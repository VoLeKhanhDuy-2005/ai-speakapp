"""SpeakApp REST API / STS Voice Broker (Python 3.12). No browser S3 credentials."""
import base64
import hashlib
import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

import boto3
from boto3.dynamodb.conditions import Attr, Key
from boto3.dynamodb.types import TypeSerializer, TypeDeserializer
from botocore.config import Config
from botocore.exceptions import ClientError

LOG = logging.getLogger(__name__)
LOG.setLevel(logging.INFO)
REGION = os.environ['AWS_REGION']
SONIC_MODEL = 'amazon.nova-2-5-sonic'
AWS_CONFIG = Config(connect_timeout=2, read_timeout=4, retries={'total_max_attempts': 2, 'mode': 'standard'})
DDB = boto3.resource('dynamodb', region_name=REGION, config=AWS_CONFIG)
# Separate low-level client; never pass typed AVs to resource.meta.client.
DB = boto3.client('dynamodb', region_name=REGION, config=AWS_CONFIG)
SQS = boto3.client('sqs', region_name=REGION, config=AWS_CONFIG)
STS = boto3.client('sts', region_name=REGION, config=AWS_CONFIG)
S3 = boto3.client('s3', region_name=REGION, config=Config(signature_version='s3v4', request_checksum_calculation='when_required'))
TOPICS = DDB.Table(os.environ['TOPICS_TABLE'])
VOICE = DDB.Table(os.environ['VOICE_SESSIONS_TABLE'])
TRANSCRIPTS = DDB.Table(os.environ['TRANSCRIPTS_TABLE'])
MISTAKES = DDB.Table(os.environ['MISTAKES_TABLE'])
MAX_SECONDS = int(os.environ['MAX_SESSION_SECONDS'])
MAX_SESSIONS = int(os.environ['MAX_SESSIONS_PER_DAY'])
MAX_SLOTS = int(os.environ['MAX_GLOBAL_ACTIVE'])
MAX_RESUMES = int(os.environ['MAX_RESUMES'])
LATE_GRACE = int(os.environ['LATE_COMPLETE_SECONDS'])
MAX_AUDIO = 10 * 1024 * 1024
MODE = os.environ['VOICE_AUTH_MODE']
CORS = os.environ['CORS_ALLOW_ORIGIN']
SER, DES = TypeSerializer(), TypeDeserializer()

class APIError(Exception):
    def __init__(self, status, code, **extra):
        self.status, self.body = status, {'error': code, **extra}


def fail(status, code, **extra):
    raise APIError(status, code, **extra)


def now():
    return int(time.time())


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def day(t):
    return datetime.fromtimestamp(t, ZoneInfo('Asia/Ho_Chi_Minh')).date().isoformat()


def json_default(v):
    if isinstance(v, Decimal):
        return int(v) if v == v.to_integral_value() else float(v)
    raise TypeError(type(v).__name__)


def reply(status, body):
    return {'statusCode': status, 'headers': {
        'Content-Type': 'application/json', 'Cache-Control': 'no-store',
        'Access-Control-Allow-Origin': CORS, 'Access-Control-Allow-Headers': 'Authorization,Content-Type',
        'Access-Control-Allow-Methods': 'GET,POST,OPTIONS', 'Vary': 'Origin'},
        'body': json.dumps(body, default=json_default, ensure_ascii=False)}


def env(name):
    value = os.getenv(name)
    if not value:
        raise RuntimeError('Missing configuration: ' + name)
    return value


def body(event):
    raw = event.get('body') or '{}'
    if event.get('isBase64Encoded'):
        raw = base64.b64decode(raw, validate=True)
    if not isinstance(raw, (str, bytes)) or len(raw) > 200000:
        fail(400, 'INVALID_BODY')
    value = json.loads(raw)
    if not isinstance(value, dict):
        fail(400, 'INVALID_BODY')
    return value


def uid(value, v4=False):
    if not isinstance(value, str):
        raise ValueError('Invalid UUID')
    u = uuid.UUID(value)
    if v4 and u.version != 4:
        raise ValueError('Expected UUID v4')
    return str(u)


def skey(user, sid):
    return {'pk': 'USER#' + user, 'sk': 'SESSION#' + sid}


def lkey(user):
    return {'pk': 'USER#' + user, 'sk': 'LOCK#ACTIVE'}


def dkey(user, date):
    return {'pk': 'USER#' + user, 'sk': 'DAY#' + date}


def slotkey(slot):
    return {'pk': 'SYSTEM', 'sk': 'SLOT#' + slot}


CONFIG_KEY = {'pk': 'SYSTEM', 'sk': 'CONFIG'}


def get(table, key):
    return table.get_item(Key=key, ConsistentRead=True).get('Item')


def avmap(data):
    return {k: SER.serialize(v) for k, v in data.items()}


def op(action, table, *, key=None, item=None, condition=None, update=None, values=None, names=None):
    obj = {'TableName': table.name}
    if key is not None: obj['Key'] = avmap(key)
    if item is not None: obj['Item'] = avmap(item)
    if condition: obj['ConditionExpression'] = condition
    if update: obj['UpdateExpression'] = update
    if values: obj['ExpressionAttributeValues'] = avmap(values)
    if names: obj['ExpressionAttributeNames'] = names
    return {action: obj}


def tx(*ops):
    DB.transact_write_items(TransactItems=list(ops))


def conditional(exc):
    return exc.response.get('Error', {}).get('Code') in ('ConditionalCheckFailedException', 'TransactionCanceledException')


def config():
    return get(VOICE, CONFIG_KEY) or {}


def enabled_check(slot):
    return op('ConditionCheck', VOICE, key=CONFIG_KEY,
              condition='voice_enabled = :on AND globalLimit >= :slot', values={':on': True, ':slot': int(slot)})


def owner_check(key, user, session, t):
    return op('ConditionCheck', VOICE, key=key,
              condition='sessionId = :sid AND userId = :u AND leaseExpiresAt > :t',
              values={':sid': session['sessionId'], ':u': user, ':t': t})


def deadline(session):
    return int(session.get('expiresAt', int(session['startedAtEpoch']) + int(session['maxSeconds'])))


def elapsed(session, t):
    return max(0, min(int(session['maxSeconds']), t - int(session['startedAtEpoch'])))


def public_session(session):
    t = now()
    status = session['status']
    if status in ('ACTIVE', 'ALLOCATING') and t >= deadline(session): status = 'EXPIRED'
    mcount = int(session['mistakeCount']) if 'mistakeCount' in session else None
    return {'sessionId': session['sessionId'], 'topicId': session['topicId'], 'status': status,
            'startedAtEpoch': int(session['startedAtEpoch']), 'maxSeconds': int(session['maxSeconds']),
            'expiresAt': deadline(session), 'leaseExpiresAt': int(session['leaseExpiresAt']),
            'slotId': session['slotId'], 'secondsUsed': int(session.get('secondsUsed', 0)),
            'secondsRemaining': max(0, deadline(session)-t) if status == 'ACTIVE' else 0,
            'mistakeCount': mcount,
            'hasMistakes': (mcount > 0) if mcount is not None else None}


def release(user, session):
    # Never delete a reassigned lease (including a UUID collision between users).
    for key in (lkey(user), slotkey(session['slotId'])):
        try:
            VOICE.delete_item(Key=key, ConditionExpression='sessionId = :sid AND userId = :u',
                              ExpressionAttributeValues={':sid': session['sessionId'], ':u': user})
        except ClientError as exc:
            if not conditional(exc): LOG.warning('lease cleanup deferred: %s', exc.response['Error']['Code'])
        except Exception as exc:
            LOG.warning('lease cleanup deferred: %s', type(exc).__name__)


def assume(user, session):
    if MODE == 'mock': return {'mode': 'mock', 'reason': 'REST-only test; no Bedrock credentials'}
    if MODE != 'sts-lab': fail(503, 'VOICE_DISABLED')
    # STS minimum = 900s. Limit NEW authorized calls to the original session deadline.
    policy = {'Version': '2012-10-17', 'Statement': [{
        'Effect': 'Allow', 'Action': 'bedrock:InvokeModel',
        'Resource': f'arn:aws:bedrock:{REGION}::foundation-model/{SONIC_MODEL}',
        'Condition': {'DateLessThan': {'aws:CurrentTime': iso(deadline(session))}}}]}
    result = STS.assume_role(RoleArn=env('SONIC_ROLE_ARN'), RoleSessionName='voice-' + uuid.uuid4().hex,
                             DurationSeconds=900, Policy=json.dumps(policy, separators=(',', ':')),
                             Tags=[{'Key': 'userId', 'Value': user}, {'Key': 'sessionId', 'Value': session['sessionId']}])
    c = result['Credentials']
    return {'mode': 'sts-lab', 'region': REGION, 'modelId': SONIC_MODEL,
            'invokeAllowedUntil': iso(deadline(session)), 'credentials': {
                'accessKeyId': c['AccessKeyId'], 'secretAccessKey': c['SecretAccessKey'],
                'sessionToken': c['SessionToken'], 'expiration': c['Expiration'].isoformat()}}


def compensate(user, session):
    # Only an ALLOCATING session can be refunded. No credentials were returned.
    try:
        tx(op('Update', VOICE, key=skey(user, session['sessionId']), condition='#s = :alloc',
              update='SET #s = :err, endedAtEpoch = :t', names={'#s': 'status'},
              values={':alloc': 'ALLOCATING', ':err': 'ERROR', ':t': now()}),
           op('Update', VOICE, key=dkey(user, session['usageDate']),
              condition='sessionCount >= :one AND reservedSeconds >= :duration',
              update='ADD sessionCount :minus, reservedSeconds :negative',
              values={':one': 1, ':duration': int(session['maxSeconds']), ':minus': -1, ':negative': -int(session['maxSeconds'])}))
    except Exception as exc:
        LOG.warning('allocation compensation deferred: %s', type(exc).__name__)
        return
    release(user, session)


def existing_start(user, sid, topic):
    s = get(VOICE, skey(user, sid))
    if not s: return None
    if s['topicId'] != topic: fail(409, 'REQUEST_ID_PAYLOAD_MISMATCH')
    out = public_session(s)
    if out['status'] == 'ALLOCATING': fail(409, 'SESSION_ALLOCATING', sessionId=sid)
    if out['status'] != 'ACTIVE': fail(409, 'REQUEST_ALREADY_USED', sessionId=sid, status=out['status'])
    out.update(repeat=True, resumeRequired=True)
    return 200, out


def start(user, data):
    topic_id = data.get('topicId')
    if not isinstance(topic_id, str) or not 1 <= len(topic_id) <= 80: fail(400, 'INVALID_TOPIC')
    sid = uid(data.get('clientRequestId'), v4=True)
    if MODE not in ('sts-lab', 'mock'): fail(503, 'VOICE_DISABLED')
    if not (1 <= MAX_SECONDS <= 900 and 1 <= MAX_SESSIONS and 1 <= MAX_SLOTS <= 100):
        raise RuntimeError('Invalid quota configuration')
    old = existing_start(user, sid, topic_id)
    if old: return old
    topic = get(TOPICS, {'topicId': topic_id})
    if not topic or topic.get('active') is not True: fail(404, 'TOPIC_NOT_FOUND')
    cfg = config()
    limit = min(MAX_SLOTS, int(cfg.get('globalLimit', 0)))
    if cfg.get('voice_enabled') is not True or limit < 1: fail(503, 'VOICE_DISABLED')
    # Rotate starting slot to reduce contention on SLOT#01.
    offset = uuid.UUID(sid).int % limit
    for i in range(limit):
        t = now(); date = day(t); expires = t + MAX_SECONDS
        slot = f'{(offset+i)%limit+1:02d}'
        session = {**skey(user, sid), 'sessionId': sid, 'userId': user, 'topicId': topic_id,
                   'status': 'ALLOCATING', 'startedAtEpoch': t, 'expiresAt': expires,
                   'leaseExpiresAt': expires, 'maxSeconds': MAX_SECONDS, 'slotId': slot,
                   'usageDate': date, 'clientRequestId': sid, 'secondsUsed': 0, 'resumeCount': 0}
        lease = {'sessionId': sid, 'userId': user, 'topicId': topic_id, 'leaseExpiresAt': expires, 'ttlDeleteAfter': expires+86400}
        try:
            tx(enabled_check(slot),
               op('Put', VOICE, item=session, condition='attribute_not_exists(pk)'),
               op('Put', VOICE, item={**lkey(user), **lease}, condition='attribute_not_exists(pk) OR leaseExpiresAt <= :t', values={':t': t}),
               op('Update', VOICE, key=dkey(user, date), update='SET updatedAtEpoch = :t ADD sessionCount :one, reservedSeconds :duration',
                  condition='(attribute_not_exists(sessionCount) OR sessionCount < :max) AND (attribute_not_exists(reservedSeconds) OR reservedSeconds <= :before)',
                  values={':t': t, ':one': 1, ':duration': MAX_SECONDS, ':max': MAX_SESSIONS, ':before': MAX_SECONDS*(MAX_SESSIONS-1)}),
               op('Put', VOICE, item={**slotkey(slot), **lease}, condition='attribute_not_exists(pk) OR leaseExpiresAt <= :t', values={':t': t}))
        except ClientError as exc:
            if not conditional(exc): raise
            reasons = [r.get('Code') for r in exc.response.get('CancellationReasons', [])]
            if any(r in ('ProvisionedThroughputExceeded', 'ThrottlingError', 'TransactionConflict') for r in reasons): fail(503, 'RETRYABLE_TRANSACTION')
            if any(r not in ('None', None, 'ConditionalCheckFailed') for r in reasons): raise
            old = existing_start(user, sid, topic_id)
            if old: return old
            cfg = config()
            if cfg.get('voice_enabled') is not True: fail(503, 'VOICE_DISABLED')
            daily = get(VOICE, dkey(user, date)) or {}
            if int(daily.get('sessionCount', 0)) >= MAX_SESSIONS or int(daily.get('reservedSeconds', 0)) + MAX_SECONDS > MAX_SECONDS*MAX_SESSIONS:
                fail(429, 'DAILY_LIMIT_EXCEEDED', dailyLimit=MAX_SESSIONS)
            lock = get(VOICE, lkey(user)) or {}
            if int(lock.get('leaseExpiresAt', 0)) > now(): fail(409, 'ACTIVE_SESSION_EXISTS', activeSessionId=lock.get('sessionId'))
            continue
        try:
            auth = assume(user, session)
            t2 = now()
            tx(enabled_check(slot), owner_check(lkey(user), user, session, t2), owner_check(slotkey(slot), user, session, t2),
               op('Update', VOICE, key=skey(user, sid), condition='#s = :alloc AND leaseExpiresAt > :t',
                  update='SET #s = :active, lastAuthAtEpoch = :t', names={'#s': 'status'},
                  values={':alloc': 'ALLOCATING', ':active': 'ACTIVE', ':t': t2}))
        except Exception as exc:
            LOG.warning('voice activation failed: %s', type(exc).__name__)
            compensate(user, session)
            fail(503, 'VOICE_AUTH_NOT_AVAILABLE')
        session['status'] = 'ACTIVE'
        return 201, {**public_session(session), 'systemPrompt': (topic.get('systemPrompt') or '').strip(), 'streamAuth': auth}
    fail(429, 'GLOBAL_BUSY')


def resume(user, session):
    t = now(); sid = session['sessionId']; slot = session['slotId']
    if MODE not in ('sts-lab', 'mock') or config().get('voice_enabled') is not True: fail(503, 'VOICE_DISABLED')
    if session['status'] != 'ACTIVE' or t >= deadline(session): fail(409, 'SESSION_EXPIRED')
    try:
        tx(enabled_check(slot), owner_check(lkey(user), user, session, t), owner_check(slotkey(slot), user, session, t),
           op('Update', VOICE, key=skey(user, sid), names={'#s': 'status'},
              condition='#s = :active AND leaseExpiresAt > :t AND (attribute_not_exists(resumeCount) OR resumeCount < :max) AND (attribute_not_exists(lastAuthAtEpoch) OR lastAuthAtEpoch <= :cool)',
              update='SET lastAuthAtEpoch = :t ADD resumeCount :one',
              values={':active': 'ACTIVE', ':t': t, ':max': MAX_RESUMES, ':cool': t-5, ':one': 1}))
    except ClientError as exc:
        if conditional(exc): fail(409, 'RESUME_DENIED_OR_RATE_LIMITED')
        raise
    auth = assume(user, session)
    # Do not return a credential if the session was closed while STS was running.
    latest = get(VOICE, skey(user, sid))
    if not latest or latest['status'] != 'ACTIVE' or now() >= deadline(latest) or config().get('voice_enabled') is not True:
        fail(409, 'SESSION_NO_LONGER_ACTIVE')
    topic = get(TOPICS, {'topicId': latest['topicId']}) or {}
    return 200, {**public_session(latest), 'systemPrompt': (topic.get('systemPrompt') or '').strip(), 'streamAuth': auth}


def validate_turns(turns):
    if not isinstance(turns, list) or not 1 <= len(turns) <= 100: fail(400, 'INVALID_TURNS')
    cleaned = []
    for row in turns:
        if not isinstance(row, dict) or row.get('speaker') not in ('USER', 'AI'): fail(400, 'INVALID_SPEAKER')
        text = row.get('text')
        if not isinstance(text, str) or not 1 <= len(text) <= 2000 or not text.strip(): fail(400, 'INVALID_TEXT')
        cleaned.append({'speaker': row['speaker'], 'text': text})
    if len(json.dumps(cleaned, ensure_ascii=False).encode('utf-8')) > 30000: fail(400, 'TRANSCRIPT_TOO_LARGE')
    return cleaned


def transcript_hash(turns):
    return hashlib.sha256(json.dumps(turns, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def usage_op(user, session, delta):
    return op('Update', VOICE, key=dkey(user, session['usageDate']), update='ADD usedSeconds :delta',
              condition='attribute_exists(pk)', values={':delta': delta})


def heartbeat(user, session):
    for _ in range(3):
        t = now()
        if session['status'] != 'ACTIVE' or t >= deadline(session): fail(409, 'SESSION_EXPIRED')
        if config().get('voice_enabled') is not True: fail(503, 'VOICE_DISABLED')
        prev = int(session.get('secondsUsed', 0)); used = max(prev, elapsed(session, t))
        try:
            tx(enabled_check(session['slotId']), owner_check(lkey(user), user, session, t), owner_check(slotkey(session['slotId']), user, session, t),
               op('Update', VOICE, key=skey(user, session['sessionId']), names={'#s': 'status'},
                  condition='#s = :active AND leaseExpiresAt > :t AND (attribute_not_exists(secondsUsed) OR secondsUsed = :prev)',
                  update='SET secondsUsed = :used, lastHeartbeatAtEpoch = :t',
                  values={':active': 'ACTIVE', ':t': t, ':prev': prev, ':used': used}),
               usage_op(user, session, used-prev))
            return 200, {'secondsUsed': used, 'secondsRemaining': max(0, deadline(session)-t)}
        except ClientError as exc:
            if not conditional(exc): raise
            session = get(VOICE, skey(user, session['sessionId']))
            if not session: fail(404, 'SESSION_NOT_FOUND')
    fail(409, 'HEARTBEAT_CONFLICT')


def enqueue(user, sid):
    key = {'userId': user, 'sessionId': sid}
    doc = get(TRANSCRIPTS, key)
    if not doc or doc.get('analysisStatus') not in ('PENDING', 'ENQUEUE_FAILED'): return
    try:
        SQS.send_message(QueueUrl=env('ANALYZE_QUEUE_URL'), MessageBody=json.dumps({
            'eventType': 'ANALYZE_TRANSCRIPT', 'userId': user, 'sessionId': sid, 'transcriptVersion': 1}))
        TRANSCRIPTS.update_item(Key=key, UpdateExpression='SET analysisStatus = :q, queuedAtEpoch = :t',
                                ConditionExpression='analysisStatus IN (:p,:f)',
                                ExpressionAttributeValues={':q': 'QUEUED', ':t': now(), ':p': 'PENDING', ':f': 'ENQUEUE_FAILED'})
    except ClientError as exc:
        if conditional(exc): return
        mark_enqueue_failed(key)
        raise
    except Exception:
        mark_enqueue_failed(key)
        raise


def mark_enqueue_failed(key):
    try:
        TRANSCRIPTS.update_item(Key=key, UpdateExpression='SET analysisStatus = :f',
                                ConditionExpression='analysisStatus IN (:p,:f)',
                                ExpressionAttributeValues={':p': 'PENDING', ':f': 'ENQUEUE_FAILED'})
    except Exception as exc:
        LOG.warning('enqueue status update deferred: %s', type(exc).__name__)


def cancel(user, session):
    sid = session['sessionId']
    for _ in range(3):
        if session['status'] == 'CANCELLED':
            release(user, session)
            return 200, {'sessionId': sid, 'status': 'CANCELLED', 'repeat': True}
        if session['status'] != 'ACTIVE': fail(409, 'SESSION_NOT_ACTIVE')
        t = now(); prev = int(session.get('secondsUsed', 0)); used = max(prev, elapsed(session, t))
        try:
            tx(op('Update', VOICE, key=skey(user, sid), names={'#s': 'status'},
                  condition='#s = :active AND (attribute_not_exists(secondsUsed) OR secondsUsed = :prev)',
                  update='SET #s = :cancelled, secondsUsed = :used, endedAtEpoch = :t',
                  values={':active': 'ACTIVE', ':prev': prev, ':cancelled': 'CANCELLED', ':used': used, ':t': t}),
               usage_op(user, session, used-prev))
        except ClientError as exc:
            if not conditional(exc): raise
            session = get(VOICE, skey(user, sid))
            if not session: fail(404, 'SESSION_NOT_FOUND')
            continue
        release(user, session)
        return 200, {'sessionId': sid, 'status': 'CANCELLED', 'secondsUsed': used}
    fail(409, 'CANCEL_CONFLICT')


def complete(user, session, data):
    sid = session['sessionId']; key = {'userId': user, 'sessionId': sid}
    turns = validate_turns(data['turns']) if 'turns' in data else None
    for _ in range(3):
        if session['status'] == 'COMPLETED':
            doc = get(TRANSCRIPTS, key)
            if not doc: fail(503, 'TRANSCRIPT_INCONSISTENT')
            if turns is not None and transcript_hash(turns) != doc.get('transcriptHash', transcript_hash(doc['turns'])):
                fail(409, 'COMPLETION_PAYLOAD_MISMATCH')
            release(user, session)
            try: enqueue(user, sid)
            except Exception: fail(503, 'QUEUE_NOT_AVAILABLE', sessionId=sid, retryComplete=True, transcriptSaved=True)
            doc = get(TRANSCRIPTS, key)
            return 200, {'sessionId': sid, 'status': 'COMPLETED', 'analysisStatus': doc['analysisStatus'], 'repeat': True}
        t = now()
        if session['status'] != 'ACTIVE' or t > deadline(session)+LATE_GRACE: fail(409, 'SESSION_NOT_ACTIVE')
        if turns is None: fail(400, 'INVALID_TURNS')
        prev = int(session.get('secondsUsed', 0)); used = max(prev, elapsed(session, t))
        status = 'PENDING' if any(x['speaker'] == 'USER' for x in turns) else 'NOT_APPLICABLE'
        doc = {**key, 'topicId': session['topicId'], 'turns': turns, 'transcriptVersion': 1,
               'transcriptHash': transcript_hash(turns), 'analysisStatus': status, 'createdAtEpoch': t}
        try:
            tx(op('Update', VOICE, key=skey(user, sid), names={'#s': 'status'},
                  condition='#s = :active AND (attribute_not_exists(secondsUsed) OR secondsUsed = :prev)',
                  update='SET #s = :done, secondsUsed = :used, endedAtEpoch = :t, analysisStatus = :astatus',
                  values={':active': 'ACTIVE', ':prev': prev, ':done': 'COMPLETED', ':used': used, ':t': t, ':astatus': status}),
               op('Put', TRANSCRIPTS, item=doc, condition='attribute_not_exists(userId)'), usage_op(user, session, used-prev))
        except ClientError as exc:
            if not conditional(exc): raise
            session = get(VOICE, skey(user, sid))
            if not session: fail(404, 'SESSION_NOT_FOUND')
            continue
        release(user, session)
        try: enqueue(user, sid)
        except Exception: fail(503, 'QUEUE_NOT_AVAILABLE', sessionId=sid, retryComplete=True, transcriptSaved=True)
        return 202, {'sessionId': sid, 'status': 'COMPLETED', 'analysisStatus': get(TRANSCRIPTS, key)['analysisStatus']}
    fail(409, 'COMPLETION_CONFLICT')


def upload(user, session, data):
    if session['status'] != 'COMPLETED': fail(409, 'SESSION_NOT_COMPLETED')
    if data.get('consent') is not True: fail(403, 'AUDIO_CONSENT_REQUIRED')
    size = data.get('sizeBytes')
    if type(size) is not int or not 1 <= size <= MAX_AUDIO: fail(400, 'INVALID_AUDIO_SIZE', maxBytes=MAX_AUDIO)
    sid = session['sessionId']; key = f'audio/{user}/{sid}.webm'
    bucket = env('AUDIO_BUCKET')
    # Sign the exact size; browser sets Content-Length automatically for a Blob.
    url = S3.generate_presigned_url('put_object', Params={'Bucket': bucket, 'Key': key,
                    'ContentType': 'audio/webm', 'ContentLength': size, 'IfNoneMatch': '*'}, ExpiresIn=120, HttpMethod='PUT')
    VOICE.update_item(Key=skey(user, sid), ConditionExpression='#s = :done', ExpressionAttributeNames={'#s': 'status'},
                      UpdateExpression='SET audioConsent = :yes, audioConsentAtEpoch = :t, audioObjectKey = :key, audioDeclaredBytes = :n',
                      ExpressionAttributeValues={':done': 'COMPLETED', ':yes': True, ':t': now(), ':key': key, ':n': size})
    return 200, {'upload': {'url': url, 'method': 'PUT', 'headers': {'Content-Type': 'audio/webm', 'If-None-Match': '*'}}, 'maxBytes': MAX_AUDIO, 'expiresIn': 120}


VALID_LEVELS = {'A1', 'A2', 'B1', 'B2', 'C1', 'C2'}
VALID_SESSION_STATUSES = {'ACTIVE', 'ALLOCATING', 'COMPLETED', 'CANCELLED', 'EXPIRED', 'ERROR'}

def parse_page_params(params, default_limit=9):
    p = params or {}
    try:
        page = int(p.get('page', 1))
        limit = int(p.get('limit', default_limit))
    except (ValueError, TypeError):
        fail(400, 'INVALID_PAGINATION')
    if page < 1 or not 1 <= limit <= 50:
        fail(400, 'INVALID_PAGINATION')
    return page, limit


def paginate(items, page, limit):
    total = len(items)
    total_pages = (total + limit - 1) // limit if total else 0
    start_idx = (page - 1) * limit
    return {
        'items': items[start_idx:start_idx + limit],
        'page': page,
        'limit': limit,
        'total': total,
        'totalPages': total_pages,
        'hasMore': page < total_pages,
    }


def parse_keyword(params):
    raw = (params or {}).get('q')
    if raw is None:
        raw = (params or {}).get('keyword')
    if raw is None:
        return None
    if not isinstance(raw, str) or len(raw) > 80:
        fail(400, 'INVALID_KEYWORD')
    kw = raw.strip().lower()
    return kw or None


def scan_active_topics(level=None):
    fe = Attr('active').eq(True)
    if level:
        fe = fe & Attr('level').eq(level)
    items = []; args = {'FilterExpression': fe}
    while True:
        result = TOPICS.scan(**args); items.extend(result['Items'])
        if 'LastEvaluatedKey' not in result: break
        args['ExclusiveStartKey'] = result['LastEvaluatedKey']
    return items


def list_topics(params):
    p = params or {}
    level = p.get('level')
    if level is not None:
        level = level.strip().upper()
        if level not in VALID_LEVELS:
            fail(400, 'INVALID_LEVEL')
    kw = parse_keyword(p)
    page, limit = parse_page_params(p)
    items = scan_active_topics(level)
    if kw:
        items = [t for t in items if kw in f"{t.get('topicId', '')} {t.get('title', '')} {t.get('role', '')}".lower()]
    items.sort(key=lambda x: str(x.get('topicId', '')))
    paged = paginate(items, page, limit)
    return {'topics': paged['items'], 'page': paged['page'], 'limit': paged['limit'],
            'total': paged['total'], 'totalPages': paged['totalPages'], 'hasMore': paged['hasMore']}


def list_sessions(user, params):
    p = params or {}
    page, limit = parse_page_params(p)
    kw = parse_keyword(p)
    status_filter = p.get('status')
    if status_filter is not None:
        status_filter = status_filter.strip().upper()
        if status_filter not in VALID_SESSION_STATUSES:
            fail(400, 'INVALID_STATUS')
    has_mistakes_raw = p.get('hasMistakes')
    has_mistakes = None
    if has_mistakes_raw is not None:
        val = str(has_mistakes_raw).strip().lower()
        if val not in ('true', 'false'):
            fail(400, 'INVALID_HAS_MISTAKES')
        has_mistakes = (val == 'true')

    matched_topic_ids = None
    if kw:
        matched_topic_ids = {
            t['topicId'] for t in scan_active_topics()
            if kw in f"{t.get('topicId', '')} {t.get('title', '')} {t.get('role', '')}".lower()
        }

    args = {'KeyConditionExpression': Key('pk').eq('USER#'+user) & Key('sk').begins_with('SESSION#'), 'ConsistentRead': True}
    raw_items = []
    while True:
        result = VOICE.query(**args); raw_items.extend(result['Items'])
        if 'LastEvaluatedKey' not in result: break
        args['ExclusiveStartKey'] = result['LastEvaluatedKey']

    sessions = []
    for raw in raw_items:
        item = public_session(raw)
        if kw and kw not in item['topicId'].lower() and item['topicId'] not in matched_topic_ids: continue
        if status_filter and item['status'] != status_filter: continue
        if has_mistakes is True and not item.get('hasMistakes'): continue
        if has_mistakes is False and (raw.get('analysisStatus') != 'ANALYZED' or item.get('mistakeCount') != 0): continue
        sessions.append(item)

    sessions.sort(key=lambda x: x['startedAtEpoch'], reverse=True)
    paged = paginate(sessions, page, limit)
    return {'sessions': paged['items'], 'page': paged['page'], 'limit': paged['limit'],
            'total': paged['total'], 'totalPages': paged['totalPages'], 'hasMore': paged['hasMore']}


def maintenance(context):
    """Optional trusted direct invocation (not a REST route). One paginated scan/run.
    Persist cursors so old records cannot starve later pages. Safe to repeat.
    """
    stats = {'requeued': 0, 'expired': 0}
    for table, label in ((TRANSCRIPTS, 'TRANSCRIPTS'), (VOICE, 'VOICE')):
        cursor_key = {'pk': 'SYSTEM', 'sk': 'MAINTENANCE#'+label}
        cursor = (get(VOICE, cursor_key) or {}).get('cursor')
        args = {'Limit': 20}
        if cursor: args['ExclusiveStartKey'] = cursor
        result = table.scan(**args)
        last = cursor
        for item in result['Items']:
            if context and context.get_remaining_time_in_millis() < 5000:
                VOICE.put_item(Item={**cursor_key, 'cursor': last})
                return stats
            last = {k: item[k] for k in (('userId', 'sessionId') if table is TRANSCRIPTS else ('pk', 'sk'))}
            try:
                if table is TRANSCRIPTS and item.get('analysisStatus') in ('PENDING', 'ENQUEUE_FAILED'):
                    enqueue(item['userId'], item['sessionId']); stats['requeued'] += 1
                elif table is VOICE and item.get('sk', '').startswith('SESSION#') and item.get('status') in ('ACTIVE', 'ALLOCATING') and now() > deadline(item)+LATE_GRACE:
                    user = item.get('userId', item['pk'].removeprefix('USER#'))
                    if item['status'] == 'ALLOCATING': compensate(user, item); continue
                    prev = int(item.get('secondsUsed', 0)); used = max(prev, int(item['maxSeconds']))
                    tx(op('Update', VOICE, key=skey(user, item['sessionId']), names={'#s': 'status'},
                          condition='#s = :active AND (attribute_not_exists(secondsUsed) OR secondsUsed = :prev)',
                          update='SET #s = :expired, secondsUsed = :used, endedAtEpoch = :t',
                          values={':active': 'ACTIVE', ':prev': prev, ':expired': 'EXPIRED', ':used': used, ':t': now()}),
                       usage_op(user, item, used-prev))
                    release(user, item); stats['expired'] += 1
            except Exception as exc:
                LOG.warning('maintenance item deferred: %s', type(exc).__name__)
        VOICE.put_item(Item={**cursor_key, 'cursor': result.get('LastEvaluatedKey')})
    return stats


def lambda_handler(event, context):
    try:
        if 'requestContext' not in event and event.get('maintenance') is True:
            return maintenance(context)
        method = event.get('httpMethod', '')
        route = f"{method} {event.get('resource', '')}" if method else event.get('routeKey', '')
        if method == 'OPTIONS' or route.startswith('OPTIONS '): return reply(200, {})
        if route in ('GET /api/health', 'GET /health'): return reply(200, {'status': 'ok', 'region': REGION})
        authorizer = (event.get('requestContext') or {}).get('authorizer') or {}
        claims = authorizer.get('claims') or (authorizer.get('jwt') or {}).get('claims') or {}
        if claims.get('token_use') not in ('id', 'access') or not claims.get('sub'): fail(401, 'UNAUTHORIZED')
        user = uid(claims['sub'])  # Cognito sub is UUID; never trust a body userId.
        expected = os.environ['COGNITO_APP_CLIENT_ID']
        if claims.get('client_id' if claims['token_use'] == 'access' else 'aud') != expected: fail(403, 'WRONG_APP_CLIENT')
        params = event.get('queryStringParameters') or {}
        if route == 'GET /api/topics': return reply(200, list_topics(params))
        if route == 'GET /api/me/quota':
            t = now(); date = day(t); d = get(VOICE, dkey(user, date)) or {}; lock = get(VOICE, lkey(user)) or {}
            active = int(lock.get('leaseExpiresAt', 0)) > t
            count = int(d.get('sessionCount', 0))
            active_topic = (lock.get('topicId') or (get(VOICE, skey(user, lock['sessionId'])) or {}).get('topicId')) if active else None
            return reply(200, {'date': date, 'usedSessions': count, 'remainingSessions': max(0, MAX_SESSIONS-count),
                'usedSeconds': int(d.get('usedSeconds', 0)), 'reservedSeconds': int(d.get('reservedSeconds', 0)),
                'dailySecondsLimit': MAX_SECONDS*MAX_SESSIONS, 'activeSession': active,
                'activeSessionId': lock.get('sessionId') if active else None, 'activeTopicId': active_topic,
                'activeSessionExpiresAt': int(lock['leaseExpiresAt']) if active else None})
        if route == 'POST /api/voice-sessions': return reply(*start(user, body(event)))
        if route == 'GET /api/voice-sessions': return reply(200, list_sessions(user, params))
        prefix = '/api/voice-sessions/{sessionId}/'
        actions = {'POST '+prefix+'resume': resume, 'POST '+prefix+'heartbeat': heartbeat,
                   'POST '+prefix+'cancel': cancel, 'POST '+prefix+'complete': complete,
                   'POST '+prefix+'audio-upload-url': upload}
        if route in actions or route == 'GET '+prefix+'mistakes':
            sid = uid((event.get('pathParameters') or {}).get('sessionId'))
            session = get(VOICE, skey(user, sid))
            if not session: fail(404, 'SESSION_NOT_FOUND')
            if route == 'GET '+prefix+'mistakes':
                doc = get(TRANSCRIPTS, {'userId': user, 'sessionId': sid}) or {}
                status = doc.get('analysisStatus', 'NOT_SUBMITTED'); items = []
                if status == 'ANALYZED':
                    args = {'KeyConditionExpression': Key('userId').eq(user) & Key('mistakeId').begins_with(f'SESSION#{sid}#MISTAKE#'), 'ConsistentRead': True}
                    while True:
                        result = MISTAKES.query(**args); items.extend(result['Items'])
                        if 'LastEvaluatedKey' not in result: break
                        args['ExclusiveStartKey'] = result['LastEvaluatedKey']
                return reply(200, {'analysisStatus': status, 'mistakes': items})
            fn = actions[route]
            return reply(*(fn(user, session, body(event)) if fn in (complete, upload) else fn(user, session)))
        fail(404, 'ROUTE_NOT_FOUND')
    except APIError as exc: return reply(exc.status, exc.body)
    except (ValueError, TypeError, UnicodeError): return reply(400, {'error': 'INVALID_INPUT'})
    except ClientError as exc:
        LOG.warning('AWS request failed: %s', exc.response.get('Error', {}).get('Code'))
        return reply(409 if conditional(exc) else 503, {'error': 'CONFLICT' if conditional(exc) else 'AWS_SERVICE_ERROR'})
    except Exception as exc:
        LOG.error('API failed: %s: %s', type(exc).__name__, exc)
        return reply(500, {'error': 'INTERNAL_SERVER_ERROR'})

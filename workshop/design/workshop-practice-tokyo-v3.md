# Workshop AWS AI Speaking — Tokyo (hướng dẫn từ đầu)

> **Phiên bản 3.0 · 04/12/2026 · AWS Region `ap-northeast-1` (Tokyo)**  
> **Nguồn thiết kế:** `workshop-overview.md` và `architecture.drawio` của nhóm.  
> **Tài khoản:** AWS Free Tier / Free plan (không đồng nghĩa mọi dịch vụ đều không mất tiền).  
> **Đầu ra:** Cognito → REST API Gateway → Lambda API/Voice Broker → DynamoDB → SQS → Lambda Worker → Nova 2.5 Sonic; website riêng tư S3/CloudFront; PoC Nova 2.5 Sonic; CloudWatch/SNS/Budgets.

![Sơ đồ kiến trúc do nhóm cung cấp](architecture.jpg)

## Đọc trước: 5 quy tắc giúp làm đúng ngay từ đầu

1. **Mỗi bước có các phần: Chuẩn bị → nhập trên Console → kiểm tra → điều kiện hoàn thành.** Đừng nhảy sang bước sau khi bài test đang lỗi.
2. Chọn **Asia Pacific (Tokyo) `ap-northeast-1`** trên Console cho DynamoDB, Lambda, API Gateway, Cognito, SQS, S3 và Bedrock. **IAM/CloudFront mang tính global; AWS WAF dùng với CloudFront cấu hình ở `us-east-1`**.
3. Theo thiết kế trong `workshop-overview.md` và `architecture.jpg`, hệ thống chỉ sử dụng **một cơ chế upload audio duy nhất là Presigned PUT URL** do Lambda API ký (không cấp IAM credentials trực tiếp cho trình duyệt để ghi S3).
4. **Theo sơ đồ `architecture.jpg` (bước 7–8) và `workshop-overview.md`,** Lambda API gọi STS `AssumeRole` vào `speakapp-sonic-role` (`VOICE_AUTH_MODE=sts-lab`) để cấp credentials hẹp cho trình duyệt stream với Nova 2.5 Sonic. Lưu ý kỹ thuật AWS: `InvokeModelWithBidirectionalStream` dùng HTTP/2 (cần kiểm chứng PoC trên trình duyệt); nếu trình duyệt không hỗ trợ trực tiếp hoặc cần ngắt cứng theo giây ở backend, chuyển sang `VOICE_AUTH_MODE=gateway` (Bedrock AgentCore Runtime / ECS) và cập nhật sơ đồ.
5. **Quota 7 phút/phiên (420 giây), 5 phiên/ngày, 1 phiên/user, 20 phiên toàn hệ thống** là chính sách ứng dụng. STS `AssumeRole` có thời hạn tối thiểu 15 phút (900 giây), nên `sts-lab` chỉ giới hạn ở tầng Voice Broker + đếm ngược phía client; chỉ WebSocket Voice Gateway ở backend mới cưỡng chế ngắt stream cứng đúng 420 giây trên production.

**Bắt buộc trước khi gọi Bedrock/WAF:** xem [AWS Free Tier](https://aws.amazon.com/free/), [Bedrock Pricing](https://aws.amazon.com/bedrock/pricing/), [WAF Pricing](https://aws.amazon.com/waf/pricing/); tạo ngân sách/cảnh báo. Free plan mới có thể hạn chế Region và quyền tạo dịch vụ. Vì nhóm đã test Lambda ở Tokyo, tiếp tục dùng Tokyo trong **cùng account/project** nhưng vẫn kiểm tra quota/credit của account đó.

---

# 0. Chuẩn bị (đầu vào chung)

## 0.1. Tạo thư mục và thống nhất tên

Tạo folder trên máy:

```text
aws-speaking-workshop-v3/
├── README.md                 # tài liệu đang đọc
├── architecture.jpg          # thiết kế nhóm
├── architecture.drawio                  # nguồn sơ đồ có thể chỉnh sửa
└── code/
    ├── lambda_api.py         # copy vào Lambda API: lambda_function.py
    └── lambda_worker.py      # copy vào Lambda Worker: lambda_function.py
```

**Tên tài nguyên sử dụng xuyên suốt (đừng tùy tiện đổi một nơi mà quên nơi khác):**

| Loại | Tên | Region |
|---|---|---|
| DynamoDB | `Topics`, `VoiceSessions`, `Transcripts`, `Mistakes` | Tokyo |
| Lambda API | `speakapp-api` | Tokyo |
| Lambda Worker | `speakapp-analyze-worker` | Tokyo |
| REST API | `speakapp-api` | Tokyo |
| SQS chính | `speakapp-tasks` | Tokyo |
| SQS DLQ | `speakapp-tasks-dlq` | Tokyo |
| SNS | `speakapp-alerts` | Tokyo |
| IAM Sonic Role | `speakapp-sonic-role` | Global |
| S3 web | `<unique>-speakapp` | Tokyo |
| S3 audio | `<unique>-speakapp-audio` | Tokyo |
| Nova 2.5 Sonic | `amazon.nova-2-5-sonic` | Tokyo (dùng cho cả Voice & Worker phân tích lỗi) |

`<unique>` nghĩa là chuỗi tên toàn cầu không trùng (ví dụ tên project + vài chữ số), **không gõ ký tự `< >` vào tên bucket**.

> Nếu đang dùng bản đã thử nghiệm, không xóa `EnglishPracticeSessions` hay user pool/Lambda cũ trước khi backup. Tài liệu v3 tập trung vào 4 bảng mới và REST API mới, có thể tái sử dụng Lambda Event Function đã chạy.

## 0.2. Kiểm tra AWS Account, CLI, quyền

1. Vào [AWS Console](https://console.aws.amazon.com/) → góc trên phải chọn **Asia Pacific (Tokyo)**.
2. Kiểm tra [Billing and Cost Management](https://console.aws.amazon.com/costmanagement/home) → **Credits / Free Tier / Bills** (tên menu có thể khác theo loại account).
3. Nếu account Free plan mới có Project region bị cố định khác Tokyo, phải kiểm tra account/project có cho phép tạo tài nguyên Tokyo không; **chọn Region trên giao diện không tự vượt được hạn chế Project**.
4. Dùng AWS CLI qua CloudShell (nếu khả dụng) hoặc máy cá nhân. Không dùng root access keys.

```bash
aws sts get-caller-identity
aws lambda list-functions --region ap-northeast-1 \
  --query 'Functions[].FunctionName'
aws dynamodb list-tables --region ap-northeast-1
```

Nếu làm hoàn toàn trên Console có thể bỏ phần CLI trừ các lệnh test sau này. **Không chia sẻ ARN đầy đủ account, secret, JWT hoặc AWS credentials trong báo cáo công khai.**

## 0.3. Bật cảnh báo chi phí **trước** Bedrock

1. Mở [AWS Budgets](https://console.aws.amazon.com/costmanagement/home#/budgets) → **Create budget**.
2. Chọn **Cost budget** (nếu giao diện hỏi mục đích, chọn custom hoặc template phù hợp).
3. Period **Monthly**, tên `speakapp-cost-guard`, chọn số USD nhóm chấp nhận trả nếu vượt credit (ví dụ `5 USD`, đây chỉ là ví dụ ngân sách, **không phải cam kết tối đa chi phí**).
4. Alert thresholds `50%`, `80%`, `100%` với email admin; kiểm tra xác nhận email nếu yêu cầu.
5. Kiểm tra lại giá theo region trước khi bật Bedrock hoặc AWS WAF.

**Nghiệm thu:** Có Budget hiển thị Active và có ít nhất một email cảnh báo.

AWS docs: [Free Tier](https://aws.amazon.com/free/), [Project region](https://docs.aws.amazon.com/accounts/latest/reference/project-regions.html), [Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html).

---

# 1. DynamoDB: tạo 4 bảng và seed dữ liệu (làm trước Lambda API)

Mở [DynamoDB Console Tokyo](https://ap-northeast-1.console.aws.amazon.com/dynamodb/home?region=ap-northeast-1) → **Tables → Create table**.

## 1.1. Tạo lần lượt 4 bảng

Điền chính xác các thông số:

| Table name | Partition key (String) | Sort key (String) | Sử dụng |
|---|---|---|---|
| `Topics` | `topicId` | **Không có** | Danh sách chủ đề và nội dung vai diễn |
| `VoiceSessions` | `pk` | `sk` | Session + lock + quota + config + slot |
| `Transcripts` | `userId` | `sessionId` | Nội dung đối thoại và trạng thái phân tích |
| `Mistakes` | `userId` | `mistakeId` | Kết quả AI phân tích lỗi |

Cấu hình cho **mỗi bảng**:

1. **Table class:** Standard.
2. **Capacity mode:** **On-Demand (`PAY_PER_REQUEST`)** cho production (tự động co giãn theo `TransactWriteItems` 5 item cùng lúc mà không bị `DYNAMODB_CAPACITY_THROTTLED` ở `globalLimit = 20`). Nếu chọn Provisioned để dự toán chi phí, bắt buộc bật **Auto Scaling**.
3. **Encryption:** AWS owned key (mặc định) hoặc AWS managed KMS key.
"4. **Point-in-time recovery (PITR):** **Bật (Enabled)** cho `VoiceSessions`, `Transcripts`, `Mistakes` (và `Topics` nếu cập nhật thường xuyên) để khôi phục dữ liệu production khi có sự cố."
"5. **Deletion protection:** **Bật (Enabled)** cho toàn bộ 4 bảng trên production để tránh xóa nhầm."
"6. **TTL (cho `VoiceSessions`):** Sau khi tạo bảng, bật **Time to Live (TTL)** trên thuộc tính `ttlDeleteAfter` để tự động dọn bản ghi `SESSION#` cũ (ví dụ sau 30–90 ngày) mà không ảnh hưởng đến kiểm tra lease `leaseExpiresAt`."
7. Chọn **Create table** → chờ trạng thái `Active` rồi mới sang bảng tiếp theo.

**Nghiệm thu:** đủ bốn bảng ở Tokyo, đúng key type. Không thêm `sessionId` thành sort key cho `Topics`.

## 1.2. Seed 3 Topics (Console hoặc CLI)

Vào **Topics → Explore items → Create item**. Thêm các thuộc tính bằng giao diện *Add new attribute* (kiểu String/Boolean), hoặc dùng CLI ở dưới. Dữ liệu logic ví dụ:

```json
{
  "topicId": "travel",
  "title": "Travel at the airport",
  "level": "A2",
  "role": "Airport check-in staff",
  "systemPrompt": "You are polite airport check-in staff. Speak simple CEFR A2 English and ask one short question at a time. Stay in character, react naturally to the literal meaning of any grammar or vocabulary mistake the traveler makes so they notice it, and keep each reply under two short sentences.",
  "active": true
}
```

> Trong DynamoDB Console, tùy chế độ editor bạn có thể cần chọn kiểu `S`/`BOOL` cho từng field, không đơn giản dán JSON thuần nếu editor đang dùng định dạng **DynamoDB JSON**.

Tạo thêm hai item `daily` và `job-interview` với đầy đủ `title`, `level`, `role`, `systemPrompt` chuẩn production (giữ vai diễn tự nhiên, mỗi lượt hỏi 1 câu ngắn, phản ứng theo đúng câu nói của người học):

```json
{
  "topicId": "daily",
  "title": "Ordering coffee and daily small talk",
  "level": "B1",
  "role": "Cafe barista",
  "systemPrompt": "You are a friendly cafe barista. Speak naturally at CEFR B1 level and ask one short question at a time. Stay in character, react naturally to the literal meaning of any grammar or vocabulary mistake the customer makes so they notice it, and keep each reply under two short sentences.",
  "active": true
}
```

```json
{
  "topicId": "job-interview",
  "title": "Software engineering job interview",
  "level": "B2",
  "role": "Technical interviewer",
  "systemPrompt": "You are a polite technical interviewer. Conduct a CEFR B2 English interview, asking one clear question at a time about past projects, teamwork, or problem-solving. Stay in character, respond naturally to what the candidate literally says—including subtle misunderstandings caused by grammar or word-choice mistakes—and keep replies concise for voice conversation.",
  "active": true
}
```

Hoặc seed nhanh cả 3 topic bằng AWS CLI (DynamoDB JSON):

```bash
aws dynamodb put-item --table-name Topics --region ap-northeast-1 \
  --item '{"topicId":{"S":"travel"},"title":{"S":"Travel at the airport"},"level":{"S":"A2"},"role":{"S":"Airport check-in staff"},"systemPrompt":{"S":"You are polite airport check-in staff. Speak simple CEFR A2 English and ask one short question at a time. Stay in character, react naturally to the literal meaning of any grammar or vocabulary mistake the traveler makes so they notice it, and keep each reply under two short sentences."},"active":{"BOOL":true}}'

aws dynamodb put-item --table-name Topics --region ap-northeast-1 \
  --item '{"topicId":{"S":"daily"},"title":{"S":"Ordering coffee and daily small talk"},"level":{"S":"B1"},"role":{"S":"Cafe barista"},"systemPrompt":{"S":"You are a friendly cafe barista. Speak naturally at CEFR B1 level and ask one short question at a time. Stay in character, react naturally to the literal meaning of any grammar or vocabulary mistake the customer makes so they notice it, and keep each reply under two short sentences."},"active":{"BOOL":true}}'

aws dynamodb put-item --table-name Topics --region ap-northeast-1 \
  --item '{"topicId":{"S":"job-interview"},"title":{"S":"Software engineering job interview"},"level":{"S":"B2"},"role":{"S":"Technical interviewer"},"systemPrompt":{"S":"You are a polite technical interviewer. Conduct a CEFR B2 English interview, asking one clear question at a time about past projects, teamwork, or problem-solving. Stay in character, respond naturally to what the candidate literally says—including subtle misunderstandings caused by grammar or word-choice mistakes—and keep replies concise for voice conversation."},"active":{"BOOL":true}}'
```

Đối chiếu lại bằng CLI:

```bash
aws dynamodb get-item --table-name Topics \
  --key '{"topicId":{"S":"travel"}}' \
  --region ap-northeast-1
```

## 1.3. Hiểu chính xác một bảng `VoiceSessions` chứa 5 loại item

**Hai khóa `pk`, `sk` đều có kiểu `String`.** `pk` là nhóm; `sk` xác định bản ghi trong nhóm. Không tạo 5 bảng riêng.

| Loại | `pk` | `sk` | Field quan trọng |
|---|---|---|---|
| session | `USER#<CognitoSub>` | `SESSION#<uuid>` | `status`, `topicId`, `startedAtEpoch`, `leaseExpiresAt`, `maxSeconds`, `slotId`, `usageDate` |
| lock | `USER#<CognitoSub>` | `LOCK#ACTIVE` | `sessionId`, `leaseExpiresAt` |
| daily usage | `USER#<CognitoSub>` | `DAY#YYYY-MM-DD` | `sessionCount`, `reservedSeconds`, `usedSeconds` |
| global config | `SYSTEM` | `CONFIG` | `voice_enabled`, `globalLimit` |
| slot | `SYSTEM` | `SLOT#01` .. `SLOT#20` | `sessionId`, `userId`, `leaseExpiresAt` |

**Không tạo sẵn `SESSION`/`LOCK`/`DAY` cho user**: Lambda API sẽ tự tạo sau khi Cognito xác thực. Chỉ tạo item `SYSTEM / CONFIG` bằng Console hoặc lệnh:

```bash
aws dynamodb put-item --table-name VoiceSessions --region ap-northeast-1 \
  --item '{"pk":{"S":"SYSTEM"},"sk":{"S":"CONFIG"},"voice_enabled":{"BOOL":true},"globalLimit":{"N":"20"}}'
```

Các item `SLOT#01`..`SLOT#20` không cần tạo sẵn trong bản code thực hành; Lambda cấp slot bằng transaction `Put` có điều kiện. Sau khi các user bắt đầu phiên mới, các item slot tương ứng mới xuất hiện.

**Thuật ngữ và hành vi thực tế:**

- **session:** metadata của phiên thoại.
- **lock:** từ chối phiên thứ hai cùng user khi lease chưa hết.
- **daily usage:** tính ngày theo `Asia/Ho_Chi_Minh`; `sessionCount` tối đa 5, `reservedSeconds` cộng trước 420s mỗi phiên và **không hoàn lại nếu kết thúc sớm trong mẫu MVP**; `usedSeconds` là số giây đo từ server khi hoàn tất.
- **global config:** `voice_enabled=false` tắt cấp phiên mới; `globalLimit=20` giới hạn slot tối đa toàn hệ thống trong code.
- **slot:** tối đa 20 phiên đồng thời trong toàn hệ thống (`SLOT#01`..`SLOT#20`) theo chính sách nhóm, không phải quota mặc định của AWS.

**Lưu ý TTL:** `leaseExpiresAt` là thời điểm quyết định lock/slot còn hiệu lực bằng **conditional write**. DynamoDB TTL chỉ xóa item không đồng bộ và không tự ngắt stream đúng giờ; không đặt TTL bằng `leaseExpiresAt` cho bản ghi cần lưu làm lịch sử. Có thể thêm trường `ttlDeleteAfter` tách biệt nếu sau này bật TTL để dọn dữ liệu cũ.

## 1.4. Không dùng chuỗi GetItem → PutItem thiếu điều kiện để cấp quota

Lambda API trong `code/lambda_api.py` dùng **DynamoDB `TransactWriteItems` gồm 5 hành động khác item**: kiểm tra config, tạo session, đặt user lock, tăng daily usage, giữ slot. Transaction đảm bảo tất cả hoặc không có gì; hai action trong cùng transaction **không được sửa/kiểm tra cùng một item bằng hai thao tác riêng**.

Nếu bảng có mức Provisioned thấp, transaction có thể cần thêm WCU so với PutItem thường. Khi test concurrency, xem metric throttling và tăng capacity nếu cần.

**Nghiệm thu bước 1:** 4 bảng `Active`, đọc được Topic `travel`, đọc được `SYSTEM/CONFIG`, chưa cần tạo bất cứ user session nào.

AWS docs: [Create table](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/getting-started-step-1.html), [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html), [TTL](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html), [Transaction limitations](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TransactWriteItems.html).

---

# 2. Cognito User Pool: tạo SPA + đăng nhập + lấy token thật

Vào [Cognito Console Tokyo](https://ap-northeast-1.console.aws.amazon.com/cognito/v2/idp/user-pools?region=ap-northeast-1).

## 2.1. Tạo User Pool/App client

Nếu nhóm đã tạo thành công User Pool/app client thì **kiểm tra và tái sử dụng**, không tạo trùng.

1. Chọn **Create application** (hoặc **User pools → Create user pool**, tùy Console).
2. Application type: **Single-page application (SPA)**.
3. Application name: `speakapp`.
4. Sign-in: **Email**; self-registration **Enabled** nếu cần test đăng ký.
5. Để **client secret trống**: public SPA client không lưu secret trong trình duyệt.
6. OAuth grant: **Authorization code**; dùng **PKCE S256** ở Postman/React khi đổi code lấy token (PKCE không nhất thiết có nút bật riêng trong Console).
7. OIDC scopes cho demo: `openid`, `email`, `profile`.
8. Callback URL dev: `http://localhost:5173/callback`.
9. Lưu → ghi **User Pool ID**, **App Client ID** và region.

Nếu không thấy callback/OAuth khi mới tạo: vào **User pool → App clients → chọn app client → Login pages → Edit**. Thêm callback ở đây.

## 2.2. Cognito Managed Login

1. User pool → **Domain** → tạo Cognito domain (nếu chưa có).
2. Domain branding: **Managed login** nếu gói/tài khoản hỗ trợ.
3. **App clients → Login pages → View login pages**, thử đăng ký/đăng nhập user test.
4. Khi không chạy React local, redirect đến `localhost:5173` có thể báo không kết nối được dù Cognito đã xác thực; để lấy access token hoàn chỉnh hãy dùng Postman tiếp theo.

## 2.3. Postman OAuth 2.0 + PKCE (nhóm đã test thành công cách này)

Trong **App clients → Login pages → Edit → Allowed callback URLs**, thêm **đúng Callback URL của Postman đang hiển thị** (Postman Desktop thường là `https://oauth.pstmn.io/v1/callback`, bản Web có thể khác). Vẫn giữ callback React.

Postman → Request → **Authorization → OAuth 2.0** → Configure New Token:

| Trường Postman | Giá trị |
|---|---|
| Grant Type | **Authorization Code (With PKCE)** |
| Callback URL | URL Postman vừa thêm vào Cognito (https://oauth.pstmn.io/v1/callback) |
| Auth URL | `https://<COGNITO_DOMAIN>/oauth2/authorize` |
| Access Token URL | `https://<COGNITO_DOMAIN>/oauth2/token` |
| Client ID | **App Client ID**, không phải User Pool ID |
| Client Secret | Để trống |
| Code Challenge Method | SHA-256 |
| Scope | `openid email profile` |
| Client Authentication | **Send client credentials in body** và đảm bảo không gửi `Authorization: Basic ...` |

Nhấn **Get New Access Token** → đăng nhập → **Use Token**.

**Lỗi nhóm đã gặp:** `invalid_client` → kiểm tra đúng App Client ID, cùng Cognito domain, SPA không secret, Postman không gửi Basic authentication cho public client. `redirect_mismatch` → callback phải khớp. Không gửi token/authorization code cho người khác.

**Nghiệm thu:** Postman có **access token** của user thử nghiệm; chưa cần API Gateway.

AWS docs: [App clients](https://docs.aws.amazon.com/cognito/latest/developerguide/user-pool-settings-client-apps.html), [Managed login](https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-managed-login.html), [Token endpoint](https://docs.aws.amazon.com/cognito/latest/developerguide/token-endpoint.html); [Postman OAuth](https://learning.postman.com/docs/use/send-requests/authorization/oauth-20/).

---

# 3. Lambda API/Voice Broker: tạo Event Function và code
## 3.0 Chuẩn bị
Vào Amazon SQS Console -> Chọn Queue → speakapp-tasks
![3.0.png](./image/3.0.png)

copy URL (có dạng https://sqs.ap-northeast-1.amazonaws.com/<ACCOUNT_ID>/speakapp-tasks). 
(Ví dụ https://sqs.ap-northeast-1.amazonaws.com/085992663711/speakapp-tasks như ảnh)
![3.0.2.png](./image/3.0.2.png)

## 3.1. Tạo **Event Function**, không phải Durable Function

Vào [Lambda Tokyo](https://ap-northeast-1.console.aws.amazon.com/lambda/home?region=ap-northeast-1) → **Event Functions → Create Event Function** (giao diện có thể ghi **Functions → Create function**).

| Mục | Điền |
|---|---|
| Function name | `speakapp-api` |
| Runtime | Python 3.12 |
| Architecture | x86_64 (default) |
| Durable execution | **OFF / không chọn** (default) |
| Execution role | Giữ role basic mà AWS tạo hoặc Role Manager gắn, sau đó bổ sung quyền có giới hạn |
| Memory | 128 MB (default) |
| Timeout | 10 giây |

"Edit Memory sau khi tạo: **Configuration → General configuration → Edit** ("nên nâng lên `256 MB` cho production để giảm cold start `boto3`" - hiện tại 138). Với Concurrency trên production (**Configuration → Concurrency → Edit**): Worker vẫn được giới hạn bằng **`Maximum concurrency = 2`** trên SQS Trigger (Mục 6.4), còn API kiểm soát tải bằng **WAF Rate-based rule** / **API Gateway Stage Throttling** (hoặc gửi yêu cầu tăng quota tại **Service Quotas → AWS Lambda → Concurrent executions**). Nếu không thấy tùy chọn role: tạo function trước, xem **Configuration → Permissions → Execution role**."

**Lỗi nhóm đã gặp:** `You cannot invoke a durable function using an unqualified ARN` → đã tạo nhầm Durable Function. Không dùng function cũ `speakapp-api` nếu còn là Durable; dùng Event Function `speakapp-api`.

## 3.2. Thêm Environment variables **trước khi chạy code**

Lambda → `speakapp-api` → **Configuration → Environment variables → Edit → Nhấn Add environment variable** (12 lần để nhập 12 cặp key value sau):

```env
TOPICS_TABLE=Topics
VOICE_SESSIONS_TABLE=VoiceSessions
TRANSCRIPTS_TABLE=Transcripts
MISTAKES_TABLE=Mistakes
MAX_SESSION_SECONDS=420
MAX_SESSIONS_PER_DAY=5
MAX_GLOBAL_ACTIVE=20
ANALYZE_QUEUE_URL=https://sqs.ap-northeast-1.amazonaws.com/<ACCOUNT_ID>/speakapp-tasks
CORS_ALLOW_ORIGIN=https://d2x7zn5ucdcfbu.cloudfront.net
"
VOICE_AUTH_MODE=disabled #tmp to test
"
```
![3.2.png](./image/3.2.png)

Nhấn Save
![3.2.2.png](./image/3.2.2.png)

Chỉ thêm các biến sau **khi có tài nguyên tương ứng** (khi bật luồng 7–8 theo sơ đồ `architecture.jpg`, đổi `VOICE_AUTH_MODE=sts-lab` với `SONIC_ROLE_ARN`; nếu dùng Voice Gateway cho production, đổi `VOICE_AUTH_MODE=gateway` với `VOICE_GATEWAY_URL`):

```env
ANALYZE_QUEUE_URL=https://sqs.ap-northeast-1.amazonaws.com/<ACCOUNT_ID>/speakapp-tasks
SONIC_ROLE_ARN=arn:aws:iam::<ACCOUNT_ID>:role/speakapp-sonic-role
VOICE_GATEWAY_URL=wss://<your-voice-gateway.example/ws>
AUDIO_BUCKET=<unique>-speakapp-audio
```

**Cẩn thận:** dấu `<...>` trong ví dụ phải được thay, không dùng nguyên văn. Không đặt AWS secret key vào environment variables. Region Lambda do AWS cung cấp sẵn qua biến `AWS_REGION`.

**Lỗi nhóm đã gặp:** `KeyError: 'TABLE_NAME'` vì code cũ đọc biến chưa tạo; bản v3 dùng `TOPICS_TABLE`, `VOICE_SESSIONS_TABLE`, v.v. Code mới đọc default ở cấp module và chỉ yêu cầu một số biến khi sử dụng tính năng đó.

## 3.3. Dán code Lambda API

1. Mở **Code → `lambda_function.py`**.
2. Copy toàn bộ file `code/lambda_api.py` vào `lambda_function.py` (không cần cài package ngoài: dùng boto3 có sẵn trong Lambda Python managed runtime).
3. Chọn **Deploy**. Kiểm tra `Last update status = Successful`.
4. **Test** với event:

```json
{"httpMethod":"GET","resource":"/api/health","path":"/api/health"}
```

Kết quả mong đợi: `Status: Succeeded`, `statusCode: 200`, body JSON chứa `{"status":"ok","region":"ap-northeast-1"}`.

> Trong file này, **`VOICE_AUTH_MODE=disabled`** nghĩa là tạo phiên và quota hoạt động nhưng **chưa cấp credentials để gọi Nova Sonic**. Bản demo luồng REST/SQS vẫn làm được mà chưa tốn chi phí gọi Sonic.

## 3.4. IAM execution role cho Lambda API (Note: tái sử dụng speakapp-lambda-api-role, nhưng thêm DynamoDB role)

Vào Lambda **Configuration → Permissions → Execution role**, nhấn role (nếu Console cho phép). Trong IAM → **Add permissions → Create inline policy → JSON**. Thay `ACCOUNT_ID` theo account thực tế; policy mẫu **chưa cần thêm STS/S3/SQS** ở mốc này:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:Scan"],
      "Resource": "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/Topics"
    },
    {
      "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:Query", "dynamodb:PutItem", "dynamodb:UpdateItem", "dynamodb:DeleteItem", "dynamodb:ConditionCheckItem"],
      "Resource": [
        "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/VoiceSessions",
        "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/Transcripts",
        "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/Mistakes"
      ]
    }
  ]
}
```

Đặt tên `EnglishSpeakingApiDynamoPolicy`. Gắn quyền ghi log CloudWatch (ví dụ managed policy `AWSLambdaBasicExecutionRole`) nếu chưa được AWS tự gắn. Khi dùng SQS, STS và S3, bổ sung policy **theo từng bước** để dễ biết quyền nào bị thiếu.

**Nghiệm thu:** `GET /api/health` trong Lambda Console thành công và IAM role chỉ có quyền cần thiết; DynamoDB chưa cần có session. **Lưu ý IAM:** DynamoDB authorize từng thao tác trong `TransactWriteItems`; `ConditionCheck` yêu cầu `dynamodb:ConditionCheckItem`, không chỉ một action IAM tên `dynamodb:TransactWriteItems`.

AWS docs: [Event Function](https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html), [Execution Role](https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html), [Memory](https://docs.aws.amazon.com/lambda/latest/dg/configuration-memory.html).

---

# 4. API Gateway REST API + Cognito User Pool Authorizer

## 4.1. Tạo REST API

Mở [API Gateway Tokyo](https://ap-northeast-1.console.aws.amazon.com/apigateway/main/apis?region=ap-northeast-1) → **Create API → REST API → Build** (không chọn *REST API Private* hay *Import*).

1. API name: `speakapp-api`, API endpoint type: **Regional**.
2. Trong mục **Resources → Create resource**, tạo lần lượt cây path theo đúng cấu trúc dưới đây (các path có `{sessionId}` bật/nhập đúng dấu ngoặc nhọn).

| Resource path (chọn node cha) | Resource name (nhập chính xác) | Bật CORS |
|---|---|---|
| `/` | `api` | Không |
| `/api/` | `health` | Không |
| `/api/` | `topics` | Có |
| `/api/` | `voice-sessions` | Có |
| `/api/voice-sessions/` | `{sessionId}` | Không |
| `/api/voice-sessions/{sessionId}/` | `heartbeat` | Có |
| `/api/voice-sessions/{sessionId}/` | `resume` | Có |
| `/api/voice-sessions/{sessionId}/` | `cancel` | Có |
| `/api/voice-sessions/{sessionId}/` | `complete` | Có |
| `/api/voice-sessions/{sessionId}/` | `mistakes` | Có |
| `/api/voice-sessions/{sessionId}/` | `audio-upload-url` | Có |
| `/api/` | `me` | Không |
| `/api/me/` | `quota` | Có |

3. Với mỗi resource, chọn **Create method**:
   - **Integration type:** Lambda function;
   - Bật **Lambda proxy integration = ON** (bắt buộc để Lambda nhận đủ `httpMethod`, `resource`, `pathParameters`, `requestContext.authorizer.claims`);
   - Chọn Lambda `speakapp-api` trong Tokyo
   - Nhấn Create Method

Tạo các method sau:

| HTTP Method | Resource path | Cognito Authorizer? |
|---|---|---|
| GET | `/api/health` | Không |
| GET | `/api/topics` | Có |
| GET | `/api/me/quota` | Có |
| POST | `/api/voice-sessions` | Có |
| POST | `/api/voice-sessions/{sessionId}/heartbeat` | Có |
| POST | `/api/voice-sessions/{sessionId}/resume` | Có |
| POST | `/api/voice-sessions/{sessionId}/complete` | Có |
| GET | `/api/voice-sessions` | Có |
| GET | `/api/voice-sessions/{sessionId}/mistakes` | Có |
| POST | `/api/voice-sessions/{sessionId}/audio-upload-url` | Có (bật sau bước S3) |

**Quan trọng:**
- Sơ đồ đặt CloudFront behavior `/api/*`, do đó API Gateway cũng dùng path **`/api/...`**. CloudFront không tự loại bỏ `/api`.
- Sau khi tạo xong (hoặc mỗi lần chỉnh sửa method/authorizer/CORS), nhấn **Deploy API** → **New stage** tên `prod` (sau đó chọn lại stage `prod` mỗi lần re-deploy).

## 4.2. Tạo Cognito User Pool Authorizer và gắn vào Method

API Gateway → chọn `speakapp-api` → **Authorizers → Create authorizer**:

| Mục | Giá trị |
|---|---|
| Authorizer name | `cognito-user-pool-authorizer` |
| Authorizer type | **Cognito** |
| Cognito user pool | Chọn User Pool ở `ap-northeast-1` vừa tạo ở bước 2 |
| Token source | `Authorization` |

Nhấn **Create authorizer**, sau đó vào từng Method (**trừ** `GET /api/health` và `OPTIONS`) → **Method request → Edit**:

- **Authorization:** chọn `cognito-user-pool-authorizer`.
- **OAuth scopes:**
  - Nếu để **trống**: REST API mặc định yêu cầu **ID token** trong header `Authorization` (nếu gửi Access token sẽ bị `401`).
  - Nếu điền `openid`: REST API sẽ xác thực **Access token** có scope `openid` (khớp với nút **Use Token** mặc định của Postman OAuth 2.0 ở bước 2.3).
- Sau khi gắn xong toàn bộ method, nhấn **Deploy API** vào stage `prod`.

Code `lambda_api.py` đọc claims từ `requestContext.authorizer.claims` (chuẩn REST API Proxy) và chấp nhận `token_use` là `access` hoặc `id` sau khi API Gateway Authorizer đã xác thực chữ ký Cognito.

## 4.3. CORS cho REST API + React

Với REST API Lambda Proxy integration, CORS gồm 2 phần:

1. **Preflight `OPTIONS`:** Trên từng resource (/api/topics
/api/me/quota
/api/voice-sessions
/api/voice-sessions/{sessionId}/heartbeat
/api/voice-sessions/{sessionId}/resume
/api/voice-sessions/{sessionId}/complete
/api/voice-sessions/{sessionId}/mistakes
/api/voice-sessions/{sessionId}/audio-upload-url) cần gọi từ trình duyệt, nhấn **Enable CORS**, chọn Access-Control-Allow-Method (`GET/POST/OPTIONS`) tương ứng, Access-Control-Allow-Headers (`Content-Type,Authorization`), Access-Control-Allow-Origin (`https://<distribution>.cloudfront.net`) → **Save**. 
2. **Response headers từ Lambda:** Trong REST API Lambda Proxy, API Gateway không tự chèn header CORS vào response của Lambda. Vì vậy `lambda_api.py` đã trả sẵn `Access-Control-Allow-Origin` dựa theo biến môi trường `CORS_ALLOW_ORIGIN` (đặt `https://<distribution>.cloudfront.net` khi lên CloudFront, hoặc `*` lúc test local).
3. Nhấn **Deploy API** vào stage `prod` sau khi bật CORS.

## 4.4. Test từng route với Postman

Tìm **Invoke URL** (API Gateway → **Stages → `prod`**):

```text
https://<API_ID>.execute-api.ap-northeast-1.amazonaws.com/prod
```

1. Gọi **GET `<INVOKE_URL>/api/health`** không token → HTTP **200**.
2. Gọi **GET `<INVOKE_URL>/api/topics`** không token → HTTP **401**.
3. Postman **Authorization → Bearer Token → token Cognito thật** (dùng Access token nếu đã đặt OAuth scope `openid`, hoặc ID token nếu để trống OAuth scopes); gọi `GET <INVOKE_URL>/api/topics` → HTTP **200**, có `travel`.
4. Nếu `403 Missing Authentication Token`, kiểm tra lại đã **Deploy API** vào stage `prod` và URL có đúng `/prod/api/...` chưa. Nếu `404`, kiểm tra `httpMethod` + `resource` và Lambda Proxy integration. Nếu `500`, xem **Lambda → Monitor → CloudWatch Logs**. Nếu `401`, kiểm tra loại token (Access vs ID) khớp với OAuth scopes trên Method Request.

**Nghiệm thu:** Có cả 200 với token và 401 khi không token; Login Page xuất hiện **chưa phải bằng chứng** API đã gắn Cognito.

AWS docs: [REST APIs](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-rest-api.html), [Cognito user pool authorizer](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html), [REST API CORS](https://docs.aws.amazon.com/apigateway/latest/developerguide/how-to-cors.html).

---

# 5. Kiểm thử VoiceSessions quota, lock, daily usage, global slots (chưa gọi Bedrock)

**Giá trị demo** lấy từ environment variables (nhóm đặt):

| Quy tắc | Giá trị | Nơi thực thi |
|---|---|---|
| Max session | 420 giây | Server đo elapsed và báo `maxSeconds`; voice gateway mới có thể cắt stream thật |
| Sessions per user/day | 5 | DynamoDB daily item với condition |
| Daily allocated seconds | 2100 | DynamoDB daily item với condition |
| Concurrent sessions per user | 1 | `LOCK#ACTIVE` lease có condition |
| Concurrent sessions system | 20 | `SLOT#01`..`SLOT#20` lease có condition |
| Kill switch | `voice_enabled` | `SYSTEM/CONFIG` |
| Quota date reset | `Asia/Ho_Chi_Minh` | Python `zoneinfo` |

## 5.1. Tạo session đầu tiên qua Postman

1. Đảm bảo `VoiceSessions` đã có item `SYSTEM / CONFIG` với `voice_enabled = true`, `globalLimit = 20`.
2. Postman tạo request `POST <INVOKE_URL>/api/voice-sessions`.
3. Authorization: **Bearer Token** (access token Cognito).
4. Body → raw → JSON. Tạo UUID mới trên máy:

```bash
python -c 'import uuid; print(uuid.uuid4())'
```

5. Dán UUID vừa sinh vào `clientRequestId` (mỗi phiên mới dùng UUID mới):

```json
{
  "topicId": "travel",
  "clientRequestId": "11111111-2222-4333-8444-555555555555"
}
```

6. Nhấn **Send**. Kết quả mong đợi **201**, JSON có `sessionId`, `maxSeconds = 420`, `slotId = 01 hoặc 02`, `streamAuth.mode = disabled`.
7. DynamoDB → **VoiceSessions → Explore table items** → tìm các item:
   - `USER#<sub> / SESSION#<uuid>`;
   - `USER#<sub> / LOCK#ACTIVE`;
   - `USER#<sub> / DAY#<ngày VN>`;
   - `SYSTEM / SLOT#01` (hoặc `SLOT#02`..`SLOT#20` nếu đang có phiên khác chạy song song).

Nếu trả `503 VOICE_DISABLED`, thiếu config hoặc `voice_enabled` chưa phải Boolean `true`. Nếu `AccessDeniedException`, kiểm tra quyền `dynamodb:ConditionCheckItem` (cho thao tác ConditionCheck trong transaction), `PutItem` và `UpdateItem` ở bước 3.4. Nếu có transaction conflict, xem lock/quota và throughput. Code trả `503 DYNAMODB_CAPACITY_THROTTLED` nếu DynamoDB báo thiếu throughput trong cancellation reasons.

## 5.2. Test khóa phiên trùng

Ngay sau request 201, tạo UUID **khác**, gọi lại `POST /api/voice-sessions` bằng cùng Cognito user. Kết quả hợp lý là **409 `ACTIVE_SESSION_EXISTS`**. Với nhiều tài khoản test khác nhau, hệ thống có thể mở đồng thời đến `globalLimit = 20` slot; tài khoản thứ 21 (hoặc khi tạm hạ `globalLimit = 2` trong `SYSTEM/CONFIG` để test nhanh với 3 tài khoản) sẽ nhận **429 `GLOBAL_BUSY`** nếu các slot vẫn còn hiệu lực.

## 5.3. Test heartbeat và kết thúc

POST `<INVOKE_URL>/api/voice-sessions/<sessionId>/heartbeat` với Bearer token; body `{}`. Kết quả trả `secondsUsed`, `secondsRemaining` tính bằng **thời gian server**, không tin số giây do client gửi.

Sau đó POST `<INVOKE_URL>/api/voice-sessions/<sessionId>/complete`, Body:

```json
{
  "turns": [
    {"speaker": "USER", "text": "She go to school yesterday."},
    {"speaker": "AI", "text": "Can you try using the past tense?"}
  ]
}
```

**Lưu ý:** Ở bước này **chưa có SQS**, nên `/complete` sẽ trả `503 QUEUE_NOT_AVAILABLE` sau khi đã ghi transcript/đánh dấu session `COMPLETED`. Đây là trạng thái **trung gian đã dự kiến**, không phải lỗi DynamoDB. Sau khi tạo SQS ở bước 6, bạn gọi lại `/complete` để enqueue lại. Hoặc chờ tạo SQS rồi mới kiểm tra complete để nhận **202** ngay lần đầu.

Kiểm tra `VoiceSessions`: session chuyển `COMPLETED`, `LOCK#ACTIVE`/`SLOT#...` được giải phóng nếu còn thuộc phiên đó; `Transcripts` có item `userId/sessionId` và `analysisStatus` đang chờ queue. Khi bị mất mạng, lease sẽ hết thời gian mà không cần DynamoDB TTL chạy đúng phút. Dừng stream thật sau 420 giây **chỉ được bảo đảm bởi voice gateway**.

## 5.4. Test quota ngày

Tạo/hoàn tất đủ **5 phiên** (mỗi phiên phải có UUID mới), rồi thử lần 6 → **429 `DAILY_LIMIT_EXCEEDED`**. Nếu đã tạo session thử trước đó, bộ đếm trong item `DAY#YYYY-MM-DD` sẽ tính vào số lượt. Không reset daily usage của user thật để vượt quota; chỉ dùng user test riêng.

## 5.5. Test cờ tắt AI

DynamoDB → `VoiceSessions` → item `pk=SYSTEM,sk=CONFIG` → Edit → `voice_enabled=false` (Boolean). Thử tạo mới → **503 `VOICE_DISABLED`**. Sau bài test nhớ bật lại nếu còn muốn demo.

**Giới hạn kỹ thuật quan trọng:** Bản code có giao dịch atomic lúc **cấp phiên**, nhưng chưa có cơ chế chủ động thu hồi STS credentials hoặc server tự đóng browser→Bedrock direct stream. Vì vậy đây là **quota đối với broker**, không phải giới hạn cứng tiền model nếu trình duyệt có thể tự ký request Bedrock sau khi nhận credentials.

AWS docs: [Conditional writes](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/Expressions.ConditionExpressions.html), [Transactions](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis.html), [STS session duration](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html).

---

# 6. SQS + DLQ + Lambda Worker + Nova 2.5 Sonic (phân tích lỗi bất đồng bộ)

## 6.1. Tạo DLQ trước

Mở [SQS Console Tokyo](https://ap-northeast-1.console.aws.amazon.com/sqs/v2/home?region=ap-northeast-1) → **Create queue**:

1. Type: **Standard**.
2. Name: `speakapp-tasks-dlq`.
3. Encryption: mặc định SSE-SQS (tránh tùy ý dùng KMS key tính phí khi đang học).
4. Message retention: `14 days` (Visibility timeout giữ mặc định `30 seconds`).
5. Create queue; copy **ARN** của DLQ.

## 6.2. Tạo main queue và redrive

Tạo queue `speakapp-tasks`:

1. Type Standard; **Visibility timeout = 180 seconds** (`3 Minutes`).
2. Message retention `4 days`.
3. **Dead-letter queue / Redrive policy** → Enable → chọn `speakapp-tasks-dlq`, **Maximum receives = 3**.
4. Create queue → copy **Queue URL** và **Queue ARN**.

**Lý do visibility 180s:** Worker timeout 30s (với `SONIC_TIMEOUT_SECONDS=22`); AWS khuyến nghị ít nhất `6 × timeout` cho SQS Lambda trigger. DLQ không đồng nghĩa Lambda `on-failure destination`.

## 6.3. Thêm SQS environment và IAM cho API Lambda

Lambda API → Configuration → Environment variables:

```env
ANALYZE_QUEUE_URL=<queue-url-copy-tu-SQS>
```

Execution role của Lambda API → tạo inline policy `EnglishSpeakingEnqueuePolicy`:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["sqs:SendMessage"],
      "Resource": "arn:aws:sqs:ap-northeast-1:ACCOUNT_ID:speakapp-tasks"
    }
  ]
}
```

## 6.4. Tạo Lambda Worker **Event Function**

Tại mục Event Functions của Lamda Console (https://ap-northeast-1.console.aws.amazon.com/lambda/home?region=ap-northeast-1#/functions), nhấn Create Event Function

| Mục | Giá trị |
|---|---|
| Function name | `speakapp-analyze-worker` |
| Runtime | Python 3.12 |
| Memory | 256 MB (hoặc 512 MB cho `awscrt` + `asyncio`) |
| Timeout | 30 giây (khớp 180 giây/6 với SQS, lớn hơn `SONIC_TIMEOUT_SECONDS=22`) |
| Durable execution | OFF |
| Execution role | Role basic, bổ sung quyền DynamoDB/SQS/Bedrock đúng phạm vi |

**Đóng gói code và thư viện ngoài (bắt buộc):** `lambda_function_speakapp-analyze-worker.py` sử dụng `aws_sdk_bedrock_runtime`, `smithy_http.aio.crt` và `awscrt` (**không có sẵn** trong Lambda Python 3.12 managed runtime, không thể chỉ dán code vào Console). Trên máy Linux/WSL hoặc Docker (`--platform manylinux2014_x86_64`), cài dependencies vào thư mục `package/` cùng file `lambda_function.py` rồi nén `.zip` upload lên Lambda (qua tạo Lambda Layer):

Environment variables:

```env
TRANSCRIPTS_TABLE=Transcripts
MISTAKES_TABLE=Mistakes
MODEL_ID=amazon.nova-2-5-sonic
SONIC_REGION=ap-northeast-1
SONIC_TIMEOUT_SECONDS=22
```

"Role Worker → gắn managed policy **`AWSLambdaSQSQueueExecutionRole`** (hoặc cấp riêng SQS `ReceiveMessage`, `DeleteMessage`, `GetQueueAttributes`) và inline DynamoDB:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["dynamodb:GetItem", "dynamodb:UpdateItem", "dynamodb:PutItem"],
    "Resource": [
      "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/Transcripts",
      "arn:aws:dynamodb:ap-northeast-1:ACCOUNT_ID:table/Mistakes"
    ]
  }]
}
```
"

Trong Lambda Worker → **Configuration → Triggers → Add trigger**:

![7.1.add_trigger.png](./image/7.1.add_trigger.png)

- Chọn Trigger configuration: SQS -> Chọn SQS queue: `speakapp-tasks` -> Chọn Activate trigger -> Batch size **1** (để dễ debug)
![6.4.Add_trigger.png](./image/6.4.Add_trigger.png)
- **An toàn chi phí:** cấu hình **Maximum concurrency = 2** cho SQS event source mapping nếu Console hỗ trợ; với workshop ít người hãy giới hạn concurrency Worker, theo dõi throughput trước khi tăng.
![6.4.2.maximum_concurrency.png](./image/6.4.2.maximum_concurrency.png)

## 6.5. Test `/complete` → SQS (chưa gọi Bedrock)

1. Đảm bảo Lambda API đã lưu transcript bằng `/complete` tại bước 5.
2. Nếu trước đó complete trả `503 QUEUE_NOT_AVAILABLE` (và bạn chưa bật trigger hoặc muốn giữ message trong queue để kiểm tra trước), gọi lại `/complete` cùng session để enqueue lại; khi đã có queue, response có thể là 200 (idempotent) hoặc 202 tùy thời điểm.
3. Kiểm tra DynamoDB → `Transcripts`, tìm `userId/sessionId` → `analysisStatus` chuyển sang `QUEUED`.
4. Nếu chưa cấp quyền Bedrock ở bước 6.6 mà trigger đang bật, Worker sẽ fail `AccessDeniedException` khi gọi `InvokeModelWithBidirectionalStream` và retry sang DLQ. Để test đường truyền SQS → Worker trước khi gọi model, gắn quyền Bedrock ở bước 6.6 rồi mới gửi session thật.

Nếu không có transcript trước, tạo một session **mới** rồi complete sau khi queue đã tạo. Không gửi message ngẫu nhiên với `userId/sessionId` không có trong Transcripts (sẽ retry và vào DLQ).

## 6.6. Bật Nova 2.5 Sonic cho Worker **sau khi nhóm phê duyệt chi phí & kiểm tra quota**

1. Mở [Amazon Bedrock Tokyo](https://ap-northeast-1.console.aws.amazon.com/bedrock/home?region=ap-northeast-1), xác nhận model `amazon.nova-2-5-sonic` khả dụng và kiểm tra **Service Quotas → Amazon Bedrock** đảm bảo `Applied account-level quota value > 0` cho Nova 2 Sonic.
2. Kiểm tra metadata model qua CLI:

```bash
aws bedrock get-foundation-model \
  --model-identifier amazon.nova-2-5-sonic \
  --region ap-northeast-1
```

3. Role Worker → tạo inline policy Bedrock chỉ cho đúng model `amazon.nova-2-5-sonic` tại Tokyo (API `InvokeModelWithBidirectionalStream` dùng quyền IAM `bedrock:InvokeModel`):

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"],
      "Resource": "arn:aws:bedrock:ap-northeast-1::foundation-model/amazon.nova-2-5-sonic"
    }
  ]
}
```

4. Gửi một session mới có transcript đúng cú pháp qua `/complete`.
5. CloudWatch Worker: Worker mở bidirectional stream gửi text prompt + silence PCM và nhận tool call `submit_mistakes`; nếu lỗi JSON/schema hoặc stream kết thúc không có tool call hợp lệ → Lambda raise exception, SQS retry; đạt 3 lần vào DLQ. Đọc `Mistakes` theo `userId` và `SESSION#<id>#MISTAKE#...` để xác nhận kết quả thật (`analysisStatus = ANALYZED`).

Với test cố ý DLQ, **không cần gửi transcript thật để gọi model**. Thay vào đó gửi một SQS message sai `eventType` tới main queue bằng Console (Send and receive messages); Worker sẽ raise `ValueError("Unexpected event type")` **trước khi gọi Bedrock** nên không tốn token model. Sau 3 lần nhận (theo Maximum receives = 3) và visibility timeout, message vào DLQ. Xóa message test sau khi lấy bằng chứng.

**Lưu ý:** Worker dùng xử lý at-least-once. `mistakeId` xác định theo session + index và `PutItem` có điều kiện để tránh trùng. Worker chỉ kiểm lỗi ngữ pháp/từ vựng từ transcript chữ qua tool `submit_mistakes`, **không chấm phát âm định lượng**.

AWS docs: [SQS event source mapping](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html), [SQS retries & DLQ](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html), [Nova 2.5 Sonic model](https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-5-sonic.html).

---

# 7. Nova 2.5 Sonic + Voice Broker: triển khai có điểm kiểm chứng PoC

## 7.1. Kiểm tra model và chi phí tại Tokyo

Bedrock Console chọn `ap-northeast-1`. Qua CloudShell:

```bash
aws bedrock get-foundation-model \
  --model-identifier amazon.nova-2-5-sonic \
  --region ap-northeast-1
```

Nova 2.5 Sonic dùng API streaming hai chiều `InvokeModelWithBidirectionalStream` và quyền IAM `bedrock:InvokeModel`. Kết quả get-foundation-model chỉ xác nhận metadata, **không xác nhận thực sự Invoke thành công**. AWS có hạn mức concurrent streams theo tài khoản/region; nhóm đang đặt thêm giới hạn 20 phiên đồng thời riêng của ứng dụng.

## 7.2. PoC local **trước** khi cấp credentials trên trình duyệt

1. Tạo thư mục demo local, `python -m venv .venv`, cài thư viện theo chính ví dụ trong tài liệu AWS (phụ thuộc phiên bản SDK).
2. Theo [Nova Sonic getting started](https://docs.aws.amazon.com/nova/latest/nova2-userguide/sonic-getting-started.html) và [AWS Samples Nova 2.5 Migration](https://github.com/aws-samples/amazon-ai-samples/blob/main/speech-to-speech/amazon-nova-2.5-sonic/Getting_Started_and_Migrating_to_Nova_2.5_Sonic.md), cấu hình region Tokyo và model ID `amazon.nova-2-5-sonic`.
3. Kiểm chứng microphone input, phản hồi audio output, transcript và việc đóng stream. Dùng **1–2 phút/phiên**, tối đa vài lượt trước khi xem billing.
4. Ghi bằng chứng: model ID, region, thời lượng, screenshot log, kết quả nghe được. **Không chép access keys vào frontend repo.**

> Các ví dụ Nova 2 Sonic cũ không mặc nhiên tương thích từng field với Nova 2.5 Sonic. Nếu sample yêu cầu phiên bản SDK mới hoặc đổi constructor/model ID, làm theo tài liệu phiên bản tương ứng thay vì copy code không kiểm chứng.

## 7.3. Tạo IAM Role riêng cho Sonic (chỉ khi PoC đạt) (H làm r)

Vào [IAM Roles](https://console.aws.amazon.com/iam/home#/roles) → **Create role → Custom trust policy** (nếu Role Manager giới hạn, nhờ admin cấp). Thay `ACCOUNT_ID` và **tên execution role thật của Lambda API**:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"AWS": "arn:aws:iam::ACCOUNT_ID:role/<API_EXECUTION_ROLE_NAME>"},
    "Action": ["sts:AssumeRole", "sts:TagSession"]
  }]
}
```

Tên role: `speakapp-sonic-role`. Permissions policy chỉ cho đúng model:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["bedrock:InvokeModel"],
    "Resource": "arn:aws:bedrock:ap-northeast-1::foundation-model/amazon.nova-2-5-sonic"
  }]
}
```

Role API Lambda → gắn policy chỉ cho AssumeRole/TagSession đối với **Sonic role**:

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["sts:AssumeRole", "sts:TagSession"],
    "Resource": "arn:aws:iam::ACCOUNT_ID:role/speakapp-sonic-role"
  }]
}
```

**Nghiệm thu IAM:** API Lambda assume role thành công nếu đúng role, không assume được các role khác; Sonic role **không** có S3 hoặc DynamoDB permissions. Tránh logging credentials.

## 7.4. Bật Voice Broker theo sơ đồ (`VOICE_AUTH_MODE=sts-lab`)

Theo bước 7–8 trong `architecture.jpg` và `workshop-overview.md`, Lambda API gọi STS `AssumeRole` vào `speakapp-sonic-role` với session policy chỉ cho `bedrock:InvokeModel` trên `arn:aws:bedrock:ap-northeast-1::foundation-model/amazon.nova-2-5-sonic` và session tag `userId`:

```env
VOICE_AUTH_MODE=sts-lab
SONIC_ROLE_ARN=arn:aws:iam::ACCOUNT_ID:role/speakapp-sonic-role
```

SONIC_ROLE_ARN=arn:aws:iam::085992663711:role/speakapp-sonic-role

POST `/api/voice-sessions` với JWT Cognito sau khi pass quota sẽ trả `sessionId`, `maxSeconds = 420`, và `streamAuth.credentials` (AWS temporary credentials). **Lưu ý bảo mật:** không ghi response chứa credentials vào Postman public collection, CloudWatch, browser analytics hoặc `localStorage`.

**Giới hạn kỹ thuật cần biết cho production:** STS `AssumeRole` có `DurationSeconds` tối thiểu **900 giây (15 phút)** trong khi mỗi phiên chỉ 420 giây (7 phút). Temporary credentials vẫn còn hiệu lực cho đến khi hết 900 giây ngay cả khi server đã đánh dấu `COMPLETED` hoặc `voice_enabled=false`. Frontend đếm ngược đến `maxSeconds` để đóng stream, nhưng không thể coi đây là cơ chế chặn cứng chi phí ở tầng IAM.

## 7.5. Kiểm chứng Browser Direct (theo sơ đồ) vs Voice Gateway (production cứng)

1. **Theo đúng sơ đồ (`architecture.jpg` bước 8 — Browser Direct SigV4):** Trình duyệt dùng credentials từ `sts-lab` để mở stream với Nova 2.5 Sonic. Vì `InvokeModelWithBidirectionalStream` chạy trên HTTP/2, **phải kiểm chứng PoC thực tế trên trình duyệt mục tiêu**; nếu SDK/trình duyệt không hỗ trợ trực tiếp HTTP/2 bidirectional streaming hoặc cần ngắt cứng đúng 420 giây từ server, chuyển sang phương án 2.
2. **Phương án Production cứng — WebSocket Voice Gateway (`VOICE_AUTH_MODE=gateway`):** **Browser ↔ Authenticated WebSocket Voice Gateway (Bedrock AgentCore Runtime tại `ap-northeast-1` hoặc ECS/Fargate) ↔ Bedrock Nova 2.5 Sonic**. Gateway giữ credentials IAM ở backend, xác thực JWT + `sessionId`, và tự động đóng stream cứng sau 420 giây (nếu chọn phương án này, cập nhật thêm node Voice Gateway vào `architecture.drawio` / `workshop-overview.md`).

AWS docs: [AgentCore WebSocket bidirectional streaming](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-bidirectional-streaming-examples.html), [AWS sample WebSocket + React](https://github.com/aws-samples/sample-nova-sonic-websocket-agentcore).

**Điều kiện nghiệm thu voice:** trong cùng một buổi thử, có microphone → AI audio → transcript; session hết 420s được đóng đúng hạn; lưu `turns` qua `/complete` để Worker phân tích.

---

# 8. S3 Audio: presigned PUT URL

## 8.1. Tạo bucket Audio private (H làm r)

Vào [S3 Console](https://s3.console.aws.amazon.com/s3/home?region=ap-northeast-1) → **Create bucket**:

- Region `ap-northeast-1`;
- Bucket name `<unique>-speakapp-audio`;
- **Block all public access = ON**;
- Default encryption: SSE-S3;
- Không bật các tính năng có thể phát sinh phí mà nhóm chưa duyệt.

Bucket → Permissions → **CORS configuration** (thay origin phù hợp):

```json
[
  {
    "AllowedHeaders": ["*"],
    "AllowedMethods": ["PUT"],
    "AllowedOrigins": ["https://<CLOUDFRONT_DOMAIN>"],
    "ExposeHeaders": [],
    "MaxAgeSeconds": 300
  }
]
```

Ghi chú: bản MVP upload trực tiếp lên S3 bằng **presigned PUT URL**, nên CORS chỉ cần cho phép `PUT`. Khi frontend deploy CloudFront, thêm origin HTTPS thực tế. Không cung cấp bucket policy public.

## 8.2. IAM cho API Lambda để ký upload

Thêm Environment variable:

```env
AUDIO_BUCKET=<unique>-speakapp-audio
```
AUDIO_BUCKET=speakapp-audio-utehihihaha

API execution role → inline policy: (H làm r)

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:PutObject"],
    "Resource": "arn:aws:s3:::<unique>-speakapp-audio/audio/*"
  }]
}
```

Trong code API v3, endpoint `POST /api/voice-sessions/{sessionId}/audio-upload-url` chỉ trả presigned PUT URL **khi JWT hợp lệ, user sở hữu session, session đã COMPLETED, request có `{"consent":true}`**.

Test request body:

```json
{"consent": true}
```

Kết quả trả về gồm `upload.url`, `upload.method = "PUT"`, `upload.headers` (`Content-Type: audio/webm`) và `maxBytes=10485760`. Phía web dùng `fetch(upload.url, { method: "PUT", headers: upload.headers, body: audioBlob })` để upload trực tiếp file `.webm` lên S3 (presigned PUT URL kiểm soát `Content-Type` và thời hạn `ExpiresIn=120` giây; việc kiểm tra dung lượng tối đa `maxBytes` thực hiện ở tầng ứng dụng trước khi upload). **Không log presigned URL.** Test upload xong, kiểm tra object xuất hiện trong S3 prefix `audio/<userSub>/<sessionId>.webm`, bucket vẫn private.

**Lưu ý về quyền:** Presigned PUT URL được ký bằng execution role của Lambda; quyền `s3:PutObject` của role trên prefix `audio/*` là điều kiện bắt buộc. Không cấp `s3:*` cho Cognito user hoặc mọi browser.

**Đối chiếu:** [STS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html), [S3 presigned URL upload](https://docs.aws.amazon.com/AmazonS3/latest/userguide/PresignedUrlUploadObject.html).

---

# 9. S3 Web UI + CloudFront (HTTPS + routing `/api/*`)

Bước này do người phụ trách frontend/hạ tầng làm, nhưng bạn cần hiểu chính xác API origin để tích hợp.

## 9.1. S3 Web UI private

1. S3 → Create bucket `<unique>-speakapp` (Tokyo); **Block all public access ON**. (H làm r)
2. Frontend React/Vite build `npm run build` → có thư mục `dist/` (hoặc UI build của nhóm).
3. S3 bucket → **Upload** các file bên trong `dist/` sao cho `index.html` nằm ở gốc bucket.
4. **Không bật S3 static website hosting** nếu dùng CloudFront OAC. CloudFront sẽ đọc qua **S3 REST origin**.

## 9.2. CloudFront distribution + OAC

1. CloudFront → **Create distribution**.
2. Origin: chọn S3 bucket Web UI, dùng **S3 REST endpoint** (không dùng website endpoint).
3. **Origin access:** Origin Access Control (OAC), chọn/create OAC, ký request (Sign requests).
4. Copy bucket policy được Console gợi ý, giới hạn đọc `s3:GetObject` cho `cloudfront.amazonaws.com` **kèm SourceArn đúng distribution ARN**; paste vào S3 Web bucket → Permissions → Bucket policy.
5. Viewer protocol policy: **Redirect HTTP to HTTPS**.
6. Default root object: `index.html`.
7. SPA deep link/refresh: cấu hình custom error/rewrite `/index.html` phù hợp, nhưng **không biến lỗi `/api/*` thành HTML**.
8. Wait distribution status `Deployed`, mở `https://<DISTRIBUTION>.cloudfront.net` để kiểm tra UI.

## 9.3. Thêm API Gateway thành origin thứ hai

CloudFront → Distribution → **Origins → Create origin**:

- Origin domain: hostname API Gateway `API_ID.execute-api.ap-northeast-1.amazonaws.com` (không gõ `https://`, không gõ path).
- **Origin path:** `/prod` (bắt buộc với REST API có stage `prod`, để CloudFront nối `/prod` + `/api/...` thành `/prod/api/...`).
- Origin type: API Gateway/Custom origin phù hợp.
- Origin protocol: HTTPS only.

Tab **Behaviors → Create behavior**:

| Field | Giá trị |
|---|---|
| Path pattern | `/api/*` |
| Origin | API Gateway origin mới |
| Allowed methods | GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE |
| Cache policy | **CachingDisabled** |
| Origin request policy | **AllViewerExceptHostHeader** (kiểm tra Authorization được forward) |
| Viewer protocol | Redirect HTTP to HTTPS |

**API URL cần hoạt động theo hai đường:**

- API origin: `https://<API_ID>.execute-api.ap-northeast-1.amazonaws.com/prod/api/health`
- CloudFront: `https://<DISTRIBUTION>.cloudfront.net/api/health`

Nếu origin không forward `Authorization`, JWT routes sẽ trả 401. Nếu API Gateway chỉ trả HTML khi 404, kiểm tra default SPA error mapping (chỉ áp dụng Web UI). Nếu frontend chạy cùng domain CloudFront và gọi `/api/*` cùng origin, thường không gặp vấn đề CORS.

## 9.4. Cập nhật Cognito callbacks và redirect (R ở bước trước)

Cognito User Pool → App client → **Login pages → Edit** → Allowed callback URLs thêm:

```text
https://<DISTRIBUTION>.cloudfront.net/callback
```

Allowed sign-out URL có thể thêm `https://<DISTRIBUTION>.cloudfront.net/`. Giữ localhost để dev. Frontend React phải dùng đúng Cognito domain, Client ID, callback URL và Authorization Code + PKCE.

**Nghiệm thu:** Mở SPA qua CloudFront HTTPS → login Cognito → React nhận token → gọi `/api/topics` 200, `/api/me/quota` 200, không JWT 401.

AWS docs: [CloudFront OAC for S3](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html), [Origin request policy](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-origin-request-policies.html), [REST API Cognito authorizer](https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html).

---

# 10. WAF & Khóa Origin (Bắt buộc cho Production)

Trên production, cần bảo vệ cả **CloudFront** lẫn **REST API** để tránh truy cập trực tiếp bỏ qua CloudFront:

1. **AWS WAF trên CloudFront (`us-east-1`, scope Global):**
   - Vào AWS WAF Console → chọn scope **Global (CloudFront)** tại `us-east-1`.
   - Tạo Web ACL, gắn vào **CloudFront distribution**.
   - Bật AWS Managed Rules (ví dụ `AWSManagedRulesCommonRuleSet`) và thêm **Rate-based rule** cho URI path `/api/voice-sessions`.
2. **Bảo vệ REST API không bị gọi thẳng qua `execute-api` (`ap-northeast-1`, scope Regional):**
   - Trong **CloudFront → Origin (API Gateway) → Custom headers**, thêm header bí mật `x-origin-verify` với giá trị ngẫu nhiên độ entropy cao (lưu trong AWS Secrets Manager).
   - Tạo Web ACL scope **Regional** tại `ap-northeast-1`, gắn vào stage `prod` của REST API `speakapp-api`, thêm rule: **chặn (`403 Block`)** mọi request không có header `x-origin-verify` khớp giá trị bí mật (kết hợp rate-based rule nếu cần).
   - Lưu ý: AWS WAF sẽ tính phí theo Web ACL, số rule và lượng request.

**Nghiệm thu:** Request đi qua CloudFront hợp lệ trả 200/401 đúng theo JWT; request gọi thẳng `https://<API_ID>.execute-api.ap-northeast-1.amazonaws.com/prod/...` thiếu `x-origin-verify` bị WAF Regional chặn `403`.

AWS docs: [WAF resources](https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html), [Restricting access to API Gateway](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/restrict-access-to-load-balancer.html), [WAF pricing](https://aws.amazon.com/waf/pricing/).

---

# 11. CloudWatch + SNS cảnh báo + Budgets

## 11.1. CloudWatch log groups

Mở CloudWatch Console (https://ap-northeast-1.console.aws.amazon.com/cloudwatch/home?region=ap-northeast-1#home:) -> Chọn tab Log management -> Tích chọn /aws/lambda/speakapp-analyze-worker -> Chọn Actions -> Chọn Edit retention setting(s)

![11.1.edit_retention.png](./image/11.1.edit_retention.png)

Chọn Expire events after: 1 month (30 days) -> Nhấn Save
![11.1.edit_retention.png](./image/11.1.edit_retention_2.png)

Lambda API/Worker phải có CloudWatch basic log permissions. Không log email đăng nhập, JWT, AWS keys, Sonic credentials, presigned URL, raw audio hoặc toàn bộ transcript.

"""
Tạo mới
Theo thực hành tốt nhất của AWS cho production, **tạo trước Log Group** kèm Retention ngay từ đầu (để tránh mặc định `Never expire` nếu để Lambda tự tạo):

- Với log group chưa có (ví dụ `/aws/lambda/speakapp-analyze-worker`), nhấn **Create log group** → nhập đúng tên trên → chọn **Retention setting = `30 days`** → **Create**.
- Với log group đã tự sinh từ lần test trước (ví dụ `/aws/lambda/speakapp-api`), mở group đó → **Actions → Edit retention** → chọn `30 days` hoặc `90 days`.

Ngoài Alarm cho DLQ bên dưới, production nên đặt thêm Alarm cho **Lambda `Errors >= 1`** và **API Gateway `5XXError >= 1`** gửi vào cùng SNS topic `speakapp-alerts`. Không log email đăng nhập, JWT, AWS keys, Sonic credentials, presigned URL, raw audio hoặc toàn bộ transcript.
"""

Theo dõi **Lambda Invocations, Errors, Duration, Throttles**. Với SQS, xem `ApproximateNumberOfMessagesVisible` ở main queue và DLQ.

## 11.2. SNS topic và Email subscription

1. [SNS Tokyo](https://ap-northeast-1.console.aws.amazon.com/sns/v3/home?region=ap-northeast-1) → **Topics → Create topic**.
2. Type **Standard**; tên `speakapp-alerts`.
3. Vào topic → **Create subscription → Protocol Email → Endpoint** là email admin.
4. Mở email xác nhận → **Confirm subscription**. Nếu chưa xác nhận, alarm không gửi đến email đó.

## 11.3. CloudWatch Alarm DLQ (H làm r)

1. CloudWatch → **Alarms → Create alarm → Select metric**.
2. Chọn **SQS → Per-Queue Metrics → `speakapp-tasks-dlq` → ApproximateNumberOfMessagesVisible**.
3. Threshold: **Greater/Equal 1** (đánh giá trong vài period tùy yêu cầu).
4. Notification: SNS topic `speakapp-alerts`.
5. Create alarm. Gửi message lỗi vào main queue để Worker retry → vào DLQ → alarm gửi email (có thể cần vài phút theo visibility timeout/metric delay).

## 11.4. Kết hợp Budgets

Cost budget được tạo từ bước 0; có thể dùng email alert trực tiếp. Nếu gửi Budgets alert vào SNS topic, cần thiết lập **SNS topic resource policy** cho `budgets.amazonaws.com`, không chỉ chọn topic rồi mặc định sẽ gửi được. **Budget cảnh báo chứ không tự ngắt tài nguyên**. Nếu vượt ngưỡng do Bedrock, có thể tạm đặt `voice_enabled=false` để không cấp phiên mới (không thu hồi credentials đã cấp).

**Nghiệm thu:** Có log API/Worker, DLQ alarm gắn SNS, email xác nhận; ghi nhận credit/chi phí thực tế sau các lần gọi model.

AWS docs: [Lambda metrics](https://docs.aws.amazon.com/lambda/latest/dg/monitoring-metrics.html), [SQS Lambda](https://docs.aws.amazon.com/lambda/latest/dg/with-sqs.html), [Budgets SNS topic policy](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-sns-policy.html).

---

# 12. Kiểm thử end-to-end theo thứ tự (chỉ đánh dấu PASS khi có bằng chứng)

| ID | Test | Kết quả PASS cần thấy | Mốc |
|---|---|---|---|
| T01 | DynamoDB 4 tables Active P | Có 4 bảng và `SYSTEM/CONFIG` | 1 |
| T02 | Cognito Sign-in + OAuth PKCE | Postman lấy được **access token** P | 2 |
| T03 | Lambda API `GET /api/health` P | 200; `region=ap-northeast-1` P | 3 |
| T04 | API `/api/topics` không token P | 401 | 4 |
| T05 | API `/api/topics` có token P | 200; có `travel` | 4 |
| T06 | `POST /api/voice-sessions` P | 201; có SESSION/LOCK/DAY/SLOT | 5 |
| T07 | Tạo phiên trùng cùng user P | 409 | 5 |
| T08 | Vượt 5 phiên/ngày P | 429 | 5 |
| T09 | `voice_enabled=false` | 503 | 5 |
| T10 | `/complete` → SQS enqueue | `/complete` trả 202, transcript có `analysisStatus=QUEUED` P | 6 |
| T11 | Nova 2.5 Sonic Worker phân tích thật | Mistakes có item đúng session (`submit_mistakes`) | 6 |
| T12 | SQS hỏng thử → DLQ + SNS | DLQ > 0; email alarm P | 6,11 |
| T13 | Nova 2.5 Sonic local PoC | Mic ↔ AI audio, transcript P| 7 |
| T14 | Browser direct/voice gateway PoC | Có bằng chứng một đường streaming thật | 7 |
| T15 | S3 audio presigned PUT URL | upload PUT có consent và đúng Content-Type, bucket private | 8 |
| T16 | CloudFront UI + `/api/health` | HTTPS và JSON 200 | 9 |
| T17 | React login + authenticated API | React JWT gọi `/api/topics` 200 | 9 |
| T18 | WAF (optional) | Metrics + rule test, cost approved | 10 |

**Không gộp T13 và T14:** Python local nói chuyện với Nova Sonic chưa chứng minh browser ký được stream trực tiếp.

## Lỗi phổ biến và cách xử lý

| Lỗi | Kiểm tra |
|---|---|
| `Invalid Status in invocation output` khi gọi nhầm Durable | Đã tạo nhầm Durable Function; dùng **Event Function**, test bằng unqualified function ARN |
| `KeyError: 'TABLE_NAME'` | Code cũ thiếu Env var; bản v3 dùng tên biến mới ở bước 3.2 |
| API 401 | Cognito User Pool Authorizer, OAuth scopes (`openid` cho Access token, trống cho ID token), `Authorization` được CloudFront forward hay chưa |
| Cognito Postman `invalid_client` | SPA không secret, Client ID đúng, client auth không Basic |
| API 403 / 404 | Chưa **Deploy API** ra stage `prod`, thiếu Origin path `/prod` trên CloudFront, Lambda Proxy integration chưa bật, hoặc sai path `/api/...` |
| DynamoDB transaction conflict | Quota/lock/slot/config/đồng thời; nếu trả `DYNAMODB_CAPACITY_THROTTLED` thì nâng capacity hoặc giảm tốc độ test |
| DynamoDB `AccessDeniedException` | Role Lambda có `ConditionCheckItem`, `PutItem`, `UpdateItem`, GetItem/Query? |
| SQS Worker không chạy | Trigger enabled, queue đúng region, quyền Receive/Delete, message schema |
| Worker gọi Sonic lỗi (`AccessDenied` / `ThrottlingException` / thiếu module) | Gói `.zip`/Layer có `aws_sdk_bedrock_runtime` + `awscrt`, quyền `bedrock:InvokeModel` trên `amazon.nova-2-5-sonic`, Service Quotas `> 0`, Timeout `30s` |
| Nova Sonic không nghe | Audio format, SDK/giao thức, IAM InvokeModel, region, actual client PoC |
| CloudFront `/api/*` 401 | Origin request policy không forward Authorization |
| Browser CORS/S3 upload lỗi | CORS bucket (`PUT`), `Content-Type: audio/webm`, presigned URL còn hạn 120s, đúng origin HTTPS |

---

# 13. Cleanup / dừng chi phí sau workshop

**Trước tiên backup code và chụp bằng chứng test; không xóa tài nguyên của người khác.** Nếu chỉ dừng test, đặt `voice_enabled=false`, `VOICE_AUTH_MODE=disabled`, disable SQS trigger và ngừng sample voice local/gateway; sau đó kiểm tra billing.

**Full cleanup khi nhóm thống nhất:**

1. API Gateway → xóa REST API demo.
2. Lambda → xóa **Event Function API/Worker** và Durable Function cũ nếu còn.
3. DynamoDB → xóa 4 bảng (sau backup nếu cần), kiểm tra independent backups/PITR.
4. SQS → xóa main queue và DLQ; SNS → xóa topic/subscriptions test; CloudWatch → xóa alarms/log groups demo nếu không cần lưu.
5. Cognito → xóa User Pool/App client/Domain, sau khi xác minh không còn app dùng.
6. S3 → xóa objects/versions trong cả hai bucket rồi xóa buckets; CloudFront → disable distribution rồi delete; WAF → tháo Web ACL rồi xóa nếu đã bật.
7. IAM → xóa **chỉ** roles/policies riêng workshop không còn được service sử dụng; không xóa admin roles hay IAM dùng chung.
8. Bedrock → không có foundation model on-demand nào phải xóa, nhưng phải dừng mọi client stream/gateway; kiểm tra thêm Provisioned Throughput hoặc AgentCore nếu nhóm đã tạo.
9. **Giữ Budgets ít nhất đến khi Billing cập nhật đầy đủ**, kiểm tra Cost Explorer theo service/region và quay lại kiểm tra nếu còn chi phí.

---

# 14. Tài liệu AWS/nguồn đối chiếu chính thức (đã kiểm tra 04/12/2026)

| Nội dung | Nguồn |
|---|---|
| DynamoDB transactions và IAM | https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/transaction-apis-iam.html |
| DynamoDB TTL | https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/TTL.html |
| Lambda Event Function | https://docs.aws.amazon.com/lambda/latest/dg/getting-started.html |
| Lambda execution roles | https://docs.aws.amazon.com/lambda/latest/dg/lambda-intro-execution-role.html |
| REST API Cognito authorizer | https://docs.aws.amazon.com/apigateway/latest/developerguide/apigateway-integrate-with-cognito.html |
| Cognito Managed login | https://docs.aws.amazon.com/cognito/latest/developerguide/cognito-user-pools-managed-login.html |
| SQS trigger & timeout | https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html |
| Bedrock Nova 2.5 Sonic | https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-5-sonic.html |
| Bedrock Nova 2 Lite | https://docs.aws.amazon.com/bedrock/latest/userguide/model-card-amazon-nova-2-lite.html |
| JP cross-region inference IAM | https://docs.aws.amazon.com/bedrock/latest/userguide/geographic-cross-region-inference.html |
| Nova 2.5 Sonic Migration | https://github.com/aws-samples/amazon-ai-samples/blob/main/speech-to-speech/amazon-nova-2.5-sonic/Getting_Started_and_Migrating_to_Nova_2.5_Sonic.md |
| AgentCore browser WebSocket samples | https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/runtime-bidirectional-streaming-examples.html |
| STS minimum duration | https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html |
| S3/CloudFront OAC | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html |
| WAF Global/CloudFront | https://docs.aws.amazon.com/waf/latest/developerguide/how-aws-waf-works-resources.html |
| AWS Free Tier | https://aws.amazon.com/free/ |
| Bedrock pricing | https://aws.amazon.com/bedrock/pricing/ |

---
 

**Trạng thái tài liệu & Khuyến nghị Production:** Tài liệu đã được điều chỉnh theo các thực hành tốt nhất của AWS cho production (DynamoDB On-Demand + PITR + Deletion Protection + TTL, WebSocket Voice Gateway trên AgentCore/ECS thay cho `sts-lab`, WAF khóa origin `x-origin-verify`, CloudWatch Alarms & Reserved Concurrency). Khi vận hành chính thức, nên đóng gói toàn bộ tài nguyên bằng **IaC** (AWS SAM, CDK hoặc Terraform) và quản lý triển khai qua **CI/CD** thay vì thao tác thủ công trên Console.

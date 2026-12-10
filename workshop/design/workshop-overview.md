---
title: "Tổng quan workshop"
weight: 1
---

# TỔNG QUAN WORKSHOP

## Bạn sẽ xây dựng gì

Trong workshop này, bạn sẽ triển khai kiến trúc serverless cốt lõi của ... - một ứng dụng luyện nói tiếng Anh với AI. Khi người học nói sai, AI phản ứng theo đúng câu nói sai đó để người học nhớ lỗi, và mọi lỗi được lưu lại thành lịch sử. Sau khi hoàn thành, bạn sẽ có luồng end-to-end hoạt động:

> Người dùng mở website -> đăng nhập qua Cognito -> chọn chủ đề hội thoại -> nói chuyện trực tiếp với AI (model Nova 2.5 Sonic) -> gửi bản ghi chữ về API -> Lambda (API) lưu vào DynamoDB và đưa yêu cầu vào hàng đợi SQS -> Lambda (Worker) gọi Nova 2 Lite để phân tích lỗi -> lưu lịch sử lỗi sai.

## Kiến trúc tổng quan

![Kiến trúc hệ thống](architecture.png)

Hệ thống được chia thành 6 lớp:

### Lớp 1 - Biên & Frontend

- **Amazon S3 (Web UI)** lưu trữ ứng dụng web tĩnh (HTML/CSS/JS), chỉ CloudFront đọc được qua Origin Access Control (OAC).
- **Amazon CloudFront** phân phối nội dung toàn cầu qua HTTPS (bắt buộc để trình duyệt cho phép dùng micro) và chuyển tiếp các request `/api/*` đến API Gateway.
- **AWS WAF** lọc các truy cập độc hại ở biên, giới hạn tần suất (rate-based) cho endpoint xin phiên thoại.

### Lớp 2 - Xác thực & API

- **Amazon Cognito User Pool** quản lý đăng ký, đăng nhập và token JWT cho người dùng.
- **Amazon API Gateway** dùng Cognito Authorizer xác thực mọi request trước khi chuyển tiếp đến Lambda.

### Lớp 3 - AI hội thoại giọng nói

- **Amazon Bedrock – Nova 2.5 Sonic** nghe và nói lại trong một kết nối stream hai chiều. Trình duyệt kết nối trực tiếp bằng credentials hẹp, ngắn hạn do Voice Broker cấp để độ trễ thấp. Cấu hình chủ đề, nhập vai và hậu quả tương ứng với lỗi sai được cấu hình ở đây. Model cũng trả về bản ghi chữ của cuộc hội thoại.

### Lớp 4 - Xử lý nghiệp vụ & phân tích bất đồng bộ

- **Lambda (API):** kiểm tra đầu vào, đọc danh sách chủ đề, lưu bản ghi chữ vào DynamoDB, đưa yêu cầu phân tích vào SQS và tạo đường dẫn tạm thời (presigned URL) để tải bản ghi âm. Lambda sử dụng execution role của chính nó để ký URL; quyền `s3:PutObject` cần được giới hạn vào bucket/prefix Audio phù hợp. Frontend chỉ nhận URL có thời hạn và dùng URL đó để PUT file trực tiếp lên S3, không nhận AWS credentials. Lambda này cũng đóng vai trò **Voice Broker**: kiểm tra hạn mức, tạo bản ghi phiên, gọi STS để cấp credentials hẹp và nhận heartbeat từ trình duyệt.
- **IAM Role (Sonic):** role chỉ được Lambda (API) assume qua STS. Mỗi lần assume dùng session policy chỉ cho phép bedrock:InvokeModel (quyền mà API InvokeModelWithBidirectionalStream yêu cầu) trên đúng ARN arn:aws:bedrock:<region>::foundation-model/amazon.nova-2-5-sonic, kèm session tag userId để truy vết.
- **Amazon SQS + DLQ:** hàng đợi tách việc phân tích khỏi buổi hội thoại; yêu cầu thất bại nhiều lần được chuyển vào hàng đợi lỗi (DLQ) để không bị mất.
- **Lambda (Worker):** nhận yêu cầu từ SQS, xây prompt từ bản ghi chữ, gọi Nova 2 Lite, ép định dạng JSON đầu ra, xử lý lỗi và lưu kết quả.
- **Amazon Bedrock – Nova 2 Lite:** model chữ đọc bản ghi chữ và trả về danh sách lỗi (loại lỗi, câu đúng, giải thích ngắn).

### Lớp 5 - Dữ liệu & lưu trữ

- **Amazon DynamoDB** _(cấu trúc bảng dự kiến)_:
  - **Topics:** danh sách chủ đề và nội dung vai diễn.
  - **Transcripts:** bản ghi chữ của từng buổi nói.
  - **Mistakes:** lịch sử lỗi sai của từng người dùng.
  - **VoiceSessions:** phiên thoại của từng người dùng (`sessionId`, `status`, `startedAt`, `expiresAt`, `secondsUsed`), bộ đếm thời gian dùng theo ngày, bộ đếm số phiên đang mở toàn hệ thống và cờ cấu hình `voice_enabled`. Mỗi bản ghi phiên có `expiresAt`: khi kiểm tra hạn mức, Voice Broker coi phiên quá `expiresAt` là đã giải phóng slot. TTL của DynamoDB chỉ dùng để dọn dữ liệu cũ vì việc xóa không diễn ra đúng giờ.
- **Amazon S3 (Audio, Private):** lưu bản ghi âm (tùy chọn), bucket riêng tư tách khỏi bucket giao diện.

### Lớp 6 - Giám sát & chi phí

- **Amazon CloudWatch** thu log và đặt cảnh báo, gồm cảnh báo khi DLQ có yêu cầu lỗi.
- **Amazon SNS** gửi email cảnh báo cho quản trị viên.
- **AWS Budgets** cảnh báo khi chi phí vượt ngưỡng, vì hai model Bedrock tính tiền theo mức dùng.

## Luồng request đi như thế nào

1. Người dùng truy cập website qua HTTPS - WAF lọc request tại CloudFront.
2. CloudFront phục vụ file giao diện từ S3 (qua OAC).
3. Người dùng đăng nhập qua Cognito User Pool -> nhận token JWT.
4. Frontend gọi `/api/*` kèm token trong header Authorization: lấy danh sách chủ đề, **xin phiên thoại** (`POST /api/voice-sessions`), gửi heartbeat và gửi bản ghi chữ sau buổi nói. Request đi qua CloudFront tới API Gateway.
5. API Gateway invoke Lambda (API).
6. Lambda (API) kiểm tra hạn mức trong DynamoDB: cờ `voice_enabled`, tối đa 1 phiên đang mở cho mỗi người dùng (ghi có điều kiện), hạn mức thời gian trong ngày, số phiên đang mở toàn hệ thống. Nếu đạt hạn mức thì trả lỗi 429; nếu hệ thống bận thì báo người dùng thử lại sau.
7. Nếu hợp lệ, Lambda (API) gọi STS assume IAM Role (Sonic) với session policy và session tag, tạo bản ghi phiên rồi trả về trình duyệt credentials tạm thời, `sessionId` và `maxSeconds`.
8. Người dùng nói chuyện bằng giọng nói với AI nhập vai: trình duyệt stream âm thanh hai chiều trực tiếp với Nova 2.5 Sonic bằng credentials vừa nhận (SigV4). Frontend đếm ngược đến `maxSeconds` rồi đóng stream, và gửi heartbeat định kỳ để server cộng dồn thời gian sử dụng.
9. Sau buổi nói, frontend gửi bản ghi chữ. Lambda (API) lưu vào DynamoDB, chốt thời gian của phiên, giải phóng slot, đưa yêu cầu phân tích vào SQS và trả kết quả "đã lưu" ngay cho người dùng.
10. SQS kích hoạt Lambda (Worker).
11. Lambda (Worker) gửi bản ghi chữ cho Nova 2 Lite -> validate JSON đầu ra.
12. Lambda (Worker) lưu danh sách lỗi vào bảng Mistakes trong DynamoDB. Nếu xử lý thất bại nhiều lần, yêu cầu được chuyển vào DLQ.
13. Khi cần lưu Audio, frontend yêu cầu API cấp Presigned URL bằng request có JWT. Lambda (API) kiểm tra quyền/ngữ cảnh upload và tạo URL có thời hạn. Trình duyệt dùng Presigned URL để PUT bản ghi âm trực tiếp lên S3 (Audio).

Trong suốt quá trình, log từ các thành phần được gửi về CloudWatch; cảnh báo và cảnh báo chi phí được gửi qua SNS.

**Lưu ý về quyền upload Audio:** Chỉ sử dụng một cơ chế cấp quyền upload là Presigned URL do Lambda (API) tạo. Cognito User Pool/JWT dùng để xác thực request xin URL; execution role của Lambda cần quyền `s3:PutObject` tối thiểu trên prefix Audio. Bucket Audio giữ private access và không cấp quyền upload trực tiếp cho trình duyệt bằng IAM credentials. Presigned URL nên có thời hạn ngắn, object key do backend kiểm soát và giới hạn loại/kích thước file ở tầng ứng dụng khi phù hợp.

## Những phần không nằm trong phạm vi workshop

Workshop này tập trung vào core serverless backend. Các phần sau được lược bỏ có chủ đích:

- Phát triển chi tiết frontend code (sử dụng sẵn bản build giao diện)
- Chấm điểm phát âm chi tiết theo từng âm
- Hỗ trợ ngôn ngữ khác ngoài tiếng Anh
- Pipeline CI/CD

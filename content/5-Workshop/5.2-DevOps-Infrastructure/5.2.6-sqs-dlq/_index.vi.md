---
title : "Amazon SQS và Dead-letter queue"
date : 2026-12-10
weight : 6
chapter : false
pre : " <b> 5.2.6. </b> "
---

#### 5.2.6.1. Tạo DLQ

**Mục đích:** DLQ giữ lại các message xử lý thất bại nhiều lần để không bị mất, lưu tối đa 14 ngày để có thời gian kiểm tra nguyên nhân.

##### Bước 1: Mở SQS

(1) Tìm “SQS”.  
(2) Chọn Simple Queue Service.

![Mở Amazon SQS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/01-mo-amazon-sqs.png)

*Hình 118. Mở Amazon SQS*

##### Bước 2: Tạo queue

Nhấn Create queue.

![Minh chứng: Danh sách queue](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/02-danh-sach-queue.png)

*Hình 119. Minh chứng: Danh sách queue*

##### Bước 3: Cấu hình DLQ

(1) Type: Standard.  
(2) Name: speakapp-tasks-dlq.  
(3) Message retention period: 14 ngày.

![Cấu hình DLQ](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/03-cau-hinh-dlq.png)

*Hình 120. Cấu hình DLQ*

##### Bước 4: Mã hóa và access policy

Giữ mã hóa SSE-SQS và access policy Basic (chỉ chủ queue).

![Minh chứng: Mã hóa và access policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/04-ma-hoa-va-access-policy.png)

*Hình 121. Minh chứng: Mã hóa và access policy*

##### Bước 5: Hoàn tất

Nhấn Create queue.

![Minh chứng: Nút Create queue](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/05-nut-create-queue.png)

*Hình 122. Minh chứng: Nút Create queue*

![Minh chứng: DLQ đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/06-dlq-da-tao.png)

*Hình 123. Minh chứng: DLQ đã tạo*

#### 5.2.6.2. Tạo queue chính

**Mục đích:** Queue chính tách việc phân tích lỗi ra khỏi buổi hội thoại, giúp phản hồi người dùng nhanh. Message nhận thất bại 3 lần sẽ chuyển sang DLQ. Visibility timeout 180 giây phải lớn hơn hoặc bằng timeout của Lambda Worker.

##### Bước 1: Tạo queue mới

Nhấn Create queue.

![Minh chứng: Tạo queue chính](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/07-tao-queue-chinh.png)

*Hình 124. Minh chứng: Tạo queue chính*

##### Bước 2: Cấu hình queue

(1) Standard.  
(2) Name: speakapp-tasks.  
(3) Visibility timeout: 180 giây (cần lớn hơn hoặc bằng timeout của Lambda Worker).  
(4) Message retention: 4 ngày.

![Cấu hình speakapp-tasks](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/08-cau-hinh-speakapp-tasks.png)

*Hình 125. Cấu hình speakapp-tasks*

##### Bước 3: Mã hóa và access policy

Giữ SSE-SQS và access policy Basic.

![Minh chứng: Mã hóa queue chính](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/09-ma-hoa-queue-chinh.png)

*Hình 126. Minh chứng: Mã hóa queue chính*

##### Bước 4: Gắn DLQ

(1) Dead-letter queue: Enabled.  
(2) Chọn ARN speakapp-tasks-dlq.  
(3) Maximum receives: 3.  
(4) Create queue.

![Cấu hình redrive policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/10-cau-hinh-redrive-policy.png)

*Hình 127. Cấu hình redrive policy*

![Minh chứng: Queue chính đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/11-queue-chinh-da-tao.png)

*Hình 128. Minh chứng: Queue chính đã tạo*

#### 5.2.6.3. Kiểm thử queue

**Mục đích:** Gửi và nhận một message thử để xác nhận hai queue hoạt động.

##### Bước 1: Kiểm tra DLQ và mở trang gửi message

(1) Tab Dead-letter queue.  
(2) Xác nhận ARN DLQ và Maximum receives = 3.  
(3) Send and receive messages.

![Redrive policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/12-redrive-policy.png)

*Hình 129. Redrive policy*

##### Bước 2: Gửi message thử

(1) Message body: test.  
(2) Send message.

![Gửi message](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/13-gui-message.png)

*Hình 130. Gửi message*

##### Bước 3: Nhận message

Nhấn Poll for messages, mở message và kiểm tra nội dung.

![Minh chứng: Nhận được message](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/14-nhan-duoc-message.png)

*Hình 131. Minh chứng: Nhận được message*

![Minh chứng: Nội dung message](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/15-noi-dung-message.png)

*Hình 132. Minh chứng: Nội dung message*

![Minh chứng: Hai queue sau kiểm thử](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.6-sqs-dlq/16-hai-queue-sau-kiem-thu.png)

*Hình 133. Minh chứng: Hai queue sau kiểm thử*

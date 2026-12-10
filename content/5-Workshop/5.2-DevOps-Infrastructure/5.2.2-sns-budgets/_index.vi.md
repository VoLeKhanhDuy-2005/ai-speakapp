---
title : "Amazon SNS và AWS Budgets"
date : 2026-12-10
weight : 2
chapter : false
pre : " <b> 5.2.2. </b> "
---

#### 5.2.2.1. Cho phép IAM user xem thông tin Billing

**Mục đích:** Mặc định chỉ tài khoản root xem được thông tin hóa đơn và chi phí. Bật IAM Access để user nguoi2-devops truy cập được trang Billing và Budgets, phục vụ việc theo dõi chi phí ở các bước sau.

##### Bước 1: Mở trang Account

Đăng nhập bằng root, mở menu tài khoản và chọn Account.

![Minh chứng: Mở trang Account](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/01-mo-trang-account.png)

*Hình 9. Minh chứng: Mở trang Account*

##### Bước 2: Mở mục cấp quyền Billing

Tại mục IAM user and role access to Billing information (đang Deactivated), nhấn Edit.

![Minh chứng: Quyền Billing trước khi bật](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/02-quyen-billing-truoc-khi-bat.png)

*Hình 10. Minh chứng: Quyền Billing trước khi bật*

##### Bước 3: Kích hoạt IAM Access

(1) Chọn Activate IAM Access.  
(2) Nhấn Update.

![Kích hoạt IAM Access](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/03-kich-hoat-iam-access.png)

*Hình 11. Kích hoạt IAM Access*

![Minh chứng: Trạng thái Activated](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/04-trang-thai-activated.png)

*Hình 12. Minh chứng: Trạng thái Activated*

#### 5.2.2.2. Tạo SNS topic và đăng ký email

**Mục đích:** Topic speakapp-alerts là kênh nhận cảnh báo chung của hệ thống. Đăng ký email cho các thành viên để cảnh báo từ CloudWatch (DLQ có lỗi, Lambda lỗi, API lỗi) được gửi tới hộp thư mà không cần mở console. Mỗi subscription phải được xác nhận qua email thì mới nhận được thông báo.

##### Bước 1: Mở dịch vụ SNS

Chọn Region Tokyo.  
(1) Tìm “sns”.  
(2) Chọn Simple Notification Service.

![Mở Amazon SNS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/05-mo-amazon-sns.png)

*Hình 13. Mở Amazon SNS*

##### Bước 2: Tạo topic

(1) Chọn Topics.  
(2) Nhấn Create topic.

![Danh sách Topics](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/06-danh-sach-topics.png)

*Hình 14. Danh sách Topics*

##### Bước 3: Cấu hình topic

(1) Chọn Type: Standard.  
(2) Nhập Name: speakapp-alerts. Các mục còn lại giữ mặc định.

![Cấu hình topic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/07-cau-hinh-topic.png)

*Hình 15. Cấu hình topic*

##### Bước 4: Hoàn tất tạo topic

Cuộn xuống cuối trang, nhấn Create topic.

![Minh chứng: Nút Create topic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/08-nut-create-topic.png)

*Hình 16. Minh chứng: Nút Create topic*

![Minh chứng: Topic speakapp-alerts đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/09-topic-speakapp-alerts-da-tao.png)

*Hình 17. Minh chứng: Topic speakapp-alerts đã tạo*

##### Bước 5: Mở trang tạo subscription

(1) Chọn Subscriptions.  
(2) Nhấn Create subscription.

![Danh sách Subscriptions](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/10-danh-sach-subscriptions.png)

*Hình 18. Danh sách Subscriptions*

##### Bước 6: Đăng ký email nhận cảnh báo

(1) Chọn Topic ARN của speakapp-alerts.  
(2) Protocol: Email.  
(3) Endpoint: địa chỉ email thành viên.  
(4) Nhấn Create subscription.

![Cấu hình subscription](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/11-cau-hinh-subscription.png)

*Hình 19. Cấu hình subscription*

![Minh chứng: Trạng thái Pending confirmation](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/12-trang-thai-pending-confirmation.png)

*Hình 20. Minh chứng: Trạng thái Pending confirmation*

##### Bước 7: Xác nhận qua email

Mở thư AWS Notifications, chọn Confirm subscription và xác nhận trên trang hiện ra.

![Minh chứng: Email xác nhận](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/13-email-xac-nhan.png)

*Hình 21. Minh chứng: Email xác nhận*

![Minh chứng: Trang Confirm subscription](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/14-trang-confirm-subscription.png)

*Hình 22. Minh chứng: Trang Confirm subscription*

![Minh chứng: Xác nhận thành công](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/15-xac-nhan-thanh-cong.png)

*Hình 23. Minh chứng: Xác nhận thành công*

![Minh chứng: Subscription đã Confirmed](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/16-subscription-da-confirmed.png)

*Hình 24. Minh chứng: Subscription đã Confirmed*

##### Bước 8: Đăng ký thành viên còn lại

Lặp lại cho email thành viên thứ hai.

![Minh chứng: Subscription của thành viên thứ hai](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/17-subscription-cua-thanh-vien-thu-hai.png)

*Hình 25. Minh chứng: Subscription của thành viên thứ hai*

![Minh chứng: Cả hai subscription đã Confirmed](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/18-ca-hai-subscription-da-confirmed.png)

*Hình 26. Minh chứng: Cả hai subscription đã Confirmed*

#### 5.2.2.3. Kiểm thử gửi thông báo

**Mục đích:** Kiểm tra kênh cảnh báo hoạt động đúng bằng cách gửi một thông báo thử và xác nhận email đã nhận được, trước khi gắn các alarm thật vào topic.

##### Bước 1: Chọn topic cần gửi

(1) Chọn speakapp-alerts.  
(2) Nhấn Publish message.

![Chọn topic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/19-chon-topic.png)

*Hình 27. Chọn topic*

##### Bước 2: Soạn thông báo

(1) Subject: test.  
(2) Chọn Identical payload for all delivery protocols.  
(3) Message body: test thông báo.

![Nội dung thông báo thử](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/20-noi-dung-thong-bao-thu.png)

*Hình 28. Nội dung thông báo thử*

##### Bước 3: Gửi và kiểm tra

Nhấn Publish message, sau đó kiểm tra hộp thư.

![Minh chứng: Gửi thông báo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/21-gui-thong-bao.png)

*Hình 29. Minh chứng: Gửi thông báo*

![Minh chứng: Email nhận được](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/22-email-nhan-duoc.png)

*Hình 30. Minh chứng: Email nhận được*

#### 5.2.2.4. Tạo ngân sách chi phí

**Mục đích:** Hai model Bedrock được tính tiền theo mức sử dụng nên cần đặt ngân sách để kiểm soát chi phí. Ngân sách 30 USD/tháng sẽ gửi email khi chi phí thực tế đạt 85% hoặc 100%, hoặc khi chi phí dự báo đạt 100%.

##### Bước 1: Mở AWS Budgets

(1) Tìm “budgets”.  
(2) Chọn Budgets.

![Mở AWS Budgets](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/23-mo-aws-budgets.png)

*Hình 31. Mở AWS Budgets*

##### Bước 2: Tạo ngân sách

Nhấn Create budget.

![Minh chứng: Danh sách ngân sách](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/24-danh-sach-ngan-sach.png)

*Hình 32. Minh chứng: Danh sách ngân sách*

##### Bước 3: Chọn mẫu ngân sách

(1) Chọn Use a template (simplified).  
(2) Chọn Monthly cost budget.

![Chọn mẫu Monthly cost budget](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/25-chon-mau-monthly-cost-budget.png)

*Hình 33. Chọn mẫu Monthly cost budget*

##### Bước 4: Khai báo ngân sách

(1) Budget name: speakapp-monthly-budget.  
(2) Số tiền: 30.00 USD. (đặt mức lớn hơn so với chi phí dự tính ban đầu để tránh cảnh báo giả)  
(3) Email recipients: email hai thành viên.  
(4) Nhấn Create budget.  
Mẫu này cảnh báo khi chi phí thực tế đạt 85% và 100%, hoặc chi phí dự báo đạt 100%. Email được Budgets gửi trực tiếp đến người nhận.

![Cấu hình ngân sách](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/26-cau-hinh-ngan-sach.png)

*Hình 34. Cấu hình ngân sách*

![Minh chứng: Ngân sách đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/27-ngan-sach-da-tao.png)

*Hình 35. Minh chứng: Ngân sách đã tạo*

![Minh chứng: Chi tiết ngưỡng cảnh báo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.2-sns-budgets/28-chi-tiet-nguong-canh-bao.png)

*Hình 36. Minh chứng: Chi tiết ngưỡng cảnh báo*

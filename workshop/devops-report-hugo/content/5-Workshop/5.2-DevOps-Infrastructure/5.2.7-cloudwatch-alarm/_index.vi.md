---
title : "CloudWatch Alarm gửi qua SNS"
date : 2026-12-10
weight : 7
chapter : false
pre : " <b> 5.2.7. </b> "
---

#### 5.2.7.1. Alarm cho DLQ

**Mục đích:** Cảnh báo ngay khi DLQ có message, tức là có yêu cầu phân tích bị lỗi nhiều lần. Alarm gửi thông báo đến SNS topic speakapp-alerts để quản trị viên xử lý kịp thời.

##### Bước 1: Mở CloudWatch

(1) Tìm “cloudwatch”.  
(2) Chọn CloudWatch.

![Mở CloudWatch](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/01-mo-cloudwatch.png)

*Hình 134. Mở CloudWatch*

##### Bước 2: Tạo alarm

(1) Chọn Alarms.  
(2) Create alarm.

![Danh sách alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/02-danh-sach-alarm.png)

*Hình 135. Danh sách alarm*

##### Bước 3: Chọn nguồn dữ liệu

(1) Metrics.  
(2) Classic.  
(3) Select metric.

![Chọn nguồn dữ liệu](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/03-chon-nguon-du-lieu.png)

*Hình 136. Chọn nguồn dữ liệu*

##### Bước 4: Tìm metric của DLQ

Chọn SQS → Queue Metrics, lọc theo speakapp-tasks-dlq.

![Minh chứng: Namespace SQS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/04-namespace-sqs.png)

*Hình 137. Minh chứng: Namespace SQS*

![Minh chứng: Queue Metrics](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/05-queue-metrics.png)

*Hình 138. Minh chứng: Queue Metrics*

![Minh chứng: Lọc theo tên DLQ](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/06-loc-theo-ten-dlq.png)

*Hình 139. Minh chứng: Lọc theo tên DLQ*

##### Bước 5: Chọn metric

(1) Chọn ApproximateNumberOfMessagesVisible.  
(2) Select metric.

![Chọn metric](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/07-chon-metric.png)

*Hình 140. Chọn metric*

##### Bước 6: Điều kiện cảnh báo

(1) Statistic: Maximum.  
(2) Period: 1 phút.  
(3) Greater/Equal.  
(4) Ngưỡng: 1.  
(5) Missing data: Treat as good.  
(6) Next.

![Điều kiện của alarm DLQ](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/08-dieu-kien-cua-alarm-dlq.png)

*Hình 141. Điều kiện của alarm DLQ*

##### Bước 7: Hành động gửi thông báo

(1) Trạng thái In alarm.  
(2) Select an existing SNS topic.  
(3) speakapp-alerts.  
(4) Thêm thông báo cho trạng thái OK.  
(5) Select an existing SNS topic.  
(6) speakapp-alerts.

![Thông báo In alarm và OK](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/09-thong-bao-in-alarm-va-ok.png)

*Hình 142. Thông báo In alarm và OK*

![Minh chứng: Nút Next](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/10-nut-next.png)

*Hình 143. Minh chứng: Nút Next*

##### Bước 8: Đặt tên alarm

(1) Alarm name: speakapp-dlq-has-messages.  
(2) Nhập mô tả.  
(3) Next.

![Tên và mô tả alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/11-ten-va-mo-ta-alarm.png)

*Hình 144. Tên và mô tả alarm*

##### Bước 9: Tạo alarm

Kiểm tra lại và nhấn Create alarm.

![Minh chứng: Review alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/12-review-alarm.png)

*Hình 145. Minh chứng: Review alarm*

![Minh chứng: Alarm đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/13-alarm-da-tao.png)

*Hình 146. Minh chứng: Alarm đã tạo*

#### 5.2.7.2. Kiểm thử alarm DLQ

**Mục đích:** Gửi một message giả vào DLQ để kiểm chứng alarm chuyển sang trạng thái ALARM và email cảnh báo được gửi đi.

##### Bước 1: Mở DLQ

(1) Vào Amazon SQS → Queues.  
(2) Mở speakapp-tasks-dlq.

![Chọn DLQ](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/14-chon-dlq.png)

*Hình 147. Chọn DLQ*

##### Bước 2: Gửi message giả lập lỗi

Nhấn Send and receive messages.

![Minh chứng: Mở trang gửi message](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/15-mo-trang-gui-message.png)

*Hình 148. Minh chứng: Mở trang gửi message*

##### Bước 3: Nhập nội dung

(1) Nhập: loi gia lap de test alarm.  
(2) Send message.

![Message giả lập](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/16-message-gia-lap.png)

*Hình 149. Message giả lập*

##### Bước 4: Theo dõi trạng thái

(1) Vào CloudWatch → Alarms.  
(2) Mở speakapp-dlq-has-messages.

![Alarm trước khi chuyển trạng thái](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/17-alarm-truoc-khi-chuyen-trang-thai.png)

*Hình 150. Alarm trước khi chuyển trạng thái*

##### Bước 5: Kết quả

Alarm chuyển sang In alarm và email được gửi qua SNS.

![Minh chứng: Đồ thị và lịch sử alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/18-do-thi-va-lich-su-alarm.png)

*Hình 151. Minh chứng: Đồ thị và lịch sử alarm*

![Minh chứng: Email trạng thái OK](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/19-email-trang-thai-ok.png)

*Hình 152. Minh chứng: Email trạng thái OK*

![Minh chứng: Email trạng thái ALARM](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/20-email-trang-thai-alarm.png)

*Hình 153. Minh chứng: Email trạng thái ALARM*

#### 5.2.7.3. Alarm lỗi Lambda API

**Mục đích:** Phát hiện sớm lỗi khi chạy của Lambda API (số lỗi từ 1 trở lên trong 5 phút) và báo qua SNS.

##### Bước 1: Chọn nguồn dữ liệu

(1) Metrics.  
(2) Classic.  
(3) Select metric.

![Tạo alarm mới](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/21-tao-alarm-moi.png)

*Hình 154. Tạo alarm mới*

##### Bước 2: Tìm metric Lambda

Chọn Lambda → By Function Name.

![Minh chứng: Namespace Lambda](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/22-namespace-lambda.png)

*Hình 155. Minh chứng: Namespace Lambda*

![Minh chứng: By Function Name](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/23-by-function-name.png)

*Hình 156. Minh chứng: By Function Name*

##### Bước 3: Chọn metric

(1) Hàm speakapp-api, metric Errors.  
(2) Select metric.

![Metric Errors của speakapp-api](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/24-metric-errors-cua-speakapp-api.png)

*Hình 157. Metric Errors của speakapp-api*

##### Bước 4: Điều kiện

(1) Statistic: Sum, chu kỳ 5 phút.  
(2) Greater/Equal.  
(3) Ngưỡng 1.  
(4) Treat missing data as good.  
(5) Next.

![Điều kiện alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/25-dieu-kien-alarm.png)

*Hình 158. Điều kiện alarm*

##### Bước 5: Thông báo

Trạng thái In alarm, chọn topic speakapp-alerts rồi Next.

![Minh chứng: Chọn SNS topic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/26-chon-sns-topic.png)

*Hình 159. Minh chứng: Chọn SNS topic*

![Minh chứng: Nút Next](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/27-nut-next.png)

*Hình 160. Minh chứng: Nút Next*

##### Bước 6: Đặt tên

(1) speakapp-api-errors.  
(2) Mô tả lỗi.  
(3) Next.

![Tên và mô tả](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/28-ten-va-mo-ta.png)

*Hình 161. Tên và mô tả*

##### Bước 7: Tạo alarm

Nhấn Create alarm.

![Minh chứng: Review và tạo alarm](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/29-review-va-tao-alarm.png)

*Hình 162. Minh chứng: Review và tạo alarm*

#### 5.2.7.4. Alarm lỗi Lambda Worker

**Mục đích:** Tương tự mục 5.2.7.3 nhưng áp dụng cho Lambda Worker, hàm phân tích lỗi sai.

##### Bước 1: Chọn metric

Thực hiện tương tự mục 5.2.7.3, chọn metric Errors của speakapp-analyze-worker.

![Minh chứng: Metric Errors của Worker](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/30-metric-errors-cua-worker.png)

*Hình 163. Minh chứng: Metric Errors của Worker*

##### Bước 2: Đặt tên

(1) speakapp-worker-errors.  
(2) Mô tả lỗi. Hoàn tất như mục 5.2.7.3.

![Tên alarm Worker](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/31-ten-alarm-worker.png)

*Hình 164. Tên alarm Worker*

#### 5.2.7.5. Alarm lỗi 5xx của API Gateway

**Mục đích:** Phát hiện khi API Gateway trả lỗi 5xx, tức là lỗi phía máy chủ mà người dùng gặp phải.

##### Bước 1: Tìm metric

Chọn ApiGateway → By Api Name.

![Minh chứng: Namespace ApiGateway](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/32-namespace-apigateway.png)

*Hình 165. Minh chứng: Namespace ApiGateway*

![Minh chứng: By Api Name](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/33-by-api-name.png)

*Hình 166. Minh chứng: By Api Name*

##### Bước 2: Chọn metric

Chọn 5XXError của speakapp-api.

![Minh chứng: Metric 5XXError](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/34-metric-5xxerror.png)

*Hình 167. Minh chứng: Metric 5XXError*

##### Bước 3: Đặt tên

(1) speakapp-api-5xx.  
(2) Mô tả: API Gateway tra loi 5xx. Điều kiện là ≥ 1 trong 5 phút.

![Tên alarm 5xx](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/35-ten-alarm-5xx.png)

*Hình 168. Tên alarm 5xx*

![Minh chứng: Bốn alarm đều ở trạng thái OK](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.7-cloudwatch-alarm/36-bon-alarm-deu-o-trang-thai-ok.png)

*Hình 169. Minh chứng: Bốn alarm đều ở trạng thái OK*

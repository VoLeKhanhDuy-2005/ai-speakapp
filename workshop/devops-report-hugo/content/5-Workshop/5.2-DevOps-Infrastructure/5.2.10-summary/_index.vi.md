---
title : "Tổng kết và hướng cải thiện"
date : 2026-12-10
weight : 10
chapter : false
pre : " <b> 5.2.10. </b> "
---

| Hạng mục | Kết quả kiểm chứng trong báo cáo |
| --- | --- |
| SNS và Budgets | Email thử đã nhận; ngân sách đã tạo |
| S3 Web UI và CloudFront | Website chạy qua HTTPS; /api/\* đến được API (401 khi thiếu token) |
| S3 Audio | Riêng tư, mã hóa, CORS, lifecycle 30 ngày |
| IAM | Ba role đã cấu hình |
| SQS và DLQ | Gửi và nhận message thử thành công |
| CloudWatch | Bốn alarm; alarm DLQ đã gửi email |
| WAF | Đã cấu hình rule cho CloudFront và API Gateway; chưa kiểm thử chặn 429 |
| Triển khai giao diện web | Build, đồng bộ lên S3 và tạo invalidation; bucket có đủ file giao diện |

#### Các điểm cần hoàn thiện

- Trang lỗi 403/404 áp dụng cho cả /api/\*, làm lỗi 403/404 của API bị đổi thành index.html với mã 200. CloudFront Function speakapp-spa-rewrite đã được tạo và gắn vào behavior mặc định ở mục 5.2.9. Sau khi kiểm thử định tuyến SPA hoạt động đúng, nên xóa hai trang lỗi 403/404 ở mục 5.2.3.5.
- Rule trên CloudFront dùng “Starts with /api/voice-sessions” nên có thể đếm cả heartbeat nếu heartbeat là POST dưới đường dẫn này. Nên đổi sang khớp chính xác đường dẫn xin phiên.
- Request qua CloudFront đến API Gateway mang IP của CloudFront, nên rule theo Source IP ở Web ACL Regional có thể gộp nhiều người dùng.
- Quyền Bedrock của Worker đang là Resource "\*"; nên giới hạn theo ARN model Nova 2 Lite. Quyền DynamoDB của Worker nên thu hẹp vào bảng lưu lỗi.
- Lệnh npm ci báo 3 lỗ hổng trong thư viện (1 mức moderate, 2 mức critical). Nên chạy npm audit để xem chi tiết và cập nhật thư viện phù hợp.
- Access key của user nguoi2-devops (quyền AdministratorAccess) đang được lưu trên máy dùng để deploy. Nên vô hiệu hóa hoặc xóa key khi không cần dùng, hoặc chuyển sang user có quyền hẹp hơn.

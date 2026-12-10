---
title : "Cấu hình hạ tầng AWS (DevOps)"
date : 2026-12-10
weight : 2
chapter : false
pre : " <b> 5.2. </b> "
---

Báo cáo trình bày phần cấu hình hạ tầng AWS do Người 2 (DevOps) thực hiện cho SpeakApp, ứng dụng serverless luyện nói tiếng Anh với AI. Region triển khai chính là Asia Pacific (Tokyo), ap-northeast-1.

![Kiến trúc tổng quan của hệ thống](/images/5-Workshop/5.2-DevOps-Infrastructure/overview/01-kien-truc-tong-quan-cua-he-thong.jpg)

*Hình 1. Kiến trúc tổng quan của hệ thống*

#### Các tài nguyên đã cấu hình

| Hạng mục | Tài nguyên |
| --- | --- |
| IAM user | nguoi1-backend, nguoi2-devops |
| SNS, Budgets | speakapp-alerts; speakapp-monthly-budget (30 USD/tháng) |
| Web UI | Bucket speakapp-webui-utehihihaha; CloudFront speakapp-webui (d2x7zn5ucdcfbu.cloudfront.net) |
| Audio | Bucket speakapp-audio-utehihihaha; lifecycle expire-audio-30d |
| IAM role | speakapp-lambda-api-role, speakapp-lambda-worker-role, speakapp-sonic-role |
| SQS | speakapp-tasks, speakapp-tasks-dlq |
| CloudWatch | speakapp-dlq-has-messages, speakapp-api-errors, speakapp-worker-errors, speakapp-api-5xx |
| WAF | CreatedByCloudFront-471dc2e1 (CloudFront); speakapp-api-waf (API Gateway) |
| Triển khai giao diện | CloudFront Function speakapp-spa-rewrite; script deploy.ps1 |

Quy ước: các số (1), (2), (3)… trong phần hướng dẫn trùng với số đánh trên ảnh. Ảnh ghi “Minh chứng” dùng để xác nhận thao tác hoặc kết quả.

#### Nội dung

1. [Chuẩn bị: tạo IAM user cho thành viên (sử dụng tài khoản root)](5.2.1-iam-user/)
2. [Amazon SNS và AWS Budgets](5.2.2-sns-budgets/)
3. [Amazon S3 (Web UI) và CloudFront](5.2.3-s3-cloudfront/)
4. [Amazon S3 Audio (private)](5.2.4-s3-audio/)
5. [IAM Roles](5.2.5-iam-roles/)
6. [Amazon SQS và Dead-letter queue](5.2.6-sqs-dlq/)
7. [CloudWatch Alarm gửi qua SNS](5.2.7-cloudwatch-alarm/)
8. [AWS WAF](5.2.8-waf/)
9. [Triển khai giao diện web (Deploy)](5.2.9-deploy/)
10. [Tổng kết và hướng cải thiện](5.2.10-summary/)

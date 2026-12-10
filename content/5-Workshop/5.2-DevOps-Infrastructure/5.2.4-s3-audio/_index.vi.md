---
title : "Amazon S3 Audio (private)"
date : 2026-12-10
weight : 4
chapter : false
pre : " <b> 5.2.4. </b> "
---

#### 5.2.4.1. Tạo bucket Audio

**Mục đích:** Bucket Audio lưu bản ghi âm của người học. Bucket riêng tư, chặn truy cập công khai và mã hóa dữ liệu, tách biệt với bucket giao diện.

##### Bước 1: Mở dịch vụ S3

(1) Tìm “s3”.  
(2) Chọn S3.

![Mở Amazon S3](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/01-mo-amazon-s3.png)

*Hình 73. Mở Amazon S3*

##### Bước 2: Mở trang tạo bucket

(1) Chọn tab General purpose buckets.  
(2) Nhấn Create bucket.

![Danh sách bucket](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/02-danh-sach-bucket.png)

*Hình 74. Danh sách bucket*

##### Bước 3: Cấu hình chung

(1) General purpose.  
(2) Global namespace.  
(3) Bucket name: speakapp-audio-utehihihaha (Tokyo).

![Đặt tên bucket Audio](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/03-dat-ten-bucket-audio.png)

*Hình 75. Đặt tên bucket Audio*

##### Bước 4: Chặn truy cập công khai

(1) ACLs disabled.  
(2) Block all public access. Thiết lập này giống bucket Web UI.

![Object Ownership và Block Public Access](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/04-object-ownership-va-block-public-access.png)

*Hình 76. Object Ownership và Block Public Access*

##### Bước 5: Bật mã hóa

(1) Versioning: Disable.  
(2) SSE-S3.  
(3) Bucket Key: Enable.

![Versioning và mã hóa](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/05-versioning-va-ma-hoa.png)

*Hình 77. Versioning và mã hóa*

##### Bước 6: Tạo bucket và kiểm tra

Nhấn Create bucket, sau đó vào tab Permissions để xác nhận Block all public access đang On.

![Minh chứng: Nút Create bucket](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/06-nut-create-bucket.png)

*Hình 78. Minh chứng: Nút Create bucket*

![Minh chứng: Bucket Audio ở chế độ riêng tư](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/07-bucket-audio-o-che-do-rieng-tu.png)

*Hình 79. Minh chứng: Bucket Audio ở chế độ riêng tư*

#### 5.2.4.2. Cấu hình CORS

**Mục đích:** Trình duyệt tải bản ghi âm lên S3 bằng presigned URL từ trang web chạy ở tên miền CloudFront, khác với tên miền S3. CORS cho phép tên miền CloudFront gửi request PUT/GET tới bucket.

##### Bước 1: Mở phần CORS

Trong tab Permissions, tại Cross-origin resource sharing (CORS) nhấn Edit.

![Minh chứng: Mục CORS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/08-muc-cors.png)

*Hình 80. Minh chứng: Mục CORS*

##### Bước 2: Nhập cấu hình

(1) Dán cấu hình JSON cho phép PUT, GET từ tên miền CloudFront.  
(2) Nhấn Save changes.

![Nhập cấu hình CORS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/09-nhap-cau-hinh-cors.png)

*Hình 81. Nhập cấu hình CORS*

![Minh chứng: Lưu CORS thành công](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/10-luu-cors-thanh-cong.png)

*Hình 82. Minh chứng: Lưu CORS thành công*

```json
[
  {
    "AllowedOrigins": ["https://d2x7zn5ucdcfbu.cloudfront.net"],
    "AllowedMethods": ["PUT", "GET"],
    "AllowedHeaders": ["*"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 3000
  }
]
```

#### 5.2.4.3. Lifecycle xóa file sau 30 ngày

**Mục đích:** Tự động xóa bản ghi âm sau 30 ngày và dọn các lần upload dở dang để giảm chi phí lưu trữ và hạn chế giữ dữ liệu người dùng lâu hơn mức cần thiết.

##### Bước 1: Tạo lifecycle rule

(1) Chọn tab Management.  
(2) Nhấn Create lifecycle rule.

![Tab Management](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/11-tab-management.png)

*Hình 83. Tab Management*

##### Bước 2: Phạm vi và hành động

(1) Tên rule: expire-audio-30d.  
(2) Apply to all objects in the bucket.  
(3) Đánh dấu xác nhận.  
(4) Chọn Expire current versions of objects và Delete expired object delete markers or incomplete multipart uploads.

![Cấu hình lifecycle rule](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/12-cau-hinh-lifecycle-rule.png)

*Hình 84. Cấu hình lifecycle rule*

##### Bước 3: Số ngày

(1) Days after object creation: 30.  
(2) Xóa multipart upload dở dang sau 1 ngày.

![Thời hạn xóa](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/13-thoi-han-xoa.png)

*Hình 85. Thời hạn xóa*

##### Bước 4: Hoàn tất

Nhấn Create rule.

![Minh chứng: Nút Create rule](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/14-nut-create-rule.png)

*Hình 86. Minh chứng: Nút Create rule*

![Minh chứng: Rule ở trạng thái Enabled](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.4-s3-audio/15-rule-o-trang-thai-enabled.png)

*Hình 87. Minh chứng: Rule ở trạng thái Enabled*

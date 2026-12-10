---
title : "Amazon S3 (Web UI) và CloudFront"
date : 2026-12-10
weight : 3
chapter : false
pre : " <b> 5.2.3. </b> "
---

#### 5.2.3.1. Tạo bucket Web UI

**Mục đích:** Bucket Web UI chứa giao diện tĩnh (HTML/CSS/JS). Bucket được giữ ở chế độ riêng tư để chỉ CloudFront đọc được nội dung, không cho truy cập trực tiếp từ Internet.

##### Bước 1: Mở dịch vụ S3

(1) Tìm “s3”.  
(2) Chọn S3.

![Mở Amazon S3](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/01-mo-amazon-s3.png)

*Hình 37. Mở Amazon S3*

##### Bước 2: Mở trang tạo bucket

(1) Chọn General purpose buckets.  
(2) Chọn tab General purpose buckets.  
(3) Nhấn Create bucket.

![Danh sách bucket](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/02-danh-sach-bucket.png)

*Hình 38. Danh sách bucket*

##### Bước 3: Cấu hình chung

(1) Bucket type: General purpose.  
(2) Bucket namespace: Global namespace.  
(3) Bucket name: speakapp-webui-utehihihaha (Region Tokyo).

![Cấu hình chung của bucket Web UI](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/03-cau-hinh-chung-cua-bucket-web-ui.png)

*Hình 39. Cấu hình chung của bucket Web UI*

##### Bước 4: Quyền sở hữu và chặn truy cập công khai

(1) Chọn ACLs disabled.  
(2) Giữ Block all public access.

![Object Ownership và Block Public Access](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/04-object-ownership-va-block-public-access.png)

*Hình 40. Object Ownership và Block Public Access*

##### Bước 5: Versioning và mã hóa

(1) Bucket Versioning: Disable.  
(2) Mã hóa SSE-S3.  
(3) Bucket Key: Enable.

![Versioning và mã hóa](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/05-versioning-va-ma-hoa.png)

*Hình 41. Versioning và mã hóa*

##### Bước 6: Tạo bucket

Giữ storage class Standard, nhấn Create bucket.

![Minh chứng: Nút Create bucket](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/06-nut-create-bucket.png)

*Hình 42. Minh chứng: Nút Create bucket*

![Minh chứng: Bucket tạo thành công](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/07-bucket-tao-thanh-cong.png)

*Hình 43. Minh chứng: Bucket tạo thành công*

#### 5.2.3.2. Tải giao diện lên bucket

**Mục đích:** Tải một trang index.html thử lên bucket để có nội dung kiểm tra website sau khi tạo CloudFront. Giao diện thật được đưa lên ở mục 5.2.9.

##### Bước 1: Mở trang Upload

(1) Chọn General purpose buckets.  
(2) Mở bucket speakapp-webui-utehihihaha.  
(3) Nhấn Upload.

![Mở trang Upload](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/08-mo-trang-upload.png)

*Hình 44. Mở trang Upload*

##### Bước 2: Chọn file

Nhấn Add files và chọn index.html (trang thử có nội dung “Hello SpeakApp”).

![Minh chứng: Nút Add files](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/09-nut-add-files.png)

*Hình 45. Minh chứng: Nút Add files*

##### Bước 3: Tải file

(1) Chọn index.html.  
(2) Nhấn Upload.

![Tải index.html](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/10-tai-index-html.png)

*Hình 46. Tải index.html*

![Minh chứng: Upload thành công](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/11-upload-thanh-cong.png)

*Hình 47. Minh chứng: Upload thành công*

#### 5.2.3.3. Tạo CloudFront distribution

**Mục đích:** CloudFront phân phối website qua HTTPS (trình duyệt chỉ cho dùng micro trên HTTPS) và dùng Origin Access Control để chỉ distribution này đọc được bucket. WAF được bật để lọc request độc hại ngay tại biên.

##### Bước 1: Mở CloudFront

(1) Tìm “cloudfront”.  
(2) Chọn CloudFront.

![Mở CloudFront](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/12-mo-cloudfront.png)

*Hình 48. Mở CloudFront*

##### Bước 2: Tạo distribution

(1) Chọn Distributions.  
(2) Nhấn Create distribution.

![Danh sách distribution](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/13-danh-sach-distribution.png)

*Hình 49. Danh sách distribution*

##### Bước 3: Thông tin distribution

(1) Distribution name: speakapp-webui.  
(2) Description: SpeakApp web UI.  
(3) Chọn Single website configuration.  
(4) Nhấn Next.

![Bước Get started](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/14-buoc-get-started.png)

*Hình 50. Bước Get started*

##### Bước 4: Chọn loại origin

(1) Origin type: Amazon S3.  
(2) Nhấn Browse S3.

![Bước Specify origin](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/15-buoc-specify-origin.png)

*Hình 51. Bước Specify origin*

##### Bước 5: Chọn bucket

(1) Chọn speakapp-webui-utehihihaha.  
(2) Nhấn Choose.

![Chọn bucket làm origin](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/16-chon-bucket-lam-origin.png)

*Hình 52. Chọn bucket làm origin*

##### Bước 6: Cấu hình truy cập riêng tư (OAC)

(1) Chọn Allow private S3 bucket access to CloudFront.  
(2) Use recommended origin settings.  
(3) Use recommended cache settings tailored to serving S3 content.  
(4) Nhấn Next.

![Thiết lập origin](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/17-thiet-lap-origin.png)

*Hình 53. Thiết lập origin*

##### Bước 7: Bật bảo vệ WAF

(1) Chọn Enable security protections (CloudFront tự tạo một Web ACL).  
(2) Nhấn Next.

![Bước Enable security](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/18-buoc-enable-security.png)

*Hình 54. Bước Enable security*

##### Bước 8: Hoàn tất

Kiểm tra lại và nhấn Create distribution.

![Minh chứng: Review and create](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/19-review-and-create.png)

*Hình 55. Minh chứng: Review and create*

![Minh chứng: Distribution đã được tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/20-distribution-da-duoc-tao.png)

*Hình 56. Minh chứng: Distribution đã được tạo*

##### Bước 9: Kiểm tra bucket policy

(1) Chọn General purpose buckets.  
(2) Mở bucket Web UI, vào tab Permissions.  
(3) Xác nhận chỉ cloudfront.amazonaws.com được s3:GetObject, với điều kiện đúng ARN của distribution.

![Bucket policy cho CloudFront](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/21-bucket-policy-cho-cloudfront.png)

*Hình 57. Bucket policy cho CloudFront*

```json
{
  "Version": "2008-10-17",
  "Id": "PolicyForCloudFrontPrivateContent",
  "Statement": [{
    "Sid": "AllowCloudFrontServicePrincipal",
    "Effect": "Allow",
    "Principal": { "Service": "cloudfront.amazonaws.com" },
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::speakapp-webui-utehihihaha/*",
    "Condition": { "ArnLike": {
      "AWS:SourceArn": "arn:aws:cloudfront::<ACCOUNT_ID>:distribution/E25KR04D6IYRK3" } }
  }]
}
```

#### 5.2.3.4. Cấu hình Default root object

**Mục đích:** Khi người dùng truy cập tên miền gốc, CloudFront cần biết trả về file nào. Đặt index.html làm Default root object để trang chủ hiển thị đúng.

##### Bước 1: Mở phần Settings

(1) Chọn Distributions.  
(2) Mở distribution E25KR04D6IYRK3.  
(3) Chọn tab General.  
(4) Nhấn Edit.

![Default root object đang để trống](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/22-default-root-object-dang-de-trong.png)

*Hình 58. Default root object đang để trống*

##### Bước 2: Nhập file mặc định

Tại Default root object, nhập index.html.

![Minh chứng: Nhập index.html](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/23-nhap-index-html.png)

*Hình 59. Minh chứng: Nhập index.html*

##### Bước 3: Lưu và kiểm tra

Nhấn Save changes, chờ triển khai rồi truy cập tên miền CloudFront.

![Minh chứng: Nút Save changes](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/24-nut-save-changes.png)

*Hình 60. Minh chứng: Nút Save changes*

![Minh chứng: Default root object là index.html](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/25-default-root-object-la-index-html.png)

*Hình 61. Minh chứng: Default root object là index.html*

![Minh chứng: Website hiển thị qua HTTPS](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/26-website-hien-thi-qua-https.png)

*Hình 62. Minh chứng: Website hiển thị qua HTTPS*

#### 5.2.3.5. Trang lỗi cho ứng dụng SPA

**Mục đích:** Ứng dụng SPA có các đường dẫn không tương ứng với file nào trên S3. Cấu hình trả về index.html (mã 200) để router phía trình duyệt xử lý, thay vì hiển thị lỗi 403/404.

##### Bước 1: Tạo custom error response

(1) Chọn tab Error pages.  
(2) Nhấn Create custom error response.

![Tab Error pages](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/27-tab-error-pages.png)

*Hình 63. Tab Error pages*

##### Bước 2: Cấu hình mã lỗi 403 và 404

(1) HTTP error code: 403.  
(2) Error caching minimum TTL: 0.  
(3) Customize error response: Yes.  
(4) Response page path: /index.html.  
(5) HTTP Response code: 200.  
(6) Nhấn Create custom error response. Làm tương tự cho mã 404.

![Cấu hình trang lỗi 403](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/28-cau-hinh-trang-loi-403.png)

*Hình 64. Cấu hình trang lỗi 403*

![Minh chứng: Hai trang lỗi 403 và 404](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/29-hai-trang-loi-403-va-404.png)

*Hình 65. Minh chứng: Hai trang lỗi 403 và 404*

#### 5.2.3.6. Thêm origin API Gateway

**Mục đích:** Khai báo API Gateway làm origin thứ hai để CloudFront chuyển tiếp các request API. Origin path /prod tương ứng với stage prod của API.

##### Bước 1: Mở trang tạo origin

(1) Mở distribution.  
(2) Chọn tab Origins.  
(3) Nhấn Create origin.

![Tab Origins](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/30-tab-origins.png)

*Hình 66. Tab Origins*

##### Bước 2: Cấu hình origin

(1) Origin domain: tên miền execute-api của API Gateway (do Người 1 cung cấp).  
(2) Origin path: /prod.  
(3) Name: speakapp-api. Protocol HTTPS only, tối thiểu TLSv1.2.

![Origin API Gateway](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/31-origin-api-gateway.png)

*Hình 67. Origin API Gateway*

##### Bước 3: Tạo origin

Giữ các mục còn lại, nhấn Create origin.

![Minh chứng: Nút Create origin](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/32-nut-create-origin.png)

*Hình 68. Minh chứng: Nút Create origin*

#### 5.2.3.7. Thêm behavior /api/*

**Mục đích:** Behavior /api/\* chuyển các request API sang API Gateway, tắt cache và chuyển tiếp header Authorization (JWT) để Cognito Authorizer xác thực được người dùng.

##### Bước 1: Mở trang tạo behavior

(1) Chọn tab Behaviors.  
(2) Nhấn Create behavior. Behavior mặc định đã đặt Redirect HTTP to HTTPS.

![Tab Behaviors](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/33-tab-behaviors.png)

*Hình 69. Tab Behaviors*

##### Bước 2: Đường dẫn và origin

(1) Path pattern: /api/\*.  
(2) Chọn origin API Gateway.  
Chọn Redirect HTTP to HTTPS và cho phép đầy đủ GET, HEAD, OPTIONS, PUT, POST, PATCH, DELETE.

![Cấu hình behavior /api/*](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/34-cau-hinh-behavior-api.png)

*Hình 70. Cấu hình behavior /api/\**

##### Bước 3: Cache policy và origin request policy

Cache policy: CachingDisabled.  
(1) Origin request policy: AllViewerExceptHostHeader, để header Authorization (JWT) đi đến API.  
(2) Nhấn Create behavior.

![Chính sách cache và origin request](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/35-chinh-sach-cache-va-origin-request.png)

*Hình 71. Chính sách cache và origin request*

##### Bước 4: Kiểm thử

Gọi POST /api/voice-sessions qua CloudFront mà không gửi token. Kết quả 401 Unauthorized cho thấy request đã đến API Gateway và bị từ chối do thiếu xác thực.

![Minh chứng: Behavior /api/* và kết quả curl](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.3-s3-cloudfront/36-behavior-api-va-ket-qua-curl.png)

*Hình 72. Minh chứng: Behavior /api/\* và kết quả curl*

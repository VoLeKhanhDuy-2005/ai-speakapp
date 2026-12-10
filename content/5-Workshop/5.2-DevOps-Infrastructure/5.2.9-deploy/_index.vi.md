---
title : "Triển khai giao diện web (Deploy)"
date : 2026-12-10
weight : 9
chapter : false
pre : " <b> 5.2.9. </b> "
---

Sau khi hạ tầng sẵn sàng, giao diện web (frontend) được đóng gói thành các file tĩnh, tải lên bucket Web UI và làm mới cache CloudFront để người dùng nhận bản mới.

#### 5.2.9.1. Tạo file cấu hình môi trường production

**Mục đích:** Frontend cần biết thông tin Cognito (User Pool, Client, Domain) và địa chỉ API khi build bản production. Các giá trị này được khai báo trong file .env.production. Các giá trị dạng `<USER_POOL_ID>` do Người 1 cung cấp.

##### Bước 1: Tạo file .env.production

Trong thư mục frontend của dự án:  
(1) Nhấn biểu tượng New File.  
(2) Đặt tên file là .env.production và nhập các biến môi trường như bên dưới. VITE_API_BASE_URL để trống vì request /api/\* đi qua cùng tên miền CloudFront.

![Tạo file .env.production](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/01-tao-file-env-production.png)

*Hình 191. Tạo file .env.production*

```ini
VITE_COGNITO_REGION=ap-northeast-1
VITE_COGNITO_USER_POOL_ID=<USER_POOL_ID>
VITE_COGNITO_CLIENT_ID=<CLIENT_ID>
VITE_COGNITO_DOMAIN=<COGNITO_DOMAIN>
VITE_API_TOKEN_TYPE=email
VITE_API_BASE_URL=
VITE_VOICE_GATEWAY_OVERRIDE=
```

#### 5.2.9.2. Tạo CloudFront Function xử lý định tuyến SPA

**Mục đích:** Ứng dụng SPA có các đường dẫn không tồn tại dưới dạng file trên S3. Function này chạy ở biên, chuyển các đường dẫn không có đuôi file về /index.html để router của ứng dụng xử lý. Function chỉ gắn vào behavior mặc định, nên không ảnh hưởng đến request /api/\*.

##### Bước 1: Mở CloudFront

(1) Tìm “cloudfront”.  
(2) Chọn CloudFront.

![Mở CloudFront](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/02-mo-cloudfront.png)

*Hình 192. Mở CloudFront*

##### Bước 2: Tạo function

(1) Chọn Functions.  
(2) Nhấn Create function.

![Danh sách CloudFront Functions](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/03-danh-sach-cloudfront-functions.png)

*Hình 193. Danh sách CloudFront Functions*

##### Bước 3: Đặt tên và runtime

(1) Function name: speakapp-spa-rewrite.  
(2) Runtime: cloudfront-js-2.0.  
(3) Nhấn Create.

![Khai báo function](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/04-khai-bao-function.png)

*Hình 194. Khai báo function*

##### Bước 4: Nhập mã và lưu

(1) Nhập mã như bên dưới vào Function code.  
(2) Nhấn Save changes.  
(3) Chọn tab Publish.

![Mã của function speakapp-spa-rewrite](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/05-ma-cua-function-speakapp-spa-rewrite.png)

*Hình 195. Mã của function speakapp-spa-rewrite*

```javascript
function handler(event) {
  var request = event.request;
  var uri = request.uri;

  if (uri.lastIndexOf('.') > uri.lastIndexOf('/')) {
    return request;
  }

  request.uri = '/index.html';
  return request;
}
```

##### Bước 5: Publish function

Nhấn Publish function để đưa function sang môi trường live.

![Minh chứng: Publish function](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/06-publish-function.png)

*Hình 196. Minh chứng: Publish function*

#### 5.2.9.3. Gắn function vào behavior mặc định

**Mục đích:** Gắn function vào sự kiện Viewer request của behavior mặc định (Default) để mọi request tới giao diện đều đi qua function.

##### Bước 1: Mở distribution

(1) Chọn Distributions.  
(2) Mở distribution speakapp-webui.

![Chọn distribution speakapp-webui](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/07-chon-distribution-speakapp-webui.png)

*Hình 197. Chọn distribution speakapp-webui*

##### Bước 2: Sửa behavior mặc định

(1) Chọn tab Behaviors.  
(2) Chọn behavior Default (\*).  
(3) Nhấn Edit.

![Chọn behavior Default (*)](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/08-chon-behavior-default.png)

*Hình 198. Chọn behavior Default (\*)*

##### Bước 3: Gắn function

Tại mục Function associations:  
(1) Viewer request: chọn CloudFront Functions.  
(2) Chọn function speakapp-spa-rewrite.  
(3) Nhấn Save changes.

![Gắn function vào Viewer request](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/09-gan-function-vao-viewer-request.png)

*Hình 199. Gắn function vào Viewer request*

#### 5.2.9.4. Build frontend

**Mục đích:** Cài các thư viện và đóng gói ứng dụng thành các file tĩnh trong thư mục dist, là nội dung sẽ được tải lên S3.

##### Bước 1: Cài thư viện

Trong thư mục frontend, chạy lệnh npm ci.

![Minh chứng: Chạy npm ci](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/10-chay-npm-ci.png)

*Hình 200. Minh chứng: Chạy npm ci*

##### Bước 2: Build ứng dụng

Chạy lệnh npm run build. Kết quả được tạo trong thư mục dist (gồm index.html và thư mục assets).

![Minh chứng: Chạy npm run build](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/11-chay-npm-run-build.png)

*Hình 201. Minh chứng: Chạy npm run build*

![Minh chứng: Thư mục dist sau khi build](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/12-thu-muc-dist-sau-khi-build.png)

*Hình 202. Minh chứng: Thư mục dist sau khi build*

#### 5.2.9.5. Cài đặt và cấu hình AWS CLI

**Mục đích:** Script triển khai dùng AWS CLI để tải file lên S3 và làm mới cache CloudFront, nên máy cần cài AWS CLI và cấu hình access key của IAM user nguoi2-devops. Access key và secret là thông tin bí mật, không đưa vào báo cáo hay kho mã nguồn.

##### Bước 1: Cài AWS CLI

Chạy lệnh winget install Amazon.AWSCLI.

![Minh chứng: Cài AWS CLI bằng winget](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/13-cai-aws-cli-bang-winget.png)

*Hình 203. Minh chứng: Cài AWS CLI bằng winget*

##### Bước 2: Mở trang tạo access key

(1) Vào IAM → IAM users, mở user nguoi2-devops.  
(2) Chọn IAM users.  
(3) Nhấn Create access key.

![Trang user nguoi2-devops](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/14-trang-user-nguoi2-devops.png)

*Hình 204. Trang user nguoi2-devops*

##### Bước 3: Chọn trường hợp sử dụng

(1) Chọn Application running outside AWS.  
(2) Nhấn Next.

![Chọn use case cho access key](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/15-chon-use-case-cho-access-key.png)

*Hình 205. Chọn use case cho access key*

##### Bước 4: Tạo access key

Bỏ trống Description tag, nhấn Create access key.

![Minh chứng: Tạo access key](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/16-tao-access-key.png)

*Hình 206. Minh chứng: Tạo access key*

##### Bước 5: Lấy access key

(1) Sao chép Access key.  
(2) Sao chép Secret access key. Secret chỉ hiển thị một lần.  
(3) Nhấn Done.

![Lấy access key và secret](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/17-lay-access-key-va-secret.png)

*Hình 207. Lấy access key và secret*

##### Bước 6: Cấu hình AWS CLI

Chạy lệnh aws configure, nhập Access Key ID, Secret Access Key, Default region name là ap-northeast-1 và Default output format là json.

![Minh chứng: Cấu hình AWS CLI](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/18-cau-hinh-aws-cli.png)

*Hình 208. Minh chứng: Cấu hình AWS CLI*

#### 5.2.9.6. Chạy script triển khai

**Mục đích:** Script deploy.ps1 tự động hóa toàn bộ quy trình: build, tải file lên S3 và làm mới cache CloudFront. Nhờ vậy mỗi lần cập nhật giao diện chỉ cần chạy một lệnh.

##### Bước 1: Chạy script

Đặt hai biến môi trường BUCKET và DISTRIBUTION_ID, cho phép chạy script trong phiên hiện tại rồi chạy deploy.ps1. Script thực hiện:

- Kiểm tra biến BUCKET, DISTRIBUTION_ID và danh tính AWS đang dùng.
- Cài thư viện, kiểm tra kiểu và build trong thư mục frontend.
- Đồng bộ thư mục assets lên S3 với cache dài hạn (max-age 1 năm, immutable).
- Đồng bộ các file còn lại với cache-control no-cache và xóa file cũ không còn dùng (--delete).
- Tạo invalidation cho /index.html, /worklets/\* và / để CloudFront lấy bản mới.

![Minh chứng: Script deploy.ps1 và lệnh chạy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/19-script-deploy-ps1-va-lenh-chay.png)

*Hình 209. Minh chứng: Script deploy.ps1 và lệnh chạy*

```powershell
$env:BUCKET="speakapp-webui-utehihihaha"
$env:DISTRIBUTION_ID="E25KR04D6IYRK3"
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\deploy\deploy.ps1
```

```powershell
$ErrorActionPreference = "Stop"
if (-not $env:BUCKET) { throw "Cần đặt `$env:BUCKET" }
if (-not $env:DISTRIBUTION_ID) { throw "Cần đặt `$env:DISTRIBUTION_ID" }
$Region = if ($env:REGION) { $env:REGION } else { "ap-northeast-1" }

aws sts get-caller-identity --query Arn --output text

Push-Location frontend
npm ci
npx tsc --noEmit
npm run build
Pop-Location

aws s3 sync frontend/dist/assets "s3://$($env:BUCKET)/assets" --region $Region --cache-control "public,max-age=31536000,immutable"
aws s3 sync frontend/dist "s3://$($env:BUCKET)" --region $Region --exclude "assets/*" --cache-control "no-cache" --delete
aws cloudfront create-invalidation --distribution-id $env:DISTRIBUTION_ID --paths "/index.html" "/worklets/*" "/"
Write-Host "Xong."
```

##### Bước 2: Kiểm tra kết quả

Mở bucket speakapp-webui-utehihihaha trên S3 và xác nhận các file giao diện đã được tải lên: thư mục assets, worklets, favicon.svg, hero-robot.jpg, icons.svg và index.html.

![Minh chứng: Nội dung bucket Web UI sau khi triển khai](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.9-deploy/20-noi-dung-bucket-web-ui-sau-khi-trien-khai.png)

*Hình 210. Minh chứng: Nội dung bucket Web UI sau khi triển khai*

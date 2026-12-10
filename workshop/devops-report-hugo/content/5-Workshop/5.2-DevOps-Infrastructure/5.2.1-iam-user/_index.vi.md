---
title : "Chuẩn bị: tạo IAM user cho thành viên (sử dụng tài khoản root)"
date : 2026-12-10
weight : 1
chapter : false
pre : " <b> 5.2.1. </b> "
---

**Mục đích:** Tạo tài khoản IAM riêng cho từng thành viên để làm việc trên AWS Console mà không phải dùng tài khoản root trong công việc hằng ngày. Cách này an toàn hơn và giúp truy vết ai đã thay đổi cấu hình nào.

#### Bước 1: Khai báo thông tin người dùng

Vào IAM → IAM users → Create user.  
(1) Nhập User name: nguoi2-devops.  
(2) Chọn Provide user access to the AWS Management Console.  
(3) Chọn Custom password và nhập mật khẩu.  
(4) Nhấn Next.

![Khai báo thông tin IAM user](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/01-khai-bao-thong-tin-iam-user.png)

*Hình 2. Khai báo thông tin IAM user*

#### Bước 2: Gán quyền

(1) Chọn Attach policies directly.  
(2) Chọn policy AdministratorAccess, sau đó nhấn Next.

![Gán policy cho IAM user](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/02-gan-policy-cho-iam-user.png)

*Hình 3. Gán policy cho IAM user*

#### Bước 3: Kiểm tra và tạo user

Kiểm tra thông tin, nhấn Create user.

![Minh chứng: Trang Review and create](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/03-trang-review-and-create.png)

*Hình 4. Minh chứng: Trang Review and create*

![Minh chứng: Tạo user thành công](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/04-tao-user-thanh-cong.png)

*Hình 5. Minh chứng: Tạo user thành công*

#### Bước 4: Tải thông tin đăng nhập

Nhấn Download .csv file và lưu file ở nơi an toàn, không đưa file này vào báo cáo hoặc kho mã nguồn.

![Minh chứng: Tải file thông tin đăng nhập](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/05-tai-file-thong-tin-dang-nhap.png)

*Hình 6. Minh chứng: Tải file thông tin đăng nhập*

#### Bước 5: Kiểm tra danh sách user

Xác nhận hai user nguoi1-backend (làm tương tự các bước như tạo người 2) và nguoi2-devops đã được tạo và bật Console access.

![Minh chứng: Danh sách IAM user](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/06-danh-sach-iam-user.png)

*Hình 7. Minh chứng: Danh sách IAM user*

![Minh chứng: Trạng thái Console access](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.1-iam-user/07-trang-thai-console-access.png)

*Hình 8. Minh chứng: Trạng thái Console access*

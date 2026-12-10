---
title : "IAM Roles"
date : 2026-12-10
weight : 5
chapter : false
pre : " <b> 5.2.5. </b> "
---

#### 5.2.5.1. Role cho Lambda API

**Mục đích:** Lambda API cần quyền ghi log, đọc/ghi DynamoDB, gửi message vào SQS và tạo presigned URL cho S3 Audio. Role chỉ cấp các quyền này, theo nguyên tắc quyền tối thiểu.

##### Bước 1: Mở IAM

(1) Tìm “iam”.  
(2) Chọn IAM.

![Mở IAM](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/01-mo-iam.png)

*Hình 88. Mở IAM*

##### Bước 2: Tạo role

(1) Chọn Roles.  
(2) Nhấn Create role.

![Danh sách role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/02-danh-sach-role.png)

*Hình 89. Danh sách role*

##### Bước 3: Chọn trusted entity

(1) AWS service.  
(2) Service: Lambda.  
(3) Use case: Lambda.  
(4) Next.

![Trusted entity cho Lambda API](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/03-trusted-entity-cho-lambda-api.png)

*Hình 90. Trusted entity cho Lambda API*

##### Bước 4: Gắn quyền ghi log

(1) Use existing policy.  
(2) Tìm AWSLambdaBasicExecutionRole.  
(3) Chọn policy.  
(4) Không dùng permissions boundary.  
(5) Next.

![Gắn AWSLambdaBasicExecutionRole](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/04-gan-awslambdabasicexecutionrole.png)

*Hình 91. Gắn AWSLambdaBasicExecutionRole*

##### Bước 5: Đặt tên và tạo role

Role name: speakapp-lambda-api-role. Kiểm tra rồi nhấn Create role.

![Minh chứng: Tên role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/05-ten-role.png)

*Hình 92. Minh chứng: Tên role*

![Minh chứng: Nút Create role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/06-nut-create-role.png)

*Hình 93. Minh chứng: Nút Create role*

##### Bước 6: Mở role vừa tạo

(1) Tìm “speakapp”.  
(2) Mở speakapp-lambda-api-role.

![Role đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/07-role-da-tao.png)

*Hình 94. Role đã tạo*

##### Bước 7: Tạo inline policy

(1) Tab Permissions.  
(2) Add permissions → Create inline policy.

![Thêm inline policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/08-them-inline-policy.png)

*Hình 95. Thêm inline policy*

##### Bước 8: Nhập policy

(1) Chọn JSON.  
(2) Nhập policy cho DynamoDB, SQS và S3 Audio.  
(3) Next. Đây là phiên bản đầu, được cập nhật ở mục 5.2.5.4.

![Policy ban đầu của Lambda API](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/09-policy-ban-dau-cua-lambda-api.png)

*Hình 96. Policy ban đầu của Lambda API*

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Sid": "DynamoDBAccess", "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem",
                 "dynamodb:UpdateItem", "dynamodb:Query", "dynamodb:Scan"],
      "Resource": [
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*",
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*/index/*" ] },
    { "Sid": "SendToQueue", "Effect": "Allow",
      "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-northeast-1:<ACCOUNT_ID>:speakapp-tasks" },
    { "Sid": "AudioPresignedUrl", "Effect": "Allow",
      "Action": ["s3:PutObject", "s3:GetObject"],
      "Resource": "arn:aws:s3:::speakapp-audio-utehihihaha/*" }
  ]
}
```

##### Bước 9: Lưu policy

(1) Policy name: speakapp-lambda-api-policy.  
(2) Create policy.

![Tạo policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/10-tao-policy.png)

*Hình 97. Tạo policy*

![Minh chứng: Role có đủ hai policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/11-role-co-du-hai-policy.png)

*Hình 98. Minh chứng: Role có đủ hai policy*

#### 5.2.5.2. Role cho Lambda Worker

**Mục đích:** Lambda Worker cần quyền nhận và xóa message SQS, gọi Bedrock (Nova 2 Lite) để phân tích lỗi và ghi kết quả vào DynamoDB.

##### Bước 1: Chọn trusted entity

(1) AWS service.  
(2) Service: Lambda.  
(3) Use case: Lambda.  
(4) Next.

![Trusted entity cho Lambda Worker](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/12-trusted-entity-cho-lambda-worker.png)

*Hình 99. Trusted entity cho Lambda Worker*

##### Bước 2: Gắn quyền ghi log

(1) Use existing policy.  
(2) Tìm AWSLambdaBasicExecutionRole.  
(3) Chọn policy.  
(4) Không dùng permissions boundary.  
(5) Next.

![Gắn AWSLambdaBasicExecutionRole](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/13-gan-awslambdabasicexecutionrole.png)

*Hình 100. Gắn AWSLambdaBasicExecutionRole*

##### Bước 3: Đặt tên và tạo role

Role name: speakapp-lambda-worker-role, nhấn Create role.

![Minh chứng: Tên role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/14-ten-role.png)

*Hình 101. Minh chứng: Tên role*

![Minh chứng: Nút Create role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/15-nut-create-role.png)

*Hình 102. Minh chứng: Nút Create role*

##### Bước 4: Mở role Worker

(1) Tìm “speak”.  
(2) Mở speakapp-lambda-worker-role.

![Danh sách role speakapp](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/16-danh-sach-role-speakapp.png)

*Hình 103. Danh sách role speakapp*

##### Bước 5: Tạo inline policy

(1) Tab Permissions.  
(2) Create inline policy.

![Thêm inline policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/17-them-inline-policy.png)

*Hình 104. Thêm inline policy*

##### Bước 6: Nhập policy

(1) Chọn JSON.  
(2) Nhập quyền đọc SQS, gọi Bedrock và đọc/ghi DynamoDB.  
(3) Next.

![Policy của Lambda Worker](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/18-policy-cua-lambda-worker.png)

*Hình 105. Policy của Lambda Worker*

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Sid": "ReadFromQueue", "Effect": "Allow",
      "Action": ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"],
      "Resource": "arn:aws:sqs:ap-northeast-1:<ACCOUNT_ID>:speakapp-tasks" },
    { "Sid": "CallBedrock", "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"], "Resource": "*" },
    { "Sid": "SaveMistakes", "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem",
                 "dynamodb:UpdateItem", "dynamodb:Query"],
      "Resource": [
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*",
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*/index/*" ] }
  ]
}
```

##### Bước 7: Lưu policy

(1) Policy name: speakapp-lambda-worker-policy.  
(2) Create policy.

![Tạo policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/19-tao-policy.png)

*Hình 106. Tạo policy*

![Minh chứng: Role Worker có đủ hai policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/20-role-worker-co-du-hai-policy.png)

*Hình 107. Minh chứng: Role Worker có đủ hai policy*

#### 5.2.5.3. Role Sonic cho Voice Broker

**Mục đích:** Role Sonic chỉ cho phép Lambda API assume qua STS và chỉ được gọi model Nova 2.5 Sonic. Trình duyệt nhận credentials ngắn hạn từ role này để kết nối trực tiếp với model, không phải giữ credentials dài hạn.

Theo kiến trúc workshop, Lambda API (Voice Broker) gọi STS để assume role này và cấp credentials ngắn hạn cho trình duyệt.

##### Bước 1: Tạo role với custom trust policy

(1) Chọn Custom trust policy.  
(2) Chỉ cho phép speakapp-lambda-api-role thực hiện sts:AssumeRole và sts:TagSession.

![Custom trust policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/21-custom-trust-policy.png)

*Hình 108. Custom trust policy*

![Minh chứng: Nút Next](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/22-nut-next.png)

*Hình 109. Minh chứng: Nút Next*

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": { "AWS": "arn:aws:iam::<ACCOUNT_ID>:role/speakapp-lambda-api-role" },
    "Action": ["sts:AssumeRole", "sts:TagSession"]
  }]
}
```

##### Bước 2: Đặt tên role

(1) Role name: speakapp-sonic-role.  
(2) Description: Role Sonic cho Voice Broker.

![Tên và mô tả role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/23-ten-va-mo-ta-role.png)

*Hình 110. Tên và mô tả role*

##### Bước 3: Tạo role

Chưa gắn policy ở bước này, nhấn Create role.

![Minh chứng: Nút Create role](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/24-nut-create-role.png)

*Hình 111. Minh chứng: Nút Create role*

![Minh chứng: Role Sonic đã tạo](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/25-role-sonic-da-tao.png)

*Hình 112. Minh chứng: Role Sonic đã tạo*

##### Bước 4: Tạo inline policy

(1) Tab Permissions.  
(2) Create inline policy.

![Thêm inline policy](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/26-them-inline-policy.png)

*Hình 113. Thêm inline policy*

##### Bước 5: Cấp quyền gọi Nova 2.5 Sonic

(1) Chọn JSON.  
(2) Cho phép bedrock:InvokeModel trên đúng ARN model.  
(3) Next.

![Policy của role Sonic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/27-policy-cua-role-sonic.png)

*Hình 114. Policy của role Sonic*

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "InvokeNovaSonic", "Effect": "Allow",
    "Action": "bedrock:InvokeModel",
    "Resource": "arn:aws:bedrock:ap-northeast-1::foundation-model/amazon.nova-2-5-sonic"
  }]
}
```

##### Bước 6: Lưu policy

(1) Policy name: speakapp-sonic-policy.  
(2) Create policy.

![Tạo policy cho role Sonic](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/28-tao-policy-cho-role-sonic.png)

*Hình 115. Tạo policy cho role Sonic*

#### 5.2.5.4. Cập nhật policy Lambda API

**Mục đích:** Điều chỉnh policy của Lambda API cho khớp thiết kế cuối: giới hạn DynamoDB vào các bảng speakapp-\*, S3 chỉ còn quyền PutObject và thêm quyền assume role Sonic.

##### Bước 1: Chỉnh sửa policy

(1) Chọn JSON.  
(2) Giới hạn DynamoDB vào bảng speakapp-\*, S3 chỉ còn s3:PutObject, thêm quyền assume role Sonic.  
(3) Next.

![Policy cuối cùng của Lambda API](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/29-policy-cuoi-cung-cua-lambda-api.png)

*Hình 116. Policy cuối cùng của Lambda API*

```json
{
  "Version": "2012-10-17",
  "Statement": [
    { "Sid": "DynamoDBAccess", "Effect": "Allow",
      "Action": ["dynamodb:GetItem", "dynamodb:PutItem", "dynamodb:UpdateItem",
                 "dynamodb:Query", "dynamodb:Scan"],
      "Resource": [
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*",
        "arn:aws:dynamodb:ap-northeast-1:<ACCOUNT_ID>:table/speakapp-*/index/*" ] },
    { "Sid": "SendToQueue", "Effect": "Allow", "Action": "sqs:SendMessage",
      "Resource": "arn:aws:sqs:ap-northeast-1:<ACCOUNT_ID>:speakapp-tasks" },
    { "Sid": "AudioPresignedUrl", "Effect": "Allow", "Action": "s3:PutObject",
      "Resource": "arn:aws:s3:::speakapp-audio-utehihihaha/*" },
    { "Sid": "AssumeSonicRole", "Effect": "Allow",
      "Action": ["sts:AssumeRole", "sts:TagSession"],
      "Resource": "arn:aws:iam::<ACCOUNT_ID>:role/speakapp-sonic-role" }
  ]
}
```

##### Bước 2: Lưu thay đổi

Kiểm tra bốn dịch vụ DynamoDB, S3, SQS, STS và nhấn Save changes.

![Minh chứng: Lưu policy đã cập nhật](/images/5-Workshop/5.2-DevOps-Infrastructure/5.2.5-iam-roles/30-luu-policy-da-cap-nhat.png)

*Hình 117. Minh chứng: Lưu policy đã cập nhật*

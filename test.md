
---
title: "Worklog Tuần 4"
date: 2026-10-24
weight: 4
chapter: false
pre: " <b> 1.4. </b> "
---

### Mục tiêu tuần 4:

* Tìm hiểu tổng quan về Amazon S3: Khái niệm, đặc điểm, cách thức hoạt động, S3 Access Points, các lớp lưu trữ và quản lý vòng đời dữ liệu.
* Tìm hiểu về Host Static Website & CORS trên S3, các cơ chế kiểm soát quyền truy cập thông qua ACL, S3 Bucket Policy và IAM Policy.
* Tìm hiểu về S3 Endpoint, S3 Versioning, S3 Glacier và Object Lock trong việc bảo vệ và lưu trữ dữ liệu dài hạn.
* Tìm hiểu về AWS Snow Family: Mục đích sử dụng và các thiết bị chính hỗ trợ chuyển dữ liệu dung lượng lớn lên AWS.
* Tìm hiểu về AWS Storage Gateway và các phương thức kết nối giữa hệ thống lưu trữ on-premises với AWS.
* Tìm hiểu các chiến lược khắc phục thảm họa (Disaster Recovery), các khái niệm RTO, RPO và bốn chiến lược phục hồi chính trên AWS.
* Tìm hiểu về AWS Backup: Khái niệm, đặc điểm, khả năng quản lý sao lưu tập trung và các lưu ý để tối ưu chi phí.
* Tìm hiểu và thực hành sử dụng dịch vụ VM Import/Export để import các máy ảo từ môi trường ảo hóa on-premises vào Amazon EC2 và ngược lại.

### Các công việc cần triển khai trong tuần này:

| Thứ | Công việc | Ngày bắt đầu | Ngày hoàn thành | Nguồn tài liệu |
| --- | --- | --- | --- | --- |
| 2 |  | 19/10/2026 | 19/10/2026 | <https://youtu.be/_yunukwcAwc?si=NFxIUPppigcONm5w/> <br> <br> <https://youtu.be/mPBjB6Ltl_Q?si=yyGb74_4TaX8jWhE/> <br> <br> <https://youtu.be/YXn8Q_Hpsu4?si=22-2X8JCW28cCVhV/> |
| 3 | - Tìm hiểu về dịch vụ VM Import/Export.<br>- **Thực hành:**<br>&emsp; + Khởi tạo máy ảo Ubuntu Desktop trên VMware Workstation.<br>&emsp; + Export máy ảo từ môi trường ảo hóa on-premises.<br>&emsp; + Tạo S3 Bucket và tải tập tin máy ảo lên AWS.<br>&emsp; + Tạo IAM Role (vmimport) phục vụ quá trình import máy ảo.<br>&emsp; + Import máy ảo từ S3 thành Amazon Machine Image (AMI).<br>&emsp; + Triển khai EC2 Instance từ AMI vừa được import.<br>&emsp; + Tạo S3 Bucket để lưu trữ bản export và cấu hình Block Public Access, Access Control List.<br>&emsp; + Export máy ảo từ EC2 Instance và lưu trữ trên Amazon S3.<br>&emsp; + Sử dụng AWS CLI để export máy ảo từ AMI.<br>&emsp; + Dọn dẹp các tài nguyên liên quan sau khi hoàn thành bài thực hành. | 20/10/2026 | 20/10/2026 | <https://000014.awsfcaj.com/vi/1-deploy-application-server/> <br> <br> <https://000014.awsfcaj.com/vi/2-import-vm-to-aws/> <br> <br> <https://000014.awsfcaj.com/vi/3-export-vm-from-aws/> <br> <br> <https://000014.awsfcaj.com/vi/4-clean-up/> |
| 4 | - Tìm hiểu tổng quan về AWS Snow Family:<br>&emsp; + Mục đích sử dụng trong việc chuyển dữ liệu dung lượng lớn lên AWS.<br>&emsp; + Các trường hợp sử dụng khi băng thông Internet không đáp ứng được yêu cầu.<br>&emsp; + Các thiết bị chính: AWS Snowball, AWS Snowball Edge và AWS Snowmobile.<br>- Tìm hiểu về AWS Storage Gateway:<br>&emsp; + Mô hình Hybrid Storage kết hợp hệ thống lưu trữ on-premises với AWS.<br>&emsp; + File Gateway và các giao thức NFS, SMB.<br>&emsp; + Volume Gateway và giao thức iSCSI.<br>&emsp; + Tape Gateway và cơ chế lưu trữ băng từ ảo. | 21/10/2026 | 21/10/2026 | <https://cloudjourney.awsstudygroup.com/> |
| 5 | - Tìm hiểu về chiến lược khắc phục thảm họa (Disaster Recovery):<br>&emsp; + Recovery Time Objective (RTO).<br>&emsp; + Recovery Point Objective (RPO).<br>&emsp; + Backup and Restore.<br>&emsp; + Pilot Light.<br>&emsp; + Low Capacity Active-Active.<br>&emsp; + Full Capacity Active-Active.<br>- Tìm hiểu tổng quan về AWS Backup:<br>&emsp; + Khả năng quản lý và tự động hóa các tác vụ sao lưu tập trung.<br>&emsp; + Các dịch vụ AWS được hỗ trợ sao lưu.<br>&emsp; + Lập lịch, cấu hình chính sách và giám sát các tác vụ sao lưu.<br>&emsp; + Thiết lập thời gian lưu giữ bản sao lưu (Retention) để tối ưu chi phí lưu trữ. | 22/10/2026 | 22/10/2026 | <https://cloudjourney.awsstudygroup.com/> |
| 6 | - Tìm hiểu về Amazon FSx for Windows File Server:<br>&emsp; + Khái niệm và mục đích sử dụng.<br>&emsp; + Khả năng cung cấp bộ lưu trữ tập tin dùng chung.<br>&emsp; + Cách sử dụng Amazon FSx for Windows File Server để cung cấp bộ lưu trữ dùng chung.<br>- Tổng hợp và ôn tập các kiến thức về lưu trữ, sao lưu, khôi phục dữ liệu và di chuyển máy ảo trên AWS. | 23/10/2026 | 23/10/2026 | <https://cloudjourney.awsstudygroup.com/> |

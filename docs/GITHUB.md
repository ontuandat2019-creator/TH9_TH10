# Chuyển sang ổ D và đưa mã lên GitHub

## Dùng lại hệ thống trên máy thực hành

Mở PowerShell. File .env cục bộ đã đặt COMPOSE_PROJECT_NAME=lab để dùng lại volume Kafka và Hadoop của dự án trước. Việc sao chép mã không đổi đường dẫn gắn vào container đang chạy. Thực hiện lúc đã ngừng phát dữ liệu. Nếu đang chạy Airflow, ghi nhận để khởi động lại sau.

```powershell
Set-Location D:\TH9_TH10
docker compose --profile jobs ps -a
docker compose --profile jobs config --quiet
python check.py live
```

Nếu tên container là lab-* và đã sẵn sàng tạm dừng dịch vụ, chạy lần lượt. Không thêm -v vào down. Không xóa thư mục cũ trước khi kiểm tra xong.

```powershell
docker compose --profile jobs down
docker compose up -d kafka hdfs bi
docker compose exec hdfs hdfs dfsadmin -report
```

Chờ Live datanodes (1). Xác nhận HDFS còn dữ liệu rồi mới tiếp tục.

```powershell
docker compose exec hdfs hdfs dfs -ls /lab/events
docker compose up -d spark
docker inspect lab-spark-1 --format '{{range .Mounts}}{{println .Source .Destination}}{{end}}'
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/refresh
python check.py live
```

Đường dẫn mount /lab phải tương ứng với ổ D và thư mục TH9_TH10. Nếu HDFS trống, kiểm tra tên project và volume bằng docker volume ls trước khi phát lại. Chỉ bật lại Airflow nếu cần bằng docker compose up -d airflow. Không cần nạp lại dữ liệu khi đã có đủ 19.963 dòng. Với Power BI, nguồn Web giữ nguyên URL. Nếu trước đây dùng File.Contents, chỉnh đường dẫn trong Power Query sang file live trên ổ D.

## Đăng mã

1. Tạo kho tại [GitHub New](https://github.com/new), đặt tên TH9_TH10. Ưu tiên Private. Để trống phần khởi tạo README, .gitignore và license.
2. Trong thư mục dự án, kiểm tra danh sách tệp của commit và remote. Đừng thêm file dữ liệu bằng git add -f.
3. Thay TEN_GITHUB bằng tên tài khoản hoặc tổ chức sở hữu kho. Chỉ thêm origin một lần.

```powershell
Set-Location D:\TH9_TH10
git status
git ls-files
git remote -v
git remote add origin https://github.com/TEN_GITHUB/TH9_TH10.git
git push -u origin main
```

Nếu đã có origin, kiểm tra URL và bỏ qua lệnh add nếu đúng. Đăng nhập qua trình duyệt khi Git yêu cầu. Không đưa mã truy cập vào URL. Mở kho kiểm tra README, mã và danh sách tệp. Nếu kho riêng tư, cấp quyền xem cho giảng viên theo yêu cầu môn học.

## Cập nhật sau này

```powershell
git status
git add README.md docs
git diff --cached
git commit -m "Cap nhat tai lieu do an"
git push
```

Chọn tên tệp tương ứng với phần đã sửa. File .env, CSV thật, PBIX và kết quả chạy chỉ lưu trên máy. Cần sao lưu riêng nếu chuyển máy.

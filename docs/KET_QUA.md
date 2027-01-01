# Kết quả lần chạy với dữ liệu User0

## Đối chiếu

| Chỉ số | Kết quả |
|---|---:|
| Tổng lượt | 19.963 |
| Thành công | 19.362 |
| Fraud | 27 |
| Có lỗi | 574 |
| Giá trị âm trên tất cả lượt | 650 |
| Tổng ròng hợp lệ | 1.561.554,06 USD |
| Tỷ giá VCB đã ghi nhận | 25.820 VND/USD |
| Tổng sau làm tròn từng dòng | 40.319.325.833 VND |

Đối chiếu bằng `python check.py live`. Mốc VND thay đổi theo tỷ giá. Bảng merchant có 17.299 dòng theo ngày, 6.735 theo tháng, 2.067 theo năm. Chọn một cấp khi tính tổng.

## Kịch bản vấn đáp

1. Trình bày topic pos và cơ chế phát ngẫu nhiên. Trong môi trường trống, phát 20 dòng từ dòng 4100 để kiểm tra 6 thành công, 13 fraud và một Bad PIN. Tránh phát lại vào môi trường đã có đủ dữ liệu.
2. Xem Spark UI cổng 4040, đối chiếu log batch, nguồn FX và checkpoint. Mở HDFS cổng 9870 để xem /lab/events.
3. Gọi POST /refresh trên cổng 8765. Đọc live/transactions.csv và live/merchant.csv rồi chạy check.py. So sánh các chỉ số trên với thẻ Power BI sau khi bỏ bộ lọc.
4. Trình bày DAG hd10 và kiểm tra trạng thái từng task. Chỉ kết luận tự động làm mới thành công khi có Refresh history tương ứng trong Power BI Service.

## Giới hạn

Bộ dữ liệu có một người dùng. Không suy rộng hành vi cho toàn bộ khách hàng. ONLINE là kênh giao dịch. Phân tích dân số cần dữ liệu bổ sung. Đã kiểm tra nhánh tỷ giá VCB trong lần chạy này. Chưa xác nhận riêng nhánh dự phòng Agribank, mức độ hoàn thiện của báo cáo PBIX hoặc lịch làm mới Power BI Service.

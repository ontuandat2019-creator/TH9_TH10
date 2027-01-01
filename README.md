# TH9 – TH10 | Xử lý giao dịch thẻ theo thời gian thực

Đồ án CSC17106 mô phỏng giao dịch POS, kiểm tra lỗi và gian lận, quy đổi USD sang VND, tổng hợp theo merchant và chuẩn bị báo cáo Power BI.

```mermaid
flowchart LR
    CSV[CSV] --> P[Python Producer] --> K[Kafka • pos]
    K --> S[Spark Structured Streaming]
    FX[Vietcombank XML / Agribank HTML] --> S
    S --> H[(Hadoop HDFS)]
    H --> B[WebHDFS và bridge.py]
    B -->|CSV tổng hợp| H
    B --> BI[Power BI]
    A[Airflow 00:05 giờ Việt Nam] -->|Tạo bản tổng hợp| B
    A -->|REST API khi đã cấu hình| BI
```

## Chạy thử trong một phút

Cần Python 3.11. Chạy từ thư mục gốc sau khi clone.

```powershell
python -m unittest -v test_sample
```

Bài kiểm thử đọc năm giao dịch giả lập trong thư mục tạm. Ba giao dịch hợp lệ có tổng ròng 5.187.500 VND ở tỷ giá thử nghiệm 25.000. Bài kiểm thử cũng kiểm tra lỗi PIN, fraud, khoản âm, ngày cuối tuần và tổng hợp theo ba cấp thời gian.

Muốn xem các bảng CSV mẫu trên một bản clone mới, chạy các lệnh dưới khi chưa có data.csv.

```powershell
if (-not (Test-Path data.csv)) { Copy-Item examples/transactions.sample.csv data.csv }
python common.py 25000
python analysis.py
```

## Triển khai đầy đủ

Xem [hướng dẫn từng bước và 10 câu phân tích](docs/HUONG_DAN.md) và [kết quả kiểm thử](docs/KET_QUA.md). Cần Docker Desktop chạy Linux containers, Compose v2 và Power BI Desktop. Giữ file gốc được cấp riêng với tên data.csv. Lệnh check.py chỉ dùng cho bộ User0 đầy đủ. Tách riêng volume nếu đổi bộ dữ liệu vì ID phụ thuộc số thứ tự dòng.

| Thành phần | Tệp |
|---|---|
| Dịch vụ và lưu trữ | compose.yaml, Dockerfile, hadoop.sh, storage.py |
| Phát dữ liệu mỗi 1–5 giây | producer.py, common.py |
| Xử lý và lấy tỷ giá | stream.py, fx.py |
| Thống kê và kiểm tra | analysis.py, check.py, test_sample.py |
| Nguồn CSV cho báo cáo | bridge.py |
| Mô hình Power BI | PowerQuery.m, Measures.dax |
| Lịch tổng hợp và làm mới | dags/hd10.py |

Tỷ lệ fraud tính trên tất cả lượt thử. Chỉ giao dịch không fraud và không có lỗi mới có giá trị VND. Mỗi khoản được làm tròn đến đồng trước khi cộng. Dùng tỷ giá tại ngày phát lại dữ liệu. Giữ merchant dưới dạng chuỗi để bảo toàn mã dài.

## Phạm vi chia sẻ

Git chỉ lưu mã, tài liệu và dữ liệu giả lập. Tự cung cấp CSV gốc, tạo .env từ env.example và dựng báo cáo từ PowerQuery.m cùng Measures.dax. File PBIX có thể chứa dữ liệu nhập. Chỉ chia sẻ bản chứa dữ liệu khi được phép. Cụm HDFS một nút dành cho thực hành cục bộ. Không công khai các cổng dịch vụ.

[Chuyển thư mục và đưa mã lên GitHub](docs/GITHUB.md)

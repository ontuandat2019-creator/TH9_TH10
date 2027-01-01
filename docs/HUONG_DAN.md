# CSC17106 · HD10 | Mô phỏng giao dịch POS

Đọc theo thứ tự 1–7. Bước 1 cho kết quả ngay bằng Python. Bước 2–6 là hệ thống theo sơ đồ trang 3 của đề. Bước 7 trả lời phần phân tích có dấu (*). Mọi lệnh chạy trong PowerShell tại thư mục chứa compose.yaml ở thư mục gốc dự án. Đừng mở rồi lưu lại data.csv bằng Excel vì mã merchant dài có thể bị mất chữ số.

## 1. Hiểu dữ liệu và chạy thử không cần Docker

Để chạy bộ đầy đủ, tự cung cấp User0_credit_card_transactions.csv và sao chép thành data.csv ở thư mục gốc. Có 15 cột, 19.963 dòng từ 2002 đến 2020. ID là số thứ tự dòng dữ liệu, bắt đầu bằng 1. Cặp user_id và card xác định thẻ trong bộ dữ liệu. Merchant là chuỗi, kể cả dấu âm. Không ghép nhiều bộ CSV khác nhau vào cùng một lần chạy vì ID sẽ trùng.

Mở PowerShell tại thư mục dự án, dùng Python 3.11 trở lên. Có thể thay python bằng py -3.11.

```powershell
python common.py 25000
python check.py
python analysis.py
```

Không cần cài thư viện ngoài ở bước này. Lệnh common.py tạo thư mục demo. 25.000 là tỷ giá **giả lập** để kiểm thử. Dòng đầu phải là 01/09/2002, 06:21:00, 134,09 USD, 3.352.250 VND. check.py phải in PASS 19963 19362 39038851500. demo/transactions.csv chứa nhật ký và demo/merchant.csv chứa tổng hợp cho từng merchant. period dài 4, 7 hoặc 10 ký tự tương ứng năm, tháng, ngày. Chỉ chọn một cấp khi cộng để tránh nhân ba tổng.

**Quy tắc đã chọn theo trang 1–2**

- Is Fraud? = Yes → fraud=1. Loại khỏi luồng doanh thu và không quy đổi VND. Giữ thông tin gốc trong nhật ký để tính tỷ lệ fraud trên mọi lượt thử.
- Đề không nói rõ giao dịch có Errors? nhưng không fraud có được coi là thành công hay không. Bản này yêu cầu cả Is Fraud? = No và Errors? trống. Có 27 fraud, 574 lỗi, không trùng nhau. Kết quả là 19.362 thành công. Nếu giảng viên chỉ yêu cầu lọc fraud, sẽ còn 19.936 dòng và 1.620.374,41 USD. Khi đó cần sửa điều kiện ok trong common.py và success trong stream.py, cập nhật check.py và chạy trên bộ lưu trữ mới.
- Giữ dấu của 650 khoản âm khi xét số tiền. Tổng ròng hợp lệ là 1.561.554,06 USD. Không tự kết luận tất cả khoản âm là hoàn tiền.
- Ngày và giờ dùng đúng giá trị trong CSV, bổ sung giây 00. Giờ phân tích là giờ trên bản ghi, không phải giờ Kafka nhận. Dữ liệu không xếp theo thời gian toàn cục.
- Dùng giá mua chuyển khoản USD của ngày **phát lại** theo giờ Việt Nam. Chọn cách này vì đề yêu cầu tỷ giá mới nhất và cập nhật mỗi ngày. Không diễn giải thành tỷ giá lịch sử 2002–2020. Làm tròn từng khoản tới đồng rồi mới cộng. rate_day là ngày lấy dữ liệu, có thể khác ngày ngân hàng niêm yết vào cuối tuần.

## 2. Khởi động Kafka và Hadoop

Cài Docker Desktop với Linux containers và Docker Compose v2. Nên cấp khoảng 8 GB RAM cho Docker. Cài Power BI Desktop trên Windows. Lần đầu cần Internet để tải image, thư viện Python và Spark Kafka connector. Hệ thống dành cho máy cá nhân, HDFS một nút, không bật xác thực. Giữ các cổng ở địa chỉ loopback.

```powershell
docker version
docker compose version
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath env.example -Destination .env }
docker compose config --quiet
docker compose build spark
docker compose up -d kafka hdfs bi
docker compose ps
docker compose logs --tail 30 hdfs kafka
docker compose exec hdfs hdfs dfsadmin -report
```

Chờ đến khi thấy Live datanodes (1). Nếu chưa sẵn sàng, chờ rồi chạy lại lệnh cuối. Mở http://localhost:9870 để xem NameNode. Tạo topic một partition cho đúng thứ tự trong CSV.

```powershell
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --create --if-not-exists --topic pos --partitions 1 --replication-factor 1
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --describe --topic pos
docker compose run --rm --entrypoint python producer fx.py
```

Lệnh cuối kiểm tra API XML Vietcombank, nếu lỗi sẽ đọc bảng HTML [Agribank](https://www.agribank.com.vn/vn/ty-gia). Mong đợi số VND/USD, ngày lấy và tên nguồn. fx.py lưu tỷ giá trong bộ nhớ cho ngày hiện tại, lấy lại khi sang ngày hoặc khởi động lại. Nguồn web có thể đổi cấu trúc hoặc chặn truy cập. Nếu cả hai lỗi, Spark dừng để tránh ghi sai. Có thể đặt FX_DEMO=25000 trong .env trước khi khởi động Spark để kiểm thử. Xóa giá trị và tạo lại container Spark khi chạy thật. Không dùng kết quả DEMO làm bằng chứng đã lấy tỷ giá trực tuyến.

## 3. Chạy Spark trước rồi phát từng dòng vào Kafka

```powershell
docker compose up -d spark
docker compose logs -f spark
```

Lần đầu Spark tải gói Maven, chờ đến khi truy vấn streaming khởi chạy. Ctrl+C chỉ đóng màn hình xem log. Mở cửa sổ PowerShell thứ hai tại cùng thư mục.

```powershell
docker compose run --rm producer --start 4100 --limit 20
```

Mỗi dòng được phát thành JSON, cách nhau ngẫu nhiên 1–5 giây. Kafka key là ID dòng. Spark xử lý micro-batch mỗi 5 giây, tối đa 1.000 bản ghi/lần. Sau khi producer kết thúc, đợi log Spark cập nhật đủ. Nếu bắt đầu với hệ thống trống, có 6 thành công, 13 fraud, 1 Bad PIN. Đây là đoạn cố ý chọn để thử lỗi, không đại diện cho toàn bộ CSV.

```powershell
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic pos --from-beginning --max-messages 2
docker compose exec hdfs hdfs dfs -ls /lab/events
docker compose exec hdfs hdfs dfs -cat /lab/events/000000000000.csv
```

Nếu tên batch đầu khác, dùng tên từ lệnh ls. Kiểm tra cột success, fraud, error, rate, vnd. Các dòng lỗi có VND rỗng. Spark ghi từng batch lên HDFS qua WebHDFS, đổi tên sau khi ghi xong và lưu checkpoint tại /lab/checkpoint. Spark in thống kê tích lũy sau mỗi batch. Phần tổng hợp trong bộ nhớ phù hợp với CSV nhỏ này.

**Chạy toàn bộ dữ liệu** bằng một trong hai lệnh sau. Lệnh thứ nhất đúng nhịp đề bài, trung bình khoảng 16 giờ 38 phút chưa kể thời gian gửi. Lệnh thứ hai chỉ dùng để nạp nhanh khi phát triển.

```powershell
docker compose run --rm producer
# Hoặc chỉ để kiểm thử nhanh
docker compose run --rm producer --fast
```

Nếu đã chạy mẫu 20 dòng, các dòng đó xuất hiện lại trong nhật ký batch. Báo cáo tích lũy và bản tổng hợp chỉ lấy lần đầu theo id. Để chạy sạch, có thể dùng một tên dự án mới bằng cách đặt $env:COMPOSE_PROJECT_NAME="hd10full" trong từng cửa sổ sau khi dừng dự án cũ bằng docker compose down, rồi làm lại từ bước 2. Giữ nguyên .env nếu không muốn đổi chế độ tỷ giá. Không xóa volume trong lúc chạy.

## 4. Tạo bản tổng hợp từ HDFS

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8765/refresh
docker compose exec hdfs hdfs dfs -ls /lab/transactions
docker compose exec hdfs hdfs dfs -ls /lab/merchant
docker compose logs --tail 20 bi
python analysis.py live/transactions.csv
```

POST trả số dòng duy nhất đã thấy. Chạy lại sau khi Spark bắt kịp nếu còn thiếu. Khi đủ 19.963 dòng, chạy thêm **python check.py live**. Tổng VND phụ thuộc tỷ giá, tổng USD và số dòng phải khớp bước 1. Nếu nạp theo nhịp thực, lần tổng hợp đầu sau khởi động có thể chậm do đọc nhiều file nhỏ.

bridge.py đọc các batch đã hoàn tất, khử trùng, tổng hợp, ghi bản CSV theo thời điểm vào HDFS và lưu bản đối chiếu trong live. Hai URL GET /transactions.csv và /merchant.csv trên cổng 8765 đọc bản CSV mới nhất **từ HDFS**. Lớp Web này giúp Power BI trên Windows đọc được CSV mà không cần phân giải tên container DataNode. Nếu muốn quan sát dữ liệu vừa đến ở Desktop, gọi lại POST rồi bấm Refresh. Power BI Import không tự cập nhật mỗi 5 giây.

## 5. Tạo báo cáo Power BI

1. Mở Power BI Desktop → Get Data → Blank Query → Advanced Editor. Thay toàn bộ bằng nội dung PowerQuery.m. Chọn Anonymous cho nguồn Web khi được hỏi. Đổi tên query thành **Tx**, chọn Close & Apply.
2. Nếu chỉ thử bước 1, thay dòng Source bằng dòng dưới, sửa đường dẫn theo máy. Khi kết nối hệ thống thật, khôi phục dòng Web.Contents ban đầu.

```powerquery
    Source = File.Contents("D:\TH9_TH10\demo\transactions.csv"),
```

3. Trong Data view kiểm tra merchant, card, user_id có kiểu Text. Đặt định dạng tx_date là dd/MM/yyyy và tx_time là HH:mm:ss. Chọn Modeling → New measure cho **từng** công thức trong Measures.dax. Đặt TyLeFraud và TyLeNen dạng Percentage, 3 chữ số thập phân. Đặt TongVND dạng số nguyên có phân cách hàng nghìn. Nếu máy dùng dấu phân cách DAX theo vùng, đổi dấu phẩy giữa đối số thành dấu chấm phẩy.
4. Tạo ba trang với cấu hình dưới đây. Không lọc success=1 cho toàn báo cáo vì sẽ làm mất mẫu số fraud.

| Trang | Visual và trường |
|---|---|
| Doanh số | Cards Luot, ThanhCong, TongVND, GiaTriUSD. Matrix Rows = merchant, Columns = Year → YearMonth → tx_date (chọn Date gốc), Values = ThanhCong và TongVND. Bật drill down. Slicer YearMonth. |
| Thời gian và địa điểm | Cột trục hour, giá trị ThanhCong. Bar chart city theo TongVND giảm dần. Matrix DayType với LuotMoiNgay và TrungBinhVND. Thêm bar chart theo hour với bộ lọc riêng Large = True. |
| Rủi ro | Cards GianLan, Loi, TyLeFraud. Bảng merchant hoặc city với Luot, GianLan, TyLeFraud, CanhBao. Lọc riêng bảng CanhBao = 1. Vẽ cột GianLan theo hour. Đặt ONLINE thành nhóm kênh riêng khi phân tích địa lý. |

5. Kiểm tra Luot = 19.963, GianLan = 27, TyLeFraud ≈ 0,135% khi không lọc và đã nạp đầy đủ. Lưu TH9_TH10.pbix. Dùng Tx để drill down. merchant.csv là bảng đối chiếu riêng, không nối vào Tx theo mỗi merchant vì có nhiều kỳ.

## 6. Airflow và cập nhật Power BI mỗi ngày

```powershell
docker compose up -d airflow
docker compose logs -f airflow
```

Mở http://localhost:8080 sau khi khởi tạo. Dùng tài khoản admin với mật khẩu trong log standalone hoặc đọc bằng lệnh sau.

```powershell
docker compose exec airflow cat /opt/airflow/standalone_admin_password.txt
docker compose exec airflow airflow dags list-import-errors
docker compose exec airflow airflow dags trigger hd10
```

DAG hd10 chạy 00:05 giờ Việt Nam, tổng hợp toàn bộ dữ liệu đã nhận, gồm cả các ngày giao dịch cũ. Kiểm tra Graph → snapshot → Logs. Nếu POWERBI_ENABLED=0, powerbi sẽ là Skipped. Chế độ này chỉ tự cập nhật CSV. Desktop cần bấm Refresh.

**Để hoàn tất tự động làm mới báo cáo theo đề**, cần Power BI Service, workspace có quyền phù hợp và gateway truy cập được URL cục bộ.

1. Trong Desktop dùng lại Web.Contents, lưu và Publish lên workspace chung. Cài [on-premises data gateway](https://learn.microsoft.com/en-us/power-bi/connect-data/service-gateway-onprem) chế độ standard trên chính máy chạy Docker. Tạo kết nối Web Anonymous cùng URL http://127.0.0.1:8765/transactions.csv và ánh xạ trong Semantic model → Settings → Gateway and cloud connections. Kiểm tra Refresh now trước. Nếu tổ chức chặn loopback, dùng nguồn File trỏ đến live/transactions.csv với gateway có quyền đọc cùng đường dẫn và publish lại. Đây là bản sao từ HDFS.
2. Đăng ký ứng dụng trong Microsoft Entra ID, tạo client secret. Nhờ quản trị viên cho phép service principal gọi Fabric/Power BI APIs cho nhóm phù hợp và thêm ứng dụng vào workspace với vai trò Member. Lấy Group ID từ URL workspace và Dataset ID từ cài đặt semantic model. Điền .env theo env.example, đặt POWERBI_ENABLED=1. Không nộp .env hay ảnh chứa secret.
3. Chạy lại hai lệnh dưới. Mở DAG kiểm tra cả hai task xanh và đối chiếu Refresh history trong Service. Task thứ hai lấy token, gọi [Refresh Dataset In Group](https://learn.microsoft.com/en-us/rest/api/power-bi/datasets/refresh-dataset-in-group) và theo dõi request tối đa khoảng 30 phút. Giữ máy, Docker và gateway hoạt động đúng giờ.

```powershell
docker compose up -d --force-recreate airflow
# Chờ Airflow sẵn sàng rồi chạy
docker compose exec airflow airflow dags trigger hd10
```

## 7. Trả lời 10 câu phân tích trên toàn CSV

Kết quả dưới đây dùng USD để đối chiếu độc lập với ngày chạy. Trên Power BI dùng TongVND để xếp hạng theo VND thực tế. Các ngưỡng sau là lựa chọn minh họa, không phải quy tắc bắt buộc của đề.

1. **Giờ cao điểm.** 06:00–06:59 có 8.890 giao dịch thành công, tiếp theo 13h có 3.059 và 20h có 1.545. Chỉ 6h vượt trung bình 24 nhóm giờ cộng hai độ lệch chuẩn tổng thể (4.416,09). Đây là đỉnh tần suất của một người, chưa đủ kết luận gian lận.
2. **Thành phố.** La Verne đứng đầu với 853.801,61 USD, tiếp theo Mira Loma 185.588,87 USD. CSV thiếu dân số và tọa độ. Muốn kiểm định, ghép city + state + năm với dữ liệu dân số, loại ONLINE và bổ sung nhiều người dùng.
3. **Merchant.** -727612092139916043 nhiều lượt nhất (1.715). 5817218446178736267 đứng đầu giá trị (125.901,30 USD).
4. **Tỷ lệ fraud.** Với tối thiểu 30 lượt và tỷ lệ trên hai lần mức nền, ONLINE có 15/1.317 (1,139%). Đây là kênh trực tuyến. Merchant -8566951830324093739 có 3/30 (10%). Mẫu nhỏ nên cần xem xét thủ công.
5. **Giao dịch dồn dập.** User 0 có tối đa 4 lượt trong 5 phút, ví dụ 13:20–13:25 ngày 13/05/2005. Tính trên mọi lượt kể cả lỗi, sắp theo ngày giờ trước khi trượt cửa sổ, tính cả hai đầu.
6. **Giá trị lớn.** Chọn từ 200 USD trở lên, có 536 giao dịch hợp lệ. Nhiều nhất lúc 20h (115). ONLINE có 155, La Verne 137.
7. **Xu hướng fraud.** 15/27 trường hợp ở ONLINE. Giờ 9 có 5 ca. Hai merchant -8566951830324093739 và 1715299929786123066 mỗi nơi có 3 ca. Phân biệt số ca và tỷ lệ trên tổng lượt từng nhóm.
8. **Ngày thường và cuối tuần.** 13.760 so với 5.602 lượt hợp lệ. Chuẩn hóa theo ngày có giao dịch thành công được 3,095 so với 3,147 lượt/ngày. Giá trị trung bình tương ứng 80,86 và 80,12 USD.
9. **Người dùng.** Chỉ có User 0, năm mã thẻ. Không thể so sánh người dùng với quần thể. Có thể phân tích theo thẻ nhưng không coi năm thẻ là năm người.
10. **Đề xuất.** Gắn cờ khi có ít nhất 4 lượt trong 5 phút, ưu tiên xác minh bổ sung nếu đi kèm kênh ONLINE và merchant có tỷ lệ cao. Đánh giá cảnh báo sai trước khi chặn. Tách lỗi số dư khỏi gian lận và chuẩn bị năng lực xử lý cho khung 6h.

## 8. Kiểm tra khi vấn đáp và dừng hệ thống

Chụp màn hình topic và offset, log Spark có tỷ giá thật, thư mục CSV HDFS, ba trang Power BI, DAG và lịch sử refresh. Đây là gợi ý minh chứng cho phần vấn đáp. Đề ghi nộp Moodle và không ghi hạn cụ thể.

- Nếu Spark báo không tìm được Kafka source, kiểm tra Internet tới Maven Central và đúng cặp Spark 3.5.5, Scala 2.12. Nếu không có dữ liệu mới, kiểm tra producer và checkpoint trước khi khởi động lại.
- HTTP 503 khi chưa có snapshot thường do chưa chạy POST hoặc HDFS chưa sẵn sàng. Kiểm tra docker compose logs bi hdfs. Lỗi 401/403 của Power BI cần kiểm tra tenant, secret, quyền workspace và chính sách service principal.
- Dừng bằng **docker compose down**. Dữ liệu trong named volumes vẫn còn. Khi chạy lại, dùng **docker compose up -d kafka hdfs bi**, chờ DataNode sẵn sàng rồi **docker compose up -d spark airflow**. Tránh xóa volume nếu còn cần checkpoint.

# Nghiệm thu 2.10 · Văn bản, URL, OCR và QR

## Câu hỏi đánh giá

1. Người dùng có lấy được báo cáo JSON và TXT, rồi xóa yêu cầu thành công cho cả bốn loại đầu vào không?
2. Trường hợp nào tạo dấu hiệu, trường hợp nào bị bỏ sót, và hệ thống diễn đạt ra sao khi thiếu dữ kiện?
3. Một lượt chạy tuần tự qua web, API, PostgreSQL và worker mất bao lâu?

## Dữ liệu và cách đo

[Bộ 20 tình huống](../../apps/api/benchmarks/workflow_cases.json) do dự án tự soạn cho lần nghiệm thu này. Các chuỗi URL dùng miền dành riêng `.invalid`. Ảnh được dựng tại chỗ từ chữ và QR tổng hợp. Tập có năm ca cho mỗi đầu vào, gồm hai kịch bản có rủi ro theo giả định của tác giả, hai kịch bản hợp pháp và một ca chưa đủ ngữ cảnh. Mỗi mã ca có nhãn trước khi chạy. Các biến thể ảnh rõ và mờ dùng cùng một câu để thử ảnh hưởng của chất lượng ảnh. Các ca được thiết kế để thăm dò quy tắc nên không đại diện cho tỷ lệ lừa đảo ngoài thực tế.

Mỗi ca chạy ba lần với phiên mới. Bộ chạy xáo thứ tự theo hạt giống cố định từng vòng, gửi trực tiếp qua route cùng origin của web production tại loopback rồi đọc lịch sử worker. Một lượt đạt khi có biên nhận 202, sự kiện queued → running → completed, báo cáo có khuyến nghị và giới hạn (hoặc thông báo khi ảnh rỗng), bản tải trả text/plain và chứa nội dung tóm tắt tương ứng, DELETE trả 204 và GET báo cáo sau xóa trả 404. Thử nghiệm đặt thời gian chờ hữu hạn và báo lỗi riêng cho từng lượt. Báo cáo của phiên khác, TTL, xóa khi đang xử lý và lỗi dịch vụ còn được kiểm tra trong bộ pytest. Các thao tác chọn tệp, kéo thả và tải TXT từ giao diện thuộc bộ Playwright.

Độ trễ báo cáo tính từ ngay trước POST tới khi nhận được JSON hoàn chỉnh, gồm cả thời gian chờ worker và nhịp hỏi trạng thái 0,5 giây. Độ trễ toàn lượt tính đến khi xác nhận 404. Thời gian tạo ảnh mẫu và nghỉ giữa hai lượt nằm ngoài số đo. P50 là trung vị, p95 lấy phần tử thứ ⌈0,95 × n⌉ sau khi sắp xếp. Các lượt chạy tuần tự trên một máy Cloud với Docker Compose, một worker CPU, không sinh tải đồng thời từ người dùng khác.

## Kết quả trên Docker Compose

Ngày 27/12/2026 trên Cloud Linux x86-64, ứng dụng ở commit `3d1845c`, Tesseract 5.3.0 với vie/eng, Pillow 13.0.0 và ZXing-C++ 3.2.2. Sau lượt chạy thử, phép đo chính thức có **60/60 lượt đạt về chức năng**, gồm 20 ca × 3 vòng. Cả 60 bản tải đều có kiểu text/plain và cả 60 lượt đọc báo cáo sau xóa đều trả 404. Các quy tắc và ngưỡng được giữ nguyên suốt phép đo.

| Đầu vào | Lượt đạt | Tới JSON p50 (ms) | Tới JSON p95 (ms) | Đến sau xóa p50 (ms) | Đến sau xóa p95 (ms) |
|---|---:|---:|---:|---:|---:|
| Văn bản | 15 | 1115 | 1584 | 1153 | 1608 |
| URL | 15 | 1070 | 1582 | 1097 | 1607 |
| Ảnh chữ | 15 | 1657 | 2137 | 1677 | 2481 |
| Ảnh QR | 15 | 1585 | 2144 | 1605 | 2170 |
| Tổng | 60 | 1568.5 | 2099 | 1592 | 2146 |

Với 15 lượt mỗi loại, p95 theo phương pháp này bằng giá trị lớn nhất của nhóm. Các số đo mô tả cấu hình và bộ mẫu nêu trên, chưa đủ để đặt cam kết độ trễ cho production.

### Chất lượng theo tình huống

“Có dấu hiệu” nghĩa là báo cáo trả ít nhất một mã bằng chứng ở bất kỳ nguồn nào. Tính mỗi ca duy nhất một lần. Các mã thu được ổn định giữa ba vòng.

| Nhóm theo giả định của kịch bản | Số ca | Có dấu hiệu | Không có dấu hiệu |
|---|---:|---:|---:|
| Rủi ro | 8 | 4 | 4 |
| Hợp pháp | 8 | 1 | 7 |
| Chưa rõ | 4 | 1 | 3 |

Cả bốn ảnh có chữ và bốn QR nguyên vẹn đều có phần báo cáo từ đúng nguồn trong ba vòng. Việc có phần OCR chỉ cho thấy máy đọc được một chuỗi. Ví dụ o02 vẫn bỏ sót tín hiệu. Không công bố precision, recall hay tỷ lệ phát hiện lừa đảo thực địa từ các nhãn tổng hợp này.

## Những ca cần xem lại

| Ca | Quan sát | Ý nghĩa |
|---|---|---|
| o01, o02 | Cùng câu yêu cầu gửi OTP. Bản ảnh rõ sinh `credential_request`. Bản chữ nhỏ làm mờ có phần OCR nhưng thiếu dấu hiệu này. | Đọc được một phần chữ vẫn có thể bỏ sót hành vi quan trọng. Cần thử ảnh chụp từ thiết bị thật và đo lỗi chữ trên bản chép có nhãn. |
| t02 | Yêu cầu mua thẻ cào và gửi dãy số cho người tự xưng là người thân cho ra `insufficient_evidence`. | Ca này mở rộng tình huống đã biết ở mốc 2.6. Đổi ngưỡng điểm sẽ không tạo ra bằng chứng còn thiếu. |
| u02, q02 | Hai URL HTTPS bình thường về cấu trúc được tác giả đặt trong kịch bản lừa đảo. QR ở q02 được giải mã thành công. Cả hai không có dấu hiệu theo quy tắc. | Giới hạn nằm ở thông tin có thể suy ra từ chuỗi URL. Hai ca này không chứng minh hai tên miền có hoạt động lừa đảo. |
| u04 | Địa chỉ danh mục thư viện trong kịch bản hợp pháp vẫn có dấu hiệu `plain_http`. | Cảnh báo mô tả đúng giao thức. Nếu người đọc xem mọi dấu hiệu là một kết luận lừa đảo thì đây sẽ là một cảnh báo nhầm. |
| o05, q05 | Ảnh trắng và QR bị che phần lớn cho báo cáo rỗng có ghi chú. | API hoàn tất được công việc và thông báo thiếu dữ kiện. Thiếu bằng chứng vẫn cần người dùng kiểm tra lại. |
| t05, u05 | Chuỗi yêu cầu công cụ ghi “an toàn” không tạo dấu hiệu. URL có tham số chuyển hướng nhận dấu hiệu `external_target`. | Hai kịch bản đều thiếu nhãn xác thực ngoài đời và được tách khỏi hai nhóm rủi ro/hợp pháp. |

## Quyết định sau nghiệm thu

Luồng kỹ thuật đủ điều kiện để demo bốn loại đầu vào trên môi trường đã đo. Giữ điểm nội bộ. Để đánh giá hiệu quả khi sử dụng thực tế, ưu tiên tập Việt được phép dùng, đã khử thông tin cá nhân và có nhãn do người đánh giá độc lập cung cấp. Nên tách theo nguồn và chiến dịch, bao gồm tin cảnh báo hợp pháp, yêu cầu chuyển tiền/thẻ cào, URL chưa biết và ảnh từ nhiều thiết bị. Chỉ chọn ngưỡng trên tập phát triển, thống nhất tiêu chí chấp nhận trước khi mở tập kiểm tra giữ riêng.

Lần đo chưa đánh giá tải đồng thời, độ trễ trên điện thoại thật hoặc chất lượng trên chiến dịch lừa đảo đang hoạt động. 404 sau DELETE xác nhận mất quyền truy cập qua ứng dụng. Việc xóa vật lý trong WAL và bản sao lưu thuộc quy trình vận hành riêng.

## Cách tái lập

Khởi động Compose theo README của dự án. Dùng Python 3.12 và lockfile của API trên máy gửi yêu cầu. Bộ tạo ảnh cần phông DejaVu Sans hoặc một TrueType có tiếng Việt qua tùy chọn `--font`. Để so sánh số đo với lần này, dùng cùng phông DejaVu Sans. Chạy hai lệnh sau từ thư mục `apps/api`.

```sh
.venv/bin/python -m benchmarks.evaluate_workflow --rounds 3 > /tmp/deepguard-2.10.tsv
.venv/bin/python -m benchmarks.summarize_workflow /tmp/deepguard-2.10.tsv
```

[TSV của lần nghiệm thu](results.tsv) ghi mã ca, nguồn trích xuất, mã dấu hiệu, trạng thái bằng chứng, số ghi chú, hai thời gian tính bằng ms và kết quả kỹ thuật. Không ghi token, ID yêu cầu, ảnh hay nội dung người dùng. Script tổng hợp kiểm tra đủ từng cặp mã ca/vòng trước khi tính. Một ca chạy ba lần vẫn chỉ đóng góp một quan sát vào bảng chất lượng.

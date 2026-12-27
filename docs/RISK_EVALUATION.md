# Đánh giá nội bộ 2.6 · 27/12/2026

## Câu hỏi thử nghiệm

Nếu giữ nguyên các quy tắc và trọng số, việc thay ba ngưỡng có giúp chỉ số khớp tốt hơn với các mức kỳ vọng do người viết tình huống đặt ra không?

Từ apps/api sau khi cài dependency, chạy `.venv\Scripts\python.exe -m benchmarks.evaluate_risk`. Chương trình chỉ đọc [bộ mẫu](../apps/api/benchmarks/risk_cases.tsv), không ghi đè cấu hình worker. Có thể xem [mã đánh giá](../apps/api/benchmarks/evaluate_risk.py) và [trọng số](../apps/api/deepguard/risk.py).

## Dữ liệu và cách đo

34 tình huống tổng hợp do Coding Agent soạn cho dự án, không chứa dữ liệu cá nhân thật, không cần truy cập liên kết. Nhãn chủ quan phục vụ kiểm tra hành vi của quy tắc. Chưa có người đánh giá độc lập hay xác minh sự cố. Các tình huống được viết khi đã biết quy tắc nên có nguy cơ thiên lệch.

- dev gồm 16 mẫu thuộc các nhóm đăng ký, trợ giúp, tuyển dụng, đầu tư, tài khoản và thương hiệu.
- check gồm 18 mẫu thuộc các nhóm thông báo, gia đình, hoàn phí, danh mục và tên tương tự. Script kiểm tra nội dung trùng sau casefold và nhóm xuất hiện ở hai phần. Hai phần vẫn có thể chia sẻ mẫu câu, quy tắc hoặc tên thương hiệu.
- low, suspicious, high, very_high là mức ưu tiên kiểm tra kỳ vọng. abstain biểu thị mong muốn hệ thống chưa đưa ra mức. Mỗi mẫu tính một lần, bao gồm cả trường hợp không chấm điểm.
- So sánh 48 bộ ngưỡng trên dev, chọn bộ có nhiều nhãn khớp nhất. Nếu hòa, ưu tiên tổng khoảng cách tuyệt đối nhỏ hơn tới bộ ban đầu. Nếu vẫn hòa, lấy bộ đầu theo thứ tự duyệt. Không dùng check để chọn ngưỡng. Không thay trọng số.

## Kết quả thực thi

| Ngưỡng | Khớp dev | Khớp check | Không chấm trên check |
| --- | ---: | ---: | ---: |
| 20 / 50 / 80 · worker thử nghiệm | 12/16 | 15/18 | 7/18 |
| 20 / 45 / 75 · đề xuất từ dev | 15/16 | 17/18 | 7/18 |

Với bộ ngưỡng đề xuất, một tình huống tuyển dụng trên dev bị xếp cao hơn kỳ vọng. Hai trường hợp tên tương tự trên check chuyển từ đáng ngờ lên cao. Cả hai bộ ngưỡng đều bỏ sót yêu cầu mua thẻ cào rồi gửi mã cho người tự xưng là mẹ. Đầu vào đó không kích hoạt quy tắc, nên thay ngưỡng không giải quyết được.

## Quyết định

Giữ nguyên cấu hình worker thử nghiệm, chưa công bố điểm hoặc mức. Các con số trên chỉ đo độ khớp nhãn tình huống tổng hợp. Chưa có ước lượng độ chính xác phát hiện lừa đảo ngoài thực tế. Trước khi công bố cần dữ liệu Việt có quyền sử dụng, nhãn độc lập, tách theo nguồn và chiến dịch, giữ tập kiểm tra mới chưa xem, đánh giá lỗi bỏ sót, cảnh báo nhầm và tỷ lệ từ chối theo từng nhóm. Cần thống nhất tiêu chí chấp nhận trước khi chọn ngưỡng triển khai.

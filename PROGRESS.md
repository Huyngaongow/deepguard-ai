# Tiến độ · 27/12/2026

**Mốc 2.10 đã hoàn tất phép đo toàn tuyến trên dữ liệu tổng hợp.** Đánh giá chất lượng thực địa và hiệu chỉnh điểm vẫn cần bộ mẫu tiếng Việt có nhãn độc lập.

## Milestone 2.10 · 27/12/2026

- [Báo cáo nghiệm thu](docs/evaluation/README.md) và bảng số liệu thô ghi lại 20 ca, ba vòng, bốn kiểu đầu vào. 60/60 lượt hoàn thành qua cổng web production, tải TXT và xác nhận báo cáo trả 404 sau xóa.
- P95 từ gửi tới nhận JSON là 2099 ms. Trong 8 ca được viết theo kịch bản rủi ro, 4 ca có dấu hiệu. Trong 8 ca hợp pháp, 1 ca có cảnh báo HTTP. Bốn ca chưa rõ được thống kê riêng. Ảnh mờ và tình huống thẻ cào vẫn bỏ sót.
- Chạy pytest với PostgreSQL tạm đạt 183/183, HTTP smoke trước/sau migration đạt, 8/8 kiểm thử web đạt. Trên Compose, 4/4 kiểm tra HTTP và 4/4 ca Playwright Chromium đạt. Lint, định dạng Python và TypeScript đạt. Chạy lại bộ đo bằng các lệnh trong báo cáo.

## Milestone 2.9 · 27/12/2026

- Chọn hoặc kéo thả ảnh PNG/JPEG, theo dõi sự kiện worker, xem báo cáo OCR/QR theo từng nguồn, tải TXT và xóa. API và proxy giới hạn 4 MiB. API kiểm tra kiểu ảnh thực, dữ liệu giải mã, số khung và kích thước tối đa 4 triệu điểm ảnh, 4096 px mỗi cạnh.
- Migration 0004 giữ ảnh và yêu cầu trong cùng bản ghi PostgreSQL. Worker xóa byte ảnh khi hoàn thành hoặc thất bại cuối cùng. Bản chép OCR và chuỗi trong mã QR chỉ được xử lý trong bộ nhớ. Phiên, TTL và khóa gửi lại dùng chung với văn bản/URL. Đã thử gửi lại sau khi gỡ byte ảnh, sai phiên, xóa hoặc hết hạn trong lúc xử lý và giữ bản ghi văn bản cũ khi nâng/hạ schema.
- Tesseract 5 với vie/eng và ZXing-C++ chạy trên CPU. Bảy ảnh tự dựng dùng cho phép đo đầu tiên, gồm chữ Việt, chữ Anh, chữ nhỏ, ảnh mờ, QR, chữ kèm QR và trường hợp 4 triệu điểm ảnh. Ảnh mờ bỏ sót tín hiệu OTP. [Số đo và cách tái lập](docs/ARCHITECTURE.md#chọn-công-cụ-và-số-đo-ban-đầu).
- Ruff, ESLint, TypeScript, web build và kiểm tra lockfile đạt. 180/180 pytest trên PostgreSQL tạm, 8/8 test Node và smoke HTTP trước/sau migration đạt. Docker Compose chạy DB, migrate, API, worker và web. Trong môi trường Cloud, Docker build cần bộ CA của proxy làm BuildKit secret tạm cho pip, uv và npm. Đã sửa quyền đọc mã và alembic.ini trong image cho UID 10001.
- 4/4 kiểm tra HTTP và 4/4 E2E bằng Chromium với Playwright đạt trong lần nghiệm thu. Hai ca mới gửi ảnh bằng kéo thả trên desktop 1366×900 và chọn tệp ở kích thước 360×800 mô phỏng cảm ứng, đọc bằng chứng, tải TXT rồi kiểm tra báo cáo trả 404 sau khi xóa. Còn cần thử trên điện thoại thật và tập ảnh độc lập.

## Milestone 2.8 · 27/12/2026

- Trang chủ có Trung tâm phân tích văn bản/URL, giao diện sáng/tối, sự kiện worker, báo cáo, tô sáng từng dấu hiệu theo Unicode, tải TXT và xóa. Route Handler cùng origin. Mã phiên chỉ nằm trong bộ nhớ. Không thay schema, API hay quy tắc đánh giá.
- npm ci, ESLint, TypeScript, build production và 7/7 test Node đạt. Ruff, pytest trên PostgreSQL tạm và smoke HTTP trước/sau migration đạt. Docker Compose build và 4/4 kiểm tra HTTP đạt, gồm SSR, CSS và luồng API trực tiếp.
- Đã build lại Docker và chạy Edge headless qua Playwright, đạt 2/2. Kiểm tra văn bản trên desktop 1366×900 và URL trên màn hình cảm ứng mô phỏng 360×800. Đã đối chiếu giao diện sáng/tối, bàn phím, lỗi URL, lịch sử worker, tô sáng sau emoji, tải TXT và GET báo cáo trả 404 sau xóa. Đã xem ảnh chụp biểu mẫu và báo cáo ở cả hai kích thước. Chưa thử điện thoại thật hoặc trình đọc màn hình. Chờ duyệt trước 2.9.

## Milestone 2.7 · 27/12/2026

- GET /api/v1/analyses/{id}/report tạo JSON hoặc bản TXT với download=true từ kết quả worker. Response Agent ghép lời giải thích cho 12 mã, vị trí, nguồn, hướng dẫn hành động và giới hạn bằng tiếng Việt. Không gửi dữ liệu ra ngoài hoặc lưu tệp trên server. Không thay DB hay dependency.
- Ruff check và format đạt. Pytest 167/167 trên PostgreSQL tạm, gồm 23 bài riêng cho Response Agent. Smoke local qua trước và sau migration. Docker build đạt và 4/4 bài HTTP qua, gồm tải TXT, đọc JSON và thử lại sau xóa.
- API chưa hiển thị điểm hay mức rủi ro. Chưa thử tải qua trình duyệt, chưa có giao diện nhập hoặc xem báo cáo. Báo cáo dùng quy tắc, chưa có LLM hay xác minh ngoài hệ thống. Mốc kế tiếp sau khi duyệt là 2.8 Analysis Center.

## Milestone 2.6 · 27/12/2026

- Worker đối chiếu bằng chứng với quy tắc và đầu vào, gộp sáu nhóm, từ chối mâu thuẫn, không tính chỉ số khi thiếu hoặc chỉ kiểm tra được một phần. Chỉ số 0–100 ở chế độ thử nghiệm trong JSONB. API /assessment trả trạng thái và số nhóm, không đưa điểm hoặc mức ra ngoài. Không thêm migration hay dependency.
- Ruff đạt. 143/143 pytest với PostgreSQL tạm, smoke local trước và sau migration đạt. Docker build và 4/4 bài HTTP đạt cho cả văn bản lẫn URL, bao gồm kiểm tra hợp đồng /result, /assessment và xóa. Chưa chạy GitHub Actions.
- [Thử nghiệm 34 mẫu tổng hợp](docs/RISK_EVALUATION.md) so sánh 48 bộ ngưỡng trên 16 mẫu dev. Bộ ban đầu khớp 15/18 nhãn check, đề xuất khớp 17/18, còn sót tình huống thẻ cào. Không áp dụng bộ đề xuất. Chưa đánh giá hiệu quả thực tế hoặc xác minh nguồn độc lập. Mốc kế sau duyệt là 2.7 Response Agent và báo cáo.

## Milestone 2.5 · 27/12/2026

- Alembic 0003, worker Docker riêng dùng hàng đợi PostgreSQL, tiến trình phân tích giới hạn 10 giây, tối đa 3 lượt và phục hồi lượt bỏ dở sau 30 giây. Thêm GET /events và /result dưới từng yêu cầu. Không thêm dependency hoặc dịch vụ bên ngoài.
- Đã sửa lỗi PostgreSQL suy luận kiểu status không đồng nhất. Chạy lại Ruff đạt, pytest 115/115 với PostgreSQL tạm, smoke HTTP trước/sau migration đạt. Gồm thử tranh chấp, lỗi agent, hết hạn, xóa, ghi muộn và thử lại. Test ép timeout bằng hạn 0 giây, mô phỏng mất worker bằng cách đẩy available_at về quá khứ.
- Compose migrate thoát 0, worker Up, API/web/DB healthy. 4/4 Node HTTP qua. Cả text và URL có đủ queued → running → completed. Tín hiệu lưu trùng với kết quả trực tiếp. Chưa diễn tập dừng đột ngột container hoặc mất DB trong khi ghi.
- Hiện điều phối một agent quy tắc. DELETE ngăn ghi muộn nhưng tiến trình đang chạy có thể tiếp tục đến khi kết thúc hoặc timeout. Chưa có giám sát nhịp worker, đánh giá tải, chấm điểm hay báo cáo. Sau duyệt chuyển sang 2.6 kiểm chứng và tính điểm.

## Milestone 2.4 · 27/12/2026

- GET /api/v1/analyses/{id}/content-signals trả kết quả kết hợp của content-link-v1 cho văn bản và URL. Agent trích xuất HTTP(S), kiểm tra tối đa 20 chuỗi khác nhau, giữ vị trí gốc khi gom bằng chứng và báo partial khi bỏ sót do giới hạn hoặc lỗi URL. Giữ hợp đồng hai endpoint riêng, không đổi DB hay dependency.
- 107/107 pytest trên PostgreSQL tạm, trong đó có 19 ca riêng cho agent. Ruff check và format đạt. Smoke local qua trước và sau migration. Docker build đạt, web/API/DB healthy, 4/4 test HTTP qua kể cả gửi lại, truy cập kết quả và xóa.
- Chạy đồng bộ bằng quy tắc. Chưa hỗ trợ miền không có giao thức, phân loại ML, điểm rủi ro hoặc hiển thị trên web. Chưa đánh giá trên dữ liệu thực tế. Tiếp theo sau duyệt là 2.5 Orchestrator.

## Milestone 2.3 · 27/12/2026

- GET /api/v1/analyses/{id}/url-signals dùng chung kiểm tra quyền, TTL và loại đầu vào với text-signals. Sáu quy tắc url-rules-v1 kiểm tra HTTP, IP, liên kết rút gọn, trộn hệ chữ, tên tương tự thương hiệu và tham số chứa máy chủ khác. Không truy cập đích. Trả vị trí và lý do, không trả URL. Không đổi DB hoặc dependency.
- Ruff check và format đạt. 87/87 pytest với DB tạm, gồm 34 ca trong test_url_signals.py chặn getaddrinfo, connect và connect_ex. Smoke HTTP trước và sau migration đạt. Compose build và 4/4 bài HTTP đạt, gồm kiểm tra vị trí tên tham số và xóa yêu cầu.
- Phạm vi đối chiếu tĩnh gồm hai tên ngân hàng và hai miền rút gọn. Chưa xác minh chuyển hướng hay danh tiếng, chưa đánh giá trên tập URL thực tế. Trạng thái queued chưa đổi. Mốc tiếp theo sau duyệt là 2.4 Content & Link.

## Milestone 2.2 · 27/12/2026

- GET /api/v1/analyses/{id}/text-signals kiểm tra đúng phiên, loại text và hạn truy cập. Sáu nhóm quy tắc vi-rules-v1 trả lý do và vị trí Unicode gốc. Không trả đoạn văn bản, không lưu kết quả, không thay schema hoặc dependency.
- Ruff check và format đạt. 52/52 pytest trên PostgreSQL tạm, gồm 34 ca quy tắc tổng hợp. Smoke HTTP local qua trước và sau migration. Docker build đạt, ba dịch vụ healthy, 4/4 bài HTTP qua với scripts/check-compose.mjs và scripts/check-analyses.mjs.
- Chưa đánh giá độ chính xác trên tập Việt độc lập. Quy tắc có thể nhầm ngữ cảnh. Không suy ra an toàn từ danh sách rỗng. Chưa tích hợp vào giao diện, worker hay tính điểm. Sau khi duyệt chuyển sang 2.3 phân tích URL cục bộ.

## Milestone 2.1 · 27/12/2026

- Migration 0002 và kiểm tra readiness, API POST/GET/DELETE cho text và url. Mã phiên khách, khóa gửi lại, TTL thử nghiệm 15 phút, dọn hết hạn, giới hạn dung lượng và tần suất, lỗi có mã truy vết. Không tải URL hoặc trả lại nội dung.
- Ruff check và format đạt. Pytest 15/15 trên PostgreSQL tạm, có nâng/hạ schema, kiểm tra sai phiên, gửi đồng thời, xung đột, TTL, xóa và xử lý lỗi. Smoke local qua trước/sau migration. Cảnh báo dọn dữ liệu lúc chưa có schema là dự kiến. Lần pytest riêng trong sandbox bị treo đã dừng, bộ đầy đủ chạy thành công bên ngoài sandbox.
- Compose nâng lên 0002, migration thoát 0. Node HTTP 4/4 qua với scripts/check-compose.mjs và scripts/check-analyses.mjs. Đã thử xóa các yêu cầu tổng hợp. Test TTL điều chỉnh thời điểm trong DB tạm và gọi hàm dọn, chưa đo bằng cách chờ đủ 15 phút.
- Chỉ dùng dữ liệu thử. Chưa có xác thực tài khoản, mã hóa nội dung lưu trong DB, worker, báo cáo hay giao diện nhập. Tiếp theo là 2.2 phân tích văn bản Việt sau khi chủ dự án xác nhận.

## Milestone 1.1 · 27/12/2026

- Docker Desktop Linux, Engine 29.10.2, Compose 5.8.1. Thêm Dockerfile và .dockerignore riêng cho web/API, compose.yaml, script kiểm thử HTTP. Không thay đổi schema hay lockfile.
- Compose config và build đạt. PostgreSQL 17, API, web healthy. Alembic thoát 0. Web và API chạy UID thường. Role deepguard không có quyền superuser. DB không xuất bản cổng ra host.
- Sau khi tạo lại toàn bộ container với volume cũ, system_identifier PostgreSQL giữ nguyên, revision vẫn là 0001. Hai bài test HTTP đều qua trước và sau khi tạo lại, gồm CSS, trang SSR và API. ESLint, typecheck, 2/2 Node test và build web trực tiếp đều đạt.
- Chưa chạy lại pytest local trong mốc Docker. Không thay đổi mã Python. Mốc tiếp theo sau khi được duyệt là 2.1 Analysis API và database.

## Đã làm

- Giữ nguyên 26 mục đặc tả trong docs/PROJECT_SPEC.md, đối chiếu SHA-256 với tệp nguồn. Quy tắc làm việc, use case, ADR, sơ đồ hệ thống, workflow, ERD, rủi ro, backlog và nghiệm thu sáu giai đoạn.
- Web tiếng Việt SSR với trạng thái thật, hướng dẫn an toàn, bố cục responsive, sáng/tối theo hệ điều hành. API OpenAPI, request ID, log JSON, header bảo vệ, liveness, readiness. Migration 0001 chỉ chứa metadata yêu cầu.
- Khóa npm và uv, cấu hình mẫu, script DB tạm, kiểm thử HTTP và workflow kiểm tra thủ công.

## Kiểm tra local

Windows, Node 24.20.0, npm 11.19.0, Next 16.5.3, React 19.3.1, TypeScript 5.9.3. Python 3.12.10, uv 0.14.0, FastAPI 0.168.5, Pydantic 2.14.4, SQLAlchemy 2.0.59, Alembic 1.20.1, Psycopg 3.3.11, PostgreSQL 17.11.

| Kiểm tra | Kết quả |
|---|---|
| npm ci, ESLint, typecheck, next build | Đạt |
| Node test | 2/2, gồm lỗi mạng, sai payload và HTTP 503 |
| npm audit | 0 cảnh báo tại thời điểm chạy. Không bao gồm Python |
| Ruff và pytest với PostgreSQL tạm | Lint đạt, 2/2 test qua, kiểm tra schema, hạn lưu, upgrade và downgrade |
| HTTP Next production → Uvicorn → PostgreSQL | /health 200, /ready từ 503 sang 200 sau nâng schema, HTML tiếng Việt phản ánh cả hai trạng thái |

Đã thay ESLint 9 hết hỗ trợ, chuyển TestClient sang httpx2 theo cảnh báo Starlette, sửa TS5097 và dùng Psycopg để tạo DB khi Windows chặn createdb. Dịch vụ PostgreSQL cài sẵn vẫn dừng. Không lưu mật khẩu hoặc DB phát triển thường trực.

## Còn lại

- Chưa chạy GitHub Actions, E2E trình duyệt, kiểm tra trực quan đa thiết bị, accessibility, tải hay quét lỗ hổng Python. Backup thực tế, quan sát và triển khai cần hoàn thiện theo §20 trước phát hành.
- Chưa có đăng nhập, nhận tệp, agent, inference, bộ dữ liệu, benchmark hoặc kết quả AI. Không mở public. Chốt chính sách lưu và nguồn dữ liệu trước khi nhận dữ liệu thật.

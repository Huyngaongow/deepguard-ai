# DeepGuard AI

**Kiểm chứng trước khi tin.** Dự án của đội AI Tin Ai cho Creative AIFest 2027.

An agentic, multimodal AI system for online scam detection, deepfake analysis, and identity fraud risk assessment.

**MVP 2.9** cho phép kiểm tra văn bản, URL và ảnh chụp chứa chữ hoặc mã QR trên web, xem tiến độ, bằng chứng, khuyến nghị và tải báo cáo tiếng Việt. Phân tích sử dụng quy tắc cục bộ. Điểm và mức rủi ro vẫn đang thử nghiệm nội bộ.

[Đánh giá toàn tuyến 2.10](docs/evaluation/README.md) gồm 20 tình huống tổng hợp qua web, API và worker, số đo độ trễ và các ca bị bỏ sót.

### Thử Trung tâm phân tích sau khi khởi động Docker

1. Mở [trang chủ](http://127.0.0.1:3000), chọn Văn bản và nhập `🔎 Hãy gửi mã OTP cho tôi.` hoặc chọn URL và nhập `https://example.invalid/`. Chỉ dùng dữ liệu tổng hợp.
2. Chọn **Phân tích ngay**. Xem các sự kiện xử lý, chọn từng dấu hiệu để đối chiếu vị trí trong bản gốc. Đọc giới hạn kể cả khi không phát hiện dấu hiệu.
3. Chọn **Tải báo cáo TXT** nếu cần, rồi **Xóa dữ liệu** để xóa yêu cầu trên máy chủ. Tệp đã tải vẫn ở máy bạn. **Lượt mới** hoặc tải lại trang sẽ bỏ mã phiên, mất khả năng xóa thủ công. Phiên hết hạn sau 15 phút và tác vụ nền dọn dữ liệu hết hạn.

Để kiểm thử trình duyệt với Docker đang chạy và Microsoft Edge đã cài, từ gốc repo chạy `npm.cmd --prefix apps/web ci` rồi `npm.cmd --prefix apps/web run test:browser`. Bốn kịch bản kiểm tra văn bản, URL, chọn tệp và kéo thả ảnh. Có thể đặt `DEEPGUARD_BROWSER_EXECUTABLE` thành đường dẫn Chromium cục bộ. Trình duyệt chạy headless ở 1366×900 và mô phỏng cảm ứng 360×800, gửi dữ liệu tổng hợp tới web local.

[Đặc tả](docs/PROJECT_SPEC.md) · [Kiến trúc và ERD](docs/ARCHITECTURE.md) · [Lộ trình](ROADMAP.md) · [Tiến độ](PROGRESS.md) · [Quy tắc](AGENTS.md)

## Chạy bằng Docker Desktop

Dùng Linux containers với Docker Compose có hỗ trợ configs.content (2.23.1 trở lên). Mở terminal mới sau khi cài Docker. Tại thư mục gốc chạy

~~~powershell
docker compose up -d --build --wait --wait-timeout 120
docker compose ps -a
~~~

Mở [DeepGuard AI](http://127.0.0.1:3000) và [kiểm tra DB](http://127.0.0.1:8000/ready). Web, API và DB cần báo healthy. Tác vụ migrate chạy Alembic một lần và thoát với mã 0. Nếu đã có server chạy trực tiếp trên cổng 3000 hoặc 8000, dừng server đó trước. Lần build đầu cần Internet để tải image và thư viện. Không cần cài PostgreSQL hay tạo .env trên host.

Worker cần có trạng thái Up. Nếu có Node 24 trên máy, chạy `node --test scripts/check-compose.mjs scripts/check-analyses.mjs` để kiểm tra web và luồng xử lý nền. Nếu khởi động lỗi, xem `docker compose logs --tail 50 db migrate worker api web`. Endpoint /ready chỉ xác nhận DB và schema API. Nếu yêu cầu nằm ở queued, kiểm tra worker và đảm bảo migration 0004 đã chạy.

Để dừng và giữ dữ liệu, dùng `docker compose down`. Chạy lại lệnh up ở trên để khởi động. Hai volume pgdata và credentials lưu cụm PostgreSQL và mật khẩu ứng dụng tự sinh. Giữ chúng cùng nhau. Không dùng tùy chọn -v khi cần giữ dữ liệu. Người có quyền quản lý Docker trên máy có thể đọc volume. Cấu hình này chỉ dành cho phát triển local.

## Thử API tiếp nhận trên máy local

Khi /ready trả 200, chạy `node --test scripts/check-analyses.mjs` từ thư mục gốc với Node 24. Script tạo phiên ngẫu nhiên, gửi văn bản tổng hợp và URL .invalid, thử gửi lại, đọc trạng thái rồi xóa. Chỉ dùng dữ liệu thử nghiệm. Nội dung được lưu dạng rõ trong PostgreSQL tối đa 15 phút truy cập, sau đó chờ dọn. Khi API tắt, dữ liệu hết hạn vẫn còn trên đĩa đến khi tác vụ chạy lại.

| Phương thức và đường dẫn | Kết quả |
|---|---|
| POST /api/v1/analyses | 202, Location và biên nhận gồm id, kind, status, created_at, expires_at |
| POST /api/v1/analyses/image | Gửi trực tiếp byte ảnh với Content-Type image/png hoặc image/jpeg, trả 202 và Location |
| GET /api/v1/analyses/{id} | 200 kèm biên nhận nếu đúng phiên và còn hạn |
| GET /api/v1/analyses/{id}/events | 200 với danh sách sự kiện theo thứ tự, thời điểm, số lần chạy và mã lỗi nếu có |
| GET /api/v1/analyses/{id}/result | 200 với status và result. Trước khi hoàn thành hoặc khi lỗi, result là null |
| GET /api/v1/analyses/{id}/assessment | 200 với status và assessment. Dùng cùng Authorization và thời hạn với /result |
| GET /api/v1/analyses/{id}/report | 200 JSON với status, message và report khi đã có kết quả được kiểm chứng |
| GET /api/v1/analyses/{id}/report?download=true | Tải deepguard-report.txt khi có báo cáo, nếu chưa có thì trả JSON trạng thái |
| GET /api/v1/analyses/{id}/text-signals | 200 với tín hiệu văn bản. URL, sai phiên hoặc hết hạn trả 404 |
| GET /api/v1/analyses/{id}/url-signals | 200 với tín hiệu URL. Văn bản, sai phiên hoặc hết hạn trả 404 |
| GET /api/v1/analyses/{id}/content-signals | 200 với kết quả tổng hợp cho văn bản hoặc URL đúng phiên, còn hạn |
| DELETE /api/v1/analyses/{id} | 204 khi xóa thành công |

Mỗi phiên dùng một mã bí mật ngẫu nhiên 32 byte do client tạo, mã hóa thành 64 ký tự hex thường và gửi trong `Authorization: Bearer <token>`. Giữ kín và dùng cùng token để đọc hoặc xóa. Cả hai đường POST cần `Idempotency-Key` dạng UUID v4. Với văn bản/URL, dùng `Content-Type: application/json`. Mẫu thân yêu cầu là `{"kind":"text","content":"Tin nhắn kiểm thử"}` hoặc `{"kind":"url","content":"https://example.invalid/"}`.

Giới hạn 64 KiB mỗi JSON, tối đa 10.000 ký tự nội dung, URL HTTP(S) tối đa 2.083 ký tự và không có thông tin đăng nhập. Hệ thống không mở URL. Gửi lại cùng phiên, khóa và nội dung khi còn hạn trả về cùng ID. Đổi nội dung với khóa đó trả 409. Sai phiên, đã xóa và hết hạn đều trả 404 nếu token đúng định dạng. Lỗi trả code, message và request_id. Khi có 429, chờ theo Retry-After.

### Thử ảnh chứa chữ Việt, Anh hoặc QR

Trong Trung tâm phân tích, chọn **Ảnh**, kéo thả hoặc chọn [ảnh thử tổng hợp](apps/api/tests/fixtures/ocr-qr.png), rồi chọn **Phân tích ngay**. Báo cáo mẫu có dấu hiệu hỏi mã xác thực từ chữ trong ảnh và dấu hiệu HTTP từ mã QR. Mỗi nguồn có khuyến nghị và vị trí tính theo điểm mã Unicode trong chuỗi trích xuất. Phiên chỉ nhận lại thông tin bằng chứng. Nội dung QR và bản chép OCR chỉ tồn tại trong tiến trình xử lý.

API nhận một ảnh PNG hoặc JPEG tĩnh, tối đa 4 MiB, 4 triệu điểm ảnh và 4096 px mỗi chiều. Gửi byte trực tiếp vào `/api/v1/analyses/image` với Authorization và Idempotency-Key như trên. Worker kiểm tra tối đa tám QR văn bản UTF-8 và 10.000 ký tự mỗi nguồn. Đọc `/events` và `/report` với cùng mã phiên. Báo cáo ảnh có `kind=image`, `sections` theo nguồn OCR/QR và `notices` giải thích phần bỏ sót. Ảnh trắng có thể hoàn tất với danh sách phần rỗng. Dùng `?download=true` để tải TXT hoặc DELETE trên Location để xóa. Đối với ảnh, `/assessment` trả assessment null. Tệp ảnh được gỡ khỏi bản ghi khi worker kết thúc thành công hoặc thất bại cuối cùng. TTL vẫn áp dụng cho yêu cầu đang chờ. Chỉ dùng dữ liệu thử vì PostgreSQL có WAL và backup.

Docker đã bao gồm Tesseract 5 và dữ liệu vie/eng. Khi chạy trực tiếp, cài Tesseract vào PATH và kiểm tra `tesseract --list-langs` có cả hai ngôn ngữ. Trên Debian/Ubuntu dùng các gói `tesseract-ocr tesseract-ocr-vie tesseract-ocr-eng`. Trên Windows chọn dữ liệu Vietnamese và English khi cài. Nếu dữ liệu ngôn ngữ nằm ngoài đường dẫn mặc định, đặt `TESSDATA_PREFIX` trỏ đến thư mục chứa hai tệp traineddata trước khi khởi động worker hoặc chạy bộ test.

### Theo dõi xử lý nền

1. POST tạo yêu cầu ở trạng thái queued. Worker tự lấy việc khi đến lượt. Gửi lại cùng khóa hợp lệ trả cùng ID và trạng thái hiện tại.
2. Dùng GET trên Location mỗi 1–2 giây với cùng Authorization. Khi worker nhận việc, trạng thái chuyển sang running. Nếu công việc xong nhanh, dùng GET trên Location nối thêm `/events` để xem các bước đã xảy ra.
3. Dừng hỏi khi completed hoặc failed. Đọc `/result` để lấy kết quả đã lưu. completed có thể đi kèm coverage partial hoặc insufficient_evidence. Khi failed, xem trường error trong sự kiện cuối. Không suy ra nội dung an toàn từ lỗi.
4. DELETE xóa cả yêu cầu, lịch sử và kết quả. Nếu xóa trong lúc chạy, phép tính cục bộ đã bắt đầu có thể vẫn kết thúc nhưng không thể ghi lại dữ liệu. Khi hết hạn, các đường dẫn trên trả 404.

### Đọc và tải báo cáo

Sau khi worker hoàn tất, dùng GET với cùng Authorization trên đường dẫn Location nối thêm `/report`. Trong [Swagger UI](http://127.0.0.1:8000/docs), dùng Authorize với token của phiên, nhập ID yêu cầu và chọn download để tải. Dùng `node --test scripts/check-analyses.mjs` để thử cả hai định dạng với dữ liệu tổng hợp. Script tự xóa yêu cầu sau khi kiểm tra.

Đọc summary, actions và limitations trước. Mỗi mục evidence có mã, nguồn quy tắc, giải thích và các vị trí trong nội dung gốc. JSON dùng [start, end) từ 0 theo điểm mã Unicode. Tệp UTF-8 dùng vị trí từ 1, tính cả hai đầu. Tệp không chứa nội dung gốc hay URL đã gửi. Bản tải trên máy vẫn tồn tại sau khi xóa yêu cầu hoặc hết hạn.

Nếu đang chờ, đang chạy, đã hủy, thất bại hoặc thiếu kết quả đã kiểm chứng, report là null. Đọc message và kiểm tra status trước khi thử lại. Khi tải, kiểm tra Content-Type là text/plain trước khi lưu. Tình trạng partial vẫn có báo cáo với giới hạn cụ thể. Không có dấu hiệu phù hợp không đồng nghĩa với an toàn.

### Đọc trạng thái đánh giá

Sau khi completed, gọi GET trên Location nối thêm `/assessment`. Nếu chưa hoàn tất, thất bại hoặc kết quả có từ trước 2.6, assessment là null. Khi có đánh giá, evidence_groups đếm nhóm tín hiệu sau khi gộp. Đọc state để hiểu giới hạn.

- insufficient_evidence nghĩa là chưa có tín hiệu đủ để tính chỉ số.
- partial nghĩa là có URL lỗi hoặc bị bỏ qua do giới hạn. Worker giữ bằng chứng còn lại và không chấm điểm.
- awaiting_calibration nghĩa là đã đối chiếu được tín hiệu, nhưng chưa đủ cơ sở để công bố điểm.

API luôn trả score và level bằng null khi có assessment. Nếu /events có evidence_mismatch, kết quả agent không khớp khi đối chiếu và yêu cầu chuyển sang failed. Xem [báo cáo thử nghiệm và cách tái lập](docs/RISK_EVALUATION.md).

### Phân tích tin nhắn kèm liên kết

Gửi POST với `{"kind":"text","content":"Gửi OTP. http://example.invalid/ http://example.invalid/"}`. Nối `/content-signals` vào Location và gọi GET với cùng Authorization. Sau khi build Docker, dùng `node --test scripts/check-analyses.mjs` để kiểm tra cả hai loại đầu vào và xóa dữ liệu thử.

Trong ví dụ trên, agent kiểm tra một URL duy nhất. Kết quả có nhóm credential_request và nhóm plain_http. Nhóm plain_http gồm hai vị trí trong spans. Mỗi nhóm trong findings có source, code, reason và các khoảng [start, end) theo điểm mã Unicode của đầu vào. Dùng `Array.from(content).slice(start, end).join("")` để lấy đoạn tương ứng. Không dùng số lần lặp làm điểm rủi ro.

- links_checked đếm URL hợp lệ khác nhau đã kiểm tra. Agent chỉ trích xuất liên kết có tiền tố http:// hoặc https://. So sánh nguyên văn sau khi bỏ dấu câu cuối.
- invalid_links đếm chuỗi không hợp lệ. skipped_links đếm chuỗi khác nhau vượt quá giới hạn 20 ứng viên đầu, tính cả ứng viên lỗi. Nếu một trong hai khác 0, coverage là partial. Các tín hiệu đã tìm thấy vẫn được trả về.
- complete nghĩa là đã xử lý đủ ứng viên nhận diện được. insufficient_evidence nghĩa là chưa tìm thấy tín hiệu theo các quy tắc hiện có. Cả hai đều không bảo đảm an toàn.

### Kiểm tra URL cục bộ

Gửi POST với `{"kind":"url","content":"https://example.invalid/?next=https%3A%2F%2Fother.invalid"}`. Gọi GET trên đường dẫn Location nối thêm `/url-signals`, giữ nguyên Authorization. Sau khi cập nhật Docker, chạy `node --test scripts/check-analyses.mjs` để thử tự động cả URL và văn bản.

Trong ví dụ này, quy tắc external_target đánh dấu tên tham số next vì giá trị chứa URL có máy chủ khác. Bộ kiểm tra không thực hiện chuyển hướng, truy vấn DNS hay tra cứu danh tiếng. Kết quả có source là url-rules-v1. Mỗi tín hiệu trả mã, lý do và vị trí [start, end) theo điểm mã Unicode trong chuỗi gốc. Phản hồi không chứa URL, giá trị tham số hoặc nội dung trang.

Sáu nhóm quy tắc kiểm tra HTTP, địa chỉ IP, liên kết rút gọn, trộn hệ chữ, tên giống thương hiệu và tham số chứa đích ngoài. Danh sách đối chiếu còn nhỏ, xem [phạm vi quy tắc](docs/ARCHITECTURE.md#23--tín-hiệu-url). Một tín hiệu riêng lẻ chưa chứng minh lừa đảo. insufficient_evidence không đảm bảo liên kết an toàn.

### Đọc tín hiệu văn bản

Sau POST loại text, thêm `/text-signals` vào đường dẫn Location, dùng GET với cùng Authorization. Script `node --test scripts/check-analyses.mjs` minh họa trọn vòng đời kể cả đọc tín hiệu và xóa. Không gửi dữ liệu cá nhân.

Kết quả có source là vi-rules-v1. Mỗi phần tử signals có code, reason và vị trí [start, end) theo điểm mã Unicode của văn bản gốc. Dùng `Array.from(content).slice(start, end).join("")` trong JavaScript để lấy đúng đoạn khi có emoji. API không trả lại đoạn văn bản hay OTP.

Ví dụ với “Hãy gửi mã OTP cho tôi.”, quy tắc credential_request đánh dấu “gửi mã OTP”. signals_found chỉ cho biết có cụm từ phù hợp. insufficient_evidence nghĩa là chưa đủ dữ kiện, không xác nhận an toàn. Quy tắc có thể hiểu sai trích dẫn, phủ định và cách viết mới.

Ba endpoint đuôi -signals vẫn tính trực tiếp để đối chiếu, độc lập với worker. Ưu tiên /result khi dùng quy trình nền. Khi nâng từ phiên bản trước, chạy lại Compose với --build hoặc nâng Alembic lên head nếu chạy trực tiếp.

## Chạy trực tiếp trên Windows với PowerShell

Cần Python 3.12, Node 24 với npm và PostgreSQL 17 cho chức năng DB. Chạy từ thư mục gốc. Không cần GPU, Docker hay khóa API. Môi trường .tools đã có trên máy khởi tạo. Trên máy mới tạo một lần bằng hai lệnh sau.

~~~powershell
py -3.12 -m venv .tools
.tools\Scripts\python.exe -m pip install uv==0.14.0
~~~

Cửa sổ thứ nhất chạy API.

~~~powershell
Set-Location apps/api
..\..\.tools\Scripts\uv.exe sync --locked
.venv\Scripts\python.exe -m uvicorn deepguard.main:app --host 127.0.0.1 --port 8000 --no-access-log
~~~

Cửa sổ thứ hai chạy web.

~~~powershell
Set-Location apps/web
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd ci
npm.cmd run dev
~~~

Sau khi cấu hình DB như mục dưới và chạy migration, mở cửa sổ thứ ba tại gốc dự án để chạy worker. Worker dùng cùng apps/api/.env với API.

~~~powershell
Set-Location apps/api
.venv\Scripts\python.exe -m deepguard.worker
~~~

Mở [trang chủ](http://127.0.0.1:3000) và xem trạng thái ở chân trang. Tải lại trước khi nhập để cập nhật kết nối. Khi chưa cấu hình DB, trang hiện API đã kết nối và DB chưa sẵn sàng. Nếu đổi cổng API, đặt API_ORIGIN trong apps/web/.env.local rồi khởi động lại web. Dùng Ctrl+C để dừng mỗi tiến trình.

## Kết nối database phát triển

Dùng PostgreSQL đang chạy với một database riêng và tài khoản có quyền tạo bảng trong schema public. Tại thư mục gốc, sao chép .env.example thành apps/api/.env nếu chưa có. Đặt DATABASE_URL theo mẫu `postgresql+psycopg://USER:PASSWORD@127.0.0.1:5432/deepguard`, mã hóa URL các ký tự đặc biệt trong thông tin đăng nhập. Không đưa tệp này vào Git. Từ apps/api chạy `.venv\Scripts\alembic.exe upgrade head`, sau đó khởi động lại API. Không tự tạo schema lúc server chạy.

| Đường dẫn API | Kết quả |
| --- | --- |
| [GET /health](http://127.0.0.1:8000/health) | 200 ok khi tiến trình phản hồi |
| [GET /ready](http://127.0.0.1:8000/ready) | 200 ready khi truy cập được schema đúng phiên bản, 503 unavailable nếu chưa sẵn sàng |
| [GET /openapi.json](http://127.0.0.1:8000/openapi.json) | Hợp đồng JSON. [Swagger UI](http://127.0.0.1:8000/docs) dùng tài nguyên CDN |

Nếu /ready trả 503, kiểm tra dịch vụ, URL, quyền SELECT và `.venv\Scripts\alembic.exe current`. Không gửi chuỗi kết nối khi báo lỗi.

## Kiểm thử toàn tuyến không cần DB thường trực

Sau khi cài thư viện ở cả hai thư mục, dừng server dev trước khi build. Bắt đầu từ gốc dự án.

~~~powershell
Set-Location apps/web
$env:NEXT_TELEMETRY_DISABLED='1'
npm.cmd run lint
npm.cmd run typecheck
npm.cmd test
npm.cmd run build
Set-Location ../api
.venv\Scripts\ruff.exe check
.venv\Scripts\ruff.exe format --check
$env:Path="C:\Program Files\PostgreSQL\17\bin;$env:Path"
.venv\Scripts\python.exe tests/run_postgres.py --smoke
~~~

Điều chỉnh đường dẫn bin theo bản cài. Script khởi tạo PostgreSQL tạm bằng initdb và pg_ctl, dùng mật khẩu ngẫu nhiên, chạy pytest, thử web production qua HTTP trước và sau migration rồi dừng cụm. Bỏ --smoke nếu chỉ kiểm tra backend. Chạy pytest riêng sẽ bỏ qua tích hợp khi chưa có TEST_DATABASE_URL. Không trỏ biến test tới DB làm việc vì bài test hạ migration.

Workflow Foundation chỉ chạy thủ công. Chưa triển khai môi trường công khai.

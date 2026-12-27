# Kiến trúc và quyết định · 27/12/2026

[Đặc tả gốc](PROJECT_SPEC.md) · [Lộ trình](../ROADMAP.md)

## Use case và ranh giới

Người dùng phổ thông Việt Nam cần biết có nên dừng giao dịch và xác minh qua kênh nào. Bản 2.9 cho phép kiểm tra văn bản, URL và ảnh chụp chứa chữ hoặc QR trên web. Người vận hành dùng /health để biết tiến trình còn phản hồi và /ready để kiểm tra PostgreSQL, phiên bản schema và quyền SELECT. Hai phép kiểm tra độc lập, không xác nhận chất lượng AI.

MVP nhận tin nhắn, email dạng văn bản, URL hoặc ảnh chứa chữ/QR. Người dùng theo dõi tiến độ, kiểm tra bằng chứng cụ thể, lấy báo cáo và xóa yêu cầu. Sau MVP thêm ảnh pháp chứng, giọng nói, video, tri thức và nguồn danh tiếng. Không nhận diện danh tính sinh trắc học.

~~~mermaid
flowchart LR
 Browser --> Web[Next.js SSR]
 Web -->|health, ready, analyses| API[FastAPI]
 API --> PG[(PostgreSQL 17)]
 PG -->|Nhận việc| Queue[Worker]
 Queue --> Graph[Orchestrator]
 Graph --> Agent[Content & Link]
 Graph -.-> Models[Inference cô lập]
 Queue -.-> Store[(Object storage riêng)]
 Graph -->|Ghi trạng thái và kết quả| PG
~~~

Nét đứt là thiết kế tương lai. API trả mã 503 chung khi DB chưa sẵn sàng. Log dùng mẫu route, HTTP status, request ID do server tạo. Tắt access log của Uvicorn để tránh ghi query. Chỉ chạy local. Trước khi mở mạng phải thêm HTTPS, rà soát hạn mức, kiểm soát tài liệu API và lọc log tại proxy.

## Trung tâm phân tích · 2.8

Next SSR lấy health và ready khi tải trang. Route Handler cùng origin chỉ chuyển tiếp POST analyses, GET/DELETE theo UUID, GET events và report với tùy chọn download=true. Đích lấy từ API_ORIGIN trên server. Giới hạn POST 64 KiB khi đọc luồng. Chỉ chuyển Authorization, Idempotency-Key và Content-Type. Không chuyển cookie, theo redirect hay cache. Không cần mở CORS. Các lượt qua web dùng chung địa chỉ proxy nên cần xem lại hạn mức trước khi mở rộng.

Một biểu mẫu React dùng CSS hiện có. Token khách và khóa gửi lại nằm trong bộ nhớ theo lượt. Client đọc events tối đa 60 lần, cách nhau 1,5 giây, rồi cho phép thử lại. Trình bày lịch sử worker theo đúng thứ tự. API hiện chưa đo riêng thời gian từng agent. Khi xóa hoặc hết hạn, hủy đọc đang chờ. Tải lại trang mất mã phiên. Máy chủ quyết định quyền truy cập và TTL.

Báo cáo kiểm tra kiểu dữ liệu và biên vị trí trước khi tô sáng theo điểm mã Unicode. React hiển thị chuỗi gốc dưới dạng văn bản. Bản TXT được tải qua fetch có xác thực và URL blob tạm. Dùng [Playwright với Microsoft Edge](https://playwright.dev/docs/browsers) làm công cụ kiểm thử phát triển.

## Quyết định

1. Modular monolith với worker chung hợp đồng giảm số dịch vụ và đơn giản hóa giao dịch so với microservices. Tách inference khi tải GPU, cô lập hoặc vòng đời mô hình đòi hỏi. Chỉ tách dịch vụ độc lập sau khi đo tải. Dùng SQLAlchemy đồng bộ trong endpoint def để FastAPI chạy trong thread pool. Giới hạn pool và thời gian truy vấn. Đo p95 trước khi chọn async.
2. [Next App Router](https://nextjs.org/docs/app/getting-started/installation), [React](https://react.dev/versions), Node 24 và TypeScript 5.9. CSS theo hệ điều hành và Node test đủ cho trang SSR đầu tiên. Đánh giá Tailwind/shadcn lúc có bộ form, Query/Zod khi có trạng thái client và dữ liệu động, Recharts chỉ cho số liệu thật. ESLint 10 chạy plugin Next trực tiếp. Không phụ thuộc font từ bên ngoài.
3. Python 3.12 để giới hạn ma trận wheel cho các bước AI. [FastAPI](https://fastapi.tiangolo.com/release-notes/), Pydantic 2, [SQLAlchemy 2.0 + Psycopg 3](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html), [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html), [PostgreSQL 17](https://www.postgresql.org/support/versioning/) theo bản cài sẵn. Khóa phiên bản bằng [uv](https://docs.astral.sh/uv/concepts/projects/sync/) và npm. Kiểm tra lại hỗ trợ, giấy phép, wheel CPU/GPU và chi phí của từng gói khi thực sự tích hợp. Chưa xác minh stack ML.
4. Đặc tả §8 cần kiểm chứng trước tính điểm nhưng §22 đặt agent chuyên trách ở giai đoạn 4. MVP đã kiểm tra nguồn và loại bằng chứng không hợp lệ bằng logic xác định. Giai đoạn 4 bổ sung agent đối chiếu đa nguồn. Khi thiếu căn cứ dùng score nullable và trạng thái chưa đủ thông tin, không gán 0. Điểm 0–100 không phải xác suất. Ngưỡng, tập đánh giá Việt, thời hạn lưu và ngân sách chưa được duyệt.
5. Chưa cần broker, vector DB, LLM hoặc GPU cho Foundation. MVP chọn polling trước, chuyển SSE nếu cần độ trễ thấp hơn. Đánh giá LangGraph theo khả năng phục hồi và chi phí so với state machine có kiểu. Redis/Celery cho việc dài, lưu ID công việc thay vì nội dung. Xử lý idempotent, giới hạn retry, timeout, phân biệt thất bại với không phát hiện rủi ro.

## 1.1 · Docker local

[Compose](https://docs.docker.com/compose/how-tos/startup-order/) chờ PostgreSQL nhận kết nối TCP, sau đó chạy Alembic bằng image xây từ cùng Dockerfile với API. API chỉ bắt đầu sau migration thành công. Web đợi /ready trả 200. Khi dịch vụ mất kết nối sau khởi động, web vẫn có thể hiển thị trạng thái lỗi. Healthcheck không tự khôi phục dịch vụ.

Web dùng Next standalone trong Docker, giữ next start cho quy trình trực tiếp. Web gọi http://api:8000 qua mạng frontend. PostgreSQL chỉ tham gia mạng data nội bộ với API, migrate và worker. Không ánh xạ cổng DB lên host. Dockerfile dùng build nhiều giai đoạn, lọc build context theo danh sách cho phép và chạy web/API bằng UID không phải root.

Lúc tạo cụm mới, init script tạo role deepguard sở hữu DB riêng, không có quyền superuser. API và migrate cùng đọc mật khẩu ngẫu nhiên từ volume chỉ đọc, không đóng gói vào image. Tách quyền runtime và migration, quản lý bí mật tập trung và backup là điều kiện trước production. Không dùng dữ liệu thật trên stack local này.

## 2.1 · Tiếp nhận trên máy phát triển

Migration 0002 thêm owner_hash, retry_key và content vào analysis_requests. Dòng cũ chỉ có metadata vẫn hợp lệ và không thể được đọc qua API phiên khách. Hạ về 0001 làm mất nội dung và quyền phiên, chỉ thử trên DB tạm.

- Client sinh bí mật 256 bit bằng bộ sinh ngẫu nhiên an toàn. Server lưu SHA-256 của token và truy vấn theo cả ID lẫn hash. Ai giữ token đều dùng được phiên, chưa xác minh danh tính. Không dùng cookie hay nhận token qua URL.
- UNIQUE (owner_hash, retry_key) và ON CONFLICT tuần tự hóa các lần gửi lại trong PostgreSQL. Nội dung khác trả 409. Sau xóa hoặc hết hạn có thể dùng lại khóa để nhận ID mới. Khi thêm bảng con cần chuyển xử lý hết hạn sang xóa dây chuyền trước khi cấp ID mới.
- Giới hạn chung mỗi tiến trình local trong 60 giây là 30 POST và 180 lượt còn lại trên nhóm analyses. Đọc có giới hạn trước khi parse JSON kể cả khi không có Content-Length. Trước khi phục vụ nhiều người cần hạn mức phân tán theo phiên và nguồn, cùng giới hạn ở proxy.
- Chỉ thử bằng dữ liệu tổng hợp. Nội dung dạng rõ, TTL thử nghiệm 15 phút theo giờ DB. Truy vấn lọc hạn trực tiếp. Tác vụ dọn chạy khi mở API rồi mỗi 60 giây, thử lại nếu DB lỗi. DELETE xóa dòng logic, không đảm bảo xóa vật lý trong WAL hay backup. Phải chốt lưu trữ và bảo vệ dữ liệu trước thử nghiệm người thật.
- queued là trạng thái ban đầu. Hợp đồng và mã thử ở README và scripts/check-analyses.mjs.

## 2.2 · Tín hiệu văn bản Việt

GET /api/v1/analyses/{id}/text-signals lọc ID, hash phiên, loại text và TTL trong cùng truy vấn. Đóng kết nối trước khi chạy hàm thuần analyze_text. Không lưu thêm bản sao hoặc bằng chứng. Biên nhận và trạng thái công việc vẫn giữ nguyên. Giới hạn 10.000 ký tự cho phép thử đồng bộ trước khi tích hợp orchestrator.

vi-rules-v1 dùng casefold, NFKD, quy đổi đ, bỏ dấu kết hợp và ký tự định dạng, gộp khoảng trắng. Mỗi vị trí chuẩn hóa ánh xạ về văn bản gốc. Chỉ trả lần khớp hợp lệ đầu tiên cho mỗi nhóm, sắp theo vị trí. Không đưa nội dung người dùng vào biểu thức chính quy hay thực hiện chỉ dẫn trong văn bản.

| Mã | Điều kiện |
| --- | --- |
| credential_request | Động từ yêu cầu chia sẻ đi kèm OTP, mật khẩu, PIN hoặc mã xác thực |
| urgent_transfer | Chuyển tiền hoặc thanh toán kèm áp lực thời gian |
| account_threat | Cảnh báo sắp khóa tài khoản hoặc thẻ |
| bank_claim | Nhắc đại diện ngân hàng gần một trong ba tín hiệu trên, tối đa 200 điểm mã |
| job_fee | Đề nghị ứng tiền, cọc hoặc phí gần ngữ cảnh tuyển dụng trong phạm vi 120 ký tự chuẩn hóa |
| guaranteed_return | Cam kết lợi nhuận hoặc lãi theo ngày |

Kiểm tra tối đa 100 ký tự chuẩn hóa phía trước để giảm nhầm cảnh báo, phủ định và giao dịch đã xảy ra. Các cửa sổ này là lựa chọn thử nghiệm, chưa hiệu chỉnh trên dữ liệu thực. Có thể bỏ sót ý nghĩa qua nhiều câu, tiếng lóng và cách viết né quy tắc. Không suy ra danh tính, xác suất hay mức rủi ro. Phiên bản bộ quy tắc là nguồn của tín hiệu.

## 2.3 · Tín hiệu URL

GET /api/v1/analyses/{id}/url-signals dùng chung truy vấn kiểm tra chủ sở hữu, loại yêu cầu và TTL với text-signals. Chỉ chạy hàm phân tích sau khi trả kết nối DB. Không lưu thêm dữ liệu, thay đổi trạng thái, phân giải DNS, truy cập URL hay theo chuyển hướng. Dữ liệu thử chỉ dùng cục bộ.

POST và GET dùng cùng hàm parse_url. [Pydantic HttpUrl](https://docs.pydantic.dev/latest/api/networks/) chuẩn hóa host, gồm IDN và một số dạng viết IP. Loại thông tin đăng nhập kể cả dấu @ trống trong phần máy chủ, nhãn rỗng, nhãn dài hơn 63 ký tự ASCII sau chuẩn hóa và host dài hơn 253 ký tự. URL cũ không còn hợp lệ trả 422 khi đọc tín hiệu. Dấu chấm cuối và chữ hoa không ảnh hưởng so khớp host. Vị trí bằng chứng được tính trên chuỗi gốc.

| Mã | Dấu hiệu và giới hạn |
| --- | --- |
| plain_http | Scheme HTTP. HTTPS cũng có thể xuất hiện trên trang giả mạo. |
| ip_host | Máy chủ là IPv4 hoặc IPv6. IP có thể được dùng hợp lệ. |
| short_link | Host trùng bit.ly hoặc tinyurl.com và đường dẫn khác gốc. Chưa biết đích cuối. |
| mixed_script | Một nhãn trộn ít nhất hai hệ chữ Latin, Cyrillic và Hy Lạp. Không đánh dấu chỉ vì có dấu tiếng Việt hay Punycode. |
| brand_mismatch | Nhãn trùng tên tham chiếu hoặc biến thể giới hạn sau đổi vài ký tự và xét dấu gạch nối, nằm ngoài miền và miền con tham chiếu. Có thể nhầm miền hợp lệ khác của cùng tổ chức. |
| external_target | Một tham số redirect, redirect_uri, redirect_url, next, returnurl, url hoặc target chứa URL HTTP(S) hay //host khác máy chủ. Tách trước khi giải mã một lần. Chỉ đánh dấu tên khóa đầu tiên phù hợp. Không thể xác nhận hành vi của server. |

Nguồn đối chiếu thủ công ngày 27/12/2026 cho url-rules-v1 gồm [Vietcombank](https://vietcombank.com.vn/), [BIDV](https://www.bidv.com.vn/), [Bitly](https://support.bitly.com/hc/en-us/articles/4408507361165-How-do-I-change-my-default-domain-for-creating-links) và [TinyURL](https://tinyurl.com/). Danh sách tĩnh chỉ dùng để so sánh chuỗi. Không cấp trạng thái an toàn cho miền trùng khớp. Chưa bao phủ mọi thương hiệu, miền rút gọn hay ký tự tương tự.

## 2.4 · Content & Link Agent

GET /api/v1/analyses/{id}/content-signals dùng chung truy vấn kiểm tra phiên, TTL và loại với hai endpoint riêng. Sau khi trả kết nối DB, hàm analyze_content chọn công cụ theo loại đầu vào. Chạy đồng bộ, tất định và không dùng LLM. Endpoint này không cập nhật trạng thái hoặc lưu thêm kết quả. Worker dùng cùng hàm trong tiến trình con.

1. URL đơn đi thẳng tới công cụ URL. Với văn bản, lấy vị trí các chuỗi HTTP(S), bỏ dấu câu cuối và ngoặc đóng thừa, giữ cặp ngoặc cân bằng. Che mỗi điểm mã của liên kết bằng một dấu chấm trước khi tìm tín hiệu văn bản. Cách này giữ chỉ số gốc và ngăn ghép hai nửa cụm từ qua URL.
2. Giới hạn 20 ứng viên khác nhau theo thứ tự xuất hiện để khống chế số lần phân tích. Bộ nhớ đệm chỉ tồn tại trong một lần gọi, dùng nguyên chuỗi làm khóa để không gộp nhầm đường dẫn hay tham số khác nhau. Dữ liệu lỗi hoặc vượt ngân sách dẫn đến coverage partial. Các lỗi lập trình không được chuyển thành kết quả thiếu bằng chứng.
3. Cộng vị trí bắt đầu URL vào khoảng bằng chứng cục bộ. Gom theo cặp nguồn và mã quy tắc, giữ nhiều khoảng. Endpoint văn bản riêng vẫn trả một lần khớp đầu cho mỗi nhóm. Endpoint tổng hợp trả mọi lần khớp văn bản hợp lệ và kết quả của bộ URL 2.3 cho từng lần xuất hiện. Không trả lại URL, token, OTP hoặc nội dung gốc.

Giới hạn hiện tại gồm tên miền thiếu giao thức, URL bị ngắt dòng, dấu câu cuối vốn thuộc đường dẫn và biên dạng văn bản phức tạp. Không mở đích, không suy ra mức rủi ro từ số nhóm. Chưa có bộ điều phối, xác minh độc lập, mô hình phân loại hay đánh giá chất lượng trên dữ liệu đại diện.

## 2.5 · Điều phối và phục hồi tác vụ

Với một agent và một tác vụ cho mỗi yêu cầu, dùng ngay hàng analysis_requests làm hàng đợi để ghi nhận yêu cầu và tạo việc trong cùng giao dịch. Migration 0003 thêm attempt, available_at, events và result, cùng index riêng cho công việc queued/running. API kiểm tra revision 0003. Kết quả và sự kiện JSONB dùng chung TTL với nội dung, không tạo bản sao đầu vào. Hạ 0003 sẽ mất lịch sử và kết quả. Chỉ thử hạ trên DB tạm.

1. Worker kiểm tra việc mỗi 0,5 giây khi rảnh. [PostgreSQL FOR UPDATE SKIP LOCKED](https://www.postgresql.org/docs/17/sql-select.html) cho phép nhiều worker nhận các hàng khác nhau. Worker chỉ lấy text và url có chủ sở hữu, còn hạn. Giao dịch nhận việc tăng attempt, ghi sự kiện running và đặt available_at sau 30 giây. Khóa hàng được thả trước khi phân tích.
2. Chạy agent_task trong [tiến trình con Python](https://docs.python.org/3.12/library/subprocess.html) có hạn 10 giây. Chuyển nội dung qua stdin, không chèn vào dòng lệnh. Worker kiểm tra schema ContentSignals của đầu ra. Trong Compose worker chỉ tham gia mạng data nội bộ. Tiến trình con dùng cùng quyền hệ điều hành với worker, chưa đủ cô lập để chạy mã hoặc bộ giải mã tệp không tin cậy.
3. Nếu quá giờ, thử lại sau 1 rồi 2 giây, tối đa 3 lần chạy tính cả lần đầu. Lỗi agent hoặc sai schema trả agent_error và dừng. Khi worker chết hoặc mất DB trước lúc lưu, một worker có thể nhận lại sau khi quyền xử lý hết hạn. Sự kiện ghi lease_expired. Một công việc có thể được tính lại. Chỉ lượt đang giữ quyền, đúng ID, attempt và còn TTL được ghi kết quả. Khi DB tạm mất kết nối, vòng lặp chờ 3 giây rồi thử lại.
4. Ghi trạng thái cuối, kết quả và sự kiện trong cùng UPDATE. completed chỉ có nghĩa bước phân tích tín hiệu đã xong. Việc không có tín hiệu khác với lỗi worker. DELETE xóa hàng ngay, không dừng tức thì tiến trình con. Ghi muộn sẽ không có hiệu lực. Khi dùng lại khóa sau hết hạn, cấp UUID mới và đặt lại toàn bộ metadata xử lý.

GET /events trả lịch sử theo thứ tự, sự kiện queued đầu tiên lấy từ created_at. GET /result chỉ đọc kết quả đã lưu. Ba đường dẫn -signals vẫn cho phép tính trực tiếp. Hệ thống chưa có báo cáo chấm điểm, SSE, worker heartbeat hay hàng đợi dành cho media. Đánh giá Redis/Celery hoặc LangGraph khi có nhiều nhánh xử lý hoặc tải đo được vượt nhu cầu hiện tại.

## 2.6 · Kiểm chứng và chỉ số thử nghiệm

Worker nhận đầu ra có kiểu nghiêm ngặt từ tiến trình con. Sau đó worker chạy lại các quy tắc trên đúng nội dung và loại đầu vào. So sánh thông tin tổng hợp, phạm vi bao phủ và tập bộ giá trị nguồn, mã, lý do, vị trí đầu và cuối. Từ chối vị trí rỗng hoặc vượt giới hạn. Gộp trùng, dùng lại kết quả chuẩn để tránh giữ lời giải thích do bên ngoài cung cấp. Bất đồng, thiếu hoặc thừa bằng chứng dẫn tới failed với evidence_mismatch, không thử lại. Đây là kiểm tra tính toàn vẹn, không xác minh sự thật độc lập. Đổi lại, chi phí tính quy tắc tăng do chạy hai lần. Bước đối chiếu ngoài tiến trình con chịu giới hạn thời gian giữ việc 30 giây khi ghi DB.

Chính sách risk-experiment-v1 trong deepguard/risk.py chọn trọng số cao nhất mỗi nhóm, cộng và chặn tại 100. Các nhóm gồm thông tin đăng nhập, áp lực, danh tính, đề nghị tài chính, địa chỉ và đích liên kết. Nhóm trùng không cộng thêm. Nếu không có nhóm hoặc coverage partial thì chỉ số và mức thử nghiệm đều rỗng. Chỉ số không phải xác suất. Mốc thử nghiệm 20, 50, 80 phân tách thấp, đáng ngờ, cao và rất cao. Đây là giả định kỹ thuật. Xem [đánh giá ngưỡng](RISK_EVALUATION.md) trước khi thay đổi.

Lưu assessment cùng result JSONB theo TTL cũ, không thay schema. GET /result loại khóa assessment trong truy vấn. GET /assessment chỉ lấy version, state và evidence_groups từ DB sau kiểm tra quyền và TTL. Kiểu trả về buộc score và level là null. Bản cũ thiếu assessment vẫn đọc được và không tự động tính lại. Dữ liệu thử nghiệm nội bộ vẫn có thể đọc bởi người quản trị PostgreSQL.

## 2.7 · Response Agent

API tạo báo cáo khi đọc, sau khi worker lưu kết quả. Cách này dùng cùng TTL và điều kiện quyền sở hữu, không tạo bảng hay tệp trên server. Truy vấn chỉ lấy trạng thái, độ dài nội dung, các tín hiệu và ba trường đánh giá công khai. Không chuyển văn bản hoặc URL đầu vào sang Response Agent. API trả 404 sau khi xóa, hết hạn hoặc dùng sai phiên.

response-vi-v1 là hàm xác định, dùng danh mục giải thích theo 12 mã và ưu tiên hành động theo tình huống. Chỉ chấp nhận cặp nguồn và mã đã biết. Kiểm tra giới hạn vị trí, nhóm bằng chứng, số liên kết, độ bao phủ và trạng thái đánh giá trước khi dựng báo cáo. Không dùng nguyên văn trường reason từ DB. Không tái chạy kiểm chứng nội dung ở bước đọc. Tính đúng của vị trí phụ thuộc vào kết quả đã kiểm tra của worker và tính toàn vẹn của DB.

Biểu diễn JSON và TXT cùng lấy từ một mô hình Report. Bản tải là text/plain UTF-8 có tên tệp cố định. Nếu không đủ dữ liệu để tạo báo cáo, trả trạng thái JSON với report null và không đặt Content-Disposition. Không hiển thị mức hay điểm chưa hiệu chỉnh. Các giới hạn, nguồn quy tắc và vị trí giúp người dùng kiểm tra căn cứ của từng cảnh báo.

Nguồn tham khảo để soạn hướng dẫn an toàn ngày 27/12/2026 gồm [nguyên tắc giao dịch của Vietcombank](https://www.vietcombank.com.vn/vi-VN/KHCN/Danh-sach-nguyen-tac-GDAT), [cảnh báo về đầu tư giả mạo](https://vietcombank.com.vn/vi-VN/Trang-thong-tin-dien-tu/Articles/2026/08/25/MKTTT_Website_Canh-bao-gia-mao-Vietcombank_thang8) và [hướng dẫn nhận biết lừa đảo làm nhiệm vụ của FTC](https://consumer.ftc.gov/consumer-alerts/2025/08/how-spot-avoid-task-scams). Agent không truy cập các trang này khi xử lý và không dùng các tài liệu này làm bằng chứng cho một vụ việc cụ thể.

## Luồng mục tiêu (§7–11, §14)

~~~mermaid
flowchart TD
 Validate[Kiểm tra đầu vào và quyền] --> Route[Orchestrator phân loại]
 Route --> Content[Content và Link / OCR / QR]
 Route --> Media[Media Forensics]
 Route --> Threat[Threat Intelligence]
 Content --> Verify[Kiểm chứng nguồn và mâu thuẫn]
 Media --> Verify
 Threat --> Verify
 Verify --> Risk[Risk Engine]
 Risk --> Response[Response tiếng Việt]
 Response --> Report[Báo cáo và khuyến nghị]
~~~

POST /api/v1/analyses trả 202 và ID. Ràng buộc khóa idempotency theo chủ sở hữu. GET theo ID, events và result kiểm tra cùng chủ sở hữu. DELETE xóa dữ liệu và ngăn ghi kết quả muộn. Chuẩn hóa lỗi có code, message an toàn và request ID. Chỉ thêm history có phân trang và feedback khi có đồng ý lưu.

## ERD mục tiêu (§15)

~~~mermaid
erDiagram
 Users o|--o{ AnalysisRequests : owns
 AnalysisRequests ||--o{ UploadedAssets : contains
 AnalysisRequests ||--o{ AnalysisJobs : schedules
 AnalysisJobs ||--o{ AgentRuns : runs
 AgentRuns ||--o{ EvidenceItems : produces
 KnowledgeSources o|--o{ EvidenceItems : cites
 ThreatIndicators o|--o{ EvidenceItems : matches
 AnalysisRequests ||--o| RiskAssessments : scores
 RiskAssessments ||--o| AnalysisReports : explains
 AnalysisRequests ||--o{ Feedback : receives
 Users o|--o{ AuditLogs : acts
~~~

Migration 0001 tạo analysis_requests với UUID PK, kind và status có CHECK, created_at và expires_at có múi giờ, hạn sau thời điểm tạo, index theo hạn. Từ 0002 API dọn yêu cầu hết hạn. Từ 0003 hàng này chứa cả lịch sử và kết quả worker. Các bảng còn lại trong ERD là thiết kế mục tiêu.

Dự kiến UUID PK từng bảng, FK ở phía con với index, UNIQUE FK cho quan hệ 1:1. Index (owner_id, created_at) cho lịch sử và (status, created_at) cho hàng đợi. Điểm CHECK 0–100 khi có giá trị. Evidence giữ tham chiếu vị trí, nguồn, thời điểm, phiên bản mô hình và độ tin cậy. Tệp ở bucket riêng, chỉ lưu object key. Xóa dây chuyền kết quả theo request, xóa object qua hàng đợi có retry và đối soát. Danh mục nguồn dùng chung tách khỏi dữ liệu người dùng. Audit tối thiểu không chứa nội dung.

## Rủi ro và điều kiện mở tính năng

- Trước nhận nội dung, có phiên riêng kể cả khách, kiểm tra quyền từng tài nguyên, chống CSRF nếu dùng cookie, giới hạn kích thước/tần suất, SQL tham số hóa, escape đầu ra. UUID không đủ để cấp quyền.
- Link và QR chỉ được phân tích như dữ liệu. Không truy cập đích. Tra cứu ngoài phải có đồng ý và danh sách đích cho phép. Chặn egress mặc định ở worker, giới hạn tool, không dùng chỉ dẫn trong OCR để điều khiển agent.
- Kiểm tra chữ ký file, số pixel, thời lượng, CPU/RAM, timeout. Cô lập decoder. Không dùng file thật trong CI. Xóa theo yêu cầu và TTL trước khi nhận dữ liệu. Không lưu lịch sử mặc định.
- Trước production tách role migration và runtime, backup mã hóa, thử restore vào DB riêng, chạy migration và kiểm tra số bản ghi, quyền, TTL. Không rollback phá dữ liệu trên DB dùng chung. Xác định RPO/RTO, thời hạn backup và cách áp lại yêu cầu xóa sau restore.
- Trước công bố benchmark, tách train/validation/test theo nguồn, người và chiến dịch, kiểm tra trùng lặp. Đánh giá pretrained trước fine-tune, so baseline đơn và bỏ từng agent để đo đóng góp.

## 2.9 · Ảnh chụp, OCR và QR

Ảnh được gửi nhị phân qua route cùng origin. Proxy và API giới hạn 4 MiB khi đọc, cả khi thiếu Content-Length. Pillow giới hạn định dạng, số điểm ảnh, cạnh dài và số khung, kiểm tra cấu trúc và giải mã trước khi xếp hàng. API lưu byte ảnh trong cùng bản ghi PostgreSQL với quyền phiên và TTL. Cột content của bản ghi ảnh lưu SHA-256 để nhận biết nội dung khi gửi lại. Migration 0004 giữ các yêu cầu cũ. Khi hạ xuống 0003, migration xóa các yêu cầu ảnh có chủ sở hữu vì phiên bản cũ không phục vụ được chúng.

Worker truyền byte qua stdin sang tiến trình con. ZXing-C++ giải mã QR và che vùng đã đọc trước khi Tesseract đọc raster với vie+eng, chế độ chữ thưa và một luồng OpenMP. Mỗi nguồn đi qua Content & Link, đối chiếu bằng chứng và Response riêng để giữ đúng vị trí. Báo cáo chỉ lưu nguồn, độ dài, dấu hiệu, vị trí và khuyến nghị. Cập nhật kết quả đồng thời gỡ byte ảnh với điều kiện đúng lượt xử lý, còn hạn và bản ghi còn tồn tại. Chỉ số thử nghiệm không xuất hiện trong báo cáo.

Ngân sách cho ảnh gồm 12 giây gọi OCR và 20 giây cho tiến trình phân tích. Worker giữ quyền xử lý công việc trong 30 giây mỗi lượt. Trên Linux, tiến trình con đặt giới hạn không gian địa chỉ 768 MiB và CPU 16/18 giây (mềm/cứng), có hiệu lực cho các tiến trình nó tạo. Bản chạy trực tiếp Windows dùng giới hạn ảnh và timeout. Nếu QR đọc được nhưng OCR lỗi, báo cáo nêu rõ phần thiếu. Thất bại công cụ khi không có kết quả được ghi là lỗi công việc.

### Chọn công cụ và số đo ban đầu

Tesseract 5 và ZXing-C++ dùng Apache-2.0, Pillow dùng MIT-CMU. Cả ba chạy trên CPU. Dữ liệu ngôn ngữ được cài trước khi khởi động. Hợp đồng CLI dùng stdin/stdout và `--psm 11` được đối chiếu bằng `tesseract --help-extra`. Cách gọi thư viện để giải mã nhiều QR được đối chiếu với tài liệu của `zxingcpp.read_barcodes`. [Tesseract](https://tesseract-ocr.github.io/tessdoc/) · [ZXing-C++](https://github.com/zxing-cpp/zxing-cpp)

Trên Linux/Python 3.12, từ apps/api chạy `.venv/bin/python -m benchmarks.evaluate_screenshots` với Tesseract và dữ liệu vie/eng trong môi trường. Script dựng ảnh tổng hợp bằng DejaVu Sans, ghi thời gian tiến trình con và max RSS do wait4 báo (MiB, không cộng tổng bộ nhớ mọi tiến trình). Một lần chạy trên Cloud với Tesseract 5.5.0, Pillow 13.0.0, ZXing-C++ 3.2.2 cho các kết quả sau.

| Ảnh | Thời gian | Max RSS | Kết quả |
|---|---:|---:|---|
| 900×320 · chữ Việt / Anh cỡ 32 | 0,91 / 0,63 s | 41,5 / 41,5 MiB | OCR đọc được cả hai, câu tiếng Việt khớp quy tắc hỏi OTP |
| Chữ Việt cỡ 12 / cỡ 19 làm mờ 2 px | 0,63 / 0,69 s | 41,4 / 41,5 MiB | Chữ nhỏ có lỗi dấu nhưng còn nhận ra tín hiệu. Ảnh mờ bỏ sót tín hiệu |
| QR / chữ Việt kèm QR | 0,66 / 0,55 s | 41,3 / 41,4 MiB | Đọc được URL thử nghiệm, ảnh kết hợp tách được hai nguồn |
| 2000×2000 · chữ và QR | 1,65 s | 74,1 MiB | Đúng hai nguồn ở biên 4 triệu điểm ảnh |

Tất cả ảnh lấy từ cùng một mẫu tự dựng, URL dùng miền .invalid. Các số đo trên hỗ trợ chọn ngân sách ban đầu. Mốc [2.10](evaluation/README.md) đã đo lặp qua cổng web production với bộ mẫu tổng hợp, gồm ảnh mờ, nền tối, JPEG và QR bị che. Đánh giá thực địa vẫn cần ảnh độc lập, có quyền sử dụng và nhãn được kiểm tra.

# DeepGuard AI

**Kiểm chứng trước khi tin.** Dự án của đội AI Tin Ai cho Creative AIFest 2027.

An agentic, multimodal AI system for online scam detection, deepfake analysis, and identity fraud risk assessment.

**Foundation** có trang chủ tiếng Việt, kiểm tra API và PostgreSQL. Chưa tiếp nhận nội dung, chạy agent hoặc chấm điểm. Chỉ dùng trên máy phát triển.

[Đặc tả](docs/PROJECT_SPEC.md) · [Kiến trúc và ERD](docs/ARCHITECTURE.md) · [Lộ trình](ROADMAP.md) · [Tiến độ](PROGRESS.md) · [Quy tắc](AGENTS.md)

## Chạy trên Windows với PowerShell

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

Mở [trang chủ](http://127.0.0.1:3000) và chọn **Kiểm tra lại kết nối**. Khi chưa cấu hình DB, trang hiện API đã kết nối và DB chưa sẵn sàng. Nếu đổi cổng API, đặt API_ORIGIN trong apps/web/.env.local rồi khởi động lại web. Dùng Ctrl+C để dừng mỗi tiến trình.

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

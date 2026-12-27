# Tiến độ · 27/12/2026

**Foundation đã triển khai cục bộ, chờ chủ dự án duyệt.** Chưa bắt đầu MVP. Xuất phát từ main chỉ có README, origin vuminhson87/deepguard-ai. Không thay đổi lịch sử hay index Git.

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

- Chưa chạy GitHub Actions, E2E trình duyệt, kiểm tra trực quan đa thiết bị, accessibility, tải hay quét lỗ hổng Python. Docker chưa có trên PATH. Dockerfile/Compose, backup thực tế, quan sát và triển khai cần hoàn thiện theo §20 trước phát hành.
- Chưa có endpoint nghiệp vụ, đăng nhập, nhận tệp, agent, inference, bộ dữ liệu, benchmark hoặc kết quả AI. Không mở public.
- Sau khi được duyệt, bắt đầu giai đoạn 2 bằng hợp đồng /api/v1/analyses cho văn bản và URL, quyền sở hữu, TTL, hạn mức, bằng chứng và ca không đủ dữ kiện. Sau đó mở rộng OCR/QR theo ROADMAP.md. Chốt chính sách lưu và nguồn dữ liệu trước khi nhận dữ liệu thật.

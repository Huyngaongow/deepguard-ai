# Hướng dẫn làm việc với DeepGuard AI

- Đọc PROGRESS.md, ROADMAP.md, docs/PROJECT_SPEC.md và docs/ARCHITECTURE.md. Đối chiếu trạng thái Git và mã thực trước khi sửa. Yêu cầu trực tiếp của chủ dự án quyết định phạm vi phiên. Giữ bản gốc đặc tả để truy vết. Ghi thay đổi đã thống nhất vào quyết định kiến trúc và lộ trình.
- Chỉ chủ dự án thao tác Git/GitHub. Agent chỉ kiểm tra đọc. Không stage, tạo nhánh, commit, push, PR, merge, reset hoặc xóa thay đổi có sẵn. Dừng sau mỗi giai đoạn, chờ xác nhận. Trao đổi trước thay đổi lớn về kiến trúc hoặc phạm vi.
- Phát triển trong monorepo. Dùng Python 3.12, uv.lock, npm ci và TypeScript strict. Tách code theo miền nghiệp vụ khi xuất hiện. Khai báo schema có kiểu tại biên API. Dùng Alembic cho thay đổi DB, cập nhật kiểm tra revision, test cả nâng và hạ trên DB tạm. Không sửa migration đã phát hành.
- Dữ liệu tải lên, OCR, URL và đầu ra mô hình đều không đáng tin. Không mở URL người dùng, chạy mã, ghi log nội dung, đưa bí mật vào repo hoặc chuyển dữ liệu riêng ra ngoài. Không dùng dịch vụ mất phí khi chưa duyệt. Không dùng dữ liệu cá nhân cho demo/huấn luyện. Không giả kết quả, bằng chứng, số đo hay tiến độ.
- Chạy các lệnh kiểm tra trong README cho phần thay đổi, kể cả tích hợp khi chạm hợp đồng web/API. Sửa nguyên nhân lỗi, không tắt test/validation. Rà soát cả tệp mới và lockfile. Cập nhật README, kiến trúc, roadmap và PROGRESS khi có thay đổi liên quan.
- Báo cáo bằng tiếng Việt về chức năng, kiểm thử đã chạy, phần chưa xác minh và việc còn lại. Đề xuất Conventional Commit tiếng Anh và chờ người dùng.

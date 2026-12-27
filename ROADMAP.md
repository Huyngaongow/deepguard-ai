# DeepGuard AI · Lộ trình nghiệm thu

Mỗi giai đoạn kết thúc bằng kiểm tra diff, test, cập nhật tài liệu và báo cáo cho chủ repo tự commit. Chờ xác nhận mới sang bước kế.

1. **Foundation** · P0. Chốt use case, kiến trúc, ERD và ranh giới tin cậy. Từ lockfile chạy được API và web tiếng Việt. Web kiểm tra API thật. Liveness độc lập DB, readiness phân biệt mất DB và đúng migration. Kiểm thử nâng/hạ schema trên PostgreSQL riêng và build web.
   - **1.1 Docker local** · Build web/API từ lockfile, chạy PostgreSQL 17 và migration bằng Compose. Kiểm tra health, HTTP, CSS và khả năng giữ nguyên cụm DB sau khi tạo lại container. Chỉ mở cổng web và API trên loopback.
2. **MVP** · P0. Ưu tiên luồng văn bản/URL → kiểm tra bằng chứng → điểm → báo cáo, sau đó ảnh chụp, OCR Việt và QR. Orchestrator điều phối Content & Link và Response, có tiến độ, xuất báo cáo, xóa, giới hạn đầu vào và quyền sở hữu. E2E cả bốn loại, ca hợp pháp dễ nhầm, prompt injection, retry không tạo trùng, thiếu bằng chứng, dịch vụ lỗi. Hiệu chỉnh trên tập Việt tách biệt trước khi công bố điểm.
   - **2.1 API và DB** · Nhận văn bản/URL, đọc và xóa đúng phiên. Kiểm tra tranh chấp khóa, TTL, giới hạn, phản hồi an toàn, nâng/hạ schema và thử qua HTTP. Chưa tạo kết luận.
   - **2.2 Văn bản Việt** · Sáu nhóm tín hiệu có lý do, vị trí Unicode và nguồn quy tắc. Kiểm thử cảnh báo hợp pháp, trường hợp thiếu căn cứ, phân quyền, TTL và xóa qua API.
   - **2.3 URL** · Sáu nhóm tín hiệu có vị trí và lý do. Kiểm tra miền dễ nhầm, URL hợp lệ, Unicode, IP, tham số mã hóa, quyền phiên và TTL. Không truy cập đích.
   - **2.4 Content & Link** · Kết hợp tín hiệu văn bản và HTTP(S), gom theo nguồn và mã, giữ vị trí Unicode gốc. Kiểm tra URL lặp, sai định dạng, quá giới hạn, kết quả một phần và quyền truy cập qua API.
   - **2.5 Orchestrator** · Worker PostgreSQL xử lý text và URL, lưu sự kiện và tín hiệu. Kiểm tra tranh chấp, timeout, thử lại, phục hồi khi mất worker, lỗi agent, gửi lại, hết hạn và xóa khi đang xử lý.
   - **2.6 Kiểm chứng và tính điểm** · Đối chiếu quy tắc, loại trùng và từ chối bằng chứng mâu thuẫn. Thử ngưỡng trên bộ tổng hợp tách nhóm. Kiểm tra API không lộ chỉ số. Cần dữ liệu Việt độc lập để hiệu chỉnh trước công bố.
   - **2.7 Báo cáo** · JSON và TXT tiếng Việt cùng nguồn bằng chứng, vị trí và khuyến nghị. Kiểm tra quyền phiên, hết hạn, dữ liệu thiếu, kết quả một phần và lỗi. Không hiển thị điểm thử nghiệm.
   - **2.8 Analysis Center** · Đã triển khai nhập văn bản hoặc URL, theo dõi trạng thái thật, đọc bằng chứng và giới hạn, tải TXT, xóa. Đạt kiểm thử Edge trên desktop và màn hình di động mô phỏng, gồm sáng/tối và bàn phím.
   - **2.9 OCR/QR** · Đã triển khai nhận PNG/JPEG, OCR Việt/Anh và đọc QR cục bộ, phân tích theo nguồn, tải TXT và xóa. Kết quả nghiệm thu và giới hạn được ghi trong PROGRESS.md.
   - **2.10 Đánh giá toàn tuyến** · Đã chạy 20 ca tổng hợp × 3 vòng qua web/API/worker đến báo cáo và xóa, ghi nhận các ca bỏ sót và p50/p95. [Kết quả 2.10](docs/evaluation/README.md). Đánh giá thực địa và hiệu chỉnh điểm còn cần tập Việt có nhãn độc lập.
3. **Multimodal AI** · P1. Worker cô lập chạy ảnh, tiếng và video. Kiểm tra file hỏng, ảnh chỉnh sửa thường, giọng tổng hợp, video chất lượng thấp. Model card, quyền dữ liệu, đo sai số từng loại và RAM/VRAM, có thể từ chối kết luận.
4. **Security & Intelligence** · P1. Bổ sung Threat Intelligence, Evidence Verification độc lập và tri thức có nguồn khi hữu ích. Kiểm thử nguồn mâu thuẫn/hết hạn, mất nhà cung cấp, SSRF, phân quyền, TTL, xóa và đồng ý chia sẻ. Bảo vệ cơ bản áp dụng ngay từ lúc thu dữ liệu.
5. **Optimization** · P1. Đo từng agent và toàn luồng so với baseline đơn trên cùng tập giữ riêng. Báo cáo precision, recall, F1, AUROC, FPR/FNR, accuracy, độ trễ p95, tài nguyên, chi phí mỗi lượt, kiểm thử tải và accessibility. Chỉ giữ tối ưu có số liệu.
6. **Production & Competition** · P1. HTTPS, giám sát, quét dependency, khôi phục backup và diễn tập rollback trên staging. Hoàn tất bộ bàn giao §24, đối chiếu §25, demo ngân hàng, ảnh QR, deepfake và ca chưa đủ dữ kiện bằng dữ liệu hợp lệ. Poster, slide, video, kịch bản trực tiếp.

P2 sau MVP theo nhu cầu và phê duyệt: lịch sử tự chọn, phản hồi, xu hướng, PWA, extension, cảnh báo ngữ cảnh, chế độ cục bộ, API doanh nghiệp.

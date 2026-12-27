# DeepGuard AI · Lộ trình nghiệm thu

Mỗi giai đoạn kết thúc bằng kiểm tra diff, test, cập nhật tài liệu và báo cáo cho chủ repo tự commit. Chờ xác nhận mới sang bước kế.

1. **Foundation** · P0. Chốt use case, kiến trúc, ERD và ranh giới tin cậy. Từ lockfile chạy được API và web tiếng Việt. Web kiểm tra API thật. Liveness độc lập DB, readiness phân biệt mất DB và đúng migration. Kiểm thử nâng/hạ schema trên PostgreSQL riêng và build web.
2. **MVP** · P0. Ưu tiên luồng văn bản/URL → kiểm tra bằng chứng → điểm → báo cáo, sau đó ảnh chụp, OCR Việt và QR. Orchestrator điều phối Content & Link và Response, có tiến độ, xuất báo cáo, xóa, giới hạn đầu vào và quyền sở hữu. E2E cả bốn loại, ca hợp pháp dễ nhầm, prompt injection, retry không tạo trùng, thiếu bằng chứng, dịch vụ lỗi. Hiệu chỉnh trên tập Việt tách biệt trước khi công bố điểm.
3. **Multimodal AI** · P1. Worker cô lập chạy ảnh, tiếng và video. Kiểm tra file hỏng, ảnh chỉnh sửa thường, giọng tổng hợp, video chất lượng thấp. Model card, quyền dữ liệu, đo sai số từng loại và RAM/VRAM, có thể từ chối kết luận.
4. **Security & Intelligence** · P1. Bổ sung Threat Intelligence, Evidence Verification độc lập và tri thức có nguồn khi hữu ích. Kiểm thử nguồn mâu thuẫn/hết hạn, mất nhà cung cấp, SSRF, phân quyền, TTL, xóa và đồng ý chia sẻ. Bảo vệ cơ bản áp dụng ngay từ lúc thu dữ liệu.
5. **Optimization** · P1. Đo từng agent và toàn luồng so với baseline đơn trên cùng tập giữ riêng. Báo cáo precision, recall, F1, AUROC, FPR/FNR, accuracy, độ trễ p95, tài nguyên, chi phí mỗi lượt, kiểm thử tải và accessibility. Chỉ giữ tối ưu có số liệu.
6. **Production & Competition** · P1. HTTPS, giám sát, quét dependency, khôi phục backup và diễn tập rollback trên staging. Hoàn tất bộ bàn giao §24, đối chiếu §25, demo ngân hàng, ảnh QR, deepfake và ca chưa đủ dữ kiện bằng dữ liệu hợp lệ. Poster, slide, video, kịch bản trực tiếp.

P2 sau MVP theo nhu cầu và phê duyệt: lịch sử tự chọn, phản hồi, xu hướng, PWA, extension, cảnh báo ngữ cảnh, chế độ cục bộ, API doanh nghiệp.

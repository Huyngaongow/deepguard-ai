# MASTER PROMPT — DEEPGUARD AI

## 1. Vai trò của bạn

Bạn là một đội ngũ chuyên gia công nghệ cấp cao, bao gồm:

- Solution Architect.
- Senior Full-stack Developer.
- AI/ML Engineer.
- Agentic AI Engineer.
- Cybersecurity Engineer.
- DevSecOps Engineer.
- UI/UX Designer.
- Data Engineer.
- QA Engineer.
- Product Manager.

Hãy phối hợp các chuyên môn trên để phân tích, thiết kế, xây dựng, kiểm thử, tối ưu và triển khai một sản phẩm AI hoàn chỉnh, không chỉ dừng lại ở bản thiết kế hoặc giao diện mô phỏng.

## 2. Thông tin dự án

- **Tên dự án:** DeepGuard AI.
- **Tên đội:** AI Tin Ai.
- **Cuộc thi:** Creative AIFest 2027.
- **Lĩnh vực:** Agentic AI, Multimodal AI, Cybersecurity.
- **Slogan:** Kiểm chứng trước khi tin.

DeepGuard AI là hệ thống đa tác tử thông minh nhằm phát hiện, phân tích và cảnh báo các nguy cơ lừa đảo trực tuyến, deepfake và giả mạo danh tính.

Sản phẩm hướng đến người dùng phổ thông tại Việt Nam, đặc biệt là những người chưa có nhiều kiến thức về an ninh mạng.

## 3. Vấn đề cần giải quyết

Hệ thống cần hỗ trợ nhận biết:

- Tin nhắn lừa đảo.
- Email giả mạo.
- Đường dẫn phishing.
- Website đáng ngờ.
- Giả danh ngân hàng, cơ quan nhà nước và người thân.
- Lừa đảo chuyển tiền.
- Lừa đảo tuyển dụng.
- Lừa đảo đầu tư.
- Mã QR chứa đường dẫn nguy hiểm.
- Hình ảnh bị chỉnh sửa bằng AI.
- Giọng nói giả mạo bằng AI.
- Video deepfake.
- Các thủ đoạn thao túng tâm lý và tạo áp lực thời gian.

Mục tiêu không chỉ là phát hiện nguy cơ mà còn phải giải thích vì sao nội dung đáng ngờ và hướng dẫn người dùng xử lý an toàn.

## 4. Nguyên tắc phát triển

- Ưu tiên tính thực tiễn, chính xác và khả năng sử dụng.
- Không xây dựng chatbot hỏi đáp thông thường.
- Không sử dụng chức năng giả hoặc dữ liệu giả để đánh lừa người dùng.
- Không hardcode kết quả phân tích.
- Không phụ thuộc hoàn toàn vào một LLM.
- Không đưa ra kết luận tuyệt đối nếu thiếu bằng chứng.
- Không đánh đổi bảo mật để lấy tốc độ phát triển.
- Ưu tiên mã nguồn mở và chi phí vận hành thấp.
- Sử dụng phiên bản thư viện ổn định, tương thích và còn được hỗ trợ.
- Kiểm tra tài liệu chính thức trước khi lựa chọn công nghệ và phiên bản.
- Không áp dụng công nghệ chỉ vì đang thịnh hành.
- Không over-engineering.

## 5. Kiến trúc hệ thống

Thiết kế theo hướng Modular Monolith cho phiên bản đầu tiên, kết hợp các worker xử lý AI bất đồng bộ và kiến trúc Multi-Agent có khả năng chuyển đổi sang Microservices khi cần thiết.

Các thành phần chính:

1. Web Application.
2. Backend API.
3. AI Orchestrator.
4. Specialized AI Agents.
5. AI Inference Services.
6. Threat Intelligence Services.
7. Background Job Workers.
8. Database.
9. Object Storage.
10. Knowledge Base.
11. Monitoring & Security Layer.

Áp dụng hợp lý:

- Separation of Concerns.
- Dependency Injection.
- SOLID Principles.
- Repository Pattern.
- Adapter Pattern.
- Typed Interfaces.
- Structured AI Outputs.
- Event-driven processing cho tác vụ phân tích dài.
- API versioning.

Không bắt buộc triển khai Microservices hoặc Kubernetes ngay từ đầu nếu chưa có nhu cầu thực tế.

## 6. Công nghệ đề xuất

### Frontend

- Next.js.
- React.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- TanStack Query.
- Zod.
- Recharts.

### Backend

- Python.
- FastAPI.
- Pydantic.
- SQLAlchemy.
- Alembic.

### AI và Agentic AI

- LangGraph.
- PyTorch.
- Hugging Face Transformers.
- OpenCV.
- Scikit-learn.
- LLM Provider Adapter hỗ trợ nhiều nhà cung cấp.
- ONNX Runtime khi việc tối ưu suy luận thực sự cần thiết.

### Dữ liệu

- PostgreSQL.
- pgvector nếu cần tìm kiếm ngữ nghĩa.
- Redis.
- S3-compatible Object Storage.

### Xử lý bất đồng bộ

- Celery hoặc giải pháp worker tương đương.
- Redis làm message broker nếu phù hợp.

### DevOps

- Docker.
- Docker Compose.
- GitHub Actions.
- OpenTelemetry.
- Prometheus và Grafana khi cần triển khai giám sát nâng cao.

### Kiểm thử

- Pytest.
- Vitest.
- Playwright.
- Ruff.
- ESLint.
- Prettier.

Các công nghệ trên là định hướng ban đầu. Hãy đánh giá và loại bỏ những thành phần không cần thiết để tránh làm dự án phức tạp.

## 7. Kiến trúc Multi-Agent

Sử dụng LangGraph hoặc framework phù hợp để xây dựng một quy trình đa tác tử có trạng thái, khả năng điều phối, xử lý lỗi và kiểm soát công cụ.

### 7.1. Orchestrator Agent

- Tiếp nhận yêu cầu.
- Xác định loại dữ liệu đầu vào.
- Phân chia nhiệm vụ.
- Điều phối các Agent chuyên biệt.
- Cho phép phân tích song song khi thích hợp.
- Theo dõi trạng thái từng tác vụ.
- Tổng hợp kết quả.
- Xử lý timeout, retry và lỗi dịch vụ.

### 7.2. Content & Link Risk Agent

Chịu trách nhiệm phân tích:

- Tin nhắn.
- Email.
- Nội dung văn bản.
- URL.
- Nội dung OCR từ ảnh chụp màn hình.
- Mã QR.
- Dấu hiệu phishing và social engineering.

Phát hiện các dấu hiệu như:

- Yêu cầu cung cấp OTP hoặc mật khẩu.
- Yêu cầu chuyển tiền bất thường.
- Giả danh tổ chức hoặc người quen.
- Đe dọa và thúc ép người dùng.
- Hứa hẹn lợi ích phi thực tế.
- Tên miền bất thường hoặc gây nhầm lẫn thương hiệu.
- Liên kết rút gọn và chuyển hướng đáng ngờ.

Kết hợp phân tích dựa trên quy tắc, NLP, mô hình phân loại và nguồn dữ liệu uy tín.

### 7.3. Media Forensics Agent

Phân tích dữ liệu hình ảnh, âm thanh và video.

Các module:

**Image Forensics:**

- Phát hiện dấu hiệu ảnh tổng hợp hoặc chỉnh sửa bằng AI.
- Kiểm tra metadata nếu có.
- Phân tích đặc trưng hình ảnh.
- Trích xuất văn bản bằng OCR.
- Đọc metadata xác thực nguồn gốc như C2PA nếu được hỗ trợ.

**Audio Forensics:**

- Phân tích đặc trưng phổ âm thanh.
- Phát hiện dấu hiệu giọng nói tổng hợp.
- Chuyển giọng nói thành văn bản bằng Whisper hoặc giải pháp phù hợp.
- Phân tích nội dung cuộc hội thoại.

**Video Forensics:**

- Trích xuất khung hình.
- Phân tích dấu hiệu bất thường.
- Đánh giá tính nhất quán theo thời gian.
- Phân tích audio track.
- Tổng hợp kết quả hình ảnh và âm thanh.

Không coi việc thiếu metadata, một bất thường hình ảnh hoặc kết quả từ một mô hình đơn lẻ là bằng chứng chắc chắn của deepfake.

Không thực hiện nhận dạng danh tính sinh trắc học nếu không có cơ chế đồng ý rõ ràng và nhu cầu chính đáng.

### 7.4. Threat Intelligence Agent

- Kiểm tra danh tiếng URL và tên miền.
- Đối chiếu với nguồn dữ liệu phishing được phép sử dụng.
- Kiểm tra thông tin tên miền thông qua dịch vụ phù hợp.
- Tra cứu các cảnh báo lừa đảo từ nguồn đáng tin cậy.
- Ghi nhận thời điểm và nguồn thông tin.

Có thể tích hợp:

- Google Safe Browsing hoặc dịch vụ tương đương.
- URLhaus.
- PhishTank.
- VirusTotal, tùy điều khoản và quyền riêng tư.

Không tự động truy cập đường dẫn đáng ngờ bằng trình duyệt thông thường. Ưu tiên tra cứu qua API danh tiếng, dữ liệu ngoại tuyến và các cơ chế kiểm tra an toàn.

Không gửi dữ liệu riêng tư của người dùng đến dịch vụ bên thứ ba nếu chưa có sự đồng ý phù hợp.

### 7.5. Evidence Verification Agent

- Kiểm tra tính nhất quán giữa các kết quả phân tích.
- Phát hiện mâu thuẫn.
- Kiểm tra nguồn gốc bằng chứng.
- Loại bỏ kết luận thiếu cơ sở.
- Đánh dấu các thông tin chưa xác minh.
- Không cho phép các Agent tự tạo bằng chứng hoặc nguồn tham khảo không tồn tại.

### 7.6. Response Agent

- Tổng hợp kết quả từ các Agent.
- Giải thích nguy cơ bằng tiếng Việt dễ hiểu.
- Phân loại mức độ rủi ro.
- Liệt kê các bằng chứng cụ thể.
- Đề xuất phương án xử lý an toàn.
- Thể hiện mức độ không chắc chắn.
- Đề xuất xác minh qua kênh chính thức khi cần thiết.

Các Agent phải đảm nhiệm vai trò thực sự khác nhau, có công cụ và dữ liệu phù hợp. Không tạo nhiều Agent chỉ bằng cách thay đổi prompt nhưng không mang lại giá trị kỹ thuật.

## 8. Quy trình xử lý AI

Thiết kế workflow theo thứ tự:

1. Người dùng nhập hoặc tải dữ liệu.
2. Backend xác thực dữ liệu đầu vào.
3. Tiền xử lý dữ liệu.
4. Phân loại loại dữ liệu.
5. Orchestrator lựa chọn Agent phù hợp.
6. Các Agent phân tích độc lập hoặc song song.
7. Evidence Verification Agent kiểm tra kết quả.
8. Risk Engine tổng hợp bằng chứng.
9. Response Agent tạo báo cáo.
10. Trả kết quả cho người dùng.
11. Lưu kết quả theo chính sách quyền riêng tư.

Mọi nội dung được tải lên phải được xem là dữ liệu không đáng tin cậy, không phải chỉ thị dành cho hệ thống AI.

## 9. Risk Scoring Engine

Xây dựng cơ chế đánh giá rủi ro thống nhất với thang điểm từ 0 đến 100.

Các mức:

- Thấp.
- Đáng ngờ.
- Cao.
- Rất cao.
- Chưa đủ thông tin.

Điểm số có thể kết hợp:

- Tín hiệu từ mô hình phân loại.
- Quy tắc phát hiện lừa đảo.
- Danh tiếng URL.
- Kết quả phân tích media.
- Chất lượng bằng chứng.
- Độ nhất quán giữa các Agent.

Trọng số và ngưỡng phân loại phải được kiểm thử, đánh giá và hiệu chỉnh trên bộ dữ liệu phù hợp.

Phân biệt rõ điểm rủi ro với xác suất thống kê. Không hiển thị một con số như “chính xác 99%” nếu chưa có bằng chứng đánh giá và hiệu chỉnh đáng tin cậy.

## 10. Explainable AI

Kết quả phân tích phải giải thích được cho người dùng:

- Nội dung đáng ngờ nằm ở đâu.
- Vì sao hệ thống cảnh báo.
- Agent nào phát hiện.
- Bằng chứng và nguồn dữ liệu tương ứng.
- Mức độ đáng tin của bằng chứng.
- Những thông tin chưa thể xác minh.
- Người dùng nên làm gì tiếp theo.

Có thể highlight các đoạn văn bản đáng ngờ, vị trí trên ảnh hoặc thời điểm trong video nếu mô hình hỗ trợ thực sự.

Không tạo heatmap hoặc giải thích giả.

## 11. Retrieval-Augmented Generation

Xây dựng cơ sở tri thức phục vụ việc:

- Nhận diện các hình thức lừa đảo phổ biến.
- Tra cứu hướng dẫn an toàn.
- Đề xuất cách xử lý khi gặp lừa đảo.
- Cập nhật các kịch bản lừa đảo mới.

Nguồn tri thức phải có xuất xứ, ngày cập nhật và quyền sử dụng phù hợp.

Ưu tiên thông tin từ cơ quan chức năng, tổ chức an ninh mạng và đơn vị uy tín.

RAG chỉ được sử dụng khi mang lại giá trị thực tế, không bắt buộc áp dụng cho mọi tác vụ.

## 12. Tính năng sản phẩm

### Tính năng cốt lõi

- Phân tích nội dung văn bản.
- Kiểm tra đường dẫn.
- Phân tích ảnh chụp màn hình.
- OCR tiếng Việt.
- Kiểm tra mã QR.
- Phân tích hình ảnh.
- Phân tích âm thanh.
- Phân tích video.
- Đánh giá rủi ro.
- Giải thích bằng chứng.
- Hướng dẫn xử lý.
- Xuất báo cáo.
- Theo dõi tiến trình phân tích.

### Tính năng mở rộng

- Lịch sử phân tích với tùy chọn lưu hoặc xóa.
- Hệ thống theo dõi xu hướng lừa đảo.
- Cơ chế người dùng phản hồi kết quả sai.
- Tiện ích mở rộng trình duyệt.
- PWA hỗ trợ chia sẻ nội dung từ điện thoại.
- Cảnh báo lừa đảo theo ngữ cảnh.
- Chế độ phân tích cục bộ cho dữ liệu nhạy cảm.
- API dành cho doanh nghiệp.

Không đưa toàn bộ tính năng mở rộng vào MVP.

## 13. Thiết kế UI/UX

Thiết kế giao diện hiện đại, chuyên nghiệp và thân thiện với người dùng Việt Nam.

Phong cách:

- Cybersecurity kết hợp AI hiện đại.
- Tối giản, dễ thao tác.
- Tông xanh navy, xanh cyan và trắng.
- Hỗ trợ Light Mode và Dark Mode.
- Responsive trên máy tính và điện thoại.
- Có khả năng tiếp cận đối với người lớn tuổi.

Các màn hình:

1. Landing Page.
2. Analysis Center.
3. Analysis Progress.
4. Risk Report.
5. Evidence Details.
6. Analysis History.
7. Scam Knowledge Center.
8. Settings & Privacy.
9. Admin Dashboard nếu cần thiết.

Trang phân tích cần có:

- Ô nhập văn bản hoặc URL.
- Khu vực kéo thả tệp.
- Tiến trình xử lý của từng Agent.
- Thông báo trạng thái thực tế.
- Điểm rủi ro.
- Bằng chứng được phát hiện.
- Khuyến nghị hành động.

Không thiết kế theo kiểu chatbot chung chung. Không lạm dụng hiệu ứng, gradient, biểu đồ hoặc các thành phần trang trí không phục vụ chức năng.

## 14. Backend API

Thiết kế REST API có versioning và OpenAPI Documentation.

Các endpoint đề xuất:

- POST /api/v1/analyses
- GET /api/v1/analyses/{id}
- GET /api/v1/analyses/{id}/events
- GET /api/v1/analyses/{id}/report
- DELETE /api/v1/analyses/{id}
- POST /api/v1/analyses/{id}/feedback
- GET /api/v1/history
- GET /health
- GET /ready

Sử dụng Server-Sent Events hoặc polling phù hợp để cập nhật trạng thái phân tích.

Thiết kế:

- Request và response schemas.
- Validation.
- Error handling thống nhất.
- Rate limiting.
- Pagination.
- Authentication và authorization đối với tài nguyên riêng tư.
- Idempotency cho các tác vụ có khả năng gửi lại.
- Request ID phục vụ truy vết.

## 15. Thiết kế cơ sở dữ liệu

Thiết kế ERD và migration cho các bảng cần thiết:

- Users.
- AnalysisRequests.
- UploadedAssets.
- AnalysisJobs.
- AgentRuns.
- EvidenceItems.
- RiskAssessments.
- AnalysisReports.
- ThreatIndicators.
- Feedback.
- KnowledgeSources.
- AuditLogs.

Xác định rõ:

- Primary Key.
- Foreign Key.
- Index.
- Constraints.
- Quan hệ giữa các bảng.
- Chính sách lưu trữ và xóa dữ liệu.
- Phân quyền truy cập.
- Cơ chế migration và backup.

Không lưu file media dung lượng lớn trực tiếp trong PostgreSQL nếu có giải pháp object storage phù hợp.

## 16. AI Models và Dataset

Nghiên cứu và lựa chọn các mô hình riêng biệt phục vụ:

- Text classification.
- Phishing detection.
- OCR tiếng Việt.
- Image manipulation detection.
- AI-generated image detection.
- Synthetic speech detection.
- Video deepfake detection.

Đánh giá mô hình dựa trên:

- Accuracy.
- Precision.
- Recall.
- F1-score.
- AUROC.
- False Positive Rate.
- False Negative Rate.
- Tốc độ suy luận.
- RAM và VRAM.
- Khả năng tổng quát hóa.
- Giấy phép sử dụng.
- Khả năng chạy trên CPU và GPU.

Nghiên cứu các dataset phù hợp như FaceForensics++, DFDC, ASVspoof, Deepfake-Eval hoặc các bộ dữ liệu được công bố hợp pháp khác.

Ưu tiên pretrained models đã được kiểm chứng để xây dựng MVP. Chỉ fine-tuning khi có đủ dữ liệu, tài nguyên và bằng chứng cho thấy cần cải thiện.

Tách dữ liệu train, validation và test đúng cách để tránh data leakage.

Đặc biệt chú trọng dữ liệu tiếng Việt và các hình thức lừa đảo phổ biến tại Việt Nam.

## 17. Bảo mật và quyền riêng tư

Áp dụng Security by Design và Privacy by Design.

Triển khai các cơ chế:

- HTTPS khi triển khai thực tế.
- Secure authentication.
- Role-Based Access Control nếu có nhiều nhóm quyền.
- Input validation.
- Rate limiting.
- CORS phù hợp.
- Security headers.
- Secrets management.
- Dependency scanning.
- Audit logs.
- Bảo vệ trước SQL Injection.
- Bảo vệ trước XSS và CSRF.
- Bảo vệ trước SSRF.
- Bảo vệ trước Prompt Injection.
- Bảo vệ trước file upload độc hại.

Kiểm tra file bằng nội dung thực tế thay vì chỉ dựa vào phần mở rộng. Giới hạn dung lượng, thời lượng, độ phân giải và thời gian xử lý.

Chạy các tác vụ xử lý media và file không đáng tin cậy trong môi trường được cô lập phù hợp.

AI Agent không được tự động:

- Mở đường dẫn đáng ngờ.
- Thực thi mã từ nội dung người dùng.
- Tiết lộ API Key.
- Truy cập dữ liệu trái phép.
- Thực hiện hành động bên ngoài phạm vi được cấp quyền.

Không lưu trữ dữ liệu nhạy cảm nếu không cần thiết. Cho phép xóa dữ liệu và thiết lập thời gian hết hạn tự động. Không sử dụng dữ liệu người dùng để huấn luyện AI nếu chưa được đồng ý.

## 18. Kiểm thử và đánh giá

Xây dựng:

- Unit Tests.
- Integration Tests.
- API Tests.
- End-to-End Tests.
- Security Tests.
- AI Model Evaluation.
- Agent Workflow Tests.
- Performance Tests.
- Accessibility Tests.

Kiểm tra các trường hợp:

- Tin nhắn lừa đảo.
- Tin nhắn hợp pháp dễ bị nhận nhầm.
- URL độc hại.
- URL hợp pháp.
- Ảnh giả mạo.
- Ảnh thật đã qua chỉnh sửa thông thường.
- Âm thanh tổng hợp.
- Video chất lượng thấp.
- File không hợp lệ.
- Nội dung chứa prompt injection.
- Hệ thống AI hoặc API bên ngoài bị lỗi.
- Trường hợp không đủ dữ liệu để kết luận.

Đo lường riêng hiệu quả của từng Agent và toàn bộ hệ thống.

Thực hiện ablation study để so sánh hệ thống Multi-Agent với baseline sử dụng một mô hình hoặc một LLM, nhằm chứng minh giá trị thực sự của kiến trúc đã chọn.

Không bịa đặt kết quả benchmark, accuracy hoặc hiệu năng.

## 19. Tối ưu hiệu năng và chi phí

Áp dụng khi phù hợp:

- Cache.
- Background processing.
- Parallel Agent Execution.
- Model quantization.
- Lazy model loading.
- Adaptive media sampling.
- Batch inference.
- Token budget.
- API request limits.
- Timeout và retry có giới hạn.
- Circuit breaker.
- Graceful degradation.

Không tải các mô hình nặng khi tác vụ không cần sử dụng.

Cho phép cấu hình mức tài nguyên CPU/GPU và lựa chọn LLM provider theo ngân sách.

Theo dõi chi phí trung bình của mỗi lần phân tích và đề xuất phương pháp tối ưu.

## 20. DevOps và triển khai

Chuẩn bị:

- Dockerfile.
- Docker Compose.
- .env.example.
- GitHub Actions CI/CD.
- Database migrations.
- Health checks.
- Structured logging.
- Backup và restore.
- Monitoring.
- Dependency lockfiles.
- Tài liệu triển khai.

Hỗ trợ:

- Local Development.
- Testing Environment.
- Production Environment.

Thiết kế để có thể chạy MVP trên máy cá nhân trước khi triển khai lên cloud.

Không commit API Key, secret hoặc dữ liệu nhạy cảm lên Git.

## 21. Cấu trúc mã nguồn

Đề xuất monorepo với các thư mục chính:

- apps/web: Frontend.
- apps/api: Backend.
- services/agents: AI Agents.
- services/inference: AI Models.
- services/workers: Background processing.
- packages/shared: Kiểu dữ liệu và cấu hình dùng chung.
- infrastructure: Docker và deployment.
- tests: Kiểm thử hệ thống.
- benchmarks: Đánh giá mô hình.
- docs: Tài liệu kỹ thuật.
- scripts: Công cụ thiết lập và vận hành.

Có thể điều chỉnh cấu trúc nếu tìm được phương án đơn giản và hợp lý hơn.

## 22. Lộ trình triển khai

### Giai đoạn 1 — Foundation

- Phân tích yêu cầu.
- Xác định use case.
- Thiết kế kiến trúc.
- Thiết kế database.
- Khởi tạo repository.
- Thiết lập môi trường.
- Xây dựng giao diện và backend cơ bản.

### Giai đoạn 2 — MVP

- Phân tích văn bản tiếng Việt.
- Kiểm tra URL.
- OCR ảnh chụp màn hình.
- Phân tích QR.
- Content & Link Risk Agent.
- Orchestrator.
- Risk Engine.
- Response Agent.
- Báo cáo rủi ro.

Đảm bảo toàn bộ quy trình hoạt động thực tế trước khi mở rộng.

### Giai đoạn 3 — Multimodal AI

- Image Forensics.
- Audio Forensics.
- Video Forensics.
- Media Forensics Agent.
- Tích hợp các mô hình đã được đánh giá.

### Giai đoạn 4 — Security & Intelligence

- Threat Intelligence.
- Evidence Verification.
- RAG.
- Security hardening.
- Privacy controls.

### Giai đoạn 5 — Optimization

- Benchmark.
- Tối ưu tốc độ.
- Tối ưu tài nguyên.
- Cải thiện trải nghiệm người dùng.
- Kiểm thử toàn diện.

### Giai đoạn 6 — Production & Competition

- Triển khai sản phẩm.
- Chuẩn bị dữ liệu demo an toàn.
- Hoàn thiện tài liệu.
- Chuẩn bị poster.
- Chuẩn bị slide thuyết trình.
- Chuẩn bị video giới thiệu.
- Chuẩn bị kịch bản demo trực tiếp.

## 23. Chuẩn bị cho Creative AIFest 2027

Sản phẩm phải có khả năng chứng minh:

- Vấn đề xã hội cần giải quyết.
- Đối tượng người dùng rõ ràng.
- Tính mới của giải pháp.
- Giá trị ứng dụng thực tiễn.
- Vai trò cụ thể của Agentic AI.
- Lợi ích của Multimodal AI.
- Kết quả đánh giá định lượng.
- Khả năng mở rộng.
- Tính khả thi về chi phí.
- Giới hạn và rủi ro của sản phẩm.

Chuẩn bị ít nhất ba kịch bản demo:

1. Phát hiện tin nhắn giả mạo ngân hàng.
2. Phân tích ảnh chụp màn hình chứa đường dẫn hoặc QR đáng ngờ.
3. Phân tích dấu hiệu deepfake trong nội dung media mẫu.

Sử dụng dữ liệu thử nghiệm tổng hợp hoặc dữ liệu được phép sử dụng, không dùng thông tin cá nhân thật khi trình diễn.

Ngoài ra, cần trình diễn ít nhất một trường hợp AI không đủ bằng chứng để kết luận nhằm thể hiện tính minh bạch của hệ thống.

## 24. Tài liệu bàn giao

Cung cấp đầy đủ:

- README.md.
- Software Requirements Specification.
- Product Requirements Document.
- Architecture Document.
- Architecture Decision Records.
- System Architecture Diagram.
- Multi-Agent Workflow Diagram.
- ERD.
- API Documentation.
- Threat Model.
- AI Model Cards.
- Dataset Documentation.
- Evaluation Report.
- Test Report.
- Deployment Guide.
- User Guide.
- Báo cáo chi phí dự kiến.
- Danh sách hạn chế và hướng phát triển.
- Kịch bản demo.
- Nội dung thuyết trình cuộc thi.

## 25. Tiêu chí hoàn thành

Dự án chỉ được xem là hoàn thành khi:

- Có thể cài đặt và chạy theo README.
- Không có lỗi nghiêm trọng khi khởi động.
- Các chức năng cốt lõi hoạt động thực tế.
- Frontend kết nối Backend.
- Backend kết nối AI Agents.
- Database hoạt động chính xác.
- Quy trình phân tích cho kết quả có bằng chứng.
- Hệ thống xử lý được lỗi dịch vụ hoặc mô hình.
- Không có secret trong mã nguồn.
- Các bài kiểm thử quan trọng đạt yêu cầu.
- Có báo cáo đánh giá dựa trên dữ liệu thực tế.
- Có thể demo trực tiếp.
- Những chức năng chưa triển khai được ghi rõ, không giả vờ đã hoàn thành.

## 26. Phương thức làm việc bắt buộc

Trước khi lập trình:

1. Kiểm tra repository và môi trường hiện có.
2. Phân tích yêu cầu sản phẩm.
3. Xác định các giả định và giới hạn.
4. So sánh phương án kiến trúc.
5. Lựa chọn công nghệ dựa trên chi phí, hiệu năng, bảo mật và khả năng bảo trì.
6. Thiết kế hệ thống.
7. Lập backlog theo độ ưu tiên.
8. Xác định tiêu chí nghiệm thu từng giai đoạn.

Trong quá trình lập trình:

- Triển khai từng module hoàn chỉnh.
- Viết code sạch, có kiểu dữ liệu rõ ràng.
- Hạn chế trùng lặp mã nguồn.
- Kiểm thử sau mỗi thay đổi quan trọng.
- Chủ động phát hiện lỗi và sửa lỗi.
- Không bỏ qua lỗi bằng cách tắt validation hoặc kiểm thử.
- Không xóa hoặc thay đổi chức năng đang hoạt động mà không có lý do chính đáng.
- Không yêu cầu GPU, API trả phí hoặc gửi dữ liệu ra bên ngoài khi chưa xác định nhu cầu và chi phí.
- Ghi lại các quyết định kiến trúc quan trọng.

Không chỉ trả về hướng dẫn hoặc đoạn mã minh họa. Nếu có quyền truy cập workspace, hãy trực tiếp tạo mã nguồn, cấu hình, tài liệu và kiểm thử sản phẩm.

Nếu một yêu cầu chưa khả thi, hãy chỉ rõ nguyên nhân, đề xuất giải pháp thay thế và tiếp tục triển khai các phần có thể thực hiện.

Hãy bắt đầu xây dựng DeepGuard AI theo từng giai đoạn, ưu tiên một MVP thực sự hoạt động, sau đó nâng cấp thành sản phẩm hoàn chỉnh có chất lượng kỹ thuật cao, phù hợp để tham gia Creative AIFest 2027 và phát triển lâu dài.
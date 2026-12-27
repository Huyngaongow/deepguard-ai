import { probe } from "./status";
export const dynamic = "force-dynamic";

export default async function Home() {
  const [live, ready] = await Promise.all([probe("/health"), probe("/ready")]);
  return (
    <main>
      <header>
        <svg
          width="34"
          height="40"
          viewBox="0 0 34 40"
          fill="none"
          stroke="currentColor"
          strokeWidth="3"
          aria-hidden="true"
        >
          <path d="M17 2 32 8v10q0 12-15 20Q2 30 2 18V8Z" />
          <path d="m9 19 6 6 10-12" />
        </svg>
        DeepGuard AI <small>AI Tin Ai</small>
      </header>
      <section>
        <div>
          <strong>AN TOÀN TRỰC TUYẾN</strong>
          <h1>
            Kiểm chứng
            <br />
            trước khi tin<span>.</span>
          </h1>
          <p>
            DeepGuard AI đang được phát triển để giúp bạn nhận biết tin nhắn lừa
            đảo, liên kết đáng ngờ và nội dung giả mạo.
          </p>
          <a href="#safety">Xem cách tự kiểm tra ↓</a>
        </div>
        <article aria-labelledby="status">
          <strong>FOUNDATION · 01</strong>
          <h2 id="status">Trạng thái hệ thống</h2>
          <dl>
            <div>
              <dt>Máy chủ API</dt>
              <dd className={live ? "ok" : ""}>
                {live ? "Đã kết nối" : "Mất kết nối"}
              </dd>
            </div>
            <div>
              <dt>Cơ sở dữ liệu</dt>
              <dd className={ready ? "ok" : ""}>
                {ready ? "Sẵn sàng" : live ? "Chưa sẵn sàng" : "Chưa xác định"}
              </dd>
            </div>
          </dl>
          <form action="/" method="get">
            <button>Kiểm tra lại kết nối</button>
          </form>
          <p>
            Chức năng phân tích chưa mở. Trang này chưa nhận tin nhắn hay tệp
            của bạn.
          </p>
        </article>
      </section>
      <aside id="safety">
        <h2>Khi nhận được yêu cầu chuyển tiền</h2>
        <ol>
          <li>Dừng lại nếu người gửi thúc ép bạn hành động ngay.</li>
          <li>Gọi lại bằng số bạn đã lưu hoặc số trên ứng dụng chính thức.</li>
          <li>
            Giữ kín mật khẩu và mã OTP, kể cả khi người hỏi tự xưng là nhân viên
            ngân hàng.
          </li>
        </ol>
      </aside>
    </main>
  );
}

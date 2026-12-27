import { probe } from "./status";
import Center, { Theme } from "./center";
import { Icon, Shield } from "./icons";
export const dynamic = "force-dynamic";

export default async function Home() {
  const [live, ready] = await Promise.all([probe("/health"), probe("/ready")]);
  return (
    <>
      <header>
        <div className="wrap row">
          <div className="brand">
            <Icon name="shield" />
            DeepGuard <span>AI</span>
          </div>
          <a href="#safety">Hướng dẫn an toàn</a>
          <Theme />
        </div>
      </header>
      <main>
        <div className="hero">
          <div className="wrap row">
            <div>
              <h1>
                Kiểm chứng
                <br />
                <span>trước khi tin.</span>
              </h1>
              <p>
                Nhận biết dấu hiệu lừa đảo trong tin nhắn, liên kết và ảnh chụp. Xem bằng
                chứng và cách xử lý tiếp theo.
              </p>
            </div>
            <Shield />
          </div>
        </div>
        <div className="wrap">
          <Center />
          <aside id="safety">
            <h2>Khi có người yêu cầu chuyển tiền</h2>
            <ol>
              {[
                "Dừng lại nếu người gửi thúc ép bạn hành động ngay.",
                "Gọi lại bằng số đã lưu hoặc số trên ứng dụng chính thức.",
                "Giữ kín mật khẩu và mã OTP, kể cả khi người hỏi tự xưng là nhân viên ngân hàng.",
              ].map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ol>
          </aside>
        </div>
      </main>
      <footer className="wrap row">
        <strong>DeepGuard AI · AI Tin Ai</strong>
        <span>API · {live ? "Đã kết nối" : "Mất kết nối"}</span>
        <span>
          Cơ sở dữ liệu ·{" "}
          {ready ? "Sẵn sàng" : live ? "Chưa sẵn sàng" : "Chưa xác định"}
        </span>
      </footer>
    </>
  );
}

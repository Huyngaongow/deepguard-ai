import "./styles.css";
export const metadata = {
  title: "DeepGuard AI · Kiểm chứng trước khi tin",
  description:
    "Kiểm tra dấu hiệu lừa đảo trong tin nhắn và liên kết cùng DeepGuard AI.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}

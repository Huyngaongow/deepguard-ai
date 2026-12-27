import "./styles.css";
export const metadata = {
  title: "DeepGuard AI · Kiểm chứng trước khi tin",
  description: "Trạng thái hệ thống DeepGuard AI của đội AI Tin Ai.",
};
export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}

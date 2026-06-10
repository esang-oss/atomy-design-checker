import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "애터미 디자인 채점기",
  description: "애터미 패키지 디자인 가이드 준수도 자동 채점 서비스",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body>{children}</body>
    </html>
  );
}

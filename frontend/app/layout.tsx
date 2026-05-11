import "./globals.css";
import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "WorkGraph AI OS Enterprise",
  description: "Privacy-safe enterprise execution intelligence"
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}

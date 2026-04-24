import type { Metadata } from "next";
import { AntdRegistry } from "@ant-design/nextjs-registry";
import AppLayout from "@/components/AppLayout";
import "./globals.css";

export const metadata: Metadata = {
  title: "PID Agent - AI 工作流系统",
  description: "基于 GenericAgent 的多智能体工作流系统",
  icons: {
    icon: "/logo.png",
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="zh-CN">
      <body>
        <AntdRegistry>
          <AppLayout>{children}</AppLayout>
        </AntdRegistry>
      </body>
    </html>
  );
}

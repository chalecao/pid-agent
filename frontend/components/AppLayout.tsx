"use client";

import React, { useState } from "react";
import { Layout, Menu, theme, Typography } from "antd";
import {
  DashboardOutlined,
  UnorderedListOutlined,
  CodeOutlined,
  RobotOutlined,
  ToolOutlined,
  SettingOutlined,
} from "@ant-design/icons";
import { usePathname } from "next/navigation";
import Link from "next/link";

const { Header, Sider, Content } = Layout;
const { Title } = Typography;

const menuItems = [
  {
    key: "/dashboard",
    icon: <DashboardOutlined />,
    label: <Link href="/dashboard">执行看板</Link>,
  },
  {
    key: "/tasks",
    icon: <UnorderedListOutlined />,
    label: <Link href="/tasks">任务管理</Link>,
  },
  {
    key: "/sandboxes",
    icon: <CodeOutlined />,
    label: <Link href="/sandboxes">沙箱管理</Link>,
  },
  {
    key: "/main-agents",
    icon: <RobotOutlined />,
    label: <Link href="/main-agents">主流程 Agent</Link>,
  },
  {
    key: "/skills",
    icon: <ToolOutlined />,
    label: <Link href="/skills">Skill 管理</Link>,
  },
  {
    key: "/settings",
    icon: <SettingOutlined />,
    label: <Link href="/settings">设置</Link>,
  },
];

interface AppLayoutProps {
  children: React.ReactNode;
}

export default function AppLayout({ children }: AppLayoutProps) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const {
    token: { colorBgContainer, borderRadiusLG },
  } = theme.useToken();

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        style={{
          overflow: "auto",
          height: "100vh",
          position: "fixed",
          left: 0,
          top: 0,
          bottom: 0,
        }}
      >
        <div
          style={{
            height: 64,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: collapsed ? 0 : 8,
            padding: "0 12px",
          }}
        >
          <img
            src="/logo.png"
            alt="PID Agent"
            style={{ width: 32, height: 32, borderRadius: 6, objectFit: "contain", filter: "invert(1)" }}
          />
          {!collapsed && (
            <Title
              level={4}
              style={{ color: "white", margin: 0, whiteSpace: "nowrap" }}
            >
              PID Agent
            </Title>
          )}
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[pathname || "/dashboard"]}
          items={menuItems}
        />
      </Sider>
      <Layout style={{ marginLeft: collapsed ? 80 : 200 }}>
        <Content
          style={{
            margin: 0,
            padding: 24,
            background: colorBgContainer,
            borderRadius: borderRadiusLG,
          }}
        >
          {children}
        </Content>
      </Layout>
    </Layout>
  );
}

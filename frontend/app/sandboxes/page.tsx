"use client";

import React, { useState, useEffect } from "react";
import {
  Table,
  Button,
  Modal,
  Form,
  Input,
  message,
  Popconfirm,
  Typography,
} from "antd";
import { PlusOutlined, DeleteOutlined, EditOutlined } from "@ant-design/icons";
import apiClient from "@/lib/api";
import { Sandbox, SandboxCreate } from "@/lib/types";

const { Title } = Typography;

export default function SandboxesPage() {
  const [sandboxes, setSandboxes] = useState<Sandbox[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingSandbox, setEditingSandbox] = useState<Sandbox | null>(null);
  const [form] = Form.useForm();

  // 获取沙箱配置列表
  const fetchSandboxes = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/sandboxes");
      setSandboxes(res.data);
    } catch (error) {
      message.error("获取沙箱配置失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSandboxes();
  }, []);

  // 创建或更新沙箱配置
  const handleSave = async (values: SandboxCreate) => {
    try {
      if (editingSandbox) {
        await apiClient.put(`/sandboxes/${editingSandbox.id}`, values);
        message.success("更新成功");
      } else {
        await apiClient.post("/sandboxes", values);
        message.success("创建成功");
      }
      setModalVisible(false);
      form.resetFields();
      fetchSandboxes();
    } catch (error) {
      message.error("保存失败");
    }
  };

  // 删除沙箱配置
  const handleDelete = async (id: number) => {
    try {
      await apiClient.delete(`/sandboxes/${id}`);
      message.success("删除成功");
      fetchSandboxes();
    } catch (error) {
      message.error("删除失败");
    }
  };

  const columns = [
    {
      title: "名称",
      dataIndex: "name",
      key: "name",
    },
    {
      title: "Git 目录路径",
      dataIndex: "git_path",
      key: "git_path",
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: Sandbox) => (
        <span>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => {
              setEditingSandbox(record);
              form.setFieldsValue(record);
              setModalVisible(true);
            }}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定删除?"
            onConfirm={() => handleDelete(record.id)}
          >
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </span>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>
          沙箱管理（本地 Git 目录配置）
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditingSandbox(null);
            form.resetFields();
            setModalVisible(true);
          }}
        >
          新增沙箱配置
        </Button>
      </div>

      <Table
        dataSource={sandboxes}
        columns={columns}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title={editingSandbox ? "编辑沙箱配置" : "新增沙箱配置"}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} onFinish={handleSave} layout="vertical">
          <Form.Item
            name="name"
            label="名称"
            rules={[{ required: true, message: "请输入名称" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="git_path"
            label="本地 Git 仓库目录路径"
            rules={[{ required: true, message: "请输入 Git 目录路径" }]}
          >
            <Input placeholder="/path/to/your/git/repo" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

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
import { PlusOutlined, DeleteOutlined } from "@ant-design/icons";
import apiClient from "@/lib/api";
import { Skill, SkillCreate } from "@/lib/types";

const { Title } = Typography;

export default function SkillsPage() {
  const [skills, setSkills] = useState<Skill[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [form] = Form.useForm();

  // 获取 Skill 列表
  const fetchSkills = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/skills");
      setSkills(res.data);
    } catch (error) {
      message.error("获取 Skill 列表失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSkills();
  }, []);

  // 安装 Skill
  const handleInstall = async (values: SkillCreate) => {
    try {
      await apiClient.post("/skills", values);
      message.success("安装成功");
      setModalVisible(false);
      form.resetFields();
      fetchSkills();
    } catch (error: any) {
      if (error.response?.status === 400) {
        message.error("Skill 已存在");
      } else {
        message.error("安装失败");
      }
    }
  };

  // 卸载 Skill
  const handleUninstall = async (id: number) => {
    try {
      await apiClient.delete(`/skills/${id}`);
      message.success("卸载成功");
      fetchSkills();
    } catch (error) {
      message.error("卸载失败");
    }
  };

  const columns = [
    {
      title: "名称",
      dataIndex: "name",
      key: "name",
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
    },
    {
      title: "路径",
      dataIndex: "path",
      key: "path",
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: Skill) => (
        <Popconfirm
          title="确定卸载?"
          onConfirm={() => handleUninstall(record.id)}
        >
          <Button type="link" danger icon={<DeleteOutlined />}>
            卸载
          </Button>
        </Popconfirm>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>
          Skill 管理
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            form.resetFields();
            setModalVisible(true);
          }}
        >
          安装 Skill
        </Button>
      </div>

      <Table
        dataSource={skills}
        columns={columns}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title="安装 Skill"
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} onFinish={handleInstall} layout="vertical">
          <Form.Item
            name="name"
            label="名称"
            rules={[{ required: true, message: "请输入名称" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input />
          </Form.Item>
          <Form.Item
            name="path"
            label="路径"
            rules={[{ required: true, message: "请输入路径" }]}
          >
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

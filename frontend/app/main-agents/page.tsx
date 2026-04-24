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
import { MainAgent, MainAgentCreate } from "@/lib/types";

const { Title } = Typography;
const { TextArea } = Input;

export default function MainAgentsPage() {
  const [agents, setAgents] = useState<MainAgent[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingAgent, setEditingAgent] = useState<MainAgent | null>(null);
  const [form] = Form.useForm();

  // 获取主流程 Agent 列表
  const fetchAgents = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/main-agents");
      setAgents(res.data);
    } catch (error) {
      message.error("获取主流程 Agent 列表失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAgents();
  }, []);

  // 创建或更新主流程 Agent
  const handleSave = async (values: MainAgentCreate) => {
    try {
      if (editingAgent) {
        await apiClient.put(`/main-agents/${editingAgent.id}`, values);
        message.success("更新成功");
      } else {
        await apiClient.post("/main-agents", values);
        message.success("创建成功");
      }
      setModalVisible(false);
      form.resetFields();
      fetchAgents();
    } catch (error) {
      message.error("保存失败");
    }
  };

  // 删除主流程 Agent
  const handleDelete = async (id: number) => {
    try {
      await apiClient.delete(`/main-agents/${id}`);
      message.success("删除成功");
      fetchAgents();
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
      title: "Prompt 预览",
      dataIndex: "prompt",
      key: "prompt",
      ellipsis: true,
      width: 400,
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: MainAgent) => (
        <span>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => {
              setEditingAgent(record);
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
          主流程 Agent 管理
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditingAgent(null);
            form.resetFields();
            setModalVisible(true);
          }}
        >
          新建主流程
        </Button>
      </div>

      <Table
        dataSource={agents}
        columns={columns}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title={editingAgent ? "编辑主流程 Agent" : "新建主流程 Agent"}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
        width={800}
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
            name="prompt"
            label="执行流程 Prompt"
            rules={[{ required: true, message: "请输入 Prompt" }]}
          >
            <TextArea rows={10} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

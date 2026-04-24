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
import { Model, ModelCreate } from "@/lib/types";

const { Title } = Typography;

export default function SettingsPage() {
  const [models, setModels] = useState<Model[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingModel, setEditingModel] = useState<Model | null>(null);
  const [form] = Form.useForm();

  // 获取模型列表
  const fetchModels = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/models");
      setModels(res.data);
    } catch (error) {
      message.error("获取模型列表失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  // 创建或更新模型
  const handleSave = async (values: ModelCreate) => {
    try {
      if (editingModel) {
        await apiClient.put(`/models/${editingModel.id}`, values);
        message.success("更新成功");
      } else {
        await apiClient.post("/models", values);
        message.success("创建成功");
      }
      setModalVisible(false);
      form.resetFields();
      fetchModels();
    } catch (error) {
      message.error("保存失败");
    }
  };

  // 删除模型
  const handleDelete = async (id: number) => {
    try {
      await apiClient.delete(`/models/${id}`);
      message.success("删除成功");
      fetchModels();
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
      title: "Base URL",
      dataIndex: "base_url",
      key: "base_url",
    },
    {
      title: "模型名称",
      dataIndex: "model_name",
      key: "model_name",
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: Model) => (
        <span>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => {
              setEditingModel(record);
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
          模型配置
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditingModel(null);
            form.resetFields();
            setModalVisible(true);
          }}
        >
          新增模型
        </Button>
      </div>

      <Table
        dataSource={models}
        columns={columns}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title={editingModel ? "编辑模型" : "新增模型"}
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
            name="base_url"
            label="Base URL"
            rules={[{ required: true, message: "请输入 Base URL" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item
            name="model_name"
            label="模型名称"
            rules={[{ required: true, message: "请输入模型名称" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item name="api_key" label="API Key">
            <Input.Password />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

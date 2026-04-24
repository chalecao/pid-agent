"use client";

import React, { useState, useEffect } from "react";
import {
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  message,
  Popconfirm,
  Typography,
  Tag,
} from "antd";
import { PlusOutlined, DeleteOutlined, EditOutlined } from "@ant-design/icons";
import apiClient from "@/lib/api";
import { Task, TaskCreate, TaskStatus } from "@/lib/types";

const { Title } = Typography;

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [form] = Form.useForm();

  // 获取任务列表
  const fetchTasks = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/tasks");
      setTasks(res.data);
    } catch (error) {
      message.error("获取任务列表失败");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTasks();
  }, []);

  // 创建或更新任务
  const handleSave = async (values: TaskCreate) => {
    try {
      if (editingTask) {
        await apiClient.put(`/tasks/${editingTask.id}`, values);
        message.success("更新成功");
      } else {
        await apiClient.post("/tasks", values);
        message.success("创建成功");
      }
      setModalVisible(false);
      form.resetFields();
      fetchTasks();
    } catch (error) {
      message.error("保存失败");
    }
  };

  // 删除任务
  const handleDelete = async (id: number) => {
    try {
      await apiClient.delete(`/tasks/${id}`);
      message.success("删除成功");
      fetchTasks();
    } catch (error) {
      message.error("删除失败");
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "ready": return "green";
      case "running": return "blue";
      case "completed": return "gray";
      case "failed": return "red";
      default: return "default";
    }
  };

  const columns = [
    {
      title: "标题",
      dataIndex: "title",
      key: "title",
    },
    {
      title: "描述",
      dataIndex: "description",
      key: "description",
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      render: (status: TaskStatus) => (
        <Tag color={getStatusColor(status)}>{status}</Tag>
      ),
    },
    {
      title: "操作",
      key: "action",
      render: (_: any, record: Task) => (
        <span>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => {
              setEditingTask(record);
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
          任务管理
        </Title>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditingTask(null);
            form.resetFields();
            setModalVisible(true);
          }}
        >
          新建任务
        </Button>
      </div>

      <Table
        dataSource={tasks}
        columns={columns}
        rowKey="id"
        loading={loading}
      />

      <Modal
        title={editingTask ? "编辑任务" : "新建任务"}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
      >
        <Form form={form} onFinish={handleSave} layout="vertical">
          <Form.Item
            name="title"
            label="标题"
            rules={[{ required: true, message: "请输入标题" }]}
          >
            <Input />
          </Form.Item>
          <Form.Item name="description" label="描述">
            <Input.TextArea />
          </Form.Item>
          <Form.Item
            name="status"
            label="状态"
            initialValue="ready"
          >
            <Select>
              <Select.Option value="ready">Ready</Select.Option>
              <Select.Option value="running">Running</Select.Option>
              <Select.Option value="completed">Completed</Select.Option>
              <Select.Option value="failed">Failed</Select.Option>
            </Select>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}

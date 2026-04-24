"use client";

import React, { useState, useEffect, useRef } from "react";
import {
  Table,
  Button,
  Tag,
  Modal,
  Form,
  Select,
  InputNumber,
  Input,
  message,
  Typography,
  Drawer,
  Empty,
  Spin,
  Space,
} from "antd";
import {
  PlusOutlined,
  PlayCircleOutlined,
  RedoOutlined,
  EyeOutlined,
  CloseCircleOutlined,
  CheckCircleOutlined,
  LoadingOutlined,
  ExclamationCircleOutlined,
  MessageOutlined,
  SendOutlined,
} from "@ant-design/icons";
import apiClient from "@/lib/api";
import { Execution, ExecutionCreate, Task, MainAgent, Model, Sandbox, ExecutionOutput, ChatMessage } from "@/lib/types";

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

// ==================== 执行日志组件 ====================
function ExecutionLogPanel({ executionId, isOpen }: { executionId: number; isOpen: boolean }) {
  const [logs, setLogs] = useState<ExecutionOutput[]>([]);
  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState<string>("");
  const logEndRef = useRef<HTMLDivElement>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  // 加载历史日志
  useEffect(() => {
    if (!isOpen || !executionId) return;

    setLoading(true);
    apiClient.get(`/executions/${executionId}/outputs`).then((res: any) => {
      setLogs(res.data || []);
      setLoading(false);
    }).catch(() => setLoading(false));

    // 获取当前状态
    apiClient.get(`/executions/${executionId}`).then((res: any) => {
      setStatus(res.data.status);
    });
  }, [executionId, isOpen]);

  // 建立 SSE 连接
  useEffect(() => {
    if (!isOpen || !executionId) return;

    const es = new EventSource(`/api/v1/executions/${executionId}/stream`);
    eventSourceRef.current = es;

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === "complete") {
          es.close();
          return;
        }
        if (data.type === "status") {
          setStatus(data.content);
          return;
        }

        // History data from backend: REPLACE logs (not append)
        // This avoids duplication since we already loaded history via REST API
        if (data.history) {
          const historyLogs: ExecutionOutput[] = Array.isArray(data.content)
            ? data.content
            : [data.content].filter(Boolean);
          setLogs(
            historyLogs.map((h: any, idx: number) => ({
              id: h.id ?? idx,
              execution_id: h.execution_id ?? executionId,
              output_type: h.output_type ?? "log",
              content: typeof h === "string" ? h : h.content,
              created_at: h.created_at ?? data.timestamp ?? new Date().toISOString(),
            }))
          );
          return;
        }

        // Real-time new log: append, but skip empty/whitespace-only content
        const trimmedContent = (data.content || "").trim();
        if (!trimmedContent) return;

        setLogs((prev) => [
          ...prev,
          {
            id: prev.length + 1,
            execution_id: executionId,
            output_type: data.type || "log",
            content: trimmedContent,
            created_at: new Date().toISOString(),
          },
        ]);
      } catch {}
    };

    es.onerror = () => {
      es.close();
    };

    return () => {
      es.close();
    };
  }, [executionId, isOpen]);

  // 自动滚动到底部
  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [logs]);

  const getLogIcon = (type: string) => {
    switch (type) {
      case "log":
        return <LoadingOutlined style={{ color: "#1890ff", marginRight: 8 }} />;
      case "result":
        return <CheckCircleOutlined style={{ color: "#52c41a", marginRight: 8 }} />;
      case "error":
        return <ExclamationCircleOutlined style={{ color: "#ff4d4f", marginRight: 8 }} />;
      default:
        return null;
    }
  };

  const getLogColor = (type: string) => {
    switch (type) {
      case "log": return "#1890ff";
      case "result": return "#52c41a";
      case "error": return "#ff4d4f";
      case "git_changes": return "#faad14";
      default: return "#666";
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* 状态栏 */}
      <div
        style={{
          padding: "12px 16px",
          background: status === "running" ? "#e6f7ff" : status === "completed" ? "#f6ffed" : status === "failed" ? "#fff2f0" : "#fafafa",
          borderRadius: 6,
          marginBottom: 12,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
        }}
      >
        <Space>
          {status === "running" && <Spin size="small" />}
          <Text strong>执行状态：</Text>
          <Tag
            color={
              status === "pending"
                ? "orange"
                : status === "running"
                  ? "blue"
                  : status === "completed"
                    ? "green"
                    : status === "failed"
                      ? "red"
                      : "default"
            }
          >
            {status.toUpperCase()}
          </Tag>
        </Space>
        {status === "running" && (
          <Text type="secondary" style={{ fontSize: 12 }}>正在执行中，实时输出中...</Text>
        )}
      </div>

      {/* 日志内容区 */}
      <div
        style={{
          flex: 1,
          overflowY: "auto",
          padding: "12px 16px",
          background: "#1e1e1e",
          borderRadius: 6,
          fontFamily: "'Menlo', 'Monaco', 'Courier New', monospace",
          fontSize: 13,
          lineHeight: 1.6,
          minHeight: 300,
        }}
      >
        {loading && (
          <div style={{ textAlign: "center", padding: 40 }}>
            <Spin />
          </div>
        )}

        {!loading && logs.length === 0 && (
          <Empty description="暂无执行日志" image={Empty.PRESENTED_IMAGE_SIMPLE}>
            {status === "pending" && (
              <Text type="secondary" style={{ color: "#888" }}>点击「启动执行」后，这里将显示实时日志</Text>
            )}
          </Empty>
        )}

        {!loading &&
          logs.map((log, idx) => (
            <div key={`${idx}-${log.id}`} style={{ marginBottom: 4 }}>
              <span style={{ color: "#888", marginRight: 10, fontSize: 11 }}>
                {new Date(log.created_at).toLocaleTimeString("zh-CN")}
              </span>
              {getLogIcon(log.output_type)}
              <span style={{ color: getLogColor(log.output_type), wordBreak: "break-all" }}>
                {log.content}
              </span>
            </div>
          ))}
        <div ref={logEndRef} />
      </div>
    </div>
  );
}

// ==================== 对话弹窗组件 ====================
function ChatModal({ execution, open, onClose }: {
  execution: Execution | null;
  open: boolean;
  onClose: () => void;
}) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [inputValue, setInputValue] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const eventSourceRef = useRef<EventSource | null>(null);

  // Load chat history when modal opens
  useEffect(() => {
    if (!open || !execution) return;
    setLoading(true);
    // Fetch existing outputs as initial assistant message context
    apiClient.get(`/executions/${execution.id}/outputs`).then((res: any) => {
      const outputs: ExecutionOutput[] = res.data || [];
      const initialMessages: ChatMessage[] = [];

      // Add task prompt as first user message (from MainAgent)
      if (outputs.length > 0) {
        initialMessages.push({
          role: "user",
          content: `任务已执行，可继续对话询问详情或提出新要求。`,
          created_at: new Date().toISOString(),
        });
        // Add result/output messages as assistant context
        const resultOutputs = outputs
          .filter((o) => o.output_type === "result" || o.output_type === "output")
          .map((o) => o.content)
          .join("\n");
        if (resultOutputs.trim()) {
          initialMessages.push({
            role: "assistant",
            content: resultOutputs.slice(0, 2000),
            created_at: new Date().toISOString(),
          });
        }
      }

      setMessages(initialMessages);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, [execution?.id, open]);

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  const handleSend = async () => {
    if (!inputValue.trim() || !execution || loading) return;
    const userMsg = inputValue.trim();
    setInputValue("");

    // Add user message to local state immediately
    const userChatMsg: ChatMessage = { role: "user", content: userMsg };
    setMessages((prev) => [...prev, userChatMsg]);
    setLoading(true);
    setStreamingContent("");

    try {
      // Send message via POST /chat/send (async + SSE streaming)
      await apiClient.post(`/executions/${execution.id}/chat/send`, { message: userMsg });

      // Connect SSE stream for the response
      const es = new EventSource(`/api/v1/executions/${execution.id}/chat/stream`);
      eventSourceRef.current = es;

      let fullAssistantContent = "";

      es.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);

          if (data.type === "complete") {
            es.close();
            // Save final assistant message
            if (fullAssistantContent) {
              setMessages((prev) => [
                ...prev,
                { role: "assistant", content: fullAssistantContent },
              ]);
            }
            setStreamingContent("");
            setLoading(false);
            return;
          }

          if (data.type === "error") {
            setMessages((prev) => [
              ...prev,
              { role: "assistant", content: `[错误] ${data.content}` },
            ]);
            return;
          }

          if (data.type === "output" || data.type === "log" || data.type === "result") {
            fullAssistantContent += data.content + "\n";
            setStreamingContent(fullAssistantContent);
          }
        } catch {}
      };

      es.onerror = () => {
        es.close();
        if (fullAssistantContent) {
          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: fullAssistantContent },
          ]);
        }
        setStreamingContent("");
        setLoading(false);
      };

      // Timeout fallback (30s)
      setTimeout(() => {
        if (loading) {
          es.close();
          if (fullAssistantContent) {
            setMessages((prev) => [
              ...prev,
              { role: "assistant", content: fullAssistantContent },
            ]);
          }
          setStreamingContent("");
          setLoading(false);
        }
      }, 30000);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: `[发送失败] ${err}` },
      ]);
      setLoading(false);
    }
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (eventSourceRef.current) {
        eventSourceRef.current.close();
      }
    };
  }, []);

  const renderMessage = (msg: ChatMessage, idx: number) => {
    const isUser = msg.role === "user";
    return (
      <div
        key={idx}
        style={{
          display: "flex",
          justifyContent: isUser ? "flex-end" : "flex-start",
          marginBottom: 12,
        }}
      >
        <div
          style={{
            maxWidth: "80%",
            padding: "10px 14px",
            borderRadius: isUser ? "12px 4px 12px 12px" : "4px 12px 12px 12px",
            background: isUser ? "#1677ff" : "#f0f0f0",
            color: isUser ? "#fff" : "#333",
            fontSize: 14,
            lineHeight: 1.6,
            whiteSpace: "pre-wrap",
            wordBreak: "break-word",
          }}
        >
          {!isUser && (
            <div style={{ fontSize: 11, color: "#999", marginBottom: 4 }}>Agent</div>
          )}
          {msg.content}
        </div>
      </div>
    );
  };

  return (
    <Modal
      title={
        <span>
          <MessageOutlined style={{ marginRight: 8 }} />
          对话 - #{execution?.id ?? ""} {execution ? `(状态: ${execution.status})` : ""}
        </span>
      }
      open={open}
      onCancel={onClose}
      width={720}
      footer={null}
      destroyOnClose
    >
      {/* 消息区域 */}
      <div
        style={{
          height: 480,
          overflowY: "auto",
          padding: "16px 0",
          borderBottom: "1px solid #f0f0f0",
        }}
      >
        {messages.length === 0 && !streamingContent && (
          <Empty description="暂无对话记录，发送消息开始对话" />
        )}
        {messages.map(renderMessage)}

        {/* 流式输出中的内容 */}
        {streamingContent && (
          <div style={{ display: "flex", justifyContent: "flex-start", marginBottom: 12 }}>
            <div
              style={{
                maxWidth: "80%",
                padding: "10px 14px",
                borderRadius: "4px 12px 12px 12px",
                background: "#f0f0f0",
                color: "#333",
                fontSize: 14,
                lineHeight: 1.6,
                whiteSpace: "pre-wrap",
                wordBreak: "break-word",
              }}
            >
              <div style={{ fontSize: 11, color: "#999", marginBottom: 4 }}>
                Agent{loading ? " (思考中...)" : ""}
              </div>
              {streamingContent}
              {loading && <span style={{ animation: "blink 1s infinite" }}>&#9608;</span>}
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* 输入区域 */}
      <div style={{ display: "flex", gap: 8, paddingTop: 12, alignItems: "flex-end" }}>
        <TextArea
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          placeholder="输入消息，按 Enter 发送..."
          autoSize={{ minRows: 1, maxRows: 4 }}
          disabled={loading}
          onPressEnter={(e) => {
            if (!e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          style={{ flex: 1 }}
        />
        <Button
          type="primary"
          icon={<SendOutlined />}
          onClick={handleSend}
          loading={loading}
          disabled={!inputValue.trim()}
        >
          发送
        </Button>
      </div>

      <style>{`
        @keyframes blink {
          0%, 100% { opacity: 1; }
          50% { opacity: 0; }
        }
      `}</style>
    </Modal>
  );
}

// ==================== 主页面 ====================
export default function DashboardPage() {
  const [executions, setExecutions] = useState<Execution[]>([]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [mainAgents, setMainAgents] = useState<MainAgent[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [sandboxes, setSandboxes] = useState<Sandbox[]>([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedExecution, setSelectedExecution] = useState<Execution | null>(null);
  const [chatExecution, setChatExecution] = useState<Execution | null>(null);
  const [form] = Form.useForm();
  const refreshTimer = useRef<NodeJS.Timeout | null>(null);

  // 获取执行记录
  const fetchExecutions = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get("/executions");
      setExecutions(res.data);
    } catch (error) {
      message.error("获取执行记录失败");
    } finally {
      setLoading(false);
    }
  };

  // 获取关联数据
  const fetchRelatedData = async () => {
    try {
      const [tasksRes, agentsRes, modelsRes, sandboxesRes] = await Promise.all([
        apiClient.get("/tasks"),
        apiClient.get("/main-agents"),
        apiClient.get("/models"),
        apiClient.get("/sandboxes"),
      ]);
      setTasks(tasksRes.data);
      setMainAgents(agentsRes.data);
      setModels(modelsRes.data);
      setSandboxes(sandboxesRes.data);
    } catch (error) {
      console.error("获取关联数据失败", error);
    }
  };

  useEffect(() => {
    fetchExecutions();
    fetchRelatedData();
  }, []);

  // 当有运行中的任务时自动刷新
  useEffect(() => {
    const hasRunning = executions.some((e) => e.status === "running");
    if (hasRunning) {
      refreshTimer.current = setInterval(fetchExecutions, 3000); // 每3秒刷新
    }
    return () => {
      if (refreshTimer.current) clearInterval(refreshTimer.current);
    };
  }, [executions]);

  // 创建执行（创建后自动启动）
  const handleCreateAndRun = async (values: ExecutionCreate) => {
    try {
      const res: any = await apiClient.post("/executions", values);
      message.success("创建成功，正在启动执行...");
      setModalVisible(false);
      form.resetFields();

      // 自动启动
      await apiClient.post(`/executions/${res.data.id}/run`);
      fetchExecutions();
    } catch (error) {
      message.error("操作失败");
    }
  };

  // 启动执行
  const handleRun = async (id: number) => {
    try {
      await apiClient.post(`/executions/${id}/run`);
      message.success("执行已启动");
      fetchExecutions();
    } catch (error) {
      message.error("启动失败");
    }
  };

  // 重跑执行
  const handleRerun = async (id: number) => {
    try {
      await apiClient.post(`/executions/${id}/rerun`);
      message.success("已提交重新执行");
      fetchExecutions();
    } catch (error) {
      message.error("重跑失败");
    }
  };

  // 查看详情
  const handleViewDetail = (record: Execution) => {
    setSelectedExecution(record);
    setDrawerOpen(true);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "pending": return "orange";
      case "running": return "blue";
      case "completed": return "green";
      case "failed": return "red";
      default: return "default";
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case "pending": return "待运行";
      case "running": return "运行中";
      case "completed": return "已完成";
      case "failed": return "失败";
      default: return status;
    }
  };

  const columns = [
    {
      title: "ID",
      dataIndex: "id",
      key: "id",
      width: 60,
    },
    {
      title: "任务",
      dataIndex: "task_id",
      key: "task_id",
      render: (taskId: number) => {
        const task = tasks.find((t) => t.id === taskId);
        return task ? task.title : taskId;
      },
    },
    {
      title: "主流程",
      dataIndex: "main_agent_id",
      key: "main_agent_id",
      render: (agentId: number) => {
        const agent = mainAgents.find((a) => a.id === agentId);
        return agent ? agent.name : agentId;
      },
    },
    {
      title: "模型",
      dataIndex: "model_id",
      key: "model_id",
      render: (modelId: number) => {
        const model = models.find((m) => m.id === modelId);
        return model ? model.name : modelId;
      },
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 100,
      render: (status: string) => (
        <Tag color={getStatusColor(status)} icon={
          status === "running" ? <LoadingOutlined /> :
          status === "completed" ? <CheckCircleOutlined /> :
          status === "failed" ? <CloseCircleOutlined /> : undefined
        }>
          {getStatusText(status)}
        </Tag>
      ),
    },
    {
      title: "操作",
      key: "action",
      width: 300,
      render: (_: any, record: Execution) => (
        <Space size="small">
          {(record.status === "pending" || record.status === "failed") && (
            <Button
              type="primary"
              size="small"
              icon={<PlayCircleOutlined />}
              onClick={() => handleRun(record.id)}
            >
              启动
            </Button>
          )}
          <Button
            size="small"
            icon={<EyeOutlined />}
            onClick={() => handleViewDetail(record)}
          >
            详情
          </Button>
          <Button
            size="small"
            icon={<RedoOutlined />}
            onClick={() => handleRerun(record.id)}
            disabled={record.status === "running"}
          >
            重跑
          </Button>
          <Button
            type="link"
            size="small"
            icon={<MessageOutlined />}
            onClick={() => setChatExecution(record)}
          >
            对话
          </Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      {/* 头部 */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 16,
        }}
      >
        <Title level={4} style={{ margin: 0 }}>
          执行看板
        </Title>
        <Space>
          <Button icon={<RedoOutlined />} onClick={fetchExecutions} loading={loading}>
            刷新
          </Button>
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => setModalVisible(true)}
          >
            新建执行
          </Button>
        </Space>
      </div>

      {/* 统计卡片 */}
      <div style={{ display: "flex", gap: 12, marginBottom: 16 }}>
        {[
          { label: "全部", count: executions.length, color: "#1890ff" },
          { label: "运行中", count: executions.filter(e => e.status === "running").length, color: "#1890ff" },
          { label: "已完成", count: executions.filter(e => e.status === "completed").length, color: "#52c41a" },
          { label: "失败", count: executions.filter(e => e.status === "failed").length, color: "#ff4d4f" },
          { label: "待运行", count: executions.filter(e => e.status === "pending").length, color: "#faad14" },
        ].map((stat) => (
          <div
            key={stat.label}
            style={{
              flex: 1,
              background: "#fff",
              border: `1px solid ${stat.color}`,
              borderRadius: 8,
              padding: "12px 20px",
              textAlign: "center",
            }}
          >
            <div style={{ fontSize: 24, fontWeight: "bold", color: stat.color }}>{stat.count}</div>
            <div style={{ fontSize: 13, color: "#666", marginTop: 2 }}>{stat.label}</div>
          </div>
        ))}
      </div>

      {/* 表格 */}
      <Table
        dataSource={executions}
        columns={columns}
        rowKey="id"
        loading={loading}
        pagination={{ pageSize: 10 }}
        scroll={{ x: 800 }}
      />

      {/* 新建执行弹窗 */}
      <Modal
        title="新建执行"
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        onOk={() => form.submit()}
        okText="创建并启动"
      >
        <Form form={form} onFinish={handleCreateAndRun} layout="vertical">
          <Form.Item
            name="task_id"
            label="任务"
            rules={[{ required: true, message: "请选择任务" }]}
          >
            <Select placeholder="选择任务">
              {tasks.map((task) => (
                <Select.Option key={task.id} value={task.id}>
                  {task.title}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="main_agent_id"
            label="主流程 Agent"
            rules={[{ required: true, message: "请选择主流程 Agent" }]}
          >
            <Select placeholder="选择主流程 Agent">
              {mainAgents.map((agent) => (
                <Select.Option key={agent.id} value={agent.id}>
                  {agent.name}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="model_id"
            label="模型"
            rules={[{ required: true, message: "请选择模型" }]}
          >
            <Select placeholder="选择模型">
              {models.map((model) => (
                <Select.Option key={model.id} value={model.id}>
                  {model.name}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="sandbox_id" label="沙箱（可选）">
            <Select placeholder="选择沙箱" allowClear>
              {sandboxes.map((sandbox) => (
                <Select.Option key={sandbox.id} value={sandbox.id}>
                  {sandbox.name}
                </Select.Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="execution_count"
            label="执行次数"
            initialValue={1}
          >
            <InputNumber min={1} max={10} />
          </Form.Item>
        </Form>
      </Modal>

      {/* 执行详情抽屉 - 日志面板 */}
      <Drawer
        title={
          selectedExecution
            ? `执行 #${selectedExecution.id} 日志`
            : "执行日志"
        }
        placement="right"
        width={720}
        open={drawerOpen}
        onClose={() => {
          setDrawerOpen(false);
          setTimeout(() => setSelectedExecution(null), 200);
        }}
        destroyOnClose
      >
        {selectedExecution && (
          <ExecutionLogPanel
            executionId={selectedExecution.id}
            isOpen={drawerOpen}
          />
        )}
      </Drawer>

      {/* 对话弹窗 */}
      <ChatModal
        execution={chatExecution}
        open={!!chatExecution}
        onClose={() => setChatExecution(null)}
      />
    </div>
  );
}

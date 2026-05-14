import React, { useState, useEffect, useCallback } from "react";
import {
  Table,
  Button,
  Modal,
  Form,
  Input,
  App,
  Popconfirm,
  Space,
  Card,
  Typography,
} from "antd";
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  UserOutlined,
} from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import { useMessage } from "../../hooks/useMessage";

const { Title } = Typography;

const HRs = () => {
  const message = useMessage();
  const [hrs, setHRs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingHR, setEditingHR] = useState(null);
  const [form] = Form.useForm();

  const fetchHRs = useCallback(async () => {
    setLoading(true);
    try {
      const response = await axiosInstance.get("/hrs/");
      setHRs(response.data || []);
    } catch (error) {
      console.error("获取HR列表失败:", error);
      message.error("获取HR列表失败");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchHRs();
  }, [fetchHRs]);

  const handleAdd = () => {
    setEditingHR(null);
    form.resetFields();
    setModalVisible(true);
  };

  const handleEdit = (record) => {
    setEditingHR(record);
    form.setFieldsValue({
      hr_name: record.hr_name,
      feishu_user_id: record.feishu_user_id,
    });
    setModalVisible(true);
  };

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/hrs/${id}`);
      message.success("删除成功");
      fetchHRs();
    } catch (error) {
      console.error("删除HR失败:", error);
      message.error(error.response?.data?.detail || "删除失败");
    }
  };

  const handleSubmit = async (values) => {
    try {
      if (editingHR) {
        await axiosInstance.put(`/hrs/${editingHR.id}`, values);
        message.success("更新成功");
      } else {
        await axiosInstance.post("/hrs/", values);
        message.success("添加成功");
      }
      setModalVisible(false);
      form.resetFields();
      fetchHRs();
    } catch (error) {
      console.error("保存HR失败:", error);
      message.error(error.response?.data?.detail || "保存失败");
    }
  };

  const columns = [
    {
      title: "HR姓名",
      dataIndex: "hr_name",
      key: "hr_name",
      width: 200,
    },
    {
      title: "飞书用户ID",
      dataIndex: "feishu_user_id",
      key: "feishu_user_id",
      render: (val) => val || "-",
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      render: (val) => (val ? new Date(val).toLocaleString() : "-"),
    },
    {
      title: "操作",
      key: "action",
      width: 150,
      render: (_, record) => (
        <Space>
          <Button
            type="link"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定要删除这个HR吗？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div style={{ padding: "24px" }}>
      <Card>
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "16px",
          }}
        >
          <Title level={4} style={{ margin: 0 }}>
            <UserOutlined style={{ marginRight: "8px" }} />
            HR管理
          </Title>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加HR
          </Button>
        </div>

        <Table
          columns={columns}
          dataSource={hrs}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

      <Modal
        title={editingHR ? "编辑HR" : "添加HR"}
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          form.resetFields();
        }}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item
            name="hr_name"
            label="HR姓名"
            rules={[{ required: true, message: "请输入HR姓名" }]}
          >
            <Input placeholder="请输入HR姓名" />
          </Form.Item>
          <Form.Item
            name="feishu_user_id"
            label="飞书用户ID"
            extra="用于发送飞书卡片通知，格式如：ou_xxxxxxxxxxxxx"
          >
            <Input placeholder="请输入飞书用户ID（可选）" />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                {editingHR ? "更新" : "添加"}
              </Button>
              <Button
                onClick={() => {
                  setModalVisible(false);
                  form.resetFields();
                }}
              >
                取消
              </Button>
            </Space>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default HRs;

import { useState, useEffect, useCallback } from "react";
import {
  Card,
  Table,
  Button,
  Modal,
  Form,
  Input,
  Select,
  Switch,
  message,
  Space,
  Popconfirm,
  Tag,
  Collapse,
  Empty,
  Spin,
} from "antd";
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  StarOutlined,
  TeamOutlined,
  UserOutlined,
} from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import "../../styles/theme.css";

const { Option } = Select;
const { Panel } = Collapse;

const JobInterviewers = () => {
  const [jobs, setJobs] = useState([]);
  const [interviewers, setInterviewers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingInterviewer, setEditingInterviewer] = useState(null);
  const [form] = Form.useForm();

  const fetchJobs = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/jobs/");
      setJobs(response.data || []);
    } catch (error) {
      console.error("获取岗位列表失败:", error);
      message.error("获取岗位列表失败");
    }
  }, []);

  const fetchInterviewers = useCallback(async () => {
    try {
      setLoading(true);
      const response = await axiosInstance.get("/job-interviewers/");
      setInterviewers(response.data || []);
    } catch (error) {
      console.error("获取面试官列表失败:", error);
      message.error("获取面试官列表失败");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchJobs();
    fetchInterviewers();
  }, [fetchJobs, fetchInterviewers]);

  const groupedInterviewers = jobs.map((job) => ({
    job,
    interviewers: interviewers.filter((i) => i.job_id === job.id),
  }));

  const handleAdd = () => {
    setEditingInterviewer(null);
    form.resetFields();
    form.setFieldsValue({ is_default: false });
    setModalVisible(true);
  };

  const handleEdit = (interviewer) => {
    setEditingInterviewer(interviewer);
    form.setFieldsValue({
      job_id: interviewer.job_id,
      interviewer_name: interviewer.interviewer_name,
      is_default: interviewer.is_default,
    });
    setModalVisible(true);
  };

  const handleDelete = async (interviewerId) => {
    try {
      await axiosInstance.delete(`/job-interviewers/${interviewerId}`);
      message.success("删除成功");
      fetchInterviewers();
    } catch (error) {
      console.error("删除失败:", error);
      message.error(error.response?.data?.detail || "删除失败");
    }
  };

  const handleSetDefault = async (interviewerId) => {
    try {
      await axiosInstance.post(`/job-interviewers/${interviewerId}/set-default`);
      message.success("已设为默认面试官");
      fetchInterviewers();
    } catch (error) {
      console.error("设置默认失败:", error);
      message.error(error.response?.data?.detail || "设置默认失败");
    }
  };

  const handleSubmit = async (values) => {
    try {
      if (editingInterviewer) {
        await axiosInstance.put(`/job-interviewers/${editingInterviewer.id}`, {
          interviewer_name: values.interviewer_name,
          is_default: values.is_default,
        });
        message.success("更新成功");
      } else {
        await axiosInstance.post("/job-interviewers/", {
          job_id: values.job_id,
          interviewer_name: values.interviewer_name,
          is_default: values.is_default || false,
        });
        message.success("添加成功");
      }
      setModalVisible(false);
      form.resetFields();
      setEditingInterviewer(null);
      fetchInterviewers();
    } catch (error) {
      console.error("操作失败:", error);
      message.error(error.response?.data?.detail || "操作失败");
    }
  };

  const columns = [
    {
      title: "面试官",
      dataIndex: "interviewer_name",
      key: "interviewer_name",
      render: (text) => (
        <Space>
          <Tag icon={<UserOutlined />} color="blue">
            {text}
          </Tag>
        </Space>
      ),
    },
    {
      title: "默认",
      dataIndex: "is_default",
      key: "is_default",
      width: 80,
      render: (isDefault) =>
        isDefault ? (
          <Tag icon={<StarOutlined />} color="gold">
            默认
          </Tag>
        ) : (
          "-"
        ),
    },
    {
      title: "操作",
      key: "action",
      width: 200,
      render: (_, record) => (
        <Space size="small">
          {!record.is_default && (
            <Button
              type="link"
              size="small"
              icon={<StarOutlined />}
              onClick={() => handleSetDefault(record.id)}
            >
              设为默认
            </Button>
          )}
          <Button
            type="link"
            size="small"
            icon={<EditOutlined />}
            onClick={() => handleEdit(record)}
          >
            编辑
          </Button>
          <Popconfirm
            title="确定删除该面试官？"
            onConfirm={() => handleDelete(record.id)}
            okText="确定"
            cancelText="取消"
          >
            <Button type="link" size="small" danger icon={<DeleteOutlined />}>
              删除
            </Button>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 24,
        }}
      >
        <div>
          <h1 className="page-title">面试官管理</h1>
          <p className="page-subtitle">管理各岗位的面试官信息</p>
        </div>
        <Button
          type="primary"
          icon={<PlusOutlined />}
          className="btn-gradient"
          onClick={handleAdd}
        >
          添加面试官
        </Button>
      </div>

      <Spin spinning={loading}>
        {groupedInterviewers.length === 0 ? (
          <div className="card" style={{ padding: 40, textAlign: "center" }}>
            <Empty description="暂无岗位数据，请先添加岗位" />
          </div>
        ) : (
          <Collapse
            accordion
            defaultActiveKey={groupedInterviewers[0]?.job?.id?.toString()}
            style={{ background: "transparent", border: "none" }}
          >
            {groupedInterviewers.map(({ job, interviewers: jobInterviewers }) => (
              <Panel
                header={
                  <Space>
                    <TeamOutlined />
                    <span style={{ fontWeight: 500 }}>{job.title}</span>
                    <Tag color="blue">{jobInterviewers.length} 人</Tag>
                  </Space>
                }
                key={job.id}
                style={{
                  marginBottom: 16,
                  borderRadius: 12,
                  overflow: "hidden",
                  border: "none",
                }}
                className="card"
              >
                {jobInterviewers.length === 0 ? (
                  <Empty
                    description="该岗位暂无面试官"
                    image={Empty.PRESENTED_IMAGE_SIMPLE}
                  />
                ) : (
                  <Table
                    dataSource={jobInterviewers}
                    columns={columns}
                    rowKey="id"
                    pagination={false}
                    size="small"
                  />
                )}
              </Panel>
            ))}
          </Collapse>
        )}
      </Spin>

      <Modal
        title={editingInterviewer ? "编辑面试官" : "添加面试官"}
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false);
          setEditingInterviewer(null);
          form.resetFields();
        }}
        footer={null}
        width={500}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item
            name="job_id"
            label="岗位"
            rules={[{ required: true, message: "请选择岗位" }]}
          >
            <Select
              placeholder="请选择岗位"
              disabled={!!editingInterviewer}
            >
              {jobs.map((job) => (
                <Option key={job.id} value={job.id}>
                  {job.title}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item
            name="interviewer_name"
            label="面试官姓名"
            rules={[{ required: true, message: "请输入面试官姓名" }]}
          >
            <Input placeholder="请输入面试官姓名" maxLength={50} />
          </Form.Item>
          <Form.Item
            name="is_default"
            label="设为默认面试官"
            valuePropName="checked"
          >
            <Switch checkedChildren="是" unCheckedChildren="否" />
          </Form.Item>
          <Form.Item
            style={{
              display: "flex",
              justifyContent: "flex-end",
              gap: 8,
              marginBottom: 0,
            }}
          >
            <Button
              onClick={() => {
                setModalVisible(false);
                setEditingInterviewer(null);
              }}
            >
              取消
            </Button>
            <Button type="primary" htmlType="submit">
              确定
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default JobInterviewers;

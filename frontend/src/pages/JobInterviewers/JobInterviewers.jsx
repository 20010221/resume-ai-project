import React, { useState, useEffect, useCallback, useMemo } from "react";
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
  Select,
  Tag,
} from "antd";
import {
  PlusOutlined,
  EditOutlined,
  DeleteOutlined,
  UserOutlined,
} from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import { useMessage } from "../../hooks/useMessage";
import { useData } from "../../contexts/DataContext";

const { Title } = Typography;
const { Option } = Select;

const INTERVIEWER_TYPES = ["初试面试官", "复试面试官"];

const JobInterviewers = () => {
  const message = useMessage();
  const { jobs, refreshInterviewerNames } = useData();
  const [interviewers, setInterviewers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modalVisible, setModalVisible] = useState(false);
  const [editingInterviewer, setEditingInterviewer] = useState(null);
  const [form] = Form.useForm();

  const fetchInterviewers = useCallback(async () => {
    setLoading(true);
    try {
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
    fetchInterviewers();
  }, [fetchInterviewers]);

  const getJobTitle = (jobId) => {
    if (!jobId) return null;
    const job = jobs.find((j) => j.id === jobId);
    return job ? job.title : null;
  };

  const getJobTitlesForName = (interviewerName) => {
    const records = interviewers.filter((i) => i.interviewer_name === interviewerName);
    const jobIds = [...new Set(records.map((i) => i.job_id).filter((id) => id))];
    if (jobIds.length === 0) return "未分配";
    return jobIds.map((id) => getJobTitle(id)).filter(Boolean).join("、");
  };

  const getTypesForName = (interviewerName) => {
    const records = interviewers.filter((i) => i.interviewer_name === interviewerName);
    const types = [...new Set(records.map((i) => i.interviewer_type))];
    return types;
  };

  const uniqueInterviewers = useMemo(() => {
    const seen = new Set();
    return interviewers.filter((i) => {
      if (seen.has(i.interviewer_name)) return false;
      seen.add(i.interviewer_name);
      return true;
    });
  }, [interviewers]);

  const handleAdd = () => {
    setEditingInterviewer(null);
    form.resetFields();
    form.setFieldsValue({ interviewer_types: ["初试面试官"] });
    setModalVisible(true);
  };

  const handleEdit = (record) => {
    setEditingInterviewer(record);
    const sameNameRecords = interviewers.filter(
      (i) => i.interviewer_name === record.interviewer_name
    );
    const currentJobIds = [
      ...new Set(
        sameNameRecords
          .map((i) => i.job_id)
          .filter((id) => id !== null && id !== undefined)
      ),
    ];
    const currentTypes = [
      ...new Set(sameNameRecords.map((i) => i.interviewer_type)),
    ];
    form.setFieldsValue({
      job_ids: currentJobIds.length > 0 ? currentJobIds : [],
      interviewer_name: record.interviewer_name,
      interviewer_types: currentTypes.length > 0 ? currentTypes : ["初试面试官"],
      department: record.department,
      contact: record.contact,
    });
    setModalVisible(true);
  };

  const handleDelete = async (record) => {
    try {
      const sameNameRecords = interviewers.filter(
        (i) => i.interviewer_name === record.interviewer_name
      );
      for (const r of sameNameRecords) {
        await axiosInstance.delete(`/job-interviewers/${r.id}`);
      }
      message.success("删除成功");
      fetchInterviewers();
      refreshInterviewerNames();
    } catch (error) {
      console.error("删除失败:", error);
      message.error(error.response?.data?.detail || "删除失败");
    }
  };

  const handleSubmit = async (values) => {
    try {
      if (editingInterviewer) {
        await axiosInstance.put(
          `/job-interviewers/${editingInterviewer.id}/batch`,
          {
            interviewer_name: values.interviewer_name,
            job_ids: values.job_ids || [],
            interviewer_types: values.interviewer_types || ["初试面试官"],
            department: values.department,
            contact: values.contact,
          }
        );
        message.success("更新成功");
      } else {
        await axiosInstance.post("/job-interviewers/", {
          job_ids: values.job_ids || [],
          interviewer_name: values.interviewer_name,
          interviewer_types: values.interviewer_types || ["初试面试官"],
          department: values.department,
          contact: values.contact,
        });
        message.success("添加成功");
      }
      setModalVisible(false);
      form.resetFields();
      setEditingInterviewer(null);
      fetchInterviewers();
      refreshInterviewerNames();
    } catch (error) {
      console.error("操作失败:", error);
      message.error(error.response?.data?.detail || "操作失败");
    }
  };

  const getTypeTagColor = (type) => {
    switch (type) {
      case "初试面试官":
        return "blue";
      case "复试面试官":
        return "green";
      default:
        return "default";
    }
  };

  const columns = [
    {
      title: "面试官姓名",
      dataIndex: "interviewer_name",
      key: "interviewer_name",
      width: 150,
      render: (text) => (
        <Space>
          <UserOutlined style={{ color: "#1890ff" }} />
          {text}
        </Space>
      ),
    },
    {
      title: "所属岗位",
      dataIndex: "interviewer_name",
      key: "job_titles",
      width: 200,
      render: (name) => (
        <span style={{ color: getJobTitlesForName(name) === "未分配" ? "#999" : undefined }}>
          {getJobTitlesForName(name)}
        </span>
      ),
    },
    {
      title: "面试官类型",
      dataIndex: "interviewer_name",
      key: "interviewer_types",
      width: 150,
      render: (name) => {
        const types = getTypesForName(name);
        return (
          <Space size={[0, 4]} wrap>
            {types.map((type) => (
              <Tag key={type} color={getTypeTagColor(type)}>
                {type || "初试面试官"}
              </Tag>
            ))}
          </Space>
        );
      },
    },
    {
      title: "部门",
      dataIndex: "department",
      key: "department",
      width: 120,
      render: (val) => val || "-",
    },
    {
      title: "联系方式",
      dataIndex: "contact",
      key: "contact",
      width: 120,
      render: (val) => val || "-",
    },
    {
      title: "操作",
      key: "action",
      width: 200,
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
            title="确定要删除这个面试官吗？删除将移除该面试官的所有岗位关联。"
            onConfirm={() => handleDelete(record)}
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
            面试官管理
          </Title>
          <Button type="primary" icon={<PlusOutlined />} onClick={handleAdd}>
            添加面试官
          </Button>
        </div>

        <Table
          columns={columns}
          dataSource={uniqueInterviewers}
          rowKey="interviewer_name"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>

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
          <Form.Item name="job_ids" label="岗位">
            <Select
              mode="multiple"
              placeholder="请选择岗位（可多选，可不选）"
              allowClear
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
            name="interviewer_types"
            label="面试官类型"
            rules={[{ required: true, message: "请选择面试官类型" }]}
          >
            <Select
              mode="multiple"
              placeholder="请选择面试官类型（可多选）"
            >
              {INTERVIEWER_TYPES.map((type) => (
                <Option key={type} value={type}>
                  <Tag color={getTypeTagColor(type)} style={{ marginRight: 4 }}>{type}</Tag>
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="department" label="部门">
            <Input placeholder="请输入部门（可选）" maxLength={50} />
          </Form.Item>
          <Form.Item name="contact" label="联系方式">
            <Input placeholder="请输入联系方式（可选）" maxLength={50} />
          </Form.Item>
          <Form.Item>
            <Space>
              <Button type="primary" htmlType="submit">
                {editingInterviewer ? "更新" : "添加"}
              </Button>
              <Button
                onClick={() => {
                  setModalVisible(false);
                  setEditingInterviewer(null);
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

export default JobInterviewers;

import { useState, useEffect, useCallback } from "react";
import {
  Table, Tag, Button, Modal, Form, Input, Select, Space, Card, Row, Col,
  Statistic, Tabs, Popconfirm, Descriptions, Avatar, Tooltip, InputNumber, App
} from "antd";
import {
  PlusOutlined, EditOutlined, StopOutlined, UndoOutlined,
  SwapOutlined, DeleteOutlined, SearchOutlined, UserOutlined,
  TeamOutlined, DatabaseOutlined, WarningOutlined, StarOutlined,
  CheckCircleOutlined, FileTextOutlined
} from "@ant-design/icons";
import dayjs from "dayjs";
import axiosInstance from "../../utils/axiosInstance";
import { useWebSocket } from "../../hooks/useWebSocket";
import { useMessage } from "../../hooks/useMessage";
import "../../styles/theme.css";

const { Option } = Select;

const TalentPool = () => {
  const message = useMessage();
  const [talents, setTalents] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({ total: 0, hiring_reserve: 0, outsource: 0, blacklisted: 0 });
  const [activeTab, setActiveTab] = useState("all");
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [searchSkills, setSearchSkills] = useState("");
  const [scoreRange, setScoreRange] = useState(null);
  const [searchName, setSearchName] = useState("");
  const [addModalVisible, setAddModalVisible] = useState(false);
  const [editModalVisible, setEditModalVisible] = useState(false);
  const [blacklistModalVisible, setBlacklistModalVisible] = useState(false);
  const [interviewModalVisible, setInterviewModalVisible] = useState(false);
  const [editingTalent, setEditingTalent] = useState(null);
  const [blacklistTalent, setBlacklistTalent] = useState(null);
  const [interviewTalent, setInterviewTalent] = useState(null);
  const [addForm] = Form.useForm();
  const [editForm] = Form.useForm();
  const [blacklistReason, setBlacklistReason] = useState("");

  const fetchTalents = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (activeTab === "hiring_reserve") params.category = "hiring_reserve";
      else if (activeTab === "outsource") params.category = "outsource";
      if (activeTab === "blacklisted") {
        params.status = "blacklisted";
      } else {
        params.status = "active";
      }
      if (selectedJobId) params.job_id = selectedJobId;
      if (searchSkills) params.skills = searchSkills;
      if (searchName) params.name = searchName;
      if (scoreRange) {
        const [min, max] = scoreRange.split("-").map(Number);
        params.score_min = min;
        params.score_max = max;
      }
      const response = await axiosInstance.get("/talent-pool/", { params });
      setTalents(response.data);
    } catch (error) {
      console.error("获取人才库列表失败:", error);
      message.error("获取人才库列表失败");
    } finally {
      setLoading(false);
    }
  }, [activeTab, selectedJobId, searchSkills, scoreRange, searchName]);

  const fetchStats = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/talent-pool/stats");
      setStats(response.data);
    } catch (error) {
      console.error("获取人才库统计失败:", error);
    }
  }, []);

  const fetchJobs = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/jobs/");
      setJobs(response.data || []);
    } catch (error) {
      console.error("获取岗位列表失败:", error);
    }
  }, []);

  useWebSocket({
    'talent_pool_created': () => { fetchTalents(); fetchStats(); },
    'talent_pool_updated': () => { fetchTalents(); fetchStats(); },
    'talent_pool_deleted': () => { fetchTalents(); fetchStats(); },
  });

  useEffect(() => {
    Promise.all([fetchTalents(), fetchStats(), fetchJobs()])
  }, [fetchTalents, fetchStats, fetchJobs]);

  const handleAdd = async (values) => {
    try {
      await axiosInstance.post("/talent-pool/", values);
      message.success("人才添加成功");
      setAddModalVisible(false);
      addForm.resetFields();
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "添加失败";
      message.error(errorMsg);
    }
  };

  const handleEdit = async (values) => {
    if (!editingTalent) return;
    try {
      await axiosInstance.put(`/talent-pool/${editingTalent.id}`, values);
      message.success("人才信息更新成功");
      setEditModalVisible(false);
      setEditingTalent(null);
      editForm.resetFields();
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "更新失败";
      message.error(errorMsg);
    }
  };

  const handleBlacklist = async () => {
    if (!blacklistTalent || !blacklistReason.trim()) {
      message.error("请填写黑名单原因");
      return;
    }
    try {
      await axiosInstance.put(`/talent-pool/${blacklistTalent.id}/blacklist?reason=${encodeURIComponent(blacklistReason)}`);
      message.success("已加入黑名单");
      setBlacklistModalVisible(false);
      setBlacklistTalent(null);
      setBlacklistReason("");
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "操作失败";
      message.error(errorMsg);
    }
  };

  const handleUnblacklist = async (id) => {
    try {
      await axiosInstance.put(`/talent-pool/${id}/unblacklist`);
      message.success("已移出黑名单");
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "操作失败";
      message.error(errorMsg);
    }
  };

  const handleHire = async (id) => {
    try {
      const response = await axiosInstance.put(`/talent-pool/${id}/hire`);
      message.success("录用成功，已创建候选人记录，状态为待通知入职");
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "录用失败";
      message.error(errorMsg);
    }
  };

  const handleToCandidate = async (id) => {
    try {
      await axiosInstance.post(`/talent-pool/${id}/to-candidate`);
      message.success("已转回候选人");
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "操作失败";
      message.error(errorMsg);
    }
  };

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/talent-pool/${id}`);
      message.success("人才库记录删除成功");
      fetchTalents();
      fetchStats();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "删除失败";
      message.error(errorMsg);
    }
  };

  const openEditModal = (record) => {
    setEditingTalent(record);
    editForm.setFieldsValue({
      category: record.category,
      skills: record.skills,
      score: record.score,
      job_id: record.job_id,
      notes: record.notes,
    });
    setEditModalVisible(true);
  };

  const openInterviewModal = (record) => {
    setInterviewTalent(record);
    setInterviewModalVisible(true);
  };

  const getJobTitle = (jobId) => {
    if (!jobId) return "未分配";
    const job = jobs.find((j) => j.id === jobId);
    return job ? job.title : "未知岗位";
  };

  const getCategoryLabel = (cat) => cat === "hiring_reserve" ? "录用备选" : "可外包";
  const getCategoryColor = (cat) => cat === "hiring_reserve" ? "#8B5CF6" : "#3B82F6";

  const columns = [
    {
      title: "姓名",
      dataIndex: "name",
      key: "name",
      width: 140,
      render: (name) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Avatar style={{ background: 'linear-gradient(135deg, #8B5CF6, #3B82F6)', fontSize: '14px' }}>
            {name?.charAt(0)}
          </Avatar>
          <span style={{ fontWeight: 500 }}>{name}</span>
        </div>
      ),
    },
    {
      title: "电话",
      dataIndex: "phone",
      key: "phone",
      width: 130,
      render: (phone) => phone || "-",
    },
    {
      title: "邮箱",
      dataIndex: "email",
      key: "email",
      width: 200,
      ellipsis: true,
    },
    {
      title: "分类",
      dataIndex: "category",
      key: "category",
      width: 110,
      render: (cat) => (
        <Tag style={{ borderRadius: '20px', border: 'none', background: `${getCategoryColor(cat)}15`, color: getCategoryColor(cat) }}>
          {getCategoryLabel(cat)}
        </Tag>
      ),
    },
    {
      title: "应聘岗位",
      dataIndex: "job_id",
      key: "job_id",
      width: 140,
      ellipsis: true,
      render: (jobId) => {
        const jobTitle = getJobTitle(jobId);
        return (
          <Tooltip title={jobTitle} placement="topLeft">
            <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {jobTitle}
            </Tag>
          </Tooltip>
        );
      },
    },
    {
      title: "技能",
      dataIndex: "skills",
      key: "skills",
      width: 200,
      render: (skills) => {
        if (!skills) return "-";
        return skills.split(/[,，、;；]/).filter(Boolean).slice(0, 3).map((skill, idx) => (
          <Tag key={idx} style={{ marginBottom: 2, borderRadius: '20px', fontSize: 11 }}>{skill.trim()}</Tag>
        ));
      },
    },
    {
      title: "评分",
      dataIndex: "score",
      key: "score",
      width: 100,
      sorter: (a, b) => (a.score || 0) - (b.score || 0),
      render: (score) => {
        if (score !== null && score !== undefined) {
          let color = "#999";
          if (score >= 80) color = "#52c41a";
          else if (score >= 70) color = "#73d13d";
          else if (score >= 50) color = "#fa8c16";
          else color = "#ff4d4f";
          return <span style={{ color, fontWeight: "bold", fontSize: 14 }}>{score}分</span>;
        }
        return <span style={{ color: "#9CA3AF" }}>未评</span>;
      },
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 90,
      render: (status) => {
        let color = '#10B981';
        let text = '活跃';
        if (status === 'blacklisted') {
          color = '#EF4444';
          text = '黑名单';
        } else if (status === 'hired') {
          color = '#8B5CF6';
          text = '已录用';
        }
        return (
          <Tag style={{ borderRadius: '20px', border: 'none', padding: '4px 12px', background: `${color}15`, color }}>
            {text}
          </Tag>
        );
      },
    },
    {
      title: "操作",
      key: "action",
      width: 200,
      render: (_, record) => (
        <Space size="small">
          {record.status === "active" && record.category === "hiring_reserve" && !record.hired_at && (
            <>
              <Tooltip title="录用">
                <Popconfirm title="确定录用该人才？" onConfirm={() => handleHire(record.id)} okText="确定" cancelText="取消">
                  <Button type="text" icon={<CheckCircleOutlined style={{ color: '#10B981' }} />} size="small" />
                </Popconfirm>
              </Tooltip>
              <Tooltip title="查看面试评价">
                <Button type="text" icon={<FileTextOutlined style={{ color: '#3B82F6' }} />} size="small" onClick={() => openInterviewModal(record)} />
              </Tooltip>
            </>
          )}
          {record.status === "active" && record.category === "outsource" && (
            <Tooltip title="编辑">
              <Button type="text" icon={<EditOutlined style={{ color: '#8B5CF6' }} />} size="small" onClick={() => openEditModal(record)} />
            </Tooltip>
          )}
          {record.status === "active" && !record.hired_at && (
            <Tooltip title="加入黑名单">
              <Button type="text" icon={<StopOutlined style={{ color: '#EF4444' }} />} size="small" onClick={() => { setBlacklistTalent(record); setBlacklistModalVisible(true); }} />
            </Tooltip>
          )}
          {record.status === "blacklisted" && (
            <Tooltip title="移出黑名单">
              <Popconfirm title="确定移出黑名单？" onConfirm={() => handleUnblacklist(record.id)} okText="确定" cancelText="取消">
                <Button type="text" icon={<UndoOutlined style={{ color: '#10B981' }} />} size="small" />
              </Popconfirm>
            </Tooltip>
          )}
          {record.status === "active" && record.category === "hiring_reserve" && !record.hired_at && (
            <Tooltip title="转回候选人">
              <Popconfirm title="确定将此人才转回候选人管理？" onConfirm={() => handleToCandidate(record.id)} okText="确定" cancelText="取消">
                <Button type="text" icon={<SwapOutlined style={{ color: '#3B82F6' }} />} size="small" />
              </Popconfirm>
            </Tooltip>
          )}
          {record.status === "active" && !record.hired_at && (
            <Popconfirm title="确定删除该人才记录？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
              <Tooltip title="删除">
                <Button type="text" danger icon={<DeleteOutlined />} size="small" />
              </Tooltip>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h1 className="page-title">人才库</h1>
        <p className="page-subtitle">管理录用备选与外包人才储备</p>
      </div>

      <Row gutter={16} style={{ marginBottom: 20 }}>
        <Col span={8}>
          <Card className="card" style={{ borderRadius: 12 }}>
            <Statistic
              title={<span style={{ color: '#8B5CF6' }}>录用备选</span>}
              value={stats.hiring_reserve}
              suffix="人"
              prefix={<TeamOutlined style={{ color: '#8B5CF6' }} />}
              valueStyle={{ color: '#8B5CF6', fontWeight: 600 }}
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card className="card" style={{ borderRadius: 12 }}>
            <Statistic
              title={<span style={{ color: '#3B82F6' }}>可外包人才</span>}
              value={stats.outsource}
              suffix="人"
              prefix={<DatabaseOutlined style={{ color: '#3B82F6' }} />}
              valueStyle={{ color: '#3B82F6', fontWeight: 600 }}
            />
          </Card>
        </Col>
        <Col span={8}>
          <Card className="card" style={{ borderRadius: 12 }}>
            <Statistic
              title={<span style={{ color: '#EF4444' }}>黑名单</span>}
              value={stats.blacklisted}
              suffix="人"
              prefix={<WarningOutlined style={{ color: '#EF4444' }} />}
              valueStyle={{ color: '#EF4444', fontWeight: 600 }}
            />
          </Card>
        </Col>
      </Row>

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
          <Input
            value={searchName}
            onChange={(e) => setSearchName(e.target.value)}
            style={{ width: 160 }}
            placeholder="搜索姓名"
            allowClear
            suffix={<SearchOutlined />}
          />
          <Select
            value={selectedJobId}
            style={{ width: 160 }}
            onChange={(value) => setSelectedJobId(value || null)}
            placeholder="全部岗位"
            allowClear
          >
            {jobs.map((job) => (
              <Option key={job.id} value={job.id}>{job.title}</Option>
            ))}
          </Select>
          <Input
            value={searchSkills}
            onChange={(e) => setSearchSkills(e.target.value)}
            style={{ width: 160 }}
            placeholder="搜索技能"
            allowClear
          />
          <Select
            value={scoreRange}
            style={{ width: 170 }}
            onChange={(value) => setScoreRange(value || null)}
            placeholder="评分区间"
            allowClear
            suffixIcon={<StarOutlined />}
          >
            <Option value="85-100">85-100 优秀</Option>
            <Option value="70-84">70-84 良好</Option>
            <Option value="50-69">50-69 一般</Option>
            <Option value="0-49">0-49 较差</Option>
          </Select>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => setAddModalVisible(true)}>
            新增人才
          </Button>
        </div>
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={(key) => setActiveTab(key)}
        items={[
          { key: "all", label: "全部" },
          { key: "hiring_reserve", label: "录用备选" },
          { key: "outsource", label: "可外包人才" },
          { key: "blacklisted", label: "黑名单" },
        ]}
        style={{ marginBottom: 16 }}
      />

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <Table
          dataSource={talents}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
          locale={{ emptyText: "暂无人才库数据" }}
          scroll={{ x: 1400 }}
        />
      </div>

      <Modal
        title="新增人才"
        open={addModalVisible}
        onCancel={() => { setAddModalVisible(false); addForm.resetFields(); }}
        onOk={() => addForm.submit()}
        okText="添加"
        cancelText="取消"
      >
        <Form form={addForm} onFinish={handleAdd} layout="vertical">
          <Form.Item name="name" label="姓名" rules={[{ required: true, message: "请输入姓名" }]}>
            <Input placeholder="请输入姓名" />
          </Form.Item>
          <Form.Item name="email" label="邮箱">
            <Input placeholder="请输入邮箱" />
          </Form.Item>
          <Form.Item name="phone" label="电话">
            <Input placeholder="请输入电话" />
          </Form.Item>
          <Form.Item name="category" label="分类" initialValue="hiring_reserve">
            <Select>
              <Option value="hiring_reserve">录用备选</Option>
              <Option value="outsource">可外包人才</Option>
            </Select>
          </Form.Item>
          <Form.Item name="job_id" label="应聘岗位">
            <Select allowClear placeholder="选择岗位">
              {jobs.map((job) => (
                <Option key={job.id} value={job.id}>{job.title}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="skills" label="技能">
            <Input placeholder="多个技能用逗号分隔" />
          </Form.Item>
          <Form.Item name="score" label="评分">
            <InputNumber min={0} max={100} style={{ width: '100%' }} placeholder="0-100" />
          </Form.Item>
          <Form.Item name="notes" label="备注">
            <Input.TextArea rows={3} placeholder="备注信息" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="编辑人才信息"
        open={editModalVisible}
        onCancel={() => { setEditModalVisible(false); setEditingTalent(null); editForm.resetFields(); }}
        onOk={() => editForm.submit()}
        okText="保存"
        cancelText="取消"
      >
        <Form form={editForm} onFinish={handleEdit} layout="vertical">
          <Form.Item name="category" label="分类">
            <Select>
              <Option value="hiring_reserve">录用备选</Option>
              <Option value="outsource">可外包人才</Option>
            </Select>
          </Form.Item>
          <Form.Item name="skills" label="技能">
            <Input placeholder="多个技能用逗号分隔" />
          </Form.Item>
          <Form.Item name="score" label="评分">
            <InputNumber min={0} max={100} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="job_id" label="应聘岗位">
            <Select allowClear placeholder="选择岗位">
              {jobs.map((job) => (
                <Option key={job.id} value={job.id}>{job.title}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="notes" label="备注">
            <Input.TextArea rows={3} placeholder="备注信息" />
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="加入黑名单"
        open={blacklistModalVisible}
        onCancel={() => { setBlacklistModalVisible(false); setBlacklistTalent(null); setBlacklistReason(""); }}
        onOk={handleBlacklist}
        okText="确认加入"
        cancelText="取消"
      >
        <div style={{ marginBottom: 12 }}>
          <span>将 <strong>{blacklistTalent?.name}</strong> 加入黑名单</span>
        </div>
        <Input.TextArea
          value={blacklistReason}
          onChange={(e) => setBlacklistReason(e.target.value)}
          rows={3}
          placeholder="请填写加入黑名单的原因（必填）"
        />
      </Modal>

      <Modal
        title={`面试评价 - ${interviewTalent?.name || ''}`}
        open={interviewModalVisible}
        onCancel={() => { setInterviewModalVisible(false); setInterviewTalent(null); }}
        footer={null}
        width={600}
      >
        {interviewTalent && (
          <Descriptions column={1} bordered>
            <Descriptions.Item label="面试反馈">
              {interviewTalent.interview_feedback || "无"}
            </Descriptions.Item>
            <Descriptions.Item label="HR 审批意见">
              {interviewTalent.hr_approval_comment || "无"}
            </Descriptions.Item>
            <Descriptions.Item label="面试官审批意见">
              {interviewTalent.interviewer_approval_comment || "无"}
            </Descriptions.Item>
            <Descriptions.Item label="老板审批意见">
              {interviewTalent.boss_approval_comment || "无"}
            </Descriptions.Item>
            <Descriptions.Item label="备注">
              {interviewTalent.notes || "无"}
            </Descriptions.Item>
          </Descriptions>
        )}
      </Modal>
    </div>
  );
};

export default TalentPool;

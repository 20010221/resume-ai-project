import { useState, useEffect, useCallback } from "react";
import {
  Table,
  Tag,
  Button,
  Modal,
  Form,
  Input,
  message,
  Space,
  Select,
  Dropdown,
  Tooltip,
  Descriptions,
  Spin,
  Popconfirm,
  Avatar,
  Card,
} from "antd";
import {
  CheckOutlined,
  CloseOutlined,
  UndoOutlined,
  DownOutlined,
  FileTextOutlined,
  DeleteOutlined,
  StarOutlined,
  WarningOutlined,
  FilterOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);
import axiosInstance from "../../utils/axiosInstance";
import { useWebSocket } from "../../hooks/useWebSocket";
import "../../styles/theme.css";

const { Option } = Select;

const Candidates = () => {
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedStatus, setSelectedStatus] = useState(null);
  const [searchText, setSearchText] = useState("");
  const [user, setUser] = useState(null);
  const [resumeModalVisible, setResumeModalVisible] = useState(false);
  const [resumeContent, setResumeContent] = useState("");
  const [resumeLoading, setResumeLoading] = useState(false);
  const [resumeCandidate, setResumeCandidate] = useState(null);

  useEffect(() => {
    try {
      const userStr = localStorage.getItem("user");
      setUser(userStr ? JSON.parse(userStr) : null);
    } catch {
      setUser(null);
    }
  }, []);

  const isDirector = user?.role === "director" || user?.role === "boss" || user?.role === "hr";

  const fetchCandidates = useCallback(async () => {
    try {
      setLoading(true);
      const params = {};
      if (selectedJobId) params.job_id = selectedJobId;
      if (selectedStatus) params.status = selectedStatus;
      const response = await axiosInstance.get("/candidates/", { params });
      setCandidates(response.data);
    } catch (error) {
      console.error("获取候选人列表失败:", error);
      message.error("获取候选人列表失败");
    } finally {
      setLoading(false);
    }
  }, [selectedJobId, selectedStatus]);

  const fetchJobs = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/jobs/");
      setJobs(response.data || []);
    } catch (error) {
      console.error("获取岗位列表失败:", error);
    }
  }, []);

  useWebSocket({
    'candidate_created': () => fetchCandidates(),
    'candidate_updated': () => fetchCandidates(),
    'candidate_deleted': () => fetchCandidates(),
  });

  useEffect(() => {
    fetchCandidates();
    fetchJobs();
  }, [fetchCandidates, fetchJobs]);

  const handleApprove = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/approve`);
      message.success("候选人已通过初筛");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("通过初筛失败:", error);
    }
  };

  const handleReject = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/reject`);
      message.success("候选人已标记待淘汰");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("标记待淘汰失败:", error);
    }
  };

  const handleReconsider = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/reconsider`);
      message.success("候选人已标记待复核");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("标记待复核失败:", error);
    }
  };

  const handleViewResume = async (record) => {
    setResumeCandidate(record);
    setResumeModalVisible(true);
    setResumeLoading(true);
    setResumeContent("");
    try {
      const response = await axiosInstance.get(`/candidates/${record.id}/resume-text`);
      setResumeContent(response.data.text || "简历内容为空");
    } catch (error) {
      setResumeContent("无法获取简历内容");
    } finally {
      setResumeLoading(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/candidates/${id}`);
      message.success("候选人删除成功");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "删除失败";
      message.error(errorMsg);
      console.error("删除候选人失败:", error);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "待筛选": return "#3B82F6";
      case "通过初筛": return "#8B5CF6";
      case "待淘汰": return "#EF4444";
      case "已安排面试": return "#6366F1";
      case "面试中": return "#EC4899";
      case "已面试": return "#6366F1";
      case "待HR审批": return "#F59E0B";
      case "待总监审批": return "#6366F1";
      case "待老板审批": return "#EF4444";
      case "面试通过": return "#10B981";
      case "面试未通过": return "#EF4444";
      default: return "#9CA3AF";
    }
  };

  const getCoreTags = (record) => {
    const tags = [];
    if (record.work_years) {
      const wy = record.work_years.replace(/(年以上以下|经验|工作经验)/g, '').trim();
      if (wy && wy.length <= 6 && !/^\d{4}/.test(wy)) tags.push(wy);
    }
    if (record.education) {
      const edu = record.education.replace(/(学历|教育)/g, '').trim();
      if (edu && edu.length <= 6 && !/^\d{4}/.test(edu)) tags.push(edu);
    }
    if (record.major) {
      const m = record.major.replace(/(专业)/g, '').trim();
      if (m && m.length <= 8 && !/^\d{4}/.test(m)) tags.push(m);
    }
    return tags.slice(0, 3);
  };

  const getJobTitle = (jobId) => {
    if (!jobId) return "未分配";
    const job = jobs.find((j) => j.id === jobId);
    return job ? job.title : "未知岗位";
  };

  const filteredCandidates = candidates.filter(c => {
    if (!searchText) return true;
    const search = searchText.toLowerCase();
    return (
      c.name?.toLowerCase().includes(search) ||
      c.email?.toLowerCase().includes(search) ||
      c.phone?.includes(search)
    );
  });

  const columns = [
    {
      title: "姓名",
      dataIndex: "name",
      key: "name",
      width: 120,
      render: (name, record) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Avatar style={{ background: 'linear-gradient(135deg, #8B5CF6, #EC4899)', fontSize: '14px' }}>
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
      width: 120,
      render: (phone) => phone || "-",
    },
    {
      title: "邮箱",
      dataIndex: "email",
      key: "email",
      width: 170,
      ellipsis: true,
    },
    {
      title: "应聘岗位",
      dataIndex: "job_id",
      key: "job_id",
      width: 120,
      render: (jobId) => (
        <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6' }}>
          {getJobTitle(jobId)}
        </Tag>
      ),
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 110,
      render: (status, record) => {
        if (isDirector && (status === "待筛选" || status === "通过初筛" || status === "待淘汰")) {
          return (
            <Dropdown
              menu={{
                items: [
                  { key: "approve", label: "通过初筛", icon: <CheckOutlined />, disabled: status === "通过初筛", onClick: () => handleApprove(record.id) },
                  { key: "reject", label: "待淘汰", icon: <CloseOutlined />, disabled: status === "待淘汰", onClick: () => handleReject(record.id) },
                  { key: "reconsider", label: "待复核", icon: <UndoOutlined />, disabled: status === "待筛选", onClick: () => handleReconsider(record.id) },
                ],
              }}
              trigger={["click"]}
            >
              <Tag style={{ borderRadius: '20px', border: 'none', cursor: 'pointer', background: `${getStatusColor(status)}15`, color: getStatusColor(status) }}>
                {status} <DownOutlined style={{ fontSize: 10 }} />
              </Tag>
            </Dropdown>
          );
        }
        return (
          <Tag style={{ borderRadius: '20px', border: 'none', background: `${getStatusColor(status)}15`, color: getStatusColor(status) }}>
            {status}
          </Tag>
        );
      },
    },
    {
      title: "AI评分",
      dataIndex: "score",
      key: "score",
      width: 130,
      sorter: (a, b) => (a.score || 0) - (b.score || 0),
      render: (score, record) => {
        if (score !== null && score !== undefined) {
          let color = "#999";
          if (score >= 80) color = "#52c41a";
          else if (score >= 70) color = "#73d13d";
          else if (score >= 50) color = "#fa8c16";
          else color = "#ff4d4f";
          
          const recommendation = record.recommendation || (score >= 70 ? "推荐" : score >= 50 ? "待定" : "不推荐");
          const recColor = recommendation === "强烈推荐" ? "#52c41a" : recommendation === "推荐" ? "#52c41a" : recommendation === "待定" ? "#fa8c16" : "#ff4d4f";
          
          return (
            <div>
              <span style={{ color, fontWeight: "bold", fontSize: 14 }}>{score}分</span>
              <span style={{ color: recColor, fontSize: 11, marginLeft: 4 }}>{recommendation}</span>
            </div>
          );
        }
        return <span style={{ color: "#9CA3AF" }}>待打分</span>;
      },
    },
    {
      title: "创建时间",
      dataIndex: "created_at",
      key: "created_at",
      width: 180,
      render: (val) => {
        if (!val) return "-";
        return dayjs.utc(val).local().format("YYYY年MM月DD日 HH:mm");
      },
    },
    ...(isDirector ? [{
      title: "操作",
      key: "action",
      width: 100,
      render: (_, record) => (
        <Space size="small">
          {record.resume_path && (
            <Tooltip title="查看简历详情">
              <Button type="text" icon={<FileTextOutlined style={{ color: '#3B82F6' }} />} size="small" onClick={() => handleViewResume(record)} />
            </Tooltip>
          )}
          <Popconfirm title="确定删除该候选人？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
            <Tooltip title="删除">
              <Button type="text" danger icon={<DeleteOutlined />} size="small" />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    }] : []),
  ];

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h1 className="page-title">候选人管理</h1>
        <p className="page-subtitle">管理和筛选候选人信息</p>
      </div>

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
          <Select
            value={selectedJobId}
            style={{ width: 160, borderRadius: 12 }}
            onChange={(value) => setSelectedJobId(value || null)}
            placeholder="全部岗位"
            allowClear
          >
            {jobs.map((job) => (
              <Option key={job.id} value={job.id}>{job.title}</Option>
            ))}
          </Select>
          <Select
            value={selectedStatus}
            style={{ width: 140, borderRadius: 12 }}
            onChange={(value) => setSelectedStatus(value || null)}
            placeholder="全部状态"
            allowClear
            suffixIcon={<FilterOutlined />}
          >
            <Option value="待筛选">待筛选</Option>
            <Option value="通过初筛">通过初筛</Option>
            <Option value="待淘汰">待淘汰</Option>
            <Option value="已安排面试">已安排面试</Option>
            <Option value="面试中">面试中</Option>
            <Option value="已面试">已面试</Option>
            <Option value="待HR审批">待HR审批</Option>
            <Option value="待总监审批">待总监审批</Option>
            <Option value="待老板审批">待老板审批</Option>
            <Option value="面试通过">面试通过</Option>
            <Option value="面试未通过">面试未通过</Option>
          </Select>
        </div>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <Table
          dataSource={filteredCandidates}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
          locale={{ emptyText: "暂无候选人数据" }}
          scroll={{ x: 1100 }}
          style={{ borderRadius: 16 }}
        />
      </div>

      <Modal
        title={resumeCandidate ? `简历详情 - ${resumeCandidate.name}` : "简历详情"}
        open={resumeModalVisible}
        onCancel={() => { setResumeModalVisible(false); setResumeContent(""); setResumeCandidate(null); }}
        footer={null}
        width={750}
      >
        {resumeCandidate && (
          <>
            <Descriptions size="small" column={2} bordered style={{ marginBottom: 16 }}>
              <Descriptions.Item label="姓名">{resumeCandidate.name}</Descriptions.Item>
              <Descriptions.Item label="邮箱">{resumeCandidate.email}</Descriptions.Item>
              <Descriptions.Item label="电话">{resumeCandidate.phone || "-"}</Descriptions.Item>
              <Descriptions.Item label="应聘岗位">{(resumeCandidate.job_id && jobs.find(j => j.id === resumeCandidate.job_id)?.title) || "-"}</Descriptions.Item>
              <Descriptions.Item label="学历">{resumeCandidate.education || "-"}</Descriptions.Item>
              <Descriptions.Item label="专业">{resumeCandidate.major || "-"}</Descriptions.Item>
              <Descriptions.Item label="工作年限">{resumeCandidate.work_years || "-"}</Descriptions.Item>
              <Descriptions.Item label="AI评分">
                {resumeCandidate.score !== null && resumeCandidate.score !== undefined ? (
                  <span style={{ color: resumeCandidate.score >= 70 ? "#52c41a" : resumeCandidate.score >= 50 ? "#fa8c16" : "#ff4d4f", fontWeight: "bold" }}>
                    {resumeCandidate.score}分 {resumeCandidate.recommendation || ""}
                  </span>
                ) : "待打分"}
              </Descriptions.Item>
              {resumeCandidate.skills && (
                <Descriptions.Item label="技能" span={2}>
                  {resumeCandidate.skills.split(/[,，、;；]/).filter(Boolean).map((skill, idx) => (
                    <Tag key={idx} style={{ marginBottom: 2, borderRadius: '20px' }}>{skill.trim()}</Tag>
                  ))}
                </Descriptions.Item>
              )}
            </Descriptions>
            
            {resumeCandidate.score_reason && (
              <Card size="small" title="AI评估理由" style={{ marginBottom: 12 }}>
                <p style={{ margin: 0, color: "#666" }}>{resumeCandidate.score_reason}</p>
              </Card>
            )}
            
            <div style={{ display: "flex", gap: 12, marginBottom: 12 }}>
              {resumeCandidate.score_highlights && (
                <Card size="small" title={<span><StarOutlined style={{ color: "#52c41a", marginRight: 4 }} />亮点</span>} style={{ flex: 1 }}>
                  {resumeCandidate.score_highlights.split("|||").filter(Boolean).map((h, idx) => (
                    <div key={idx} style={{ color: "#52c41a", marginBottom: 4 }}>• {h}</div>
                  ))}
                </Card>
              )}
              {resumeCandidate.score_concerns && (
                <Card size="small" title={<span><WarningOutlined style={{ color: "#faad14", marginRight: 4 }} />疑虑</span>} style={{ flex: 1 }}>
                  {resumeCandidate.score_concerns.split("|||").filter(Boolean).map((c, idx) => (
                    <div key={idx} style={{ color: "#faad14", marginBottom: 4 }}>• {c}</div>
                  ))}
                </Card>
              )}
            </div>
          </>
        )}
        <div style={{ marginTop: 8 }}>
          <h4 style={{ marginBottom: 8 }}>简历原文</h4>
          {resumeLoading ? (
            <div style={{ textAlign: "center", padding: 20 }}><Spin tip="加载中..." /></div>
          ) : (
            <pre style={{ background: "#f5f5f5", padding: 12, borderRadius: 6, maxHeight: 300, overflow: "auto", fontSize: 12, whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
              {resumeContent}
            </pre>
          )}
        </div>
      </Modal>
    </div>
  );
};

export default Candidates;

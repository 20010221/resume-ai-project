import { useState, useEffect, useCallback } from "react";
import {
  Table,
  Tag,
  Button,
  Modal,
  Form,
  Input,
  Select,
  DatePicker,
  Tabs,
  message,
  Space,
  Popconfirm,
  Tooltip,
  Avatar,
  Divider,
  Steps,
  Descriptions,
} from "antd";
import {
  PlusOutlined,
  DeleteOutlined,
  CheckCircleOutlined,
  ScheduleOutlined,
  EditOutlined,
  CalendarOutlined,
  UserOutlined,
  SearchOutlined,
  ReloadOutlined,
  AuditOutlined,
  CloseCircleOutlined,
} from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import { useWebSocket } from "../../hooks/useWebSocket";
import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);
import "../../styles/theme.css";

const { Option } = Select;
const { TextArea } = Input;

const Interviews = () => {
  const [interviews, setInterviews] = useState([]);
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [scheduleModalVisible, setScheduleModalVisible] = useState(false);
  const [resultModalVisible, setResultModalVisible] = useState(false);
  const [approvalModalVisible, setApprovalModalVisible] = useState(false);
  const [scheduleForm] = Form.useForm();
  const [resultForm] = Form.useForm();
  const [approvalForm] = Form.useForm();
  const [currentInterview, setCurrentInterview] = useState(null);
  const [selectedResult, setSelectedResult] = useState(null);
  const [activeTab, setActiveTab] = useState("pending");
  const [currentUser, setCurrentUser] = useState(null);
  const [editingInterview, setEditingInterview] = useState(null);
  const [pendingCandidateName, setPendingCandidateName] = useState("");
  const [onboardingModalVisible, setOnboardingModalVisible] = useState(false);
  const [onboardingForm] = Form.useForm();
  const [currentOnboardingInterview, setCurrentOnboardingInterview] = useState(null);

  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedInterviewer, setSelectedInterviewer] = useState(null);
  const [allInterviewers, setAllInterviewers] = useState([]);
  const [jobInterviewers, setJobInterviewers] = useState([]);
  const [currentJobId, setCurrentJobId] = useState(null);
  const [customInterviewer, setCustomInterviewer] = useState("");
  const [customHR, setCustomHR] = useState("");
  const [allHRs, setAllHRs] = useState([]);

  const sortInterviewsByTime = (interviews) => {
    const now = dayjs();
    return [...interviews].sort((a, b) => {
      if (!a.interview_date && !b.interview_date) return 0;
      if (!a.interview_date) return 1;
      if (!b.interview_date) return -1;
      const timeA = dayjs(a.interview_date);
      const timeB = dayjs(b.interview_date);
      const diffA = Math.abs(timeA.diff(now));
      const diffB = Math.abs(timeB.diff(now));
      return diffA - diffB;
    });
  };

  useEffect(() => {
    const userStr = localStorage.getItem("user");
    if (userStr) {
      setCurrentUser(JSON.parse(userStr));
    }
  }, []);

  const fetchInterviews = useCallback(async () => {
    try {
      setLoading(true);
      const response = await axiosInstance.get("/interviews/");
      setInterviews(response.data);
    } catch (error) {
      console.error("获取面试列表失败:", error);
      message.error("获取面试列表失败");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchCandidates = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/candidates/");
      setCandidates(response.data);
    } catch (error) {
      console.error("获取候选人列表失败:", error);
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

  const fetchAllInterviewers = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/job-interviewers/names");
      setAllInterviewers(response.data || []);
    } catch (error) {
      console.error("获取面试官列表失败:", error);
    }
  }, []);

  const fetchAllHRs = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/hrs/names");
      setAllHRs((response.data || []).map(name => ({ display_name: name })));
    } catch (error) {
      console.error("获取HR列表失败:", error);
    }
  }, []);

  const fetchJobInterviewers = useCallback(async (jobId) => {
    if (!jobId) {
      setJobInterviewers([]);
      return;
    }
    try {
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${jobId}`);
      setJobInterviewers(response.data || []);
    } catch (error) {
      console.error("获取岗位面试官列表失败:", error);
      setJobInterviewers([]);
    }
  }, []);

  useWebSocket({
    'interview_created': () => { fetchInterviews(); fetchCandidates(); },
    'interview_updated': () => { fetchInterviews(); fetchCandidates(); },
    'interview_deleted': () => { fetchInterviews(); fetchCandidates(); },
    'interview_approval_updated': () => { fetchInterviews(); fetchCandidates(); },
  });

  useEffect(() => {
    fetchInterviews();
    fetchCandidates();
    fetchJobs();
    fetchAllInterviewers();
    fetchAllHRs();
  }, [fetchInterviews, fetchCandidates, fetchJobs, fetchAllInterviewers, fetchAllHRs]);

  const pendingInterviews = sortInterviewsByTime(interviews.filter((i) => !i.result));
  const completedInterviews = sortInterviewsByTime(
    interviews.filter((i) => !!i.result && (!i.approval_status || i.approval_status === "approved" || i.approval_status === "rejected"))
  );
  const approvalInterviews = sortInterviewsByTime(
    interviews.filter((i) => i.approval_status && i.approval_status !== "approved" && i.approval_status !== "rejected")
  );

  const interviewCandidateIds = new Set(interviews.filter((i) => !i.result).map((i) => i.candidate_id));
  const passedCandidates = candidates.filter(
    (c) => (c.status === "通过初筛" || c.status === "面试中") && !interviewCandidateIds.has(c.id)
  );

  const getJobTitle = (jobId) => {
    if (!jobId) return "未分配";
    const job = jobs.find((j) => j.id === jobId);
    return job ? job.title : "未知岗位";
  };

  const getCandidateInfo = (candidateId) => {
    const candidate = candidates.find((c) => c.id === candidateId);
    if (!candidate) return { name: `ID: ${candidateId}`, jobTitle: "未知", phone: null, jobId: null };
    return { name: candidate.name, jobTitle: getJobTitle(candidate.job_id), phone: candidate.phone, jobId: candidate.job_id };
  };

  const isPendingSchedule = (record) => {
    return !record.interviewer && !record.interview_date;
  };

  const getCandidateName = (candidateId) => {
    const candidate = candidates.find((c) => c.id === candidateId);
    return candidate ? candidate.name : `ID: ${candidateId}`;
  };

  const handleJobFilterChange = (jobId) => {
    setSelectedJobId(jobId);
    if (jobId) {
      fetchJobInterviewers(jobId);
    } else {
      setJobInterviewers([]);
    }
  };

  const handleResetFilters = () => {
    setSelectedJobId(null);
    setSelectedInterviewer(null);
    setJobInterviewers([]);
  };

  const filterInterviews = (list) => {
    return list.filter((i) => {
      if (selectedJobId) {
        const candidate = candidates.find((c) => c.id === i.candidate_id);
        if (!candidate || candidate.job_id !== selectedJobId) return false;
      }
      if (selectedInterviewer && i.interviewer !== selectedInterviewer) {
        return false;
      }
      return true;
    });
  };

  const filteredPendingInterviews = filterInterviews(pendingInterviews);
  const filteredCompletedInterviews = filterInterviews(completedInterviews);
  const filteredApprovalInterviews = filterInterviews(approvalInterviews);

  const handleScheduleFromPending = async (record) => {
    setEditingInterview(null);
    scheduleForm.resetFields();
    scheduleForm.setFieldsValue({ candidate_id: record.candidate_id });
    const candidate = candidates.find((c) => c.id === record.candidate_id);
    setPendingCandidateName(candidate ? candidate.name : `ID: ${record.candidate_id}`);

    if (candidate?.job_id) {
      setCurrentJobId(candidate.job_id);
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${candidate.job_id}`);
      const interviewers = response.data || [];
      setJobInterviewers(interviewers);
      const defaultInterviewer = interviewers.find(i => i.is_default);
      if (defaultInterviewer) {
        scheduleForm.setFieldsValue({ interviewer: defaultInterviewer.interviewer_name });
      }
    } else {
      setCurrentJobId(null);
      setJobInterviewers([]);
    }
    setScheduleModalVisible(true);
  };

  const handleEditInterview = async (record) => {
    setEditingInterview(record);
    setPendingCandidateName("");
    scheduleForm.setFieldsValue({
      candidate_id: record.candidate_id,
      hr_name: record.hr_name,
      interviewer: record.interviewer,
      interview_date: record.interview_date ? dayjs(record.interview_date, "YYYY-MM-DD HH:mm") : undefined,
      interview_type: record.interview_type,
    });

    const candidate = candidates.find((c) => c.id === record.candidate_id);
    if (candidate?.job_id) {
      setCurrentJobId(candidate.job_id);
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${candidate.job_id}`);
      setJobInterviewers(response.data || []);
    } else {
      setCurrentJobId(null);
      setJobInterviewers([]);
    }
    setScheduleModalVisible(true);
  };

  const handleScheduleSubmit = async (values) => {
    try {
      const submitData = { ...values };
      if (values.interview_date) {
        submitData.interview_date = values.interview_date.format("YYYY-MM-DD HH:mm");
      }
      if (editingInterview) {
        await axiosInstance.put(`/interviews/${editingInterview.id}`, submitData);
        message.success("面试更新成功");
      } else {
        await axiosInstance.post("/interviews/", submitData);
        message.success("面试安排成功");
      }
      setScheduleModalVisible(false);
      scheduleForm.resetFields();
      setEditingInterview(null);
      setPendingCandidateName("");
      setCustomInterviewer("");
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      console.error("操作失败:", error);
      message.error(error.response?.data?.detail || "操作失败");
    }
  };

  const handleResultSubmit = async (values) => {
    try {
      const submitData = { ...values };
      if (values.onboarding_date) {
        delete submitData.onboarding_date;
      }
      await axiosInstance.put(`/interviews/${currentInterview.id}`, submitData);
      message.success("面试结果记录成功");
      setResultModalVisible(false);
      resultForm.resetFields();
      setSelectedResult(null);
      setCurrentInterview(null);
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      console.error("操作失败:", error);
      message.error(error.response?.data?.detail || "操作失败");
    }
  };

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/interviews/${id}`);
      message.success("面试删除成功");
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "删除失败";
      message.error(errorMsg);
      console.error("删除面试失败:", error);
    }
  };

  const openResultModal = (interview) => {
    setCurrentInterview(interview);
    setSelectedResult(interview.result || null);
    resultForm.setFieldsValue({
      feedback: interview.feedback,
      result: interview.result,
      rejection_reason: interview.rejection_reason,
      rejection_details: interview.rejection_details,
    });
    setResultModalVisible(true);
  };

  const openOnboardingModal = (interview) => {
    setCurrentOnboardingInterview(interview);
    onboardingForm.setFieldsValue({
      onboarding_date: interview.onboarding_date ? dayjs(interview.onboarding_date, "YYYY-MM-DD") : undefined,
    });
    setOnboardingModalVisible(true);
  };

  const handleOnboardingSubmit = async (values) => {
    try {
      const submitData = {
        onboarding_date: values.onboarding_date ? values.onboarding_date.format("YYYY-MM-DD") : null,
      };
      await axiosInstance.put(`/interviews/${currentOnboardingInterview.id}`, submitData);
      message.success("入职时间已保存");
      setOnboardingModalVisible(false);
      onboardingForm.resetFields();
      fetchInterviews();
    } catch (error) {
      console.error("保存入职时间失败:", error);
      message.error(error.response?.data?.detail || "保存入职时间失败");
    }
  };

  const handleAddCustomInterviewer = () => {
    if (customInterviewer.trim()) {
      scheduleForm.setFieldsValue({ interviewer: customInterviewer.trim() });
      setCustomInterviewer("");
    }
  };

  const openApprovalModal = (interview) => {
    setCurrentInterview(interview);
    approvalForm.resetFields();
    setApprovalModalVisible(true);
  };

  const handleApprovalSubmit = async (values) => {
    try {
      const { action, comment } = values;
      let endpoint = "";
      const role = currentUser?.role;

      if (currentInterview.approval_status === "pending_hr" && (role === "hr" || role === "admin")) {
        endpoint = `/interviews/${currentInterview.id}/hr-approval`;
      } else if (currentInterview.approval_status === "pending_interviewer" && (role === "director" || role === "admin")) {
        endpoint = `/interviews/${currentInterview.id}/interviewer-approval`;
      } else if (currentInterview.approval_status === "pending_boss" && role === "boss") {
        endpoint = `/interviews/${currentInterview.id}/boss-approval`;
      } else {
        message.error("您没有权限审批此面试");
        return;
      }

      await axiosInstance.put(endpoint, { action, comment });
      message.success(action === "approve" ? "审批通过" : "审批驳回");
      setApprovalModalVisible(false);
      approvalForm.resetFields();
      setCurrentInterview(null);
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      console.error("审批操作失败:", error);
      message.error(error.response?.data?.detail || "审批操作失败");
    }
  };

  const getResultColor = (result) => {
    switch (result) {
      case "面试通过": return "#10B981";
      case "面试未通过": return "#EF4444";
      case "待定": return "#F59E0B";
      default: return "#9CA3AF";
    }
  };

  const getApprovalStatusTag = (approvalStatus) => {
    switch (approvalStatus) {
      case "pending_hr":
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(245,158,11,0.1)', color: '#F59E0B' }}>待HR审批</Tag>;
      case "pending_interviewer":
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(99,102,241,0.1)', color: '#6366F1' }}>待面试官审批</Tag>;
      case "pending_boss":
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(239,68,68,0.1)', color: '#EF4444' }}>待老板审批</Tag>;
      case "approved":
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(16,185,129,0.1)', color: '#10B981' }}>审批通过</Tag>;
      case "rejected":
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(239,68,68,0.1)', color: '#EF4444' }}>审批驳回</Tag>;
      default:
        return null;
    }
  };

  const getApprovalStepCurrent = (approvalStatus) => {
    switch (approvalStatus) {
      case "pending_hr": return 0;
      case "pending_interviewer": return 1;
      case "pending_boss": return 2;
      case "approved": return 3;
      case "rejected": return 3;
      default: return -1;
    }
  };

  const canApprove = (interview) => {
    if (!currentUser) return false;
    const role = currentUser.role;
    if (interview.approval_status === "pending_hr" && (role === "hr" || role === "admin")) return true;
    if (interview.approval_status === "pending_interviewer" && (role === "director" || role === "admin")) return true;
    if (interview.approval_status === "pending_boss" && role === "boss") return true;
    return false;
  };

  const pendingColumns = [
    {
      title: "候选人",
      dataIndex: "candidate_id",
      key: "candidate_id",
      width: 120,
      render: (id) => {
        const info = getCandidateInfo(id);
        return (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Avatar style={{ background: 'linear-gradient(135deg, #3B82F6, #8B5CF6)', fontSize: '12px' }}>
              {info.name.charAt(0)}
            </Avatar>
            <span style={{ fontWeight: 500 }}>{info.name}</span>
          </div>
        );
      },
    },
    {
      title: "联系电话",
      dataIndex: "candidate_id",
      key: "phone",
      width: 120,
      render: (id) => {
        const info = getCandidateInfo(id);
        return info.phone || "-";
      },
    },
    {
      title: "应聘岗位",
      dataIndex: "candidate_id",
      key: "job_title",
      width: 140,
      render: (id) => {
        const info = getCandidateInfo(id);
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6' }}>{info.jobTitle}</Tag>;
      },
    },
    {
      title: "状态",
      key: "status",
      width: 100,
      render: (_, record) => {
        if (isPendingSchedule(record)) {
          return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(245,158,11,0.1)', color: '#F59E0B' }}>待安排</Tag>;
        }
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6' }}>已安排</Tag>;
      },
    },
    {
      title: "HR",
      dataIndex: "hr_name",
      key: "hr_name",
      width: 100,
      render: (val) => val || "-",
    },
    {
      title: "面试官",
      dataIndex: "interviewer",
      key: "interviewer",
      width: 100,
      render: (val) => val || "-",
    },
    {
      title: "面试时间",
      dataIndex: "interview_date",
      key: "interview_date",
      width: 160,
      render: (val) => val || "-",
    },
    {
      title: "面试形式",
      dataIndex: "interview_type",
      key: "interview_type",
      width: 100,
      render: (val) => val ? <Tag style={{ borderRadius: '20px' }}>{val}</Tag> : "-",
    },
    {
      title: "操作",
      key: "action",
      width: 120,
      render: (_, record) => (
        <Space size="small">
          {isPendingSchedule(record) ? (
            <Tooltip title="安排面试">
              <Button type="primary" size="small" icon={<ScheduleOutlined />} className="btn-gradient" onClick={() => handleScheduleFromPending(record)} style={{ fontSize: '12px', padding: '2px 8px' }}>安排面试</Button>
            </Tooltip>
          ) : (
            <Tooltip title="编辑">
              <Button type="text" icon={<EditOutlined />} size="small" onClick={() => handleEditInterview(record)} />
            </Tooltip>
          )}
          <Popconfirm title="确定删除该面试记录？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
            <Tooltip title="删除">
              <Button type="text" danger icon={<DeleteOutlined />} size="small" />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const completedColumns = [
    {
      title: "候选人",
      dataIndex: "candidate_id",
      key: "candidate_id",
      width: 120,
      render: (id) => {
        const info = getCandidateInfo(id);
        return info.name;
      },
    },
    {
      title: "联系电话",
      dataIndex: "candidate_id",
      key: "phone",
      width: 120,
      render: (id) => {
        const info = getCandidateInfo(id);
        return info.phone || "-";
      },
    },
    {
      title: "应聘岗位",
      dataIndex: "candidate_id",
      key: "job_title",
      width: 140,
      render: (id) => {
        const info = getCandidateInfo(id);
        return <Tag>{info.jobTitle}</Tag>;
      },
    },
    {
      title: "HR",
      dataIndex: "hr_name",
      key: "hr_name",
      width: 100,
    },
    {
      title: "面试官",
      dataIndex: "interviewer",
      key: "interviewer",
      width: 100,
    },
    {
      title: "面试时间",
      dataIndex: "interview_date",
      key: "interview_date",
      width: 160,
      render: (val) => val || "-",
    },
    {
      title: "面试形式",
      dataIndex: "interview_type",
      key: "interview_type",
      width: 100,
      render: (val) => val ? <Tag>{val}</Tag> : "-",
    },
    {
      title: "面试结果",
      dataIndex: "result",
      key: "result",
      width: 110,
      render: (result) =>
        result ? <Tag color={getResultColor(result)}>{result}</Tag> : "-",
    },
    {
      title: "审批状态",
      dataIndex: "approval_status",
      key: "approval_status",
      width: 110,
      render: (status) => getApprovalStatusTag(status),
    },
    {
      title: "面试评价",
      key: "evaluation",
      width: 300,
      ellipsis: true,
      render: (_, record) => {
        const parts = [];
        if (record.feedback) {
          const interviewerName = record.interviewer || "面试官";
          parts.push(`${interviewerName}: ${record.feedback}`);
        }
        if (record.hr_approval_comment) {
          const hrName = record.hr_approved_by || "HR";
          parts.push(`${hrName}: ${record.hr_approval_comment}`);
        }
        if (record.interviewer_approval_comment) {
          const interviewerApproverName = record.interviewer_approved_by || "面试官";
          parts.push(`${interviewerApproverName}: ${record.interviewer_approval_comment}`);
        }
        return parts.length > 0 ? (
          <div style={{ whiteSpace: 'pre-wrap' }}>{parts.join('\n')}</div>
        ) : "-";
      },
    },
    {
      title: "入职时间",
      dataIndex: "onboarding_date",
      key: "onboarding_date",
      width: 140,
      render: (val, record) => {
        if (val) return val;
        if (record.approval_status === "approved" && currentUser?.role === "hr") {
          return (
            <Button size="small" type="link" onClick={() => openOnboardingModal(record)}>
              填写入职时间
            </Button>
          );
        }
        return "-";
      },
    },
    {
      title: "操作",
      key: "action",
      width: 120,
      render: (_, record) => (
        <Space size="small">
          {(currentUser?.role === "director" || currentUser?.role === "boss" || currentUser?.role === "admin") && !record.approval_status && (
            <Tooltip title="面试结果">
              <Button type="text" icon={<CheckCircleOutlined />} size="small" onClick={() => openResultModal(record)} />
            </Tooltip>
          )}
          <Popconfirm title="确定删除该面试记录？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
            <Tooltip title="删除">
              <Button type="text" danger icon={<DeleteOutlined />} size="small" />
            </Tooltip>
          </Popconfirm>
        </Space>
      ),
    },
  ];

  const approvalColumns = [
    {
      title: "候选人",
      dataIndex: "candidate_id",
      key: "candidate_id",
      width: 120,
      render: (id) => {
        const info = getCandidateInfo(id);
        return (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Avatar style={{ background: 'linear-gradient(135deg, #3B82F6, #8B5CF6)', fontSize: '12px' }}>
              {info.name.charAt(0)}
            </Avatar>
            <span style={{ fontWeight: 500 }}>{info.name}</span>
          </div>
        );
      },
    },
    {
      title: "应聘岗位",
      dataIndex: "candidate_id",
      key: "job_title",
      width: 140,
      render: (id) => {
        const info = getCandidateInfo(id);
        return <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6' }}>{info.jobTitle}</Tag>;
      },
    },
    {
      title: "HR",
      dataIndex: "hr_name",
      key: "hr_name",
      width: 100,
      render: (val) => val || "-",
    },
    {
      title: "面试官",
      dataIndex: "interviewer",
      key: "interviewer",
      width: 100,
      render: (val) => val || "-",
    },
    {
      title: "面试结果",
      dataIndex: "result",
      key: "result",
      width: 100,
      render: (result) =>
        result ? <Tag color={getResultColor(result)}>{result}</Tag> : "-",
    },
    {
      title: "审批进度",
      key: "approval_progress",
      width: 280,
      render: (_, record) => {
        const current = getApprovalStepCurrent(record.approval_status);
        return (
          <Steps
            size="small"
            current={current}
            items={[
              {
                title: "HR",
                description: record.hr_approved_by
                  ? `${record.hr_approved_by}`
                  : record.approval_status === "pending_hr" ? "待审批" : "",
                status: record.hr_approved_by
                  ? (record.approval_status === "rejected" && !record.director_approved_by ? "error" : "finish")
                  : (record.approval_status === "pending_hr" ? "process" : "wait"),
              },
              {
                title: "面试官",
                description: record.interviewer_approved_by
                  ? `${record.interviewer_approved_by}`
                  : record.approval_status === "pending_interviewer" ? "待审批" : "",
                status: record.interviewer_approved_by
                  ? (record.approval_status === "rejected" && !record.boss_approved_by ? "error" : "finish")
                  : (record.approval_status === "pending_interviewer" ? "process" : "wait"),
              },
              {
                title: "老板",
                description: record.boss_approved_by
                  ? `${record.boss_approved_by}`
                  : record.approval_status === "pending_boss" ? "待审批" : "",
                status: record.boss_approved_by
                  ? "finish"
                  : (record.approval_status === "pending_boss" ? "process" : "wait"),
              },
            ]}
          />
        );
      },
    },
    {
      title: "当前状态",
      dataIndex: "approval_status",
      key: "approval_status",
      width: 110,
      render: (status) => getApprovalStatusTag(status),
    },
    {
      title: "操作",
      key: "action",
      width: 120,
      render: (_, record) => (
        <Space size="small">
          {canApprove(record) && (
            <Tooltip title="审批">
              <Button type="primary" size="small" icon={<AuditOutlined />} onClick={() => openApprovalModal(record)} style={{ fontSize: '12px', padding: '2px 8px' }}>
                审批
              </Button>
            </Tooltip>
          )}
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h1 className="page-title">面试管理</h1>
        <p className="page-subtitle">安排和管理候选人面试</p>
      </div>

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <Space size="middle" wrap>
          <Select
            placeholder="按岗位筛选"
            style={{ width: 200 }}
            allowClear
            value={selectedJobId}
            onChange={handleJobFilterChange}
          >
            {jobs.map(job => (
              <Option key={job.id} value={job.id}>{job.title}</Option>
            ))}
          </Select>
          <Select
            placeholder="按面试官筛选"
            style={{ width: 200 }}
            allowClear
            value={selectedInterviewer}
            onChange={setSelectedInterviewer}
          >
            {allInterviewers.map(name => (
              <Option key={name} value={name}>{name}</Option>
            ))}
          </Select>
          <Button icon={<ReloadOutlined />} onClick={handleResetFilters}>重置筛选</Button>
        </Space>
      </div>

      <Tabs
        activeKey={activeTab}
        onChange={setActiveTab}
        items={[
          {
            key: "pending",
            label: (
              <span>
                <CalendarOutlined style={{ marginRight: 6 }} />
                未面试 ({filteredPendingInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredPendingInterviews}
                  columns={pendingColumns}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无待面试记录" }}
                  scroll={{ x: 1000 }}
                />
              </div>
            ),
          },
          {
            key: "approval",
            label: (
              <span>
                <AuditOutlined style={{ marginRight: 6 }} />
                待审批 ({filteredApprovalInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredApprovalInterviews}
                  columns={approvalColumns}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无待审批记录" }}
                  scroll={{ x: 1100 }}
                />
              </div>
            ),
          },
          {
            key: "completed",
            label: (
              <span>
                <CheckCircleOutlined style={{ marginRight: 6 }} />
                已面试 ({filteredCompletedInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredCompletedInterviews}
                  columns={completedColumns}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无已面试记录" }}
                  scroll={{ x: 1200 }}
                />
              </div>
            ),
          },
        ]}
      />

      <Modal
        title={editingInterview ? "编辑面试" : `安排面试 - ${pendingCandidateName}`}
        open={scheduleModalVisible}
        onCancel={() => { setScheduleModalVisible(false); setEditingInterview(null); setPendingCandidateName(""); setCustomInterviewer(""); }}
        footer={null}
        width={600}
      >
        <Form form={scheduleForm} layout="vertical" onFinish={handleScheduleSubmit}>
          {!editingInterview ? (
            <>
              <Form.Item label="候选人">
                <Input value={pendingCandidateName} disabled />
              </Form.Item>
              <Form.Item name="candidate_id" hidden>
                <Input />
              </Form.Item>
            </>
          ) : (
            <Form.Item name="candidate_id" label="候选人" rules={[{ required: true, message: "请选择候选人" }]}>
              <Select
                placeholder="请选择候选人"
                showSearch
                optionFilterProp="children"
              >
                {candidates.map((candidate) => (
                  <Option key={candidate.id} value={candidate.id}>
                    {candidate.name} - {getJobTitle(candidate.job_id)}
                  </Option>
                ))}
              </Select>
            </Form.Item>
          )}
          <Form.Item name="hr_name" label="HR" rules={[{ required: true, message: "请选择或输入HR" }]}>
            <Select
              placeholder="请选择或输入HR"
              showSearch
              allowClear
              optionFilterProp="children"
              filterOption={(input, option) =>
                option.children?.toString().toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
              dropdownRender={(menu) => (
                <>
                  {menu}
                  <Divider style={{ margin: '8px 0' }} />
                  <Space style={{ padding: '8px' }}>
                    <Input
                      placeholder="手动输入HR"
                      value={customHR}
                      onChange={(e) => setCustomHR(e.target.value)}
                      style={{ width: 150 }}
                    />
                    <Button type="link" onClick={() => {
                      if (customHR.trim()) {
                        scheduleForm.setFieldsValue({ hr_name: customHR.trim() });
                        setCustomHR("");
                      }
                    }}>使用</Button>
                  </Space>
                </>
              )}
            >
              {allHRs.map(hr => (
                <Option key={hr.id || hr.display_name} value={hr.display_name}>
                  {hr.display_name}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="interviewer" label="面试官" rules={[{ required: true, message: "请选择或输入面试官" }]}>
            <Select
              placeholder="请选择或输入面试官"
              showSearch
              allowClear
              optionFilterProp="children"
              filterOption={(input, option) =>
                option.children?.toString().toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
              dropdownRender={(menu) => (
                <>
                  {menu}
                  <Divider style={{ margin: '8px 0' }} />
                  <Space style={{ padding: '8px' }}>
                    <Input
                      placeholder="手动输入面试官"
                      value={customInterviewer}
                      onChange={(e) => setCustomInterviewer(e.target.value)}
                      style={{ width: 150 }}
                    />
                    <Button type="link" onClick={handleAddCustomInterviewer}>使用</Button>
                  </Space>
                </>
              )}
            >
              {jobInterviewers.map(item => (
                <Option key={item.id} value={item.interviewer_name}>
                  {item.interviewer_name}
                  {item.is_default && <Tag color="blue" style={{ marginLeft: 8, fontSize: '10px' }}>默认</Tag>}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="interview_date" label="面试时间" rules={[{ required: true, message: "请选择面试时间" }]}>
            <DatePicker showTime format="YYYY-MM-DD HH:mm" placeholder="请选择面试时间" style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="interview_type" label="面试形式" rules={[{ required: true, message: "请选择面试形式" }]}>
            <Select placeholder="请选择面试形式">
              <Option value="线下面试">线下面试</Option>
              <Option value="视频面试">视频面试</Option>
            </Select>
          </Form.Item>
          <Form.Item style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => setScheduleModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit">确定</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="面试结果"
        open={resultModalVisible}
        onCancel={() => { setResultModalVisible(false); setSelectedResult(null); setCurrentInterview(null); }}
        footer={null}
        width={600}
      >
        <div style={{ marginBottom: 16, padding: 12, background: '#f0f5ff', borderRadius: 8 }}>
          <p style={{ margin: 0, color: '#1890ff', fontSize: 13 }}>
            ℹ️ 录入"面试通过"或"待定"后，将进入多级审批流程：HR审批 → 面试官审批 → 老板审批。只有老板审批通过后，HR才能填写入职时间。
          </p>
        </div>
        <Form form={resultForm} layout="vertical" onFinish={handleResultSubmit}>
          <Form.Item name="feedback" label="面试评价">
            <Input.TextArea rows={4} placeholder="请输入面试评价与简要评语" />
          </Form.Item>
          <Form.Item name="result" label="面试结果">
            <Select placeholder="请选择面试结果" onChange={(value) => setSelectedResult(value)} allowClear>
              <Option value="面试通过">面试通过</Option>
              <Option value="待定">待定</Option>
              <Option value="面试未通过">面试未通过</Option>
            </Select>
          </Form.Item>
          {selectedResult === "面试未通过" && (
            <>
              <Form.Item name="rejection_reason" label="未通过原因" rules={[{ required: true, message: "请选择未通过原因" }]}>
                <Select placeholder="请选择未通过原因">
                  <Option value="技能不匹配">技能不匹配</Option>
                  <Option value="经验不足">经验不足</Option>
                  <Option value="稳定性不足">稳定性不足</Option>
                  <Option value="薪资期望不符">薪资期望不符</Option>
                  <Option value="沟通问题">沟通问题</Option>
                  <Option value="其他">其他</Option>
                </Select>
              </Form.Item>
              <Form.Item name="rejection_details" label="补充说明">
                <Input.TextArea rows={3} placeholder="请填写补充说明（选填）" />
              </Form.Item>
            </>
          )}
          <Form.Item style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => { setResultModalVisible(false); setSelectedResult(null); }}>取消</Button>
            <Button type="primary" htmlType="submit">确定</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="面试审批"
        open={approvalModalVisible}
        onCancel={() => { setApprovalModalVisible(false); setCurrentInterview(null); }}
        footer={null}
        width={700}
      >
        {currentInterview && (
          <>
            <Descriptions bordered size="small" column={2} style={{ marginBottom: 16 }}>
              <Descriptions.Item label="候选人">{getCandidateName(currentInterview.candidate_id)}</Descriptions.Item>
              <Descriptions.Item label="应聘岗位">{getCandidateInfo(currentInterview.candidate_id).jobTitle}</Descriptions.Item>
              <Descriptions.Item label="面试官">{currentInterview.interviewer || "-"}</Descriptions.Item>
              <Descriptions.Item label="面试时间">{currentInterview.interview_date || "-"}</Descriptions.Item>
              <Descriptions.Item label="面试结果">
                <Tag color={getResultColor(currentInterview.result)}>{currentInterview.result}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="面试形式">{currentInterview.interview_type || "-"}</Descriptions.Item>
              <Descriptions.Item label="面试评价" span={2}>{currentInterview.feedback || "-"}</Descriptions.Item>
            </Descriptions>

            <div style={{ marginBottom: 16 }}>
              <h4 style={{ marginBottom: 12 }}>审批进度</h4>
              <Steps
                size="small"
                current={getApprovalStepCurrent(currentInterview.approval_status)}
                items={[
                  {
                    title: "HR审批",
                    description: currentInterview.hr_approved_by
                      ? `${currentInterview.hr_approved_by} 已通过`
                      : currentInterview.approval_status === "pending_hr" ? "待审批" : "",
                  },
                  {
                    title: "面试官审批",
                    description: currentInterview.interviewer_approved_by
                      ? `${currentInterview.interviewer_approved_by} 已通过`
                      : currentInterview.approval_status === "pending_interviewer" ? "待审批" : "",
                  },
                  {
                    title: "老板审批",
                    description: currentInterview.boss_approved_by
                      ? `${currentInterview.boss_approved_by} 已通过`
                      : currentInterview.approval_status === "pending_boss" ? "待审批" : "",
                  },
                ]}
              />
            </div>

            {(currentInterview.hr_approved_by || currentInterview.interviewer_approved_by || currentInterview.boss_approved_by) && (
              <div style={{ marginBottom: 16, padding: 12, background: '#fafafa', borderRadius: 8 }}>
                <h4 style={{ marginBottom: 8 }}>审批记录</h4>
                {currentInterview.hr_approved_by && (
                  <div style={{ marginBottom: 4, fontSize: 13 }}>
                    <Tag color="green" style={{ marginRight: 4 }}>HR</Tag>
                    {currentInterview.hr_approved_by} · {currentInterview.hr_approved_at ? dayjs.utc(currentInterview.hr_approved_at).local().format("YYYY-MM-DD HH:mm") : ""}
                    {currentInterview.hr_approval_comment && <span style={{ color: '#666', marginLeft: 8 }}>「{currentInterview.hr_approval_comment}」</span>}
                  </div>
                )}
                {currentInterview.interviewer_approved_by && (
                  <div style={{ marginBottom: 4, fontSize: 13 }}>
                    <Tag color="blue" style={{ marginRight: 4 }}>面试官</Tag>
                    {currentInterview.interviewer_approved_by} · {currentInterview.interviewer_approved_at ? dayjs.utc(currentInterview.interviewer_approved_at).local().format("YYYY-MM-DD HH:mm") : ""}
                    {currentInterview.interviewer_approval_comment && <span style={{ color: '#666', marginLeft: 8 }}>「{currentInterview.interviewer_approval_comment}」</span>}
                  </div>
                )}
                {currentInterview.boss_approved_by && (
                  <div style={{ marginBottom: 4, fontSize: 13 }}>
                    <Tag color="red" style={{ marginRight: 4 }}>老板</Tag>
                    {currentInterview.boss_approved_by} · {currentInterview.boss_approved_at ? dayjs.utc(currentInterview.boss_approved_at).local().format("YYYY-MM-DD HH:mm") : ""}
                    {currentInterview.boss_approval_comment && <span style={{ color: '#666', marginLeft: 8 }}>「{currentInterview.boss_approval_comment}」</span>}
                  </div>
                )}
              </div>
            )}

            <Form form={approvalForm} layout="vertical" onFinish={handleApprovalSubmit}>
              <Form.Item name="action" label="审批操作" rules={[{ required: true, message: "请选择审批操作" }]}>
                <Select placeholder="请选择审批操作">
                  <Option value="approve">通过</Option>
                  <Option value="reject">驳回</Option>
                </Select>
              </Form.Item>
              <Form.Item name="comment" label="审批意见">
                <TextArea rows={3} placeholder="请输入审批意见（选填）" />
              </Form.Item>
              <Form.Item style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                <Button onClick={() => { setApprovalModalVisible(false); setCurrentInterview(null); }}>取消</Button>
                <Button type="primary" htmlType="submit">提交</Button>
              </Form.Item>
            </Form>
          </>
        )}
      </Modal>

      <Modal
        title="填写入职时间"
        open={onboardingModalVisible}
        onCancel={() => { setOnboardingModalVisible(false); onboardingForm.resetFields(); }}
        footer={null}
        width={400}
      >
        <Form form={onboardingForm} onFinish={handleOnboardingSubmit} layout="vertical">
          <Form.Item name="onboarding_date" label="入职时间" rules={[{ required: true, message: "请选择入职时间" }]}>
            <DatePicker format="YYYY-MM-DD" placeholder="请选择入职时间" style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => { setOnboardingModalVisible(false); onboardingForm.resetFields(); }}>取消</Button>
            <Button type="primary" htmlType="submit">确定</Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
};

export default Interviews;

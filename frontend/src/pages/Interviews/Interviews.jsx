import { useState, useEffect, useCallback, useMemo } from "react";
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
  App,
  Space,
  Popconfirm,
  Tooltip,
  Avatar,
  Divider,
  Steps,
  Descriptions,
  Radio,
  Checkbox,
  Alert,
  InputNumber,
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
  LinkOutlined,
  CopyOutlined,
  ClockCircleOutlined,
  BellOutlined,
} from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import { useMessage } from "../../hooks/useMessage";
import { useWebSocket } from "../../hooks/useWebSocket";
import { useData } from "../../contexts/DataContext";
import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);
import "../../styles/theme.css";

const { Option } = Select;
const { TextArea } = Input;

const Interviews = () => {
  const message = useMessage();
  const { jobs, interviewerNames: allInterviewers, hrNames: allHRs, refreshInterviewerNames, refreshHrNames } = useData();
  const [interviews, setInterviews] = useState([]);
  const [candidates, setCandidates] = useState([]);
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
  const [retestModalVisible, setRetestModalVisible] = useState(false);
  const [retestForm] = Form.useForm();
  const [currentRetestInterview, setCurrentRetestInterview] = useState(null);

  const [jobInterviewers, setJobInterviewers] = useState([]);
  const [currentJobId, setCurrentJobId] = useState(null);
  const [customHR, setCustomHR] = useState("");
  const [customInterviewer, setCustomInterviewer] = useState("");
  const [cancelModalVisible, setCancelModalVisible] = useState(false);
  const [currentCancelInterview, setCurrentCancelInterview] = useState(null);
  const [selectedDateRange, setSelectedDateRange] = useState(null);
  const [selectedCandidateName, setSelectedCandidateName] = useState("");
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedInterviewers, setSelectedInterviewers] = useState([]);
  const [editingStatusInterviewId, setEditingStatusInterviewId] = useState(null);
  const [showReminder, setShowReminder] = useState(true);
  const [selectedInterviewStatuses, setSelectedInterviewStatuses] = useState([]);
  const [selectedInterviewType, setSelectedInterviewType] = useState(null);
  const [showStatusNoteModal, setShowStatusNoteModal] = useState(false);
  const [pendingStatusInterview, setPendingStatusInterview] = useState(null);
  const [statusNoteForm] = Form.useForm();
  const [interviewTypeDisabled, setInterviewTypeDisabled] = useState(false);

  const [scheduleReminderMinutes, setScheduleReminderMinutes] = useState(60);
  const [interviewReminderHours, setInterviewReminderHours] = useState(1);
  const [scheduleReminderModalVisible, setScheduleReminderModalVisible] = useState(false);
  const [interviewReminderModalVisible, setInterviewReminderModalVisible] = useState(false);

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

  const fetchReminderSettings = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/settings/");
      const systemSettings = response.data.system || {};
      setScheduleReminderMinutes(systemSettings.interview_schedule_reminder_minutes || 60);
      setInterviewReminderHours(systemSettings.interview_reminder_hours || 1);
    } catch (error) {
      console.error("获取提醒设置失败:", error);
    }
  }, []);

  useEffect(() => {
    fetchReminderSettings();
  }, [fetchReminderSettings]);

  const handleSaveScheduleReminder = async () => {
    try {
      const response = await axiosInstance.get("/settings/");
      const settings = response.data;
      if (!settings.system) {
        settings.system = {};
      }
      settings.system.interview_schedule_reminder_minutes = scheduleReminderMinutes;
      await axiosInstance.post("/settings/", settings);
      setScheduleReminderModalVisible(false);
      message.success("面试安排提醒设置成功");
    } catch (error) {
      console.error("保存面试安排提醒设置失败:", error);
      message.error("设置失败");
    }
  };

  const handleSaveInterviewReminder = async () => {
    try {
      const response = await axiosInstance.get("/settings/");
      const settings = response.data;
      if (!settings.system) {
        settings.system = {};
      }
      settings.system.interview_reminder_hours = interviewReminderHours;
      await axiosInstance.post("/settings/", settings);
      setInterviewReminderModalVisible(false);
      message.success("面试提醒设置成功");
    } catch (error) {
      console.error("保存面试提醒设置失败:", error);
      message.error("设置失败");
    }
  };

  const fetchInterviews = useCallback(async () => {
    try {
      setLoading(true);
      const response = await axiosInstance.get("/interviews/", { params: { page_size: 50 } });
      const data = response.data;
      if (data && Array.isArray(data.items)) {
        setInterviews(data.items);
      } else {
        setInterviews(Array.isArray(data) ? data : []);
      }
    } catch (error) {
      console.error("获取面试列表失败:", error);
      message.error("获取面试列表失败");
    } finally {
      setLoading(false);
    }
  }, []);

  const fetchCandidates = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/candidates/", { params: { page_size: 200 } });
      const data = response.data;
      if (data && Array.isArray(data.items)) {
        setCandidates(data.items);
      } else {
        setCandidates(Array.isArray(data) ? data : []);
      }
    } catch (error) {
      console.error("获取候选人列表失败:", error);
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
    Promise.all([fetchInterviews(), fetchCandidates()])
  }, [fetchInterviews, fetchCandidates]);

  const pendingInterviews = useMemo(() => sortInterviewsByTime(interviews.filter((i) => !i.result)), [interviews]);
  const completedInterviews = useMemo(() => sortInterviewsByTime(
    interviews.filter((i) => !!i.result && (!i.approval_status || i.approval_status === "approved" || i.approval_status === "rejected"))
  ), [interviews]);
  const approvalInterviews = useMemo(() => sortInterviewsByTime(
    interviews.filter((i) => i.approval_status && i.approval_status !== "approved" && i.approval_status !== "rejected")
  ), [interviews]);

  const pendingRetestInterviews = useMemo(() => sortInterviewsByTime(
    interviews.filter((i) =>
      i.interview_round !== "复试" &&
      i.result === "面试通过" &&
      i.retest_status === "待复试"
    )
  ), [interviews]);

  const retestApprovalInterviews = useMemo(() => sortInterviewsByTime(
    interviews.filter((i) =>
      i.interview_round === "复试" &&
      i.approval_status &&
      i.approval_status !== "approved" &&
      i.approval_status !== "rejected"
    )
  ), [interviews]);

  const completedRetestInterviews = useMemo(() => sortInterviewsByTime(
    interviews.filter((i) =>
      i.interview_round === "复试" &&
      (i.approval_status === "approved" || i.approval_status === "rejected")
    )
  ), [interviews]);

  const pendingScheduleCount = pendingInterviews.filter(
    (i) => i.interview_status === "待安排" || !i.interview_status
  ).length;
  const alternativeScheduleCount = pendingInterviews.filter(
    (i) => i.interview_status === "可安排备选"
  ).length;

  const interviewCandidateIds = new Set(interviews.filter((i) => !i.result).map((i) => i.candidate_id));
  const passedCandidates = candidates.filter(
    (c) => (c.status === "通过初筛" || c.status === "面试中") && !interviewCandidateIds.has(c.id)
  );

  const currentUserRole = currentUser?.role;
  const canViewCompensation = currentUserRole === "boss" || currentUserRole === "admin" || currentUserRole === "director";
  const canViewInterviewReminder = currentUserRole === "hr";

  const getJobTitle = (jobId) => {
    if (!jobId) return "未分配";
    const job = jobs.find((j) => String(j.id) === String(jobId));
    return job ? job.title : "未知岗位";
  };

  const getCandidateInfo = (candidateId) => {
    const candidate = candidates.find((c) => String(c.id) === String(candidateId));
    if (!candidate) return { name: `候选人 #${candidateId}`, jobTitle: "未知", phone: null, jobId: null };
    return { name: candidate.name, jobTitle: getJobTitle(candidate.job_id), phone: candidate.phone, jobId: candidate.job_id };
  };

  const checkInterviewRounds = (jobId) => {
    if (!jobId) {
      setInterviewTypeDisabled(false);
      return;
    }
    const job = jobs.find((j) => j.id === jobId);
    if (job && job.interview_rounds === "only_initial") {
      setInterviewTypeDisabled(true);
      scheduleForm.setFieldsValue({ interview_type: "初试" });
    } else {
      setInterviewTypeDisabled(false);
    }
  };

  const isPendingSchedule = (record) => {
    return !record.interviewer && !record.interview_date;
  };

  const getCandidateName = (candidateId) => {
    const candidate = candidates.find((c) => c.id === candidateId);
    return candidate ? candidate.name : `ID: ${candidateId}`;
  };

  const handleResetFilters = () => {
    setSelectedDateRange(null);
    setSelectedCandidateName("");
    setSelectedJobId(null);
    setSelectedInterviewers([]);
    setSelectedInterviewStatuses([]);
    setSelectedInterviewType(null);
  };

  const filterInterviews = (list) => {
    return list.filter((i) => {
      if (selectedDateRange && selectedDateRange[0] && selectedDateRange[1]) {
        if (i.interview_date) {
          const interviewDate = dayjs(i.interview_date);
          const startDate = selectedDateRange[0].startOf('day');
          const endDate = selectedDateRange[1].endOf('day');
          if (interviewDate.isBefore(startDate) || interviewDate.isAfter(endDate)) {
            return false;
          }
        } else {
          return false;
        }
      }
      if (selectedCandidateName && selectedCandidateName.trim()) {
        const candidate = candidates.find((c) => c.id === i.candidate_id);
        if (!candidate || !candidate.name.toLowerCase().includes(selectedCandidateName.trim().toLowerCase())) {
          return false;
        }
      }
      if (selectedJobId) {
        const candidate = candidates.find((c) => c.id === i.candidate_id);
        if (!candidate || candidate.job_id !== selectedJobId) {
          return false;
        }
      }
      if (selectedInterviewers.length > 0) {
        const interviewerNames = i.interviewer ? i.interviewer.split("、") : [];
        const hasMatch = selectedInterviewers.some(sel => interviewerNames.includes(sel));
        if (!hasMatch) {
          return false;
        }
      }
      if (selectedInterviewStatuses.length > 0) {
        const status = i.interview_status || "待安排";
        if (!selectedInterviewStatuses.includes(status)) {
          return false;
        }
      }
      if (selectedInterviewType) {
        const type = i.interview_type || "初试";
        if (type !== selectedInterviewType) {
          return false;
        }
      }
      return true;
    });
  };

  const filteredPendingInterviews = useMemo(() => filterInterviews(pendingInterviews), [pendingInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);
  const filteredCompletedInterviews = useMemo(() => filterInterviews(completedInterviews), [completedInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);
  const filteredApprovalInterviews = useMemo(() => filterInterviews(approvalInterviews), [approvalInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);
  const filteredPendingRetestInterviews = useMemo(() => filterInterviews(pendingRetestInterviews), [pendingRetestInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);
  const filteredRetestApprovalInterviews = useMemo(() => filterInterviews(retestApprovalInterviews), [retestApprovalInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);
  const filteredCompletedRetestInterviews = useMemo(() => filterInterviews(completedRetestInterviews), [completedRetestInterviews, selectedDateRange, selectedCandidateName, selectedJobId, selectedInterviewers, selectedInterviewStatuses, selectedInterviewType]);

  const handleScheduleFromPending = async (record) => {
    setEditingInterview(null);
    scheduleForm.resetFields();
    setInterviewTypeDisabled(true);
    scheduleForm.setFieldsValue({ candidate_id: record.candidate_id, interview_type: "初试", interview_format: "线下", reminder_enabled: false });
    const candidate = candidates.find((c) => c.id === record.candidate_id);
    setPendingCandidateName(candidate ? candidate.name : `ID: ${record.candidate_id}`);

    if (candidate?.job_id) {
      setCurrentJobId(candidate.job_id);
      checkInterviewRounds(candidate.job_id);
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${candidate.job_id}&include_general=true`);
      const allJobInterviewers = response.data || [];
      setJobInterviewers(allJobInterviewers);
      const initial = allJobInterviewers.filter(i => i.interviewer_type === "初试面试官" && i.job_id === candidate.job_id);
      if (initial.length > 0) {
        scheduleForm.setFieldsValue({ interviewers: initial.map(i => i.interviewer_name) });
      }
    } else {
      setCurrentJobId(null);
      setInterviewTypeDisabled(false);
      const response = await axiosInstance.get("/job-interviewers/");
      setJobInterviewers(response.data || []);
    }
    setScheduleModalVisible(true);
  };

  const handleEditInterview = async (record) => {
    setEditingInterview(record);
    setPendingCandidateName("");
    scheduleForm.setFieldsValue({
      candidate_id: record.candidate_id,
      hr_name: record.hr_name,
      interviewers: record.interviewers || [],
      interview_date: record.interview_date ? dayjs(record.interview_date, "YYYY-MM-DD HH:mm") : undefined,
      interview_type: record.interview_type || "初试",
      interview_format: record.interview_format || "线下",
      meeting_link: record.meeting_link,
      reminder_enabled: record.reminder_enabled || false,
      reminder_date: record.reminder_date ? dayjs(record.reminder_date, "YYYY-MM-DD HH:mm") : undefined,
      available_time_note: record.available_time_note,
      status_note: record.status_note,
    });

    const candidate = candidates.find((c) => c.id === record.candidate_id);
    if (candidate?.job_id) {
      setCurrentJobId(candidate.job_id);
      checkInterviewRounds(candidate.job_id);
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${candidate.job_id}&include_general=true`);
      const allJobInterviewers = response.data || [];
      setJobInterviewers(allJobInterviewers);
    } else {
      setCurrentJobId(null);
      setInterviewTypeDisabled(false);
      const response = await axiosInstance.get("/job-interviewers/");
      setJobInterviewers(response.data || []);
    }
    setScheduleModalVisible(true);
  };

  const handleScheduleRetest = async (record) => {
    setCurrentRetestInterview(record);
    retestForm.resetFields();
    const candidate = candidates.find((c) => c.id === record.candidate_id);
    const candidateName = candidate ? candidate.name : `ID: ${record.candidate_id}`;

    if (candidate?.job_id) {
      const response = await axiosInstance.get(`/job-interviewers/?job_id=${candidate.job_id}&include_general=true`);
      const allJobInterviewers = response.data || [];
      const retestInterviewers = allJobInterviewers.filter(i => i.interviewer_type === "复试面试官" && i.job_id === candidate.job_id);
      setJobInterviewers(allJobInterviewers);
      if (retestInterviewers.length > 0) {
        retestForm.setFieldsValue({ interviewers: retestInterviewers.map(i => i.interviewer_name) });
      }
    } else {
      const response = await axiosInstance.get("/job-interviewers/");
      setJobInterviewers(response.data || []);
    }
    setRetestModalVisible(true);
  };

  const handleRetestSubmit = async (values) => {
    try {
      const submitData = { ...values };
      if (values.interview_date) {
        submitData.interview_date = values.interview_date.format("YYYY-MM-DD HH:mm");
      }
      if (values.reminder_date) {
        submitData.reminder_date = values.reminder_date.format("YYYY-MM-DD HH:mm");
      }
      const interviewers = values.interviewers || [];
      submitData.interviewer = interviewers.join("、");
      submitData.interview_format = values.interview_format || "线下";

      await axiosInstance.post(`/interviews/${currentRetestInterview.id}/schedule-retest`, submitData);
      message.success("复试安排成功");
      setRetestModalVisible(false);
      retestForm.resetFields();
      setCurrentRetestInterview(null);
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      console.error("安排复试失败:", error);
      message.error(error.response?.data?.detail || "安排复试失败");
    }
  };

  const handleScheduleSubmit = async (values) => {
    try {
      const submitData = { ...values };
      if (values.interview_date) {
        submitData.interview_date = values.interview_date.format("YYYY-MM-DD HH:mm");
      }
      if (values.reminder_date) {
        submitData.reminder_date = values.reminder_date.format("YYYY-MM-DD HH:mm");
      }
      const interviewers = values.interviewers || [];
      submitData.interviewer = interviewers.join("、");
      submitData.interview_type = values.interview_type || "初试";
      submitData.interview_format = values.interview_format || "线下";
      if (!submitData.meeting_link) {
        delete submitData.meeting_link;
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
      setInterviewTypeDisabled(false);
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
    const customValue = customInterviewer;
    if (customValue && customValue.trim()) {
      const currentValues = scheduleForm.getFieldValue("interviewers") || [];
      const newValues = [...currentValues, customValue.trim()];
      scheduleForm.setFieldsValue({ interviewers: newValues });
      setCustomInterviewer("");
    }
  };

  const handleConfirmInterview = async (record) => {
    try {
      await axiosInstance.put(`/interviews/${record.id}`, { confirmation_status: "已确认" });
      message.success("面试已确认");
      fetchInterviews();
    } catch (error) {
      console.error("确认面试失败:", error);
      message.error(error.response?.data?.detail || "确认面试失败");
    }
  };

  const openCancelModal = (record) => {
    setCurrentCancelInterview(record);
    setCancelModalVisible(true);
  };

  const handleCancelSubmit = async () => {
    try {
      await axiosInstance.put(`/interviews/${currentCancelInterview.id}/withdraw`, { cancel_reason: "" });
      message.success("面试已撤回，恢复为待确认状态");
      setCancelModalVisible(false);
      setCurrentCancelInterview(null);
      fetchInterviews();
    } catch (error) {
      console.error("撤回面试失败:", error);
      const errorDetail = error.response?.data?.detail;
      message.error(typeof errorDetail === 'string' ? errorDetail : "撤回面试失败");
    }
  };

  const handleWithdraw = async (interviewId) => {
    try {
      await axiosInstance.put(`/interviews/${interviewId}/withdraw`, { cancel_reason: "" });
      message.success("审批已撤回");
      fetchInterviews();
    } catch (error) {
      console.error("撤回审批失败:", error);
      const errorDetail = error.response?.data?.detail;
      message.error(typeof errorDetail === 'string' ? errorDetail : "撤回审批失败");
    }
  };

  const handleInterviewStatusChange = async (interviewId, newStatus) => {
    if (newStatus === "其他") {
      setPendingStatusInterview({ id: interviewId, status: newStatus });
      setShowStatusNoteModal(true);
      statusNoteForm.resetFields();
    } else {
      try {
        console.log("更新面试状态 - 请求参数:", { interviewId, newStatus });
        const response = await axiosInstance.put(`/interviews/${interviewId}`, {
          interview_status: newStatus,
        });
        console.log("更新面试状态 - 响应:", response.data);
        message.success("面试状态更新成功");
        setEditingStatusInterviewId(null);
        fetchInterviews();
      } catch (error) {
        console.error("更新面试状态失败:", error);
        console.error("错误详情:", error.response?.data);
        message.error(error.response?.data?.detail || "更新面试状态失败");
      }
    }
  };

  const handleStatusNoteSubmit = async (values) => {
    try {
      const response = await axiosInstance.put(`/interviews/${pendingStatusInterview.id}`, {
        interview_status: pendingStatusInterview.status,
        status_note: values.status_note,
      });
      message.success("面试状态更新成功");
      setShowStatusNoteModal(false);
      setPendingStatusInterview(null);
      statusNoteForm.resetFields();
      setEditingStatusInterviewId(null);
      fetchInterviews();
    } catch (error) {
      console.error("更新面试状态失败:", error);
      message.error(error.response?.data?.detail || "更新面试状态失败");
    }
  };

  const openApprovalModal = (interview) => {
    setCurrentInterview(interview);
    approvalForm.resetFields();
    setApprovalModalVisible(true);
  };

  const handleApprovalSubmit = async (values) => {
    try {
      const { action } = values;
      let endpoint = "";
      let submitData = { action };
      const role = currentUser?.role;

      if (currentInterview.approval_status === "pending_hr" && (role === "hr" || role === "admin")) {
        endpoint = `/interviews/${currentInterview.id}/hr-approval`;
        submitData.hr_comment = values.hr_comment;
      } else if (currentInterview.approval_status === "pending_interviewer" && (role === "director" || role === "admin")) {
        endpoint = `/interviews/${currentInterview.id}/interviewer-approval`;
        submitData.interviewer_comment = values.interviewer_comment;
      } else if (currentInterview.approval_status === "pending_boss" && role === "boss") {
        endpoint = `/interviews/${currentInterview.id}/boss-approval`;
        submitData.comment = values.comment;
      } else {
        message.error("您没有权限审批此面试");
        return;
      }

      await axiosInstance.put(endpoint, submitData);
      message.success(action === "approve" ? "审批通过" : "审批驳回");
      setApprovalModalVisible(false);
      approvalForm.resetFields();
      setCurrentInterview(null);
      fetchInterviews();
      fetchCandidates();
    } catch (error) {
      console.error("审批操作失败:", error);
      if (error.response?.status === 409) {
        message.warning("该审批已被其他用户处理，请刷新页面");
        fetchInterviews();
        fetchCandidates();
        setApprovalModalVisible(false);
        return;
      }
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

  const filterColumns = (columns) => columns.filter(col => !col.hidden);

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
      ellipsis: true,
      render: (id) => {
        const info = getCandidateInfo(id);
        return (
          <Tooltip title={info.jobTitle} placement="topLeft">
            <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {info.jobTitle}
            </Tag>
          </Tooltip>
        );
      },
    },
    {
      title: "状态",
      key: "status",
      width: 110,
      render: (_, record) => {
        const status = record.interview_status || "待安排";
        const colorMap = {
          "待安排": { bg: 'rgba(245,158,11,0.1)', color: '#F59E0B' },
          "可安排备选": { bg: 'rgba(59,130,246,0.1)', color: '#3B82F6' },
          "待定": { bg: 'rgba(250,173,20,0.1)', color: '#D48806' },
          "其他": { bg: 'rgba(140,140,140,0.1)', color: '#8C8C8C' },
        };
        const style = colorMap[status] || colorMap["其他"];

        if (editingStatusInterviewId === record.id) {
          return (
            <Select
              defaultValue={status}
              style={{ width: '100%' }}
              autoFocus
              onBlur={() => setEditingStatusInterviewId(null)}
              onChange={(value) => handleInterviewStatusChange(record.id, value)}
            >
              <Option value="待安排">待安排</Option>
              <Option value="可安排备选">可安排备选</Option>
              <Option value="待定">待定</Option>
              <Option value="其他">其他</Option>
            </Select>
          );
        }

        return (
          <Tag
            style={{ borderRadius: '20px', border: 'none', background: style.bg, color: style.color, cursor: 'pointer' }}
            onClick={() => setEditingStatusInterviewId(record.id)}
          >
            {status}
          </Tag>
        );
      },
    },
    {
      title: "备注",
      dataIndex: "status_note",
      key: "status_note",
      width: 150,
      ellipsis: true,
      render: (val) => val || "-",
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
      key: "interviewer_display",
      width: 200,
      render: (_, record) => {
        const interviewers = record.interviewers || [];
        if (interviewers.length === 0) {
          return record.interviewer || "-";
        }
        return <span style={{ fontSize: '12px' }}>{interviewers.join("、")}</span>;
      },
    },
    {
      title: "面试类型",
      dataIndex: "interview_type",
      key: "interview_type",
      width: 90,
      render: (val) => {
        const type = val || "初试";
        return <Tag style={{ borderRadius: '20px' }}>{type}</Tag>;
      },
    },
    {
      title: "面试形式",
      dataIndex: "interview_format",
      key: "interview_format",
      width: 90,
      render: (val) => {
        const format = val || "线下";
        return <Tag style={{ borderRadius: '20px' }}>{format}</Tag>;
      },
    },
    {
      title: "会议链接",
      dataIndex: "meeting_link",
      key: "meeting_link",
      width: 100,
      render: (val) => {
        if (!val) return "-";
        return (
          <Tooltip title="点击复制链接">
            <Button
              type="link"
              size="small"
              icon={<LinkOutlined />}
              onClick={() => {
                navigator.clipboard.writeText(val);
                message.success("链接已复制");
              }}
            />
          </Tooltip>
        );
      },
    },
    {
      title: "面试时间",
      dataIndex: "interview_date",
      key: "interview_date",
      width: 160,
      render: (val) => val || "-",
    },
    {
      title: "操作",
      key: "action",
      width: 180,
      render: (_, record) => {
        if (isPendingSchedule(record)) {
          return (
            <Space size="small">
              <Tooltip title="安排面试">
                <Button type="primary" size="small" icon={<ScheduleOutlined />} className="btn-gradient" onClick={() => handleScheduleFromPending(record)} style={{ fontSize: '12px', padding: '2px 8px' }}>安排面试</Button>
              </Tooltip>
              <Popconfirm title="确定删除该面试记录？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
                <Tooltip title="删除">
                  <Button type="text" danger icon={<DeleteOutlined />} size="small" />
                </Tooltip>
              </Popconfirm>
            </Space>
          );
        }
        const confirmationStatus = record.confirmation_status || "已确认";
        return (
          <Space size="small">
            <Tooltip title="编辑">
              <Button type="text" icon={<EditOutlined />} size="small" onClick={() => handleEditInterview(record)} />
            </Tooltip>
            {confirmationStatus === "待确认" && (
              <Tooltip title="确认面试">
                <Button type="text" icon={<CheckCircleOutlined />} size="small" onClick={() => handleConfirmInterview(record)} />
              </Tooltip>
            )}
            <Tooltip title="撤回面试">
              <Button type="text" danger icon={<CloseCircleOutlined />} size="small" onClick={() => openCancelModal(record)} disabled={currentUser?.role !== 'hr' && currentUser?.role !== 'admin' && currentUser?.role !== 'boss'} />
            </Tooltip>
            <Popconfirm title="确定删除该面试记录？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
              <Tooltip title="删除">
                <Button type="text" danger icon={<DeleteOutlined />} size="small" />
              </Tooltip>
            </Popconfirm>
          </Space>
        );
      },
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
      ellipsis: true,
      render: (id) => {
        const info = getCandidateInfo(id);
        return (
          <Tooltip title={info.jobTitle} placement="topLeft">
            <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {info.jobTitle}
            </Tag>
          </Tooltip>
        );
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
      key: "completed_interviewer",
      width: 150,
      render: (_, record) => {
        const interviewers = record.interviewers || [];
        if (interviewers.length === 0) {
          return record.interviewer || "-";
        }
        return <span style={{ fontSize: '12px' }}>{interviewers.join("、")}</span>;
      },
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
      dataIndex: "interview_format",
      key: "interview_format",
      width: 100,
      render: (val) => {
        const format = val || "线下";
        return <Tag>{format}</Tag>;
      },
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
      title: "面试轮次",
      dataIndex: "interview_round",
      key: "interview_round",
      width: 100,
      render: (val) => val ? <Tag style={{ borderRadius: '20px' }}>{val}</Tag> : <Tag style={{ borderRadius: '20px' }}>初试</Tag>,
    },
    {
      title: "复试状态",
      dataIndex: "retest_status",
      key: "retest_status",
      width: 100,
      render: (val) => {
        if (!val) return "-";
        const colorMap = {
          "待复试": { bg: 'rgba(245,158,11,0.1)', color: '#F59E0B' },
          "已复试": { bg: 'rgba(16,185,129,0.1)', color: '#10B981' },
        };
        const style = colorMap[val] || { bg: 'rgba(140,140,140,0.1)', color: '#8C8C8C' };
        return <Tag style={{ borderRadius: '20px', border: 'none', background: style.bg, color: style.color }}>{val}</Tag>;
      },
    },
    {
      title: "薪资范围",
      dataIndex: "salary_range",
      key: "salary_range",
      width: 120,
      render: (val) => val || "面议",
      hidden: !canViewCompensation,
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
        if (record.hr_approval_comment && canViewCompensation) {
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
        const candidate = candidates.find(c => c.id === record.candidate_id);
        const job = jobs.find(j => j.id === candidate?.job_id);
        const isOnlyInitial = job?.interview_rounds === "only_initial";
        if (isOnlyInitial && record.approval_status === "approved" && currentUser?.role === "hr") {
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

  const pendingRetestColumns = [
    ...completedColumns.slice(0, -1),
    {
      title: "操作",
      key: "action",
      width: 150,
      render: (_, record) => (
        <Space size="small">
          <Tooltip title="安排复试">
            <Button type="primary" size="small" icon={<ScheduleOutlined />} onClick={() => handleScheduleRetest(record)} style={{ fontSize: '12px', padding: '2px 8px' }}>
              安排复试
            </Button>
          </Tooltip>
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
      ellipsis: true,
      render: (id) => {
        const info = getCandidateInfo(id);
        return (
          <Tooltip title={info.jobTitle} placement="topLeft">
            <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6', maxWidth: '100%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
              {info.jobTitle}
            </Tag>
          </Tooltip>
        );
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
      key: "approval_interviewer",
      width: 150,
      render: (_, record) => {
        const interviewers = record.interviewers || [];
        if (interviewers.length === 0) {
          return record.interviewer || "-";
        }
        return <span style={{ fontSize: '12px' }}>{interviewers.join("、")}</span>;
      },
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
      title: "薪资范围",
      dataIndex: "salary_range",
      key: "salary_range",
      width: 100,
      render: (val) => val || "面议",
      hidden: !canViewCompensation,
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
      width: 160,
      render: (_, record) => (
        <Space size="small">
          {canApprove(record) && (
            <Tooltip title="审批">
              <Button type="primary" size="small" icon={<AuditOutlined />} onClick={() => openApprovalModal(record)} style={{ fontSize: '12px', padding: '2px 8px' }}>
                审批
              </Button>
            </Tooltip>
          )}
          {(currentUser?.role === "hr" || currentUser?.role === "admin" || currentUser?.role === "boss") && (
            <Popconfirm
              title="确定要撤回该审批吗？"
              onConfirm={() => handleWithdraw(record.id)}
              okText="确定"
              cancelText="取消"
            >
              <Tooltip title="撤回">
                <Button size="small" icon={<CloseCircleOutlined />} style={{ fontSize: '12px', padding: '2px 8px' }}>
                  撤回
                </Button>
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
        <h1 className="page-title">面试管理</h1>
        <p className="page-subtitle">安排和管理候选人面试</p>
      </div>

      {showReminder && canViewInterviewReminder && (pendingScheduleCount > 0 || alternativeScheduleCount > 0) && (
        <Alert
          message="面试安排提醒"
          description={
            <div>
              <div style={{ marginBottom: 8 }}>
                您有 <strong style={{ color: '#F59E0B' }}>{pendingScheduleCount}</strong> 位待安排面试
                {alternativeScheduleCount > 0 && (
                  <span>和 <strong style={{ color: '#3B82F6' }}>{alternativeScheduleCount}</strong> 位可安排备选</span>
                )}
                的候选人，请及时安排面试
              </div>
              <Space>
                <Button
                  size="small"
                  type="primary"
                  onClick={() => {
                    setActiveTab("pending");
                    setSelectedInterviewStatuses(["待安排"]);
                  }}
                >
                  查看待安排 ({pendingScheduleCount})
                </Button>
                {alternativeScheduleCount > 0 && (
                  <Button
                    size="small"
                    onClick={() => {
                      setActiveTab("pending");
                      setSelectedInterviewStatuses(["可安排备选"]);
                    }}
                  >
                    查看可安排备选 ({alternativeScheduleCount})
                  </Button>
                )}
                <Button
                  size="small"
                  onClick={() => {
                    setActiveTab("pending");
                    setSelectedInterviewStatuses(["待安排", "可安排备选"]);
                  }}
                >
                  查看全部 ({pendingScheduleCount + alternativeScheduleCount})
                </Button>
              </Space>
            </div>
          }
          type="warning"
          closable
          onClose={() => setShowReminder(false)}
          style={{ marginBottom: 20 }}
        />
      )}

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <Space size="middle" wrap>
          {currentUser?.role === 'hr' && (
            <>
              <Button 
                icon={<ClockCircleOutlined />}
                onClick={() => setScheduleReminderModalVisible(true)}
              >
                面试安排提醒设置 ({scheduleReminderMinutes}分钟)
              </Button>
              <Button 
                icon={<BellOutlined />}
                onClick={() => setInterviewReminderModalVisible(true)}
              >
                面试提醒设置 ({interviewReminderHours}小时)
              </Button>
            </>
          )}
          <DatePicker.RangePicker
            placeholder={["开始日期", "结束日期"]}
            style={{ width: 280 }}
            value={selectedDateRange}
            onChange={setSelectedDateRange}
            format="YYYY-MM-DD"
          />
          <Input
            placeholder="按候选人姓名筛选"
            style={{ width: 200 }}
            prefix={<SearchOutlined />}
            value={selectedCandidateName}
            onChange={(e) => setSelectedCandidateName(e.target.value)}
            allowClear
          />
          <Select
            placeholder="按岗位筛选"
            style={{ width: 200 }}
            allowClear
            value={selectedJobId}
            onChange={setSelectedJobId}
          >
            {jobs.map(job => (
              <Option key={job.id} value={job.id}>{job.title}</Option>
            ))}
          </Select>
          <Select
            mode="multiple"
            placeholder="按面试官筛选"
            style={{ width: 250 }}
            allowClear
            value={selectedInterviewers}
            onChange={setSelectedInterviewers}
          >
            {allInterviewers.map(name => (
              <Option key={name} value={name}>{name}</Option>
            ))}
          </Select>
          <Select
            mode="multiple"
            placeholder="按状态筛选"
            style={{ width: 200 }}
            allowClear
            value={selectedInterviewStatuses}
            onChange={setSelectedInterviewStatuses}
          >
            <Option value="待安排">待安排</Option>
            <Option value="可安排备选">可安排备选</Option>
            <Option value="待定">待定</Option>
            <Option value="其他">其他</Option>
          </Select>
          <Select
            placeholder="按面试类型筛选"
            style={{ width: 150 }}
            allowClear
            value={selectedInterviewType}
            onChange={setSelectedInterviewType}
          >
            <Option value="初试">初试</Option>
            <Option value="复试">复试</Option>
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
                  scroll={{ x: 660 }}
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
                  columns={filterColumns(approvalColumns)}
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
                  columns={filterColumns(completedColumns)}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无已面试记录" }}
                  scroll={{ x: 1200 }}
                />
              </div>
            ),
          },
          {
            key: "pending_retest",
            label: (
              <span>
                <ClockCircleOutlined style={{ marginRight: 6 }} />
                未复试 ({filteredPendingRetestInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredPendingRetestInterviews}
                  columns={pendingRetestColumns}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无待复试记录" }}
                  scroll={{ x: 1200 }}
                />
              </div>
            ),
          },
          {
            key: "retest_approval",
            label: (
              <span>
                <AuditOutlined style={{ marginRight: 6 }} />
                复试待审批 ({filteredRetestApprovalInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredRetestApprovalInterviews}
                  columns={filterColumns(approvalColumns)}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无复试待审批记录" }}
                  scroll={{ x: 1100 }}
                />
              </div>
            ),
          },
          {
            key: "completed_retest",
            label: (
              <span>
                <CheckCircleOutlined style={{ marginRight: 6 }} />
                已复试 ({filteredCompletedRetestInterviews.length})
              </span>
            ),
            children: (
              <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
                <Table
                  dataSource={filteredCompletedRetestInterviews}
                  columns={filterColumns(completedColumns)}
                  rowKey="id"
                  loading={loading}
                  pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
                  locale={{ emptyText: "暂无已复试记录" }}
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
        onCancel={() => { setScheduleModalVisible(false); setEditingInterview(null); setPendingCandidateName(""); setCustomInterviewer(""); setInterviewTypeDisabled(false); }}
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
                onChange={(candidateId) => {
                  const candidate = candidates.find((c) => c.id === candidateId);
                  if (candidate?.job_id) {
                    setCurrentJobId(candidate.job_id);
                    checkInterviewRounds(candidate.job_id);
                  } else {
                    setCurrentJobId(null);
                    setInterviewTypeDisabled(false);
                  }
                }}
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
              popupRender={(menu) => (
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
                <Option key={hr} value={hr}>
                  {hr}
                </Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="interview_type" label="面试类型" hidden>
            <Input value="初试" />
          </Form.Item>
          <Form.Item name="interviewers" label="面试官" rules={[{ required: true, message: "请选择或输入面试官" }]}>
            <Select
              mode="multiple"
              placeholder="请选择或输入面试官"
              showSearch
              allowClear
              optionFilterProp="children"
              filterOption={(input, option) =>
                option.children?.toString().toLowerCase().indexOf(input.toLowerCase()) >= 0
              }
              popupRender={(menu) => (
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
                    <Button type="link" onClick={handleAddCustomInterviewer}>添加</Button>
                  </Space>
                </>
              )}
            >
              {jobInterviewers
                .filter(i => {
                  const currentType = scheduleForm.getFieldValue("interview_type") || "初试";
                  return currentType === "初试" ? i.interviewer_type === "初试面试官" : i.interviewer_type === "复试面试官";
                })
                .map(item => (
                  <Option key={item.id} value={item.interviewer_name}>
                    {item.interviewer_name}{!item.job_id ? ' (通用)' : ''}
                  </Option>
                ))
              }
            </Select>
          </Form.Item>
          <Form.Item name="interview_date" label="面试时间" rules={[{ required: true, message: "请选择面试时间" }]}>
            <DatePicker showTime format="YYYY-MM-DD HH:mm" placeholder="请选择面试时间" style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="interview_format" label="面试形式" rules={[{ required: true, message: "请选择面试形式" }]}>
            <Radio.Group>
              <Radio.Button value="线下">线下</Radio.Button>
              <Radio.Button value="线上">线上</Radio.Button>
            </Radio.Group>
          </Form.Item>
          <Form.Item name="interview_status" label="面试状态">
            <Select placeholder="请选择面试状态">
              <Option value="待安排">待安排</Option>
              <Option value="可安排备选">可安排备选</Option>
              <Option value="待定">待定</Option>
              <Option value="其他">其他</Option>
            </Select>
          </Form.Item>
          <Form.Item name="reminder_enabled" label="开启提醒" valuePropName="checked">
            <Checkbox onChange={(e) => {
              if (!e.target.checked) {
                scheduleForm.setFieldsValue({ reminder_date: undefined });
              }
            }}>设置提醒时间</Checkbox>
          </Form.Item>
          <Form.Item noStyle shouldUpdate={(prevValues, currentValues) => prevValues.reminder_enabled !== currentValues.reminder_enabled}>
            {({ getFieldValue }) =>
              getFieldValue("reminder_enabled") ? (
                <Form.Item name="reminder_date" label="提醒时间" rules={[{ required: true, message: "请选择提醒时间" }]}>
                  <DatePicker showTime format="YYYY-MM-DD HH:mm" placeholder="请选择提醒时间" style={{ width: "100%" }} />
                </Form.Item>
              ) : null
            }
          </Form.Item>
          <Form.Item name="available_time_note" label="可选时间说明">
            <Input.TextArea rows={2} placeholder="如：10月回国，回京后可安排面试" />
          </Form.Item>
          <Form.Item name="status_note" label="状态备注">
            <Input.TextArea rows={2} placeholder="请填写状态备注信息" />
          </Form.Item>
          <Form.Item noStyle shouldUpdate={(prevValues, currentValues) => prevValues.interview_format !== currentValues.interview_format}>
            {({ getFieldValue }) =>
              getFieldValue("interview_format") === "线上" ? (
                <Form.Item name="meeting_link" label="会议链接">
                  <Input placeholder="请输入线上会议链接（选填）" />
                </Form.Item>
              ) : null
            }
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
              <Descriptions.Item label="面试官">
                {(() => {
                  const interviewers = currentInterview.interviewers || [];
                  if (interviewers.length === 0) {
                    return currentInterview.interviewer || "-";
                  }
                  return interviewers.join("、");
                })()}
              </Descriptions.Item>
              <Descriptions.Item label="面试时间">{currentInterview.interview_date || "-"}</Descriptions.Item>
              <Descriptions.Item label="面试结果">
                <Tag color={getResultColor(currentInterview.result)}>{currentInterview.result}</Tag>
              </Descriptions.Item>
              <Descriptions.Item label="面试形式">{currentInterview.interview_type || "-"}</Descriptions.Item>
              <Descriptions.Item label="面试评价" span={2}>{currentInterview.feedback || "-"}</Descriptions.Item>
              {canViewCompensation && (
                <Descriptions.Item label="薪资范围" span={2}>{currentInterview.salary_range || "面议"}</Descriptions.Item>
              )}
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
                    {canViewCompensation && currentInterview.hr_approval_comment && <span style={{ color: '#666', marginLeft: 8 }}>「{currentInterview.hr_approval_comment}」</span>}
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
              {currentUser?.role === "hr" && currentInterview?.approval_status === "pending_hr" ? (
                <Form.Item name="hr_comment" label="面试待遇情况" rules={[{ required: true, message: "面试待遇情况为必填项" }]}>
                  <TextArea rows={3} placeholder="请输入薪资、福利等待遇信息（必填）" />
                </Form.Item>
              ) : currentUser?.role === "director" && currentInterview?.approval_status === "pending_interviewer" ? (
                <Form.Item name="interviewer_comment" label="面试官感受" rules={[{ required: true, message: "面试官感受为必填项" }]}>
                  <TextArea rows={3} placeholder="请输入对候选人的整体印象（必填）" />
                </Form.Item>
              ) : (
                <Form.Item name="comment" label="审批意见">
                  <TextArea rows={3} placeholder="请输入审批意见（选填）" />
                </Form.Item>
              )}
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

      <Modal
        title="安排复试"
        open={retestModalVisible}
        onCancel={() => { setRetestModalVisible(false); retestForm.resetFields(); setCurrentRetestInterview(null); }}
        footer={null}
        width={600}
      >
        <Form form={retestForm} layout="vertical" onFinish={handleRetestSubmit}>
          <Form.Item label="面试官" name="interviewers" rules={[{ required: true, message: "请选择面试官" }]}>
            <Select mode="multiple" placeholder="请选择面试官" showSearch allowClear>
              {jobInterviewers.filter(i => i.interviewer_type === "复试面试官" || !i.interviewer_type).map((i) => (
                <Option key={i.interviewer_name} value={i.interviewer_name}>{i.interviewer_name}</Option>
              ))}
            </Select>
          </Form.Item>
          <Form.Item name="interview_date" label="面试时间" rules={[{ required: true, message: "请选择面试时间" }]}>
            <DatePicker showTime format="YYYY-MM-DD HH:mm" placeholder="请选择面试时间" style={{ width: "100%" }} />
          </Form.Item>
          <Form.Item name="interview_format" label="面试形式" rules={[{ required: true, message: "请选择面试形式" }]}>
            <Select placeholder="请选择面试形式">
              <Option value="线下">线下</Option>
              <Option value="视频">视频</Option>
              <Option value="电话">电话</Option>
            </Select>
          </Form.Item>
          <Form.Item style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => { setRetestModalVisible(false); retestForm.resetFields(); setCurrentRetestInterview(null); }}>取消</Button>
            <Button type="primary" htmlType="submit">确定</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="撤回面试"
        open={cancelModalVisible}
        onCancel={() => { setCancelModalVisible(false); setCurrentCancelInterview(null); }}
        onOk={handleCancelSubmit}
        okText="确认撤回"
        cancelText="取消"
        okButtonProps={{ danger: true }}
        width={400}
      >
        <p>确定要撤回该面试吗？撤回后面试将恢复为初始状态（待确认）。</p>
      </Modal>

      <Modal
        title="填写状态备注"
        open={showStatusNoteModal}
        onCancel={() => {
          setShowStatusNoteModal(false);
          setPendingStatusInterview(null);
          statusNoteForm.resetFields();
        }}
        footer={null}
        width={500}
      >
        <Form form={statusNoteForm} onFinish={handleStatusNoteSubmit}>
          <Form.Item 
            name="status_note" 
            label="备注" 
            rules={[{ required: true, message: "请填写备注" }]}
          >
            <Input.TextArea rows={4} placeholder="请填写状态备注信息" />
          </Form.Item>
          <Form.Item style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Button onClick={() => {
              setShowStatusNoteModal(false);
              setPendingStatusInterview(null);
              statusNoteForm.resetFields();
            }}>取消</Button>
            <Button type="primary" htmlType="submit">确定</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="面试安排提醒设置"
        open={scheduleReminderModalVisible}
        onCancel={() => setScheduleReminderModalVisible(false)}
        onOk={handleSaveScheduleReminder}
        okText="确定"
        cancelText="取消"
        width={500}
      >
        <div style={{ marginBottom: 16 }}>
          <div style={{ marginBottom: 8, fontWeight: 500 }}>提醒时间（分钟）</div>
          <InputNumber 
            min={1} 
            max={1440} 
            value={scheduleReminderMinutes}
            onChange={setScheduleReminderMinutes}
            addonAfter="分钟"
            style={{ width: '100%' }}
          />
          <div style={{ color: '#999', marginTop: 8, fontSize: 13 }}>
            候选人通过初筛后，经过设定的分钟数，系统将提醒HR安排面试
          </div>
        </div>
      </Modal>

      <Modal
        title="面试提醒设置"
        open={interviewReminderModalVisible}
        onCancel={() => setInterviewReminderModalVisible(false)}
        onOk={handleSaveInterviewReminder}
        okText="确定"
        cancelText="取消"
        width={500}
      >
        <div style={{ marginBottom: 16 }}>
          <div style={{ marginBottom: 8, fontWeight: 500 }}>提前提醒时间（小时）</div>
          <InputNumber 
            min={1} 
            max={72} 
            value={interviewReminderHours}
            onChange={setInterviewReminderHours}
            addonAfter="小时"
            style={{ width: '100%' }}
          />
          <div style={{ color: '#999', marginTop: 8, fontSize: 13 }}>
            在面试时间到达前设定的小时数，系统将提醒面试官准备面试
          </div>
        </div>
      </Modal>
    </div>
  );
};

export default Interviews;

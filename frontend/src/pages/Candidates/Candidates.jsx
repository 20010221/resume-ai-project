import { useState, useEffect, useCallback, useMemo } from "react";
import {
  Table,
  Tag,
  Button,
  Modal,
  Form,
  Input,
  InputNumber,
  App,
  Space,
  Select,
  Dropdown,
  Tooltip,
  Descriptions,
  Spin,
  Popconfirm,
  Avatar,
  Card,
  Tabs,
  Upload,
  Image,
  AutoComplete,
  DatePicker,
  Collapse,
  Progress,
  Row,
  Col,
  Typography,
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
  DownloadOutlined,
  UploadOutlined,
  PlayCircleOutlined,
  PictureOutlined,
  SearchOutlined,
  EditOutlined,
  InfoCircleOutlined,
  PlusOutlined,
  MinusCircleOutlined,
  DatabaseOutlined,
  EyeOutlined,
} from "@ant-design/icons";
import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);
import axiosInstance from "../../utils/axiosInstance";
import { useMessage } from "../../hooks/useMessage";
import { useWebSocket } from "../../hooks/useWebSocket";
import "../../styles/theme.css";
import SmartDateRangePicker from "./components/SmartDateRangePicker";

const { Option } = Select;
const { Dragger } = Upload;

const Candidates = () => {
  const message = useMessage();
  const [candidates, setCandidates] = useState([]);
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(false);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedStatus, setSelectedStatus] = useState(null);
  const [searchName, setSearchName] = useState("");
  const [dateRange, setDateRange] = useState(null);
  const [scoreRange, setScoreRange] = useState(null);
  const [user, setUser] = useState(null);
  const [resumeCandidate, setResumeCandidate] = useState(null);
  const [resumeModalVisible, setResumeModalVisible] = useState(false);
  const [resumeLoading, setResumeLoading] = useState(false);
  const [resumeContent, setResumeContent] = useState("");
  const [resumeFileUrl, setResumeFileUrl] = useState(null);
  const [resumeFileSize, setResumeFileSize] = useState(null);
  const [attachments, setAttachments] = useState([]);
  const [attachmentsLoading, setAttachmentsLoading] = useState(false);
  // 分片上传进度state
  const [uploadProgress, setUploadProgress] = useState({});
  const [uploadingFiles, setUploadingFiles] = useState({});
  // 图片blob URL缓存
  const [imageBlobUrls, setImageBlobUrls] = useState({});
  // [ENHANCE-UPLOAD] 视频预览弹窗state
  const [videoPreviewVisible, setVideoPreviewVisible] = useState(false);
  const [videoPreviewUrl, setVideoPreviewUrl] = useState("");
  const [videoPreviewName, setVideoPreviewName] = useState("");
  // PDF预览弹窗state
  const [pdfPreviewVisible, setPdfPreviewVisible] = useState(false);
  const [pdfPreviewUrl, setPdfPreviewUrl] = useState("");
  const [pdfPreviewName, setPdfPreviewName] = useState("");
  const [duplicateModalVisible, setDuplicateModalVisible] = useState(false);
  const [duplicateCandidate, setDuplicateCandidate] = useState(null);
  const [scoringCriteria, setScoringCriteria] = useState(null);
  const [scoringEditVisible, setScoringEditVisible] = useState(false);
  const [editingCriteria, setEditingCriteria] = useState(null);
  const [scoringSaving, setScoringSaving] = useState(false);
  const [addToPoolModalVisible, setAddToPoolModalVisible] = useState(false);
  const [addToPoolCandidate, setAddToPoolCandidate] = useState(null);
  const [addToPoolCategory, setAddToPoolCategory] = useState("hiring_reserve");
  const [onboardModalVisible, setOnboardModalVisible] = useState(false);
  const [onboardCandidate, setOnboardCandidate] = useState(null);
  const [pagination, setPagination] = useState({ current: 1, pageSize: 10, total: 0 });

  useEffect(() => {
    try {
      const userStr = localStorage.getItem("user");
      setUser(userStr ? JSON.parse(userStr) : null);
    } catch {
      setUser(null);
    }
  }, []);

  const isDirector = user?.role === "director" || user?.role === "boss" || user?.role === "admin" || user?.role === "hr";
  const isHr = user?.role === "hr" || user?.role === "boss" || user?.role === "admin";

  const fetchCandidates = useCallback(async (page = 1, pageSize = 10) => {
    try {
      setLoading(true);
      const params = { page, page_size: pageSize };
      if (selectedJobId) params.job_id = selectedJobId;
      if (selectedStatus) params.status = selectedStatus;
      if (searchName) params.name = searchName;
      if (dateRange && dateRange[0]) params.date_from = dateRange[0].startOf('day').toISOString();
      if (dateRange && dateRange[1]) params.date_to = dateRange[1].endOf('day').toISOString();
      if (scoreRange) {
        const [min, max] = scoreRange.split('-').map(Number);
        params.score_min = min;
        params.score_max = max;
      }
      const response = await axiosInstance.get("/candidates/", { params });
      if (response.data && Array.isArray(response.data.items)) {
        setCandidates(response.data.items);
        setPagination(prev => ({ ...prev, current: page, pageSize, total: response.data.total }));
      } else {
        setCandidates(Array.isArray(response.data) ? response.data : []);
      }
    } catch (error) {
      console.error("获取候选人列表失败:", error);
      message.error("获取候选人列表失败");
    } finally {
      setLoading(false);
    }
  }, [selectedJobId, selectedStatus, searchName, dateRange, scoreRange]);

  const fetchJobs = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/jobs/");
      setJobs(response.data || []);
    } catch (error) {
      console.error("获取岗位列表失败:", error);
    }
  }, []);

  const fetchScoringCriteria = useCallback(async () => {
    try {
      const response = await axiosInstance.get("/settings/scoring-criteria");
      setScoringCriteria(response.data);
    } catch (error) {
      console.error("获取评分标准失败:", error);
    }
  }, []);

  const handleSaveScoringCriteria = async () => {
    if (!editingCriteria) return;
    const totalWeight = editingCriteria.dimensions.reduce((sum, d) => sum + (d.weight || 0), 0);
    if (totalWeight !== 100) {
      message.error(`评分维度权重总和必须为100，当前为${totalWeight}`);
      return;
    }
    try {
      setScoringSaving(true);
      await axiosInstance.put("/settings/scoring-criteria", editingCriteria);
      message.success("评分标准已更新");
      setScoringEditVisible(false);
      fetchScoringCriteria();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "保存评分标准失败";
      message.error(errorMsg);
    } finally {
      setScoringSaving(false);
    }
  };

  const openScoringEdit = () => {
    setEditingCriteria(JSON.parse(JSON.stringify(scoringCriteria || {
      dimensions: [
        { name: "技能匹配度", weight: 35, description: "候选人技能与岗位要求的匹配程度，逐项对比" },
        { name: "经验匹配度", weight: 25, description: "工作年限和项目经验是否符合岗位要求" },
        { name: "学历匹配度", weight: 15, description: "学历层次和专业是否满足岗位要求" },
        { name: "薪资匹配度", weight: 10, description: "候选人期望薪资与岗位薪资范围的匹配程度" },
        { name: "综合素质", weight: 15, description: "沟通表达、学习能力、职业稳定性等" },
      ],
      recommendation_thresholds: { strongly_recommend: 85, recommend: 70, pending: 50, not_recommend: 0 },
    })));
    setScoringEditVisible(true);
  };

  const nameOptions = useMemo(() => [...new Set(candidates.map(c => c.name).filter(Boolean))].map(name => ({ value: name })), [candidates]);

  useWebSocket({
    'candidate_created': () => fetchCandidates(),
    'candidate_updated': () => fetchCandidates(),
    'candidate_deleted': () => fetchCandidates(),
  });

  useEffect(() => {
    Promise.all([fetchCandidates(), fetchJobs(), fetchScoringCriteria()])
  }, [fetchCandidates, fetchJobs, fetchScoringCriteria]);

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

  const handleNotifyOnboarding = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/status`, { status: "待通知入职" });
      message.success("已标记为待通知入职");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("标记待通知入职失败:", error);
    }
  };

  const handleConfirmOnboarding = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/status`, { status: "待入职" });
      message.success("已确认待入职");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("确认待入职失败:", error);
    }
  };

  const handleOnboarded = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/status`, { status: "已入职" });
      message.success("已确认入职");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("确认入职失败:", error);
    }
  };

  const handleResigned = async (id) => {
    try {
      await axiosInstance.put(`/candidates/${id}/status`, { status: "已离职" });
      message.success("已标记离职");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "操作失败";
      message.error(errorMsg);
      console.error("标记离职失败:", error);
    }
  };

  const handleCloseResume = () => {
    if (resumeFileUrl) {
      URL.revokeObjectURL(resumeFileUrl);
    }
    setResumeModalVisible(false);
    setResumeFileUrl(null);
    setResumeContent("");
    setAttachments([]);
  };

  const fetchAttachments = async (candidateId) => {
    try {
      setAttachmentsLoading(true);
      const response = await axiosInstance.get(`/candidates/${candidateId}/attachments`);
      setAttachments(response.data || []);
    } catch (error) {
      console.error("获取附件列表失败:", error);
    } finally {
      setAttachmentsLoading(false);
    }
  };

  const handleAttachmentUpload = async (file, candidateId) => {
    const CHUNK_SIZE = 5 * 1024 * 1024;
    const LARGE_FILE_THRESHOLD = 50 * 1024 * 1024;
    
    if (file.size > LARGE_FILE_THRESHOLD) {
      return handleChunkedUpload(file, candidateId, CHUNK_SIZE);
    }
    
    try {
      const formData = new FormData();
      formData.append("file", file);
      await axiosInstance.post(`/candidates/${candidateId}/attachments`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      message.success("附件上传成功");
      fetchAttachments(candidateId);
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "上传失败";
      message.error(errorMsg);
    }
    return false;
  };

  const handleChunkedUpload = async (file, candidateId, chunkSize) => {
    const totalChunks = Math.ceil(file.size / chunkSize);
    const uploadId = `${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    
    setUploadingFiles(prev => ({ ...prev, [uploadId]: file.name }));
    setUploadProgress(prev => ({ ...prev, [uploadId]: 0 }));
    
    try {
      const initFormData = new FormData();
      initFormData.append("filename", file.name);
      initFormData.append("file_size", file.size);
      initFormData.append("total_chunks", totalChunks);
      
      const initRes = await axiosInstance.post(
        `/candidates/${candidateId}/attachments/init-upload`,
        initFormData
      );
      
      const serverUploadId = initRes.data.upload_id;
      
      for (let i = 0; i < totalChunks; i++) {
        const start = i * chunkSize;
        const end = Math.min(start + chunkSize, file.size);
        const chunk = file.slice(start, end);
        
        const chunkFormData = new FormData();
        chunkFormData.append("upload_id", serverUploadId);
        chunkFormData.append("chunk_index", i);
        chunkFormData.append("chunk", chunk);
        
        await axiosInstance.post(
          `/candidates/${candidateId}/attachments/upload-chunk`,
          chunkFormData,
          {
            onUploadProgress: (progressEvent) => {
              const chunkProgress = progressEvent.loaded / progressEvent.total;
              const overallProgress = ((i + chunkProgress) / totalChunks) * 100;
              setUploadProgress(prev => ({
                ...prev,
                [uploadId]: Math.round(overallProgress)
              }));
            }
          }
        );
      }
      
      const completeFormData = new FormData();
      completeFormData.append("upload_id", serverUploadId);
      
      await axiosInstance.post(
        `/candidates/${candidateId}/attachments/complete-upload`,
        completeFormData
      );
      
      message.success(`${file.name} 上传成功`);
      fetchAttachments(candidateId);
      
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || "上传失败";
      message.error(`${file.name} 上传失败: ${errorMsg}`);
    } finally {
      setUploadingFiles(prev => {
        const newState = { ...prev };
        delete newState[uploadId];
        return newState;
      });
      setUploadProgress(prev => {
        const newState = { ...prev };
        delete newState[uploadId];
        return newState;
      });
    }
    
    return false;
  };

  const handleAttachmentDelete = async (candidateId, index) => {
    try {
      await axiosInstance.delete(`/candidates/${candidateId}/attachments/${index}`);
      message.success("附件删除成功");
      fetchAttachments(candidateId);
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "删除失败";
      message.error(errorMsg);
    }
  };

  // [ENHANCE-UPLOAD] 视频预览弹窗打开函数
  const handleVideoPreview = async (url, filename) => {
    try {
      message.loading({ content: "加载视频中...", key: "videoPreview" });
      const response = await axiosInstance.get(url, { responseType: 'blob' });
      const blobUrl = URL.createObjectURL(response.data);
      setVideoPreviewUrl(blobUrl);
      setVideoPreviewName(filename);
      setVideoPreviewVisible(true);
      message.destroy("videoPreview");
    } catch (error) {
      message.error("视频加载失败，请重试");
      console.error("视频加载失败:", error);
    }
  };

  // PDF预览弹窗打开函数
  const handlePdfPreview = async (url, filename) => {
    try {
      message.loading({ content: "加载PDF中...", key: "pdfPreview" });
      const response = await axiosInstance.get(url, { responseType: 'blob' });
      const blobUrl = URL.createObjectURL(response.data);
      setPdfPreviewUrl(blobUrl);
      setPdfPreviewName(filename);
      setPdfPreviewVisible(true);
      message.destroy("pdfPreview");
    } catch (error) {
      message.error("PDF加载失败，请重试");
      console.error("PDF加载失败:", error);
    }
  };

  // 加载图片blob
  const loadImageBlob = async (url, index) => {
    try {
      const response = await axiosInstance.get(url, { responseType: 'blob' });
      const blobUrl = URL.createObjectURL(response.data);
      setImageBlobUrls(prev => ({ ...prev, [index]: blobUrl }));
    } catch (error) {
      console.error("加载图片失败:", error);
    }
  };

  // 下载附件
  const handleAttachmentDownload = async (url, filename) => {
    try {
      message.loading({ content: "准备下载...", key: "download" });
      const response = await axiosInstance.get(url, { responseType: 'blob' });
      const blob = response.data;
      const blobUrl = URL.createObjectURL(blob);
      
      const link = document.createElement('a');
      link.href = blobUrl;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      
      URL.revokeObjectURL(blobUrl);
      message.success({ content: "下载成功", key: "download" });
    } catch (error) {
      message.error({ content: "下载失败，请重试", key: "download" });
      console.error("下载失败:", error);
    }
  };

  const isImageFile = (filename) => {
    const ext = filename.toLowerCase().split('.').pop();
    return ['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext);
  };

  const isVideoFile = (filename) => {
    const ext = filename.toLowerCase().split('.').pop();
    return ['mp4', 'mov'].includes(ext);
  };

  const isPdfFile = (filename) => {
    const ext = filename.toLowerCase().split('.').pop();
    return ext === 'pdf';
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return "-";
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + " KB";
    return (bytes / (1024 * 1024)).toFixed(1) + " MB";
  };

  const handleViewResume = async (record) => {
    setResumeCandidate(record);
    setResumeModalVisible(true);
    setResumeLoading(true);
    setResumeContent("");
    setResumeFileUrl(null);
    setResumeFileSize(null);
    try {
      const textPromise = axiosInstance.get(`/candidates/${record.id}/resume-text`)
        .then(res => {
          setResumeContent(res.data.text || "简历内容为空");
        })
        .catch(err => {
          console.error("获取简历文本失败:", err);
          setResumeContent("无法获取简历内容");
        });

      const filePromise = axiosInstance.get(`/candidates/${record.id}/resume-file`, {
        responseType: 'blob'
      })
        .then(res => {
          const blob = res.data;
          const fileUrl = URL.createObjectURL(blob);
          setResumeFileUrl(fileUrl);
          setResumeFileSize(blob.size);
        })
        .catch(err => {
          console.error("获取简历文件失败:", err);
          setResumeFileUrl(null);
        });

      await Promise.all([textPromise, filePromise]);
    } catch (error) {
      console.error("查看简历失败:", error);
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

  const handleAddToPool = async () => {
    if (!addToPoolCandidate) return;
    try {
      await axiosInstance.post(`/talent-pool/from-candidate/${addToPoolCandidate.id}?category=${addToPoolCategory}`);
      message.success("已加入人才库");
      setAddToPoolModalVisible(false);
      setAddToPoolCandidate(null);
      setAddToPoolCategory("hiring_reserve");
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "加入人才库失败";
      message.error(errorMsg);
    }
  };

  const handleScheduleOnboard = async (values) => {
    if (!onboardCandidate) return;
    try {
      const onboardDate = values.onboard_date.format('YYYY-MM-DD');
      await axiosInstance.put(`/candidates/${onboardCandidate.id}/schedule-onboard`, {
        onboard_date: onboardDate,
        hire_notes: values.hire_notes || ""
      });
      message.success("入职安排成功");
      setOnboardModalVisible(false);
      setOnboardCandidate(null);
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "安排入职失败";
      message.error(errorMsg);
    }
  };

  const handleConfirmOnboard = async (candidateId) => {
    try {
      await axiosInstance.put(`/candidates/${candidateId}/confirm-onboard`);
      message.success("入职确认成功");
      fetchCandidates();
    } catch (error) {
      const errorMsg = error.response?.data?.detail || "确认入职失败";
      message.error(errorMsg);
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
      case "待通知入职": return "#0EA5E9";
      case "待入职": return "#14B8A6";
      case "已入职": return "#22C55E";
      case "已离职": return "#6B7280";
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
    const job = jobs.find((j) => String(j.id) === String(jobId));
    return job ? job.title : "未知岗位";
  };

  const columns = [
    {
      title: "姓名",
      dataIndex: "name",
      key: "name",
      width: 140,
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
      title: "HR",
      dataIndex: "hr_name",
      key: "hr_name",
      width: 100,
      render: (hr_name) => hr_name || "-",
    },
    {
      title: "状态",
      dataIndex: "status",
      key: "status",
      width: 120,
      render: (status, record) => {
        const hiringStatuses = ["面试通过", "待通知入职", "待入职", "已入职", "已离职"];
        const canChangeHiringStatus = isHr || isDirector;
        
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
              <Tag style={{ borderRadius: '20px', border: 'none', cursor: 'pointer', padding: '4px 12px', background: `${getStatusColor(status)}15`, color: getStatusColor(status) }}>
                {status} <DownOutlined style={{ fontSize: 10 }} />
              </Tag>
            </Dropdown>
          );
        }
        
        if (canChangeHiringStatus && hiringStatuses.includes(status)) {
          const menuItems = [];
          if (status === "面试通过") {
            menuItems.push({ key: "notify", label: "待通知入职", icon: <CheckOutlined />, onClick: () => handleNotifyOnboarding(record.id) });
          }
          if (status === "待通知入职") {
            menuItems.push({ key: "confirm", label: "待入职", icon: <CheckOutlined />, onClick: () => handleConfirmOnboarding(record.id) });
          }
          if (status === "待入职") {
            menuItems.push({ key: "onboarded", label: "已入职", icon: <CheckOutlined />, onClick: () => handleOnboarded(record.id) });
          }
          if (status === "已入职") {
            menuItems.push({ key: "resigned", label: "已离职", icon: <CloseOutlined />, onClick: () => handleResigned(record.id) });
          }
          
          if (menuItems.length > 0) {
            return (
              <Dropdown
                menu={{ items: menuItems }}
                trigger={["click"]}
              >
                <Tag style={{ borderRadius: '20px', border: 'none', cursor: 'pointer', padding: '4px 12px', background: `${getStatusColor(status)}15`, color: getStatusColor(status) }}>
                  {status} <DownOutlined style={{ fontSize: 10 }} />
                </Tag>
              </Dropdown>
            );
          }
        }
        
        return (
          <Tag style={{ borderRadius: '20px', border: 'none', padding: '4px 12px', background: `${getStatusColor(status)}15`, color: getStatusColor(status) }}>
            {status}
          </Tag>
        );
      },
    },
    {
      title: "AI评分",
      dataIndex: "score",
      key: "score",
      width: 140,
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
      width: 180,
      render: (_, record) => (
        <Space size="small">
          {record.resume_path && (
            <Tooltip title="查看简历详情">
              <Button type="text" icon={<FileTextOutlined style={{ color: '#3B82F6' }} />} size="small" onClick={() => handleViewResume(record)} />
            </Tooltip>
          )}
          {record.status === "待通知入职" && (
            <Tooltip title="安排入职">
              <Button type="text" icon={<CheckOutlined style={{ color: '#10B981' }} />} size="small" onClick={() => { setOnboardCandidate(record); setOnboardModalVisible(true); }} />
            </Tooltip>
          )}
          {record.status === "待入职" && (
            <Popconfirm title="确认该候选人已入职？" onConfirm={() => handleConfirmOnboard(record.id)} okText="确定" cancelText="取消">
              <Tooltip title="确认入职">
                <Button type="text" icon={<CheckOutlined style={{ color: '#8B5CF6' }} />} size="small" />
              </Tooltip>
            </Popconfirm>
          )}
          <Tooltip title={["待HR审批", "待面试官审批", "待老板审批"].includes(record.status) ? "候选人正在审批流程中，请等待审批结束后操作" : "加入人才库"}>
            <Button type="text" icon={<DatabaseOutlined style={{ color: '#8B5CF6' }} />} size="small" disabled={["待HR审批", "待面试官审批", "待老板审批"].includes(record.status)} onClick={() => { setAddToPoolCandidate(record); setAddToPoolModalVisible(true); }} />
          </Tooltip>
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
        {user?.role === "hr" && (
          <Typography.Text type="secondary" style={{ fontSize: 13 }}>
            仅显示您上传的候选人
          </Typography.Text>
        )}
      </div>

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 12, alignItems: 'center', flexWrap: 'wrap' }}>
          <AutoComplete
            value={searchName}
            options={nameOptions}
            onChange={(value) => setSearchName(value)}
            onSelect={(value) => setSearchName(value)}
            style={{ width: 180 }}
            placeholder="搜索姓名"
            allowClear
            suffixIcon={<SearchOutlined />}
            filterOption={(inputValue, option) =>
              option.value.toLowerCase().includes(inputValue.toLowerCase())
            }
          />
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
            <Option value="待通知入职">待通知入职</Option>
            <Option value="待入职">待入职</Option>
            <Option value="已入职">已入职</Option>
            <Option value="已离职">已离职</Option>
          </Select>
          <SmartDateRangePicker
            value={dateRange}
            onChange={(dates) => setDateRange(dates)}
            placeholder={['开始日期', '结束日期']}
            allowClear
          />
          <Select
            value={scoreRange}
            style={{ width: 170, borderRadius: 12 }}
            onChange={(value) => setScoreRange(value || null)}
            placeholder="评分区间"
            allowClear
            suffixIcon={<StarOutlined />}
          >
            <Option value="85-100">85-100 强烈推荐</Option>
            <Option value="70-84">70-84 推荐</Option>
            <Option value="50-69">50-69 待定</Option>
            <Option value="0-49">0-49 不推荐</Option>
          </Select>
        </div>
      </div>

      {scoringCriteria && (
        <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
          <Collapse
            ghost
            items={[{
              key: 'scoring',
              label: (
                <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                  <InfoCircleOutlined style={{ color: '#8B5CF6' }} />
                  <span style={{ fontWeight: 500 }}>AI评分标准</span>
                  {isDirector && (
                    <Button
                      type="link"
                      size="small"
                      icon={<EditOutlined />}
                      onClick={(e) => { e.stopPropagation(); openScoringEdit(); }}
                    >
                      编辑权重
                    </Button>
                  )}
                </div>
              ),
              children: (
                <div>
                  <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap', marginBottom: 16 }}>
                    {scoringCriteria.dimensions?.map((dim, idx) => (
                      <Card key={idx} size="small" style={{ flex: '1 1 180px', minWidth: 180, background: '#fafafa' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                          <span style={{ fontWeight: 600, fontSize: 14 }}>{dim.name}</span>
                          <Tag color="#8B5CF6" style={{ borderRadius: '12px' }}>{dim.weight}分</Tag>
                        </div>
                        <Progress percent={dim.weight} size="small" strokeColor="#8B5CF6" showInfo={false} />
                        <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>{dim.description}</div>
                      </Card>
                    ))}
                  </div>
                  {scoringCriteria.recommendation_thresholds && (
                    <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap' }}>
                      <Tag color="#52c41a" style={{ borderRadius: '12px', padding: '4px 12px' }}>
                        强烈推荐 ≥{scoringCriteria.recommendation_thresholds.strongly_recommend}分
                      </Tag>
                      <Tag color="#73d13d" style={{ borderRadius: '12px', padding: '4px 12px' }}>
                        推荐 ≥{scoringCriteria.recommendation_thresholds.recommend}分
                      </Tag>
                      <Tag color="#fa8c16" style={{ borderRadius: '12px', padding: '4px 12px' }}>
                        待定 ≥{scoringCriteria.recommendation_thresholds.pending}分
                      </Tag>
                      <Tag color="#ff4d4f" style={{ borderRadius: '12px', padding: '4px 12px' }}>
                        不推荐 &lt;{scoringCriteria.recommendation_thresholds.pending}分
                      </Tag>
                    </div>
                  )}
                </div>
              ),
            }]}
          />
        </div>
      )}

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <Table
          dataSource={candidates}
          columns={columns}
          rowKey="id"
          loading={loading}
          pagination={{
            current: pagination.current,
            pageSize: pagination.pageSize,
            total: pagination.total,
            showTotal: (total) => `共 ${total} 条`,
            showSizeChanger: true,
            showQuickJumper: true,
          }}
          onChange={(page, pageSize) => fetchCandidates(page, pageSize)}
          locale={{ emptyText: "暂无候选人数据" }}
          scroll={{ x: 1220 }}
          style={{ borderRadius: 16, fontSize: '14px' }}
          rowClassName={() => "candidate-table-row"}
        />
      </div>

      <Modal
        title={resumeCandidate ? `简历详情 - ${resumeCandidate.name}` : "简历详情"}
        open={resumeModalVisible}
        onCancel={handleCloseResume}
        footer={null}
        width={1400}
        className="resume-detail-modal"
      >
        {resumeCandidate && (
          <Row gutter={24} className="resume-detail-row">
            <Col xs={24} md={8} className="resume-detail-left">
              <Descriptions size="small" column={1} bordered style={{ marginBottom: 16 }}>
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
                  <Descriptions.Item label="技能">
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
              
              <div style={{ display: "flex", gap: 12, marginBottom: 12, flexDirection: 'column' }}>
                {resumeCandidate.score_highlights && (
                  <Card size="small" title={<span><StarOutlined style={{ color: "#52c41a", marginRight: 4 }} />亮点</span>}>
                    {resumeCandidate.score_highlights.split("|||").filter(Boolean).map((h, idx) => (
                      <div key={idx} style={{ color: "#52c41a", marginBottom: 4 }}>• {h}</div>
                    ))}
                  </Card>
                )}
                {resumeCandidate.score_concerns && (
                  <Card size="small" title={<span><WarningOutlined style={{ color: "#faad14", marginRight: 4 }} />疑虑</span>}>
                    {resumeCandidate.score_concerns.split("|||").filter(Boolean).map((c, idx) => (
                      <div key={idx} style={{ color: "#faad14", marginBottom: 4 }}>• {c}</div>
                    ))}
                  </Card>
                )}
              </div>
            </Col>
            
            <Col xs={24} md={16} className="resume-detail-right">
              <h4 style={{ marginBottom: 8 }}>简历预览</h4>
              {resumeLoading ? (
                <div style={{ textAlign: "center", padding: 20 }}><Spin tip="加载中..." /></div>
              ) : (
                <Tabs defaultActiveKey="pdf" onTabClick={(key) => {
                  if (key === "attachments" && resumeCandidate?.id) {
                    fetchAttachments(resumeCandidate.id);
                  }
                }}>
                  <Tabs.TabPane tab={
                    <span>
                      简历原件
                      {resumeFileSize && (
                        <span style={{ marginLeft: 8, fontSize: 12, color: '#999', fontWeight: 'normal' }}>
                          ({resumeFileSize > 1024 * 1024 
                            ? `${(resumeFileSize / (1024 * 1024)).toFixed(2)} MB` 
                            : `${(resumeFileSize / 1024).toFixed(2)} KB`})
                        </span>
                      )}
                    </span>
                  } key="pdf">
                    {resumeFileUrl ? (
                      <div style={{ border: '1px solid #d9d9d9', borderRadius: 6, overflow: 'hidden', position: 'relative' }}>
                        <iframe
                          src={resumeFileUrl}
                          style={{ width: '100%', height: 'calc(80vh - 120px)', border: 'none' }}
                          title="简历预览"
                        />
                        <div style={{ position: 'absolute', top: 8, right: 8, zIndex: 10 }}>
                          <Button
                            type="primary"
                            size="small"
                            icon={<DownloadOutlined />}
                            href={resumeFileUrl}
                            download
                          >
                            下载
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <div style={{ textAlign: 'center', padding: 40, color: '#999' }}>
                        无法加载简历文件
                      </div>
                    )}
                  </Tabs.TabPane>
                  <Tabs.TabPane tab="文本摘要" key="text">
                    <pre style={{ background: "#f5f5f5", padding: 12, borderRadius: 6, maxHeight: 600, overflow: "auto", fontSize: 12, whiteSpace: "pre-wrap", wordBreak: "break-word" }}>
                      {resumeContent}
                    </pre>
                  </Tabs.TabPane>
                  <Tabs.TabPane tab="作品附件" key="attachments">
                    <div>
                      <Dragger
                        name="file"
                        beforeUpload={(file) => handleAttachmentUpload(file, resumeCandidate?.id)}
                        showUploadList={false}
                        style={{ borderRadius: 12, background: '#F5F7FA', borderStyle: 'dashed', marginBottom: 16 }}
                        accept=".pdf,.mov,.mp4,.avi,.mkv,.webm,.wmv,.jpg,.jpeg,.png,.gif,.webp,.zip"
                        maxCount={20}
                      >
                        <p className="ant-upload-drag-icon">
                          <UploadOutlined style={{ fontSize: 32, color: '#8B5CF6' }} />
                        </p>
                        <p className="ant-upload-text" style={{ fontSize: 14, color: '#374151' }}>点击或拖拽作品文件到此区域上传</p>
                        <p className="ant-upload-hint">
                          支持 PDF、MOV、MP4、AVI、MKV、WebM、WMV、JPG、PNG、GIF、WebP、ZIP，单个文件最大 1GB
                        </p>
                      </Dragger>

                      {Object.keys(uploadProgress).length > 0 && (
                        <div style={{ marginBottom: 16 }}>
                          {Object.entries(uploadProgress).map(([uploadId, progress]) => (
                            <div key={uploadId} style={{ marginBottom: 8, padding: '8px 12px', background: '#f5f5f5', borderRadius: 6 }}>
                              <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                                <span style={{ fontSize: 13, fontWeight: 500 }}>{uploadingFiles[uploadId]}</span>
                                <span style={{ fontSize: 12, color: '#666' }}>{progress}%</span>
                              </div>
                              <Progress percent={progress} size="small" status="active" showInfo={false} />
                            </div>
                          ))}
                        </div>
                      )}

                      <Spin spinning={attachmentsLoading}>
                        {attachments.length > 0 && (
                          <div style={{ marginTop: 8 }}>
                            {attachments.map((attachment, index) => {
                              const attachmentUrl = `/candidates/${resumeCandidate.id}/attachments/${index}/file`;
                              const isImage = isImageFile(attachment.filename);
                              const isVideo = isVideoFile(attachment.filename);
                              const isPdf = isPdfFile(attachment.filename);
                              
                              // 加载图片blob（如果还没加载）
                              if (isImage && !imageBlobUrls[index]) {
                                loadImageBlob(attachmentUrl, index);
                              }
                              
                              const handlePreview = () => {
                                if (isVideo) {
                                  handleVideoPreview(attachmentUrl, attachment.filename);
                                } else if (isPdf) {
                                  handlePdfPreview(attachmentUrl, attachment.filename);
                                }
                              };
                              
                              return (
                                <Card
                                  key={attachment.id || index}
                                  size="small"
                                  style={{ marginBottom: 12, display: 'flex', alignItems: 'center' }}
                                  actions={[
                                    (isImage || isVideo || isPdf) && (
                                      <Button
                                        key="preview"
                                        type="link"
                                        size="small"
                                        icon={isImage ? <EyeOutlined /> : isVideo ? <PlayCircleOutlined /> : <FileTextOutlined />}
                                        onClick={handlePreview}
                                      >
                                        预览
                                      </Button>
                                    ),
                                    <Button
                                      key="download"
                                      type="link"
                                      size="small"
                                      icon={<DownloadOutlined />}
                                      onClick={() => handleAttachmentDownload(attachmentUrl, attachment.filename)}
                                    >
                                      下载
                                    </Button>,
                                    <Popconfirm
                                      key="delete"
                                      title="确定删除该附件？"
                                      onConfirm={() => handleAttachmentDelete(resumeCandidate.id, index)}
                                      okText="确定"
                                      cancelText="取消"
                                    >
                                      <Button type="link" size="small" danger icon={<DeleteOutlined />}>
                                        删除
                                      </Button>
                                    </Popconfirm>
                                  ].filter(Boolean)}
                                >
                                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, flex: 1 }}>
                                    {isImage ? (
                                      <Image
                                        src={imageBlobUrls[index] || attachmentUrl}
                                        width={60}
                                        height={60}
                                        style={{ objectFit: 'cover', borderRadius: 4, cursor: 'pointer' }}
                                        fallback="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
                                      />
                                    ) : isVideo ? (
                                      <div
                                        style={{ width: 60, height: 60, background: '#000', borderRadius: 4, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
                                        onClick={handlePreview}
                                      >
                                        <PlayCircleOutlined style={{ fontSize: 24, color: '#fff' }} />
                                      </div>
                                    ) : isPdf ? (
                                      <div
                                        style={{ width: 60, height: 60, background: '#f0f0f0', borderRadius: 4, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
                                        onClick={handlePreview}
                                      >
                                        <FileTextOutlined style={{ fontSize: 24, color: '#8B5CF6' }} />
                                      </div>
                                    ) : (
                                      <div style={{ width: 60, height: 60, background: '#f0f0f0', borderRadius: 4, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                                        <PictureOutlined style={{ fontSize: 24, color: '#999' }} />
                                      </div>
                                    )}
                                    <div style={{ flex: 1 }}>
                                      <div style={{ fontWeight: 500, marginBottom: 4 }}>{attachment.filename}</div>
                                      <div style={{ fontSize: 12, color: '#999' }}>
                                        {formatFileSize(attachment.size)} &nbsp;|&nbsp; {dayjs.utc(attachment.uploaded_at).local().format("YYYY-MM-DD HH:mm")}
                                      </div>
                                    </div>
                                  </div>
                                </Card>
                              );
                            })}
                          </div>
                        )}
                        {attachments.length === 0 && !attachmentsLoading && (
                          <div style={{ textAlign: 'center', padding: 20, color: '#999' }}>
                            暂无作品附件，请上传
                          </div>
                        )}
                      </Spin>
                    </div>
                  </Tabs.TabPane>
                </Tabs>
              )}
            </Col>
          </Row>
        )}
      </Modal>

      <Modal
        title="加入人才库"
        open={addToPoolModalVisible}
        onCancel={() => { setAddToPoolModalVisible(false); setAddToPoolCandidate(null); }}
        onOk={handleAddToPool}
        okText="确认加入"
        cancelText="取消"
      >
        {addToPoolCandidate && (
          <div>
            <p>将 <strong>{addToPoolCandidate.name}</strong> 加入人才库</p>
            <div style={{ marginTop: 12 }}>
              <span style={{ marginRight: 12 }}>选择分类：</span>
              <Select value={addToPoolCategory} onChange={(value) => setAddToPoolCategory(value)} style={{ width: 200 }}>
                <Option value="hiring_reserve">录用备选</Option>
                <Option value="outsource">可外包人才</Option>
              </Select>
            </div>
          </div>
        )}
      </Modal>

      <Modal
        title="安排入职"
        open={onboardModalVisible}
        onCancel={() => { setOnboardModalVisible(false); setOnboardCandidate(null); }}
        footer={null}
      >
        {onboardCandidate && (
          <Form
            onFinish={handleScheduleOnboard}
            layout="vertical"
          >
            <Form.Item>
              <p>为 <strong>{onboardCandidate.name}</strong> 安排入职时间</p>
            </Form.Item>
            
            <Form.Item
              label="入职日期"
              name="onboard_date"
              rules={[{ required: true, message: "请选择入职日期" }]}
            >
              <DatePicker style={{ width: "100%" }} />
            </Form.Item>
            
            <Form.Item
              label="备注"
              name="hire_notes"
            >
              <Input.TextArea rows={3} placeholder="入职相关备注信息" />
            </Form.Item>
            
            <Form.Item style={{ marginBottom: 0 }}>
              <Space style={{ width: '100%', justifyContent: 'flex-end' }}>
                <Button onClick={() => { setOnboardModalVisible(false); setOnboardCandidate(null); }}>
                  取消
                </Button>
                <Button type="primary" htmlType="submit">
                  确认安排
                </Button>
              </Space>
            </Form.Item>
          </Form>
        )}
      </Modal>

      <Modal
        title="编辑评分权重"
        open={scoringEditVisible}
        onCancel={() => setScoringEditVisible(false)}
        width={700}
        confirmLoading={scoringSaving}
        onOk={handleSaveScoringCriteria}
        okText="保存"
        cancelText="取消"
      >
        {editingCriteria && (
          <div>
            <div style={{ marginBottom: 16 }}>
              <h4 style={{ marginBottom: 12 }}>评分维度</h4>
              {editingCriteria.dimensions.map((dim, idx) => (
                <Card key={idx} size="small" style={{ marginBottom: 12 }}>
                  <div style={{ display: 'flex', gap: 12, alignItems: 'flex-start' }}>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>维度名称</div>
                      <Input
                        value={dim.name}
                        onChange={(e) => {
                          const newCriteria = { ...editingCriteria };
                          newCriteria.dimensions = [...newCriteria.dimensions];
                          newCriteria.dimensions[idx] = { ...newCriteria.dimensions[idx], name: e.target.value };
                          setEditingCriteria(newCriteria);
                        }}
                        placeholder="维度名称"
                      />
                    </div>
                    <div style={{ width: 100 }}>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>权重（分）</div>
                      <InputNumber
                        value={dim.weight}
                        min={0}
                        max={100}
                        onChange={(value) => {
                          const newCriteria = { ...editingCriteria };
                          newCriteria.dimensions = [...newCriteria.dimensions];
                          newCriteria.dimensions[idx] = { ...newCriteria.dimensions[idx], weight: value || 0 };
                          setEditingCriteria(newCriteria);
                        }}
                        style={{ width: '100%' }}
                      />
                    </div>
                    <div style={{ flex: 2 }}>
                      <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>说明</div>
                      <Input
                        value={dim.description}
                        onChange={(e) => {
                          const newCriteria = { ...editingCriteria };
                          newCriteria.dimensions = [...newCriteria.dimensions];
                          newCriteria.dimensions[idx] = { ...newCriteria.dimensions[idx], description: e.target.value };
                          setEditingCriteria(newCriteria);
                        }}
                        placeholder="维度说明"
                      />
                    </div>
                    <Button
                      type="text"
                      danger
                      icon={<MinusCircleOutlined />}
                      onClick={() => {
                        const newCriteria = { ...editingCriteria };
                        newCriteria.dimensions = newCriteria.dimensions.filter((_, i) => i !== idx);
                        setEditingCriteria(newCriteria);
                      }}
                      style={{ marginTop: 20 }}
                    />
                  </div>
                </Card>
              ))}
              <Button
                type="dashed"
                onClick={() => {
                  const newCriteria = { ...editingCriteria };
                  newCriteria.dimensions = [...newCriteria.dimensions, { name: "", weight: 0, description: "" }];
                  setEditingCriteria(newCriteria);
                }}
                icon={<PlusOutlined />}
                style={{ width: '100%' }}
              >
                添加维度
              </Button>
              <div style={{ marginTop: 8, textAlign: 'right', color: editingCriteria.dimensions.reduce((sum, d) => sum + (d.weight || 0), 0) === 100 ? '#52c41a' : '#ff4d4f' }}>
                权重总和：{editingCriteria.dimensions.reduce((sum, d) => sum + (d.weight || 0), 0)} / 100
              </div>
            </div>
            <div>
              <h4 style={{ marginBottom: 12 }}>推荐等级阈值</h4>
              <div style={{ display: 'flex', gap: 16, flexWrap: 'wrap' }}>
                <div>
                  <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>强烈推荐 ≥</div>
                  <InputNumber
                    value={editingCriteria.recommendation_thresholds?.strongly_recommend}
                    min={0}
                    max={100}
                    onChange={(value) => {
                      const newCriteria = { ...editingCriteria };
                      newCriteria.recommendation_thresholds = { ...newCriteria.recommendation_thresholds, strongly_recommend: value || 0 };
                      setEditingCriteria(newCriteria);
                    }}
                  />
                </div>
                <div>
                  <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>推荐 ≥</div>
                  <InputNumber
                    value={editingCriteria.recommendation_thresholds?.recommend}
                    min={0}
                    max={100}
                    onChange={(value) => {
                      const newCriteria = { ...editingCriteria };
                      newCriteria.recommendation_thresholds = { ...newCriteria.recommendation_thresholds, recommend: value || 0 };
                      setEditingCriteria(newCriteria);
                    }}
                  />
                </div>
                <div>
                  <div style={{ fontSize: 12, color: '#999', marginBottom: 4 }}>待定 ≥</div>
                  <InputNumber
                    value={editingCriteria.recommendation_thresholds?.pending}
                    min={0}
                    max={100}
                    onChange={(value) => {
                      const newCriteria = { ...editingCriteria };
                      newCriteria.recommendation_thresholds = { ...newCriteria.recommendation_thresholds, pending: value || 0 };
                      setEditingCriteria(newCriteria);
                    }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>

      {/* [ENHANCE-UPLOAD] 视频预览弹窗 */}
      <Modal
        title={videoPreviewName || "视频预览"}
        open={videoPreviewVisible}
        onCancel={() => {
          if (videoPreviewUrl) {
            URL.revokeObjectURL(videoPreviewUrl);
          }
          setVideoPreviewVisible(false);
          setVideoPreviewUrl("");
          setVideoPreviewName("");
        }}
        footer={null}
        width={900}
        destroyOnHidden
      >
        {videoPreviewUrl && (
          <video
            src={videoPreviewUrl}
            controls
            autoPlay
            style={{ width: '100%', maxHeight: '70vh', borderRadius: 8 }}
          >
            您的浏览器不支持视频播放
          </video>
        )}
      </Modal>

      {/* PDF预览弹窗 */}
      <Modal
        title={pdfPreviewName || "PDF预览"}
        open={pdfPreviewVisible}
        onCancel={() => {
          if (pdfPreviewUrl) {
            URL.revokeObjectURL(pdfPreviewUrl);
          }
          setPdfPreviewVisible(false);
          setPdfPreviewUrl("");
          setPdfPreviewName("");
        }}
        footer={null}
        width={900}
        destroyOnHidden
      >
        {pdfPreviewUrl && (
          <div style={{ border: '1px solid #d9d9d9', borderRadius: 6, overflow: 'hidden' }}>
            <iframe
              src={pdfPreviewUrl}
              style={{ width: '100%', height: '70vh', border: 'none' }}
              title="PDF预览"
            />
          </div>
        )}
      </Modal>
    </div>
  );
};

const styles = `
  .resume-detail-modal .ant-modal-body {
    max-height: 80vh;
    overflow-y: auto;
  }
  
  .resume-detail-row {
    min-height: calc(80vh - 120px);  /* [PDF-PREVIEW] 原值: 600px，自适应窗口高度 */
  }
  
  .resume-detail-left {
    overflow-y: auto;
    max-height: 75vh;
  }
  
  .resume-detail-right {
    overflow-y: auto;
    max-height: 75vh;
  }
  
  @media (max-width: 800px) {
    .resume-detail-modal .ant-modal {
      max-width: 95vw !important;
      margin: 16px auto !important;
    }
    
    .resume-detail-row {
      min-height: auto;
    }
    
    .resume-detail-left,
    .resume-detail-right {
      max-height: none;
      overflow-y: visible;
    }
    
    .resume-detail-left {
      margin-bottom: 24px;
    }
  }
`;

const styleElement = document.createElement('style');
styleElement.textContent = styles;
if (!document.querySelector('style[data-resume-detail-styles]')) {
  styleElement.setAttribute('data-resume-detail-styles', 'true');
  document.head.appendChild(styleElement);
}

export default Candidates;

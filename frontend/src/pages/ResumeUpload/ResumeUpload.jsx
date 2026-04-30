import { useState, useEffect } from "react";
import {
  Button,
  Upload,
  App,
  Select,
  Tag,
  Descriptions,
  Spin,
  Avatar,
} from "antd";
import { UploadOutlined, CheckCircleOutlined, CloseCircleOutlined, FileTextOutlined, TrophyOutlined } from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import "../../styles/theme.css";

const { Dragger } = Upload;
const { Option } = Select;

const ResumeUpload = () => {
  const { message } = App.useApp();
  const [jobs, setJobs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadResults, setUploadResults] = useState([]);
  const [queueInfo, setQueueInfo] = useState(null);

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(fetchQueueStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  const fetchJobs = async () => {
    try {
      const response = await axiosInstance.get("/jobs/");
      setJobs(response.data || []);
    } catch (error) {
      console.error("获取岗位列表失败:", error);
    }
  };

  const fetchQueueStatus = async () => {
    try {
      const response = await axiosInstance.get("/candidates/queue-status");
      if (response.data.waiting_count > 0 || response.data.current_running > 0) {
        setQueueInfo(response.data);
      } else {
        setQueueInfo(null);
      }
    } catch (error) {
      console.error("获取队列状态失败:", error);
    }
  };

  const isAllowedFile = (file) => {
    const allowedTypes = [
      "application/pdf",
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      "text/plain",
    ];
    const allowedExtensions = [".pdf", ".docx", ".txt"];
    const fileName = file.name || "";
    const ext = fileName.substring(fileName.lastIndexOf(".")).toLowerCase();
    if (allowedExtensions.includes(ext)) return true;
    if (allowedTypes.includes(file.type)) return true;
    return false;
  };

  const handleBeforeUpload = (file) => {
    if (!isAllowedFile(file)) {
      message.error(`${file.name}：只支持 PDF、Word(.docx) 和 TXT 格式的简历文件`);
      return false;
    }
    const maxSize = 10 * 1024 * 1024;
    if (file.size > maxSize) {
      message.error(`${file.name}：文件大小不能超过 10MB`);
      return false;
    }
    return false;
  };

  const handleFileChange = (info) => {
    const maxFiles = 10;
    let fileList = info.fileList;
    if (fileList.length > maxFiles) {
      message.warning(`最多只能上传 ${maxFiles} 个文件`);
      fileList = fileList.slice(0, maxFiles);
    }
    const validFiles = fileList.filter((file) => {
      if (!isAllowedFile(file)) {
        message.error(`${file.name}：只支持 PDF、Word(.docx) 和 TXT 格式`);
        return false;
      }
      const maxSize = 10 * 1024 * 1024;
      if (file.size > maxSize) {
        message.error(`${file.name}：文件大小不能超过 10MB`);
        return false;
      }
      return true;
    });
    setSelectedFiles(validFiles);
    setUploadResults([]);
  };

  const handleBatchUpload = async () => {
    if (selectedFiles.length === 0) {
      message.warning("请先选择要上传的简历文件");
      return;
    }

    setUploading(true);
    setUploadResults([]);
    setQueueInfo(null);
    const results = [];

    try {
      const queueResponse = await axiosInstance.get("/candidates/queue-status");
      const currentQueueInfo = queueResponse.data;
      setQueueInfo(currentQueueInfo);
      if (currentQueueInfo.waiting_count > 0 || currentQueueInfo.current_running > 0) {
        const waitMinutes = Math.ceil(currentQueueInfo.estimated_wait_seconds / 60);
        message.info(`当前有 ${currentQueueInfo.waiting_count + currentQueueInfo.current_running} 个简历正在处理中，预计等待 ${waitMinutes} 分钟`);
      }
    } catch (error) {
      console.error("获取队列状态失败:", error);
    }

    for (let i = 0; i < selectedFiles.length; i++) {
      const fileObj = selectedFiles[i];
      try {
        const fileFormData = new FormData();
        fileFormData.append("file", fileObj.originFileObj);
        if (selectedJobId) {
          fileFormData.append("job_id", selectedJobId);
        }

        const uploadResponse = await axiosInstance.post(
          "/candidates/upload-resume-auto",
          fileFormData,
          { headers: { "Content-Type": "multipart/form-data" } }
        );

        const extractedInfo = uploadResponse.data.extracted_info || {};
        const candidate = uploadResponse.data.candidate || {};

        results.push({
          fileName: fileObj.name,
          success: true,
          candidateName: candidate.name || extractedInfo.name || "未知",
          extractedInfo,
          candidateId: candidate.id,
          score: candidate.score,
          recommendation: candidate.recommendation,
        });
      } catch (error) {
        results.push({
          fileName: fileObj.name,
          success: false,
          error: error.response?.data?.detail || error.message || "上传失败",
        });
      }
    }

    setUploadResults(results);
    setUploading(false);

    const successful = results.filter((r) => r.success).length;
    const failed = results.filter((r) => !r.success).length;

    if (successful > 0) {
      message.success(`上传完成！成功：${successful}个${failed > 0 ? `，失败：${failed}个` : ""}`);
    }
    if (failed > 0 && successful === 0) {
      message.error(`全部上传失败，请检查文件格式`);
    }
  };

  const renderExtractedInfo = (info, result) => {
    if (!info || Object.keys(info).length === 0) {
      return <span style={{ color: "#999" }}>未提取到信息</span>;
    }

    const fields = [
      { key: "name", label: "姓名" },
      { key: "email", label: "邮箱" },
      { key: "phone", label: "电话" },
      { key: "education", label: "学历" },
      { key: "major", label: "专业" },
      { key: "experience", label: "工作经验" },
      { key: "work_years", label: "工作年限" },
      { key: "skills", label: "技能标签" },
      { key: "summary", label: "个人简介" },
    ];

    return (
      <div>
        {result.score !== null && result.score !== undefined && (
          <div style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 12 }}>
            <div className="icon-box" style={{
              width: 48,
              height: 48,
              background: result.score >= 70 ? 'linear-gradient(135deg, #10B981, #3B82F6)' : result.score >= 50 ? 'linear-gradient(135deg, #F59E0B, #EF4444)' : 'linear-gradient(135deg, #EF4444, #EC4899)',
              fontSize: 20,
            }}>
              <TrophyOutlined />
            </div>
            <div>
              <span style={{ fontSize: 20, fontWeight: 700, color: result.score >= 70 ? '#10B981' : result.score >= 50 ? '#F59E0B' : '#EF4444' }}>
                {result.score}分
              </span>
              <span style={{ marginLeft: 8, fontSize: 14, color: '#6B7280' }}>
                {result.recommendation || "待定"}
              </span>
            </div>
          </div>
        )}
        <Descriptions size="small" column={2} bordered style={{ borderRadius: 12, overflow: 'hidden' }}>
          {fields.map(
            (field) =>
              info[field.key] && (
                <Descriptions.Item key={field.key} label={field.label}>
                  {field.key === "skills" ? (
                    info[field.key]
                      .split(/[,，、;；\s]+/)
                      .filter(Boolean)
                      .map((skill, idx) => (
                        <Tag key={idx} style={{ marginBottom: 2, borderRadius: '20px' }}>
                          {skill}
                        </Tag>
                      ))
                  ) : (
                    info[field.key]
                  )}
                </Descriptions.Item>
              )
          )}
        </Descriptions>
      </div>
    );
  };

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h1 className="page-title">简历上传</h1>
        <p className="page-subtitle">上传简历并自动解析候选人信息</p>
      </div>

      <div className="card" style={{ padding: '24px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 20, flexWrap: 'wrap' }}>
          <div className="icon-box icon-box-blue" style={{ width: 40, height: 40, fontSize: 18 }}>
            <FileTextOutlined />
          </div>
          <div style={{ flex: 1 }}>
            <span style={{ marginRight: 12, color: '#374151', fontWeight: 500 }}>选择目标岗位：</span>
            <Select
              style={{ width: 300, borderRadius: 12 }}
              onChange={(value) => {
                setSelectedJobId(value ? parseInt(value) : null);
              }}
              value={selectedJobId ? String(selectedJobId) : undefined}
              placeholder="选择岗位进行JD匹配评分"
              allowClear
            >
              {jobs.map((job) => (
                <Option key={job.id} value={String(job.id)}>
                  {job.title}
                </Option>
              ))}
            </Select>
          </div>
        </div>

        <Dragger
          name="file"
          multiple={true}
          beforeUpload={handleBeforeUpload}
          onChange={handleFileChange}
          fileList={selectedFiles}
          showUploadList={true}
          style={{ borderRadius: 16, background: '#F5F7FA', borderStyle: 'dashed' }}
        >
          <p className="ant-upload-drag-icon">
            <UploadOutlined style={{ fontSize: 32, color: '#8B5CF6' }} />
          </p>
          <p className="ant-upload-text" style={{ fontSize: 16, color: '#374151' }}>点击或拖拽简历文件到此区域上传</p>
          <p className="ant-upload-hint">
            支持 PDF、Word(.docx)、TXT 格式，单个文件最大 10MB，最多同时上传 10 个文件
          </p>
        </Dragger>

        {queueInfo && (queueInfo.waiting_count > 0 || queueInfo.current_running > 0) && (
          <div style={{
            marginTop: 16,
            padding: '12px 16px',
            background: '#EFF6FF',
            borderRadius: 12,
            border: '1px solid #BFDBFE',
            display: 'flex',
            alignItems: 'center',
            gap: 12
          }}>
            <div style={{
              width: 32,
              height: 32,
              borderRadius: '50%',
              background: 'linear-gradient(135deg, #3B82F6, #8B5CF6)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: '#fff',
              fontWeight: 600,
              fontSize: 14
            }}>
              <UploadOutlined />
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ fontWeight: 500, color: '#1E40AF' }}>
                AI处理队列状态
              </div>
              <div style={{ fontSize: 12, color: '#3B82F6', marginTop: 2 }}>
                正在处理: {queueInfo.current_running} 个&nbsp;&nbsp;|&nbsp;&nbsp;排队等待: {queueInfo.waiting_count} 个&nbsp;&nbsp;|&nbsp;&nbsp;预计等待: {Math.ceil(queueInfo.estimated_wait_seconds / 60)} 分钟
              </div>
            </div>
          </div>
        )}

        {selectedFiles.length > 0 && (
          <div style={{ marginTop: 16, textAlign: "center" }}>
            <Button
              type="primary"
              className="btn-gradient"
              onClick={handleBatchUpload}
              loading={uploading}
              icon={<UploadOutlined />}
              size="large"
            >
              {uploading ? "正在上传解析中..." : `上传并解析 ${selectedFiles.length} 个简历`}
            </Button>
          </div>
        )}
      </div>

      {uploadResults.length > 0 && (
        <div className="card" style={{ marginTop: 20, padding: '20px' }}>
          <h3 style={{ margin: '0 0 16px 0', fontSize: 18, fontWeight: 600 }}>上传结果</h3>
          {uploadResults.map((result, index) => (
            <div key={index} className="card" style={{ marginBottom: 16, borderLeft: `4px solid ${result.success ? '#10B981' : '#EF4444'}` }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: result.success ? 16 : 0 }}>
                {result.success ? (
                  <CheckCircleOutlined style={{ color: '#10B981', fontSize: 20 }} />
                ) : (
                  <CloseCircleOutlined style={{ color: '#EF4444', fontSize: 20 }} />
                )}
                <span style={{ fontWeight: 500 }}>{result.fileName}</span>
                {result.success && result.candidateName && (
                  <Avatar style={{ background: 'linear-gradient(135deg, #3B82F6, #8B5CF6)', fontSize: 12, marginLeft: 8 }}>
                    {result.candidateName.charAt(0)}
                  </Avatar>
                )}
                {result.success && result.score !== null && result.score !== undefined && (
                  <Tag style={{ borderRadius: '20px', border: 'none', background: `${result.score >= 70 ? '#10B981' : result.score >= 50 ? '#F59E0B' : '#EF4444'}15`, color: result.score >= 70 ? '#10B981' : result.score >= 50 ? '#F59E0B' : '#EF4444' }}>
                    {result.score}分
                  </Tag>
                )}
              </div>
              {result.success && (
                <div style={{ padding: '0 8px' }}>
                  {renderExtractedInfo(result.extractedInfo, result)}
                </div>
              )}
              {!result.success && (
                <p style={{ color: '#EF4444', margin: '0 0 0 30px' }}>{result.error}</p>
              )}
            </div>
          ))}
        </div>
      )}

      {uploading && (
        <div className="card" style={{ marginTop: 20, padding: "40px 0" }}>
          <Spin size="large" tip="正在上传并解析简历，请稍候...">
            <div style={{ padding: 50, textAlign: 'center' }}>
              <span style={{ color: '#6B7280' }}>处理中...</span>
            </div>
          </Spin>
        </div>
      )}
    </div>
  );
};

export default ResumeUpload;

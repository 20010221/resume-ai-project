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
  Modal,
  Table, // [ENHANCE-UPLOAD] 上传记录表格
} from "antd";
import { UploadOutlined, CheckCircleOutlined, CloseCircleOutlined, FileTextOutlined, TrophyOutlined, PlayCircleOutlined } from "@ant-design/icons"; // [ENHANCE-UPLOAD] 添加 PlayCircleOutlined
import { useNavigate } from "react-router-dom";
import axiosInstance from "../../utils/axiosInstance";
import "../../styles/theme.css";

const { Dragger } = Upload;
const { Option } = Select;

const ResumeUpload = () => {
  const { message } = App.useApp();
  const navigate = useNavigate();
  const [jobs, setJobs] = useState([]);
  const [selectedJobId, setSelectedJobId] = useState(null);
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [uploadResults, setUploadResults] = useState([]);
  const [queueInfo, setQueueInfo] = useState(null);
  const [duplicateModalVisible, setDuplicateModalVisible] = useState(false);
  const [duplicateCandidate, setDuplicateCandidate] = useState(null);
  const [pendingFile, setPendingFile] = useState(null);

  // [ENHANCE-UPLOAD] Task 6: 作品上传相关state
  const [portfolioCandidateId, setPortfolioCandidateId] = useState(null);
  const [portfolioCandidateName, setPortfolioCandidateName] = useState("");
  const [portfolioUploading, setPortfolioUploading] = useState(false);
  const [portfolioProgress, setPortfolioProgress] = useState(0);
  const [portfolioFiles, setPortfolioFiles] = useState([]);

  // [ENHANCE-UPLOAD] Task 7: 上传记录相关state
  const [uploadRecords, setUploadRecords] = useState([]);
  const [uploadRecordsTotal, setUploadRecordsTotal] = useState(0);
  const [uploadRecordsPage, setUploadRecordsPage] = useState(1);
  const [analyzingCandidates, setAnalyzingCandidates] = useState(new Set());

  // [ENHANCE-UPLOAD] Task 8: 预览相关state
  const [previewVideo, setPreviewVideo] = useState(null);
  const [previewImage, setPreviewImage] = useState(null);

  useEffect(() => {
    fetchJobs();
    fetchUploadRecords(); // [ENHANCE-UPLOAD] 获取上传记录
    const interval = setInterval(fetchQueueStatus, 30000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    if (analyzingCandidates.size === 0) return;
    
    const interval = setInterval(async () => {
      const updatedCandidates = new Set(analyzingCandidates);
      
      for (const candidateId of analyzingCandidates) {
        try {
          const response = await axiosInstance.get(`/candidates/${candidateId}`);
          if (response.data.name && response.data.name !== "未提取到信息") {
            updatedCandidates.delete(candidateId);
            fetchUploadRecords();
          }
        } catch (error) {
          console.error("获取候选人信息失败:", error);
        }
      }
      
      if (updatedCandidates.size !== analyzingCandidates.size) {
        setAnalyzingCandidates(updatedCandidates);
      }
    }, 5000);
    
    return () => clearInterval(interval);
  }, [analyzingCandidates]);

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

  // [ENHANCE-UPLOAD] Task 7: 获取上传记录
  const fetchUploadRecords = async (page = 1) => {
    try {
      const response = await axiosInstance.get("/uploads/upload-records", {
        params: { page, page_size: 10 }
      });
      if (response.data) {
        setUploadRecords(response.data.items || []);
        setUploadRecordsTotal(response.data.total || 0);
        setUploadRecordsPage(page);
      }
    } catch (error) {
      console.error("获取上传记录失败:", error);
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
        // [ENHANCE-UPLOAD] Task 6: 记录最后一个成功的候选人ID和姓名
        setPortfolioCandidateId(candidate.id);
        setPortfolioCandidateName(candidate.name || extractedInfo.name || "未知");
        // 添加到分析中列表
        if (candidate.id && (!candidate.name || candidate.name === "未提取到信息")) {
          setAnalyzingCandidates(prev => new Set([...prev, candidate.id]));
        }
      } catch (error) {
        if (error.response?.status === 409 && error.response?.data?.detail?.existing_candidate) {
          const existing = error.response.data.detail.existing_candidate;
          setDuplicateCandidate(existing);
          setPendingFile(fileObj);
          setDuplicateModalVisible(true);
          return;
        }
        results.push({
          fileName: fileObj.name,
          success: false,
          error: error.response?.data?.detail?.message || error.response?.data?.detail || error.message || "上传失败",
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

  const handleViewDuplicate = () => {
    setDuplicateModalVisible(false);
    navigate(`/candidates`);
  };

  const handleContinueUpload = async () => {
    setDuplicateModalVisible(false);
    if (!pendingFile) return;

    setUploading(true);
    const existingResults = [...uploadResults];
    try {
      const fileFormData = new FormData();
      fileFormData.append("file", pendingFile.originFileObj);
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

      existingResults.push({
        fileName: pendingFile.name,
        success: true,
        candidateName: candidate.name || extractedInfo.name || "未知",
        extractedInfo,
        candidateId: candidate.id,
        score: candidate.score,
        recommendation: candidate.recommendation,
      });
      // 添加到分析中列表
      if (candidate.id && (!candidate.name || candidate.name === "未提取到信息")) {
        setAnalyzingCandidates(prev => new Set([...prev, candidate.id]));
      }
    } catch (error) {
      existingResults.push({
        fileName: pendingFile.name,
        success: false,
        error: error.response?.data?.detail || error.message || "上传失败",
      });
    }

    setUploadResults(existingResults);
    setUploading(false);
    setPendingFile(null);

    const successful = existingResults.filter((r) => r.success).length;
    const failed = existingResults.filter((r) => !r.success).length;
    if (successful > 0) {
      message.success(`上传完成！成功：${successful}个${failed > 0 ? `，失败：${failed}个` : ""}`);
    }
  };

  // [ENHANCE-UPLOAD] Task 6: 作品上传相关函数
  const handlePortfolioFileChange = (info) => {
    setPortfolioFiles(info.fileList);
  };

  const handlePortfolioUpload = async () => {
    if (!portfolioCandidateId || portfolioFiles.length === 0) {
      message.warning("请先上传简历，再选择作品文件");
      return;
    }
    setPortfolioUploading(true);
    setPortfolioProgress(0);

    for (let i = 0; i < portfolioFiles.length; i++) {
      const fileObj = portfolioFiles[i];
      const formData = new FormData();
      formData.append("file", fileObj.originFileObj);

      try {
        await axiosInstance.post(
          `/candidates/${portfolioCandidateId}/attachments`,
          formData,
          {
            headers: { "Content-Type": "multipart/form-data" },
            onUploadProgress: (progressEvent) => {
              const percent = Math.round((progressEvent.loaded * 100) / progressEvent.total);
              setPortfolioProgress(percent);
            }
          }
        );
        message.success(`${fileObj.name} 上传成功`);
      } catch (error) {
        message.error(`${fileObj.name} 上传失败: ${error.response?.data?.detail || error.message}`);
      }
    }

    setPortfolioUploading(false);
    setPortfolioFiles([]);
    setPortfolioProgress(0);
    fetchUploadRecords();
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

      {/* [ENHANCE-UPLOAD] 作品上传区域 - 仅在简历上传成功后显示 */}
      {portfolioCandidateId && (
        <div className="card" style={{ marginTop: 20, padding: '24px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 20 }}>
            <div className="icon-box icon-box-purple" style={{ width: 40, height: 40, fontSize: 18 }}>
              <PlayCircleOutlined />
            </div>
            <div>
              <span style={{ color: '#374151', fontWeight: 500 }}>
                为 <Tag color="purple">{portfolioCandidateName}</Tag> 上传作品/视频
              </span>
            </div>
          </div>
          <Dragger
            name="file"
            multiple={true}
            beforeUpload={(file) => {
              const allowedExts = ['.mp4', '.mov', '.avi', '.mkv', '.webm', '.wmv', '.jpg', '.jpeg', '.png', '.gif', '.webp', '.pdf', '.zip'];
              const ext = '.' + (file.name || '').split('.').pop().toLowerCase();
              if (!allowedExts.includes(ext)) {
                message.error(`${file.name}：不支持该格式`);
                return false;
              }
              const maxSize = 1 * 1024 * 1024 * 1024;
              if (file.size > maxSize) {
                message.error(`${file.name}：文件大小不能超过1GB`);
                return false;
              }
              return false;
            }}
            onChange={handlePortfolioFileChange}
            showUploadList={true}
            style={{ borderRadius: 16, background: '#F5F7FA', borderStyle: 'dashed' }}
          >
            <p className="ant-upload-drag-icon">
              <UploadOutlined style={{ fontSize: 32, color: '#8B5CF6' }} />
            </p>
            <p className="ant-upload-text" style={{ fontSize: 16, color: '#374151' }}>点击或拖拽作品文件到此区域上传</p>
            <p className="ant-upload-hint">
              支持 MP4、MOV、AVI、MKV、WebM、WMV、JPG、PNG、GIF、WebP、PDF、ZIP，单个文件最大1GB
            </p>
          </Dragger>
          {portfolioFiles.length > 0 && (
            <div style={{ marginTop: 16, textAlign: "center" }}>
              <Button
                type="primary"
                className="btn-gradient"
                onClick={handlePortfolioUpload}
                loading={portfolioUploading}
                icon={<UploadOutlined />}
                size="large"
              >
                {portfolioUploading ? `上传中 ${portfolioProgress}%` : `上传 ${portfolioFiles.length} 个作品`}
              </Button>
            </div>
          )}
        </div>
      )}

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

      {/* [ENHANCE-UPLOAD] 上传记录列表 */}
      {uploadRecords.length > 0 && (
        <div className="card" style={{ marginTop: 20, padding: '20px' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
            <h3 style={{ margin: 0, fontSize: 18, fontWeight: 600 }}>今日上传记录</h3>
            <Button size="small" danger onClick={async () => {
              try {
                await axiosInstance.delete("/uploads/upload-records");
                message.success("上传记录已清除");
                fetchUploadRecords();
              } catch (error) {
                message.error("清除失败");
              }
            }}>清空记录</Button>
          </div>
          <Table
            dataSource={uploadRecords}
            rowKey="id"
            pagination={{
              current: uploadRecordsPage,
              pageSize: 10,
              total: uploadRecordsTotal,
              showTotal: (total) => `共 ${total} 条`,
              onChange: (page) => fetchUploadRecords(page),
            }}
            columns={[
              {
                title: "候选人",
                dataIndex: "candidate_name",
                key: "candidate_name",
                width: 120,
                render: (name, record) => {
                  const isAnalyzing = analyzingCandidates.has(record.candidate_id);
                  const displayName = isAnalyzing ? "正在分析中..." : (name || "未知");
                  return (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Avatar style={{ background: 'linear-gradient(135deg, #8B5CF6, #EC4899)', fontSize: 12 }}>
                        {displayName?.charAt(0)}
                      </Avatar>
                      <span style={{ fontWeight: 500, color: isAnalyzing ? '#999' : 'inherit' }}>{displayName}</span>
                    </div>
                  );
                },
              },
              {
                title: "应聘岗位",
                dataIndex: "job_title",
                key: "job_title",
                width: 140,
                render: (title) => title ? <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(59,130,246,0.1)', color: '#3B82F6' }}>{title}</Tag> : <span style={{ color: '#999' }}>未分配</span>,
              },
              {
                title: "作品状态",
                dataIndex: "attachment_count",
                key: "attachment_count",
                width: 120,
                render: (count) => (
                  <Tag color={count > 0 ? 'green' : 'default'}>
                    {count > 0 ? `已上传 ${count} 个` : '未上传'}
                  </Tag>
                ),
              },
              {
                title: "作品文件",
                dataIndex: "file_name",
                key: "file_name",
                render: (fileName, record) => {
                  const ext = (fileName || '').split('.').pop().toLowerCase();
                  const isVideo = ['mp4', 'mov', 'avi', 'mkv', 'webm', 'wmv'].includes(ext);
                  const isImage = ['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(ext);
                  return (
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      {isVideo ? (
                        <div style={{ width: 40, height: 40, background: '#000', borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center', cursor: 'pointer' }}
                          onClick={() => setPreviewVideo({ url: `/api/candidates/${record.candidate_id}/attachments/${record.attachment_index}/file`, name: fileName })}
                        >
                          <PlayCircleOutlined style={{ fontSize: 18, color: '#fff' }} />
                        </div>
                      ) : isImage ? (
                        <div style={{ width: 40, height: 40, borderRadius: 6, overflow: 'hidden', cursor: 'pointer' }}
                          onClick={() => setPreviewImage(`/api/candidates/${record.candidate_id}/attachments/${record.attachment_index}/file`)}
                        >
                          <img src={`/api/candidates/${record.candidate_id}/attachments/${record.attachment_index}/file`} style={{ width: '100%', height: '100%', objectFit: 'cover' }} alt="" />
                        </div>
                      ) : (
                        <div style={{ width: 40, height: 40, background: '#f0f0f0', borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                          <FileTextOutlined style={{ fontSize: 18, color: '#999' }} />
                        </div>
                      )}
                      <span>{fileName}</span>
                    </div>
                  );
                },
              },
              {
                title: "类型",
                dataIndex: "file_type",
                key: "file_type",
                width: 100,
                render: (type) => type ? <Tag style={{ borderRadius: '20px' }}>{type.split('/')[0]}</Tag> : '-',
              },
              {
                title: "大小",
                dataIndex: "file_size",
                key: "file_size",
                width: 100,
                render: (size) => {
                  if (!size) return '-';
                  if (size < 1024) return size + ' B';
                  if (size < 1024 * 1024) return (size / 1024).toFixed(1) + ' KB';
                  return (size / (1024 * 1024)).toFixed(1) + ' MB';
                },
              },
              {
                title: "上传时间",
                dataIndex: "created_at",
                key: "created_at",
                width: 160,
                render: (val) => val ? new Date(val).toLocaleString('zh-CN') : '-',
              },
            ]}
          />
        </div>
      )}

      <Modal
        title="该简历已存在"
        open={duplicateModalVisible}
        onCancel={() => setDuplicateModalVisible(false)}
        footer={null}
      >
        <div style={{ padding: '16px 0' }}>
          <p style={{ marginBottom: 16, color: '#666' }}>
            该候选人简历已存在于系统中，是否查看已有候选人记录？
          </p>
          {duplicateCandidate && (
            <Descriptions size="small" column={2} bordered style={{ marginBottom: 20 }}>
              <Descriptions.Item label="姓名">{duplicateCandidate.name}</Descriptions.Item>
              <Descriptions.Item label="邮箱">{duplicateCandidate.email}</Descriptions.Item>
              <Descriptions.Item label="状态" span={2}>
                <Tag style={{ borderRadius: '20px', border: 'none', background: '#3B82F615', color: '#3B82F6' }}>
                  {duplicateCandidate.status}
                </Tag>
              </Descriptions.Item>
            </Descriptions>
          )}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 12 }}>
            <Button onClick={handleContinueUpload}>
              继续上传（创建新记录）
            </Button>
            <Button type="primary" onClick={handleViewDuplicate}>
              查看已有候选人
            </Button>
          </div>
        </div>
      </Modal>

      {/* [ENHANCE-UPLOAD] 视频预览弹窗 */}
      <Modal
        title={previewVideo?.name || "视频预览"}
        open={!!previewVideo}
        onCancel={() => setPreviewVideo(null)}
        footer={null}
        width={900}
        destroyOnClose
      >
        {previewVideo && (
          <video
            src={previewVideo.url}
            controls
            autoPlay
            style={{ width: '100%', maxHeight: '70vh', borderRadius: 8 }}
          >
            您的浏览器不支持视频播放
          </video>
        )}
      </Modal>

      {/* [ENHANCE-UPLOAD] 图片预览 */}
      <Modal
        title="图片预览"
        open={!!previewImage}
        onCancel={() => setPreviewImage(null)}
        footer={null}
        width={800}
        destroyOnClose
      >
        {previewImage && (
          <img src={previewImage} style={{ width: '100%', borderRadius: 8 }} alt="预览" />
        )}
      </Modal>
    </div>
  );
};

export default ResumeUpload;

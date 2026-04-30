import { useState, useEffect, useCallback } from 'react'
import { Button, Modal, Form, Input, message, Space, Select, Row, Col, Tag, Popconfirm, Tooltip, Pagination } from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined, CopyOutlined,
  DollarOutlined, EnvironmentOutlined, TeamOutlined, BookOutlined, CalendarOutlined
} from '@ant-design/icons'
import axiosInstance from '../../utils/axiosInstance'
import { useWebSocket } from '../../hooks/useWebSocket'
import '../../styles/theme.css'
import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'

dayjs.extend(utc)

const { Option } = Select
const { TextArea } = Input

const Jobs = () => {
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(false)
  const [modalVisible, setModalVisible] = useState(false)
  const [form] = Form.useForm()
  const [currentJob, setCurrentJob] = useState(null)
  const [currentUser, setCurrentUser] = useState(null)
  const [detailModalVisible, setDetailModalVisible] = useState(false)
  const [selectedJob, setSelectedJob] = useState(null)
  const [currentPage, setCurrentPage] = useState(1)
  const pageSize = 9

  useEffect(() => {
    const userStr = localStorage.getItem("user");
    if (userStr) {
      setCurrentUser(JSON.parse(userStr));
    }
  }, []);

  const fetchJobs = useCallback(async () => {
    try {
      setLoading(true)
      const response = await axiosInstance.get('/jobs/')
      setJobs(response.data)
    } catch (error) {
      console.error('获取岗位列表失败:', error)
      message.error('获取岗位列表失败')
    } finally {
      setLoading(false)
    }
  }, [])

  const connectWebSocket = useCallback(() => {
  }, [fetchJobs]);

  useWebSocket({
    'job_created': () => fetchJobs(),
    'job_updated': () => fetchJobs(),
    'job_deleted': () => fetchJobs(),
  });

  useEffect(() => {
    fetchJobs()
  }, [fetchJobs])

  const handleSubmit = async (values) => {
    try {
      if (currentJob) {
        await axiosInstance.put(`/jobs/${currentJob.id}`, values)
        message.success('岗位更新成功')
      } else {
        await axiosInstance.post('/jobs/', values)
        message.success('岗位创建成功')
      }
      setModalVisible(false)
      form.resetFields()
      fetchJobs()
    } catch (error) {
      console.error('操作失败:', error)
      message.error('操作失败')
    }
  }

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/jobs/${id}`)
      message.success('岗位删除成功')
      fetchJobs()
    } catch (error) {
      console.error('删除失败:', error)
      message.error('删除失败')
    }
  }

  const openModal = (job = null) => {
    setCurrentJob(job)
    if (job) {
      form.setFieldsValue(job)
    } else {
      form.resetFields()
    }
    setModalVisible(true)
  }

  const handleViewDetail = (job) => {
    setSelectedJob(job)
    setDetailModalVisible(true)
  }

  const handleCopyJob = (job) => {
    const jobInfo = `
【职位名称】${job.title}
【薪资范围】${job.salary_range || '面议'}
【所属部门】${job.department}
【工作经验】${job.experience}
【学历要求】${job.education}

【职位描述】
${job.description}

【职位要求】
${job.requirements}
    `.trim()

    navigator.clipboard.writeText(jobInfo).then(() => {
      message.success('岗位信息已复制到剪贴板')
    }).catch(() => {
      message.error('复制失败，请手动复制')
    })
  }

  const getExperienceColor = (exp) => {
    if (exp && exp.includes('1')) return '#52c41a'
    if (exp && exp.includes('3')) return '#fa8c16'
    return '#722ed1'
  }

  const getEducationBg = (edu) => {
    return 'rgba(139,92,246,0.1)'
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">岗位管理</h1>
          <p className="page-subtitle">发布和管理招聘岗位</p>
        </div>
        {(currentUser?.role === "director" || currentUser?.role === "boss") && (
          <Button type="primary" icon={<PlusOutlined />} className="btn-gradient" onClick={() => openModal()}>
            添加新岗位
          </Button>
        )}
      </div>

      <Row gutter={[20, 20]}>
        {jobs
          .slice((currentPage - 1) * pageSize, currentPage * pageSize)
          .map((job) => (
          <Col xs={24} sm={12} lg={8} key={job.id}>
            <div className="card" style={{ position: 'relative', overflow: 'hidden', paddingBottom: 0 }}>
              <div style={{
                position: 'absolute',
                bottom: 0,
                left: 0,
                right: 0,
                height: '4px',
                background: 'linear-gradient(90deg, #3B82F6, #8B5CF6, #EC4899)',
              }} />
              <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                <div className="icon-box icon-box-purple" style={{ width: 40, height: 40, fontSize: 16 }}>
                  <TeamOutlined />
                </div>
                <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, flex: 1 }}>{job.title}</h3>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 10 }}>
                <span style={{ color: '#10B981', fontWeight: 600, fontSize: '15px' }}>{job.salary_range || '面议'}</span>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                <EnvironmentOutlined style={{ color: '#3B82F6', fontSize: 14 }} />
                <span style={{ fontSize: 13, color: '#6B7280' }}>{job.department}</span>
              </div>
              <div style={{ display: 'flex', gap: 8, marginBottom: 16, flexWrap: 'wrap' }}>
                <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(16,185,129,0.1)', color: '#10B981', fontSize: 12, padding: '2px 10px' }}>
                  {job.experience}
                </Tag>
                <Tag style={{ borderRadius: '20px', border: 'none', background: getEducationBg(job.education), color: '#7C3AED', fontSize: 12, padding: '2px 10px' }}>
                  {job.education}
                </Tag>
              </div>
              <div style={{
                borderTop: '1px solid #F3F4F6',
                paddingTop: 12,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                flexWrap: 'wrap',
                gap: 8,
              }}>
                <div style={{ fontSize: 12, color: '#9CA3AF' }}>
                  <CalendarOutlined style={{ marginRight: 4 }} />
                  {job.created_at ? dayjs.utc(job.created_at).local().format('YYYY-MM-DD HH:mm') : '-'}
                </div>
                <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                  <Button type="text" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(job)} style={{ fontSize: 12, padding: '2px 6px', height: 26 }}>
                    详情
                  </Button>
                  {(currentUser?.role === "director" || currentUser?.role === "boss") && (
                    <>
                      <Button type="text" size="small" icon={<EditOutlined />} onClick={() => openModal(job)} style={{ fontSize: 12, padding: '2px 6px', height: 26 }}>
                        编辑
                      </Button>
                      <Popconfirm title="确定删除该岗位？" onConfirm={() => handleDelete(job.id)} okText="确定" cancelText="取消">
                        <Button type="text" size="small" danger icon={<DeleteOutlined />} style={{ fontSize: 12, padding: '2px 6px', height: 26 }} />
                      </Popconfirm>
                    </>
                  )}
                </div>
              </div>
            </div>
          </Col>
        ))}
        {jobs.length === 0 && !loading && (
          <Col span={24}>
            <div style={{ textAlign: 'center', padding: '60px 0', color: '#9CA3AF' }}>
              <div className="empty-state-icon" style={{ width: '60px', height: '60px', fontSize: '24px', margin: '0 auto 12px' }}>
                <TeamOutlined />
              </div>
              <p>暂无岗位数据</p>
            </div>
          </Col>
        )}
      </Row>

      {jobs.length > pageSize && (
        <div style={{ textAlign: 'center', marginTop: 24 }}>
          <Pagination
            current={currentPage}
            pageSize={pageSize}
            total={jobs.length}
            onChange={(page) => setCurrentPage(page)}
            showSizeChanger={false}
            showTotal={(total) => `共 ${total} 条`}
          />
        </div>
      )}

      <Modal
        title={currentJob ? '编辑岗位' : '发布新岗位'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="title" label="职位标题" rules={[{ required: true, message: '请输入职位标题' }]}>
            <Input placeholder="请输入职位标题" />
          </Form.Item>
          <Form.Item name="salary_range" label="薪资范围">
            <Input placeholder="如：15K-25K 或 面议" />
          </Form.Item>
          <Form.Item name="department" label="部门" rules={[{ required: true, message: '请输入部门' }]}>
            <Input placeholder="请输入部门" />
          </Form.Item>
          <Form.Item name="experience" label="工作经验要求" rules={[{ required: true, message: '请输入工作经验要求' }]}>
            <Input placeholder="请输入工作经验要求，如：3-5年" />
          </Form.Item>
          <Form.Item name="education" label="教育背景要求" rules={[{ required: true, message: '请输入教育背景要求' }]}>
            <Input placeholder="请输入教育背景要求，如：本科及以上" />
          </Form.Item>
          <Form.Item name="description" label="职位描述" rules={[{ required: true, message: '请输入职位描述' }]}>
            <TextArea rows={4} placeholder="请输入职位描述" />
          </Form.Item>
          <Form.Item name="requirements" label="职位要求" rules={[{ required: true, message: '请输入职位要求' }]}>
            <TextArea rows={4} placeholder="请输入职位要求" />
          </Form.Item>
          <Form.Item style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Button onClick={() => setModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit" className="btn-gradient">确定</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="岗位详情"
        open={detailModalVisible}
        onCancel={() => setDetailModalVisible(false)}
        footer={[
          <Button key="copy" type="primary" icon={<CopyOutlined />} className="btn-gradient" onClick={() => handleCopyJob(selectedJob)}>
            复制信息
          </Button>,
          <Button key="close" onClick={() => setDetailModalVisible(false)}>关闭</Button>,
        ]}
        width={700}
      >
        {selectedJob && (
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
              <div className="icon-box icon-box-purple" style={{ width: 48, height: 48, fontSize: 20 }}>
                <TeamOutlined />
              </div>
              <div>
                <h2 style={{ margin: 0, fontSize: '20px', fontWeight: 600 }}>{selectedJob.title}</h2>
                <span style={{ color: '#10B981', fontSize: '16px', fontWeight: 500 }}>{selectedJob.salary_range || '面议'}</span>
              </div>
            </div>
            <div style={{ display: 'flex', gap: 16, marginBottom: 16, flexWrap: 'wrap' }}>
              <span style={{ fontSize: 13, color: '#6B7280' }}>
                <EnvironmentOutlined style={{ marginRight: 4, color: '#3B82F6' }} />
                {selectedJob.department}
              </span>
              <span style={{ fontSize: 13, color: '#6B7280' }}>
                <TeamOutlined style={{ marginRight: 4, color: '#8B5CF6' }} />
                {selectedJob.experience}
              </span>
              <span style={{ fontSize: 13, color: '#6B7280' }}>
                <BookOutlined style={{ marginRight: 4, color: '#7C3AED' }} />
                {selectedJob.education}
              </span>
            </div>
            <div style={{ marginBottom: 16 }}>
              <h4 style={{ margin: '0 0 8px', fontSize: '14px', fontWeight: 500 }}>职位描述</h4>
              <p style={{ margin: 0, color: '#6B7280', fontSize: '13px', whiteSpace: 'pre-wrap' }}>{selectedJob.description}</p>
            </div>
            <div>
              <h4 style={{ margin: '0 0 8px', fontSize: '14px', fontWeight: 500 }}>职位要求</h4>
              <p style={{ margin: 0, color: '#6B7280', fontSize: '13px', whiteSpace: 'pre-wrap' }}>{selectedJob.requirements}</p>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default Jobs

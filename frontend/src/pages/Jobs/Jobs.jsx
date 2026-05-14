import { useState, useEffect, useCallback } from 'react'
import { Button, Modal, Form, Input, App, Space, Select, Row, Col, Tag, Popconfirm, Tooltip, Pagination, Switch, Table } from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined, EyeOutlined, CopyOutlined,
  EnvironmentOutlined, TeamOutlined, BookOutlined,
  AppstoreOutlined, UnorderedListOutlined, SearchOutlined, FileTextOutlined
} from '@ant-design/icons'
import axiosInstance from '../../utils/axiosInstance'
import { useMessage } from '../../hooks/useMessage'
import { useWebSocket } from '../../hooks/useWebSocket'
import '../../styles/theme.css'
import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'

dayjs.extend(utc)

const { Option } = Select
const { TextArea } = Input

const Jobs = () => {
  const message = useMessage();
  const [jobs, setJobs] = useState([])
  const [loading, setLoading] = useState(false)
  const [modalVisible, setModalVisible] = useState(false)
  const [form] = Form.useForm()
  const [currentJob, setCurrentJob] = useState(null)
  const [currentUser, setCurrentUser] = useState(null)
  const [detailModalVisible, setDetailModalVisible] = useState(false)
  const [selectedJob, setSelectedJob] = useState(null)
  const [currentPage, setCurrentPage] = useState(1)
  const [viewMode, setViewMode] = useState('card')
  const [searchText, setSearchText] = useState('')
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

  const handleStatusChange = async (jobId, checked) => {
    try {
      const newStatus = checked ? 'online' : 'offline'
      await axiosInstance.patch(`/jobs/${jobId}/status`, { status: newStatus })
      message.success(checked ? '岗位已上线' : '岗位已下线')
      fetchJobs()
    } catch (error) {
      console.error('状态更新失败:', error)
      const detail = error.response?.data?.detail || '状态更新失败'
      message.error(detail)
      fetchJobs()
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

  const getEducationBg = (edu) => {
    return 'rgba(139,92,246,0.1)'
  }

  const filteredJobs = jobs.filter(job => {
    if (!searchText) return true
    const search = searchText.toLowerCase()
    return (
      job.title?.toLowerCase().includes(search) ||
      job.department?.toLowerCase().includes(search)
    )
  })

  const canEdit = currentUser?.role === "director" || currentUser?.role === "boss" || currentUser?.role === "hr"

  const columns = [
    {
      title: '职位标题',
      dataIndex: 'title',
      key: 'title',
      width: 180,
      render: (title, record) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <span style={{ fontWeight: 500 }}>{title}</span>
          {record.status === 'offline' && (
            <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(156,163,175,0.2)', color: '#9CA3AF', fontSize: 11, padding: '0 6px' }}>
              已下线
            </Tag>
          )}
        </div>
      ),
    },
    {
      title: '部门',
      dataIndex: 'department',
      key: 'department',
      width: 120,
      render: (dept) => (
        <span style={{ fontSize: 13, color: '#6B7280' }}>
          <EnvironmentOutlined style={{ color: '#3B82F6', marginRight: 4 }} />
          {dept}
        </span>
      ),
    },
    {
      title: '薪资范围',
      dataIndex: 'salary_range',
      key: 'salary_range',
      width: 120,
      render: (salary) => (
        <span style={{ color: '#10B981', fontWeight: 600, fontSize: 14 }}>{salary || '面议'}</span>
      ),
    },
    {
      title: '经验',
      dataIndex: 'experience',
      key: 'experience',
      width: 100,
      render: (exp) => (
        <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(16,185,129,0.1)', color: '#10B981', fontSize: 12, padding: '2px 8px' }}>
          {exp}
        </Tag>
      ),
    },
    {
      title: '学历',
      dataIndex: 'education',
      key: 'education',
      width: 100,
      render: (edu) => (
        <Tag style={{ borderRadius: '20px', border: 'none', background: getEducationBg(edu), color: '#7C3AED', fontSize: 12, padding: '2px 8px' }}>
          {edu}
        </Tag>
      ),
    },
    {
      title: () => (
        <div>
          <div>投递统计</div>
          <div style={{ fontSize: 11, color: '#9CA3AF', fontWeight: 400 }}>今日 / 累计</div>
        </div>
      ),
      key: 'stats',
      width: 120,
      render: (_, record) => (
        <span style={{ fontSize: 13 }}>
          <span style={{ fontWeight: 600, color: '#3B82F6' }}>{record.today_count || 0}</span>
          <span style={{ margin: '0 4px', color: '#D1D5DB' }}>|</span>
          <span style={{ fontWeight: 600, color: '#10B981' }}>{record.total_count || 0}</span>
        </span>
      ),
    },
    {
      title: '状态',
      dataIndex: 'status',
      key: 'status',
      width: 90,
      render: (status, record) => (
        <Switch
          checked={status !== 'offline'}
          onChange={(checked) => handleStatusChange(record.id, checked)}
          disabled={!canEdit}
          checkedChildren="上线"
          unCheckedChildren="下线"
          size="small"
        />
      ),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 160,
      render: (val) => val ? dayjs.utc(val).local().format('YYYY-MM-DD HH:mm') : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 140,
      render: (_, record) => (
        <Space size="small">
          <Button type="text" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(record)} style={{ fontSize: 12, padding: '2px 6px', height: 26 }}>
            详情
          </Button>
          {canEdit && (
            <>
              <Button type="text" size="small" icon={<EditOutlined />} onClick={() => openModal(record)} style={{ fontSize: 12, padding: '2px 6px', height: 26 }}>
                编辑
              </Button>
              <Popconfirm title="确定删除该岗位？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
                <Button type="text" size="small" danger icon={<DeleteOutlined />} style={{ fontSize: 12, padding: '2px 6px', height: 26 }} />
              </Popconfirm>
            </>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">岗位管理</h1>
          <p className="page-subtitle">发布和管理招聘岗位</p>
        </div>
        {canEdit && (
          <Button type="primary" icon={<PlusOutlined />} className="btn-gradient" onClick={() => openModal()}>
            添加新岗位
          </Button>
        )}
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <Button
            type={viewMode === 'card' ? 'primary' : 'default'}
            icon={<AppstoreOutlined />}
            onClick={() => setViewMode('card')}
            size="small"
            style={{ borderRadius: 8 }}
          />
          <Button
            type={viewMode === 'list' ? 'primary' : 'default'}
            icon={<UnorderedListOutlined />}
            onClick={() => setViewMode('list')}
            size="small"
            style={{ borderRadius: 8 }}
          />
        </div>
        <Input
          placeholder="搜索岗位名称或部门"
          prefix={<SearchOutlined style={{ color: '#9CA3AF' }} />}
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          allowClear
          style={{ width: 260, borderRadius: 12 }}
        />
      </div>

      {viewMode === 'card' ? (
        <>
          <Row gutter={[20, 20]}>
            {filteredJobs
              .slice((currentPage - 1) * pageSize, currentPage * pageSize)
              .map((job) => (
              <Col xs={24} sm={12} lg={8} key={job.id}>
                <div className="card" style={{
                  position: 'relative',
                  overflow: 'hidden',
                  paddingBottom: 0,
                  opacity: job.status === 'offline' ? 0.5 : 1,
                  transition: 'opacity 0.3s ease',
                }}>
                  <div style={{
                    position: 'absolute',
                    bottom: 0,
                    left: 0,
                    right: 0,
                    height: '4px',
                    background: job.status === 'offline'
                      ? 'linear-gradient(90deg, #9CA3AF, #D1D5DB, #9CA3AF)'
                      : 'linear-gradient(90deg, #3B82F6, #8B5CF6, #EC4899)',
                  }} />
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
                    <div className="icon-box icon-box-purple" style={{ width: 40, height: 40, fontSize: 16 }}>
                      <TeamOutlined />
                    </div>
                    <h3 style={{ margin: 0, fontSize: '16px', fontWeight: 600, flex: 1 }}>{job.title}</h3>
                    {job.status === 'offline' && (
                      <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(156,163,175,0.2)', color: '#9CA3AF', fontSize: 11, padding: '0 8px' }}>
                        已下线
                      </Tag>
                    )}
                    <span style={{ fontSize: 14, whiteSpace: 'nowrap' }}>
                      <span style={{ fontWeight: 600, color: '#3B82F6' }}>{job.today_count || 0}</span>
                      <span style={{ margin: '0 4px', color: '#D1D5DB' }}>|</span>
                      <span style={{ fontWeight: 600, color: '#10B981' }}>{job.total_count || 0}</span>
                    </span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 10 }}>
                    <span style={{ color: '#10B981', fontWeight: 600, fontSize: '15px' }}>{job.salary_range || '面议'}</span>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                    <EnvironmentOutlined style={{ color: '#3B82F6', fontSize: 14 }} />
                    <span style={{ fontSize: 13, color: '#6B7280' }}>{job.department}</span>
                  </div>
                  <div style={{ display: 'flex', gap: 8, marginBottom: 8, flexWrap: 'wrap' }}>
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
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                      <Switch
                        checked={job.status !== 'offline'}
                        onChange={(checked) => handleStatusChange(job.id, checked)}
                        disabled={!canEdit}
                        size="small"
                      />
                      <span style={{ fontSize: 12, color: job.status === 'offline' ? '#9CA3AF' : '#10B981' }}>
                        {job.status === 'offline' ? '已下线' : '上线中'}
                      </span>
                    </div>
                    <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                      <Button type="text" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(job)} style={{ fontSize: 12, padding: '2px 6px', height: 26 }}>
                        详情
                      </Button>
                      {canEdit && (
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
            {filteredJobs.length === 0 && !loading && (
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

          {filteredJobs.length > pageSize && (
            <div style={{ textAlign: 'center', marginTop: 24 }}>
              <Pagination
                current={currentPage}
                pageSize={pageSize}
                total={filteredJobs.length}
                onChange={(page) => setCurrentPage(page)}
                showSizeChanger={false}
                showTotal={(total) => `共 ${total} 条`}
              />
            </div>
          )}
        </>
      ) : (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <Table
            dataSource={filteredJobs}
            columns={columns}
            rowKey="id"
            loading={loading}
            pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
            locale={{ emptyText: "暂无岗位数据" }}
            rowClassName={(record) => record.status === 'offline' ? 'offline-job-row' : ''}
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
          <Form.Item name="interview_rounds" label="面试轮次" initialValue="initial_and_retest">
            <Select placeholder="请选择面试轮次">
              <Option value="only_initial">仅初试</Option>
              <Option value="initial_and_retest">初试+复试</Option>
            </Select>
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
              {selectedJob.status === 'offline' && (
                <Tag style={{ borderRadius: '20px', border: 'none', background: 'rgba(156,163,175,0.2)', color: '#9CA3AF' }}>
                  已下线
                </Tag>
              )}
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 16, padding: '12px 16px', background: '#F5F7FA', borderRadius: 8 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <FileTextOutlined style={{ color: '#3B82F6', fontSize: 16 }} />
                <span style={{ fontSize: 13, color: '#6B7280' }}>今日投递</span>
                <span style={{ fontSize: 18, fontWeight: 700, color: '#3B82F6' }}>{selectedJob.today_count || 0}</span>
              </div>
              <div style={{ width: 1, height: 24, background: '#E5E7EB' }} />
              <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <TeamOutlined style={{ color: '#10B981', fontSize: 16 }} />
                <span style={{ fontSize: 13, color: '#6B7280' }}>累计投递</span>
                <span style={{ fontSize: 18, fontWeight: 700, color: '#10B981' }}>{selectedJob.total_count || 0}</span>
              </div>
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

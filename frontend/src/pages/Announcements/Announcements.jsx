import { useState, useEffect, useCallback } from 'react'
import { Button, Table, Modal, Form, Input, App, Tag, Popconfirm, Checkbox, Badge, Space } from 'antd'
import {
  PlusOutlined, EditOutlined, DeleteOutlined, BellOutlined, EyeOutlined
} from '@ant-design/icons'
import axiosInstance from '../../utils/axiosInstance'
import { useMessage } from '../../hooks/useMessage'
import { useWebSocket } from '../../hooks/useWebSocket'
import '../../styles/theme.css'
import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'

dayjs.extend(utc)

const { TextArea } = Input

const Announcements = () => {
  const message = useMessage();
  const [announcements, setAnnouncements] = useState([])
  const [loading, setLoading] = useState(false)
  const [modalVisible, setModalVisible] = useState(false)
  const [detailModalVisible, setDetailModalVisible] = useState(false)
  const [detailAnnouncement, setDetailAnnouncement] = useState(null)
  const [form] = Form.useForm()
  const [currentAnnouncement, setCurrentAnnouncement] = useState(null)
  const [currentUser, setCurrentUser] = useState(null)
  const [statusFilter, setStatusFilter] = useState('all')

  const roleOptions = [
    { label: 'HR', value: 'hr' },
    { label: '总监', value: 'director' },
    { label: '老板', value: 'boss' },
    { label: '全部', value: 'all' },
  ]

  useEffect(() => {
    const userStr = localStorage.getItem("user")
    if (userStr) {
      setCurrentUser(JSON.parse(userStr))
    }
  }, [])

  const fetchAnnouncements = useCallback(async () => {
    try {
      setLoading(true)
      const response = await axiosInstance.get('/announcements/')
      setAnnouncements(response.data)
    } catch (error) {
      console.error('获取公告列表失败:', error)
      message.error('获取公告列表失败')
    } finally {
      setLoading(false)
    }
  }, [])

  useWebSocket({
    'announcement_created': () => fetchAnnouncements(),
    'announcement_updated': () => fetchAnnouncements(),
    'announcement_deleted': () => fetchAnnouncements(),
  })

  useEffect(() => {
    fetchAnnouncements()
  }, [fetchAnnouncements])

  const handleSubmit = async (values) => {
    try {
      if (currentAnnouncement) {
        await axiosInstance.put(`/announcements/${currentAnnouncement.id}`, values)
        message.success('公告更新成功')
      } else {
        await axiosInstance.post('/announcements/', values)
        message.success('公告发布成功')
      }
      setModalVisible(false)
      form.resetFields()
      fetchAnnouncements()
    } catch (error) {
      console.error('操作失败:', error)
      message.error('操作失败')
    }
  }

  const handleDelete = async (id) => {
    try {
      await axiosInstance.delete(`/announcements/${id}`)
      message.success('公告删除成功')
      fetchAnnouncements()
    } catch (error) {
      console.error('删除失败:', error)
      message.error('删除失败')
    }
  }

  const handleViewDetail = async (record) => {
    setDetailAnnouncement(record)
    setDetailModalVisible(true)
    if (!record.is_read && record.id) {
      try {
        await axiosInstance.post(`/announcements/${record.id}/read`)
        fetchAnnouncements()
      } catch (error) {
        console.error('标记已读失败:', error)
      }
    }
  }

  const openModal = (announcement = null) => {
    setCurrentAnnouncement(announcement)
    if (announcement) {
      form.setFieldsValue({
        ...announcement,
        target_roles: announcement.target_roles || []
      })
    } else {
      form.resetFields()
    }
    setModalVisible(true)
  }

  const getStatusTag = (is_active) => {
    return is_active ? (
      <Tag color="green">有效</Tag>
    ) : (
      <Tag color="red">无效</Tag>
    )
  }

  const getRoleTags = (roles) => {
    if (!roles || roles.length === 0) return '-'
    const roleNames = {
      'hr': 'HR',
      'director': '总监',
      'boss': '老板',
      'all': '全部',
    }
    return roles.map(role => (
      <Tag key={role} color="blue" style={{ marginRight: 4 }}>{roleNames[role] || role}</Tag>
    ))
  }

  const columns = [
    {
      title: '标题',
      dataIndex: 'title',
      key: 'title',
      width: 200,
      ellipsis: true,
      render: (text, record) => (
        <span style={{ fontWeight: record.is_read ? 400 : 600, color: record.is_read ? '#6B7280' : '#374151', cursor: 'pointer' }} onClick={() => handleViewDetail(record)}>
          {text}
        </span>
      ),
    },
    {
      title: '内容摘要',
      dataIndex: 'content',
      key: 'content',
      ellipsis: true,
      render: (text) => text?.substring(0, 50) + (text?.length > 50 ? '...' : ''),
    },
    {
      title: '目标角色',
      dataIndex: 'target_roles',
      key: 'target_roles',
      width: 200,
      render: (roles) => getRoleTags(roles),
    },
    {
      title: '发布时间',
      dataIndex: 'created_at',
      key: 'created_at',
      width: 180,
      render: (date) => date ? dayjs.utc(date).local().format('YYYY-MM-DD HH:mm') : '-',
    },
    {
      title: '状态',
      dataIndex: 'is_active',
      key: 'is_active',
      width: 100,
      filters: [
        { text: '有效', value: true },
        { text: '无效', value: false },
      ],
      onFilter: (value, record) => record.is_active === value,
      render: (is_active, record) => (
        <Space size={4}>
          {getStatusTag(is_active)}
          {!record.is_read && is_active && (
            <Tag color="blue" style={{ borderRadius: '20px', fontSize: '11px' }}>未读</Tag>
          )}
        </Space>
      ),
    },
    {
      title: '操作',
      key: 'action',
      width: 200,
      render: (_, record) => {
        const isAdmin = currentUser && (currentUser.role === 'boss' || currentUser.role === 'admin');
        const isCreator = currentUser && (currentUser.username === record.created_by || currentUser.display_name === record.created_by);
        const canEdit = isAdmin || isCreator;
        
        return (
          <div style={{ display: 'flex', gap: 8 }}>
            <Button type="text" size="small" icon={<EyeOutlined />} onClick={() => handleViewDetail(record)}>
              查看
            </Button>
            {canEdit && (
              <>
                <Button type="text" size="small" icon={<EditOutlined />} onClick={() => openModal(record)}>
                  编辑
                </Button>
                <Popconfirm title="确定删除该公告？" onConfirm={() => handleDelete(record.id)} okText="确定" cancelText="取消">
                  <Button type="text" size="small" danger icon={<DeleteOutlined />}>
                    删除
                  </Button>
                </Popconfirm>
              </>
            )}
          </div>
        );
      },
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">公告管理</h1>
          <p className="page-subtitle">发布和管理系统公告</p>
        </div>
        {currentUser && (currentUser.role === 'boss' || currentUser.role === 'admin' || currentUser.role === 'director' || currentUser.role === 'hr') && (
          <Button type="primary" icon={<PlusOutlined />} className="btn-gradient" onClick={() => openModal()}>
            发布公告
          </Button>
        )}
      </div>

      <div className="card" style={{ padding: '20px' }}>
        <Table
          columns={columns}
          dataSource={announcements}
          loading={loading}
          rowKey="id"
          pagination={{
            pageSize: 10,
            showTotal: (total) => `共 ${total} 条`,
          }}
        />
      </div>

      <Modal
        title={currentAnnouncement ? '编辑公告' : '发布公告'}
        open={modalVisible}
        onCancel={() => setModalVisible(false)}
        footer={null}
        width={700}
      >
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item name="title" label="标题" rules={[{ required: true, message: '请输入公告标题' }]}>
            <Input placeholder="请输入公告标题" />
          </Form.Item>
          <Form.Item name="content" label="内容" rules={[{ required: true, message: '请输入公告内容' }]}>
            <TextArea rows={6} placeholder="请输入公告内容（支持Markdown格式）" />
          </Form.Item>
          <Form.Item name="target_roles" label="目标角色" rules={[{ required: true, message: '请选择目标角色' }]}>
            <Checkbox.Group options={roleOptions} />
          </Form.Item>
          <Form.Item style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Button onClick={() => setModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit" className="btn-gradient">
              {currentAnnouncement ? '更新' : '发布'}
            </Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BellOutlined style={{ color: '#8B5CF6' }} />
            <span>{detailAnnouncement?.title}</span>
          </div>
        }
        open={detailModalVisible}
        onCancel={() => { setDetailModalVisible(false); setDetailAnnouncement(null); }}
        footer={[
          <Button key="close" onClick={() => { setDetailModalVisible(false); setDetailAnnouncement(null); }}>关闭</Button>,
        ]}
        width={700}
      >
        {detailAnnouncement && (
          <div>
            <div style={{ marginBottom: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {detailAnnouncement.is_active ? <Tag color="green">有效</Tag> : <Tag color="red">无效</Tag>}
              {detailAnnouncement.is_read ? <Tag color="default">已读</Tag> : <Tag color="blue">未读</Tag>}
              <span style={{ fontSize: '12px', color: '#9CA3AF' }}>
                发布时间: {detailAnnouncement.created_at ? dayjs.utc(detailAnnouncement.created_at).local().format('YYYY-MM-DD HH:mm') : '-'}
              </span>
              {detailAnnouncement.created_by && (
                <span style={{ fontSize: '12px', color: '#9CA3AF' }}>
                  发布人: {detailAnnouncement.created_by}
                </span>
              )}
            </div>
            <div style={{ whiteSpace: 'pre-wrap', color: '#374151', lineHeight: 1.8, fontSize: 14 }}>
              {detailAnnouncement.content}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}

export default Announcements

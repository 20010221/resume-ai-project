import { useState, useEffect } from 'react'
import { Table, Button, Modal, Form, Input, App, Popconfirm, Tag, Space, Select, Avatar, Tooltip } from 'antd'
import { PlusOutlined, DeleteOutlined, KeyOutlined, UserOutlined, SearchOutlined, EditOutlined, SaveOutlined, CloseOutlined } from '@ant-design/icons'
import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'
import axiosInstance from '../../utils/axiosInstance'
import { useMessage } from '../../hooks/useMessage'
import '../../styles/theme.css'

dayjs.extend(utc)

const { Option } = Select

const Users = () => {
  const message = useMessage();
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(false)
  const [modalVisible, setModalVisible] = useState(false)
  const [resetModalVisible, setResetModalVisible] = useState(false)
  const [resetUsername, setResetUsername] = useState('')
  const [manualPassword, setManualPassword] = useState('')
  const [searchText, setSearchText] = useState('')
  const [form] = Form.useForm()
  const [editingUserId, setEditingUserId] = useState(null)
  const [editingDisplayName, setEditingDisplayName] = useState('')

  useEffect(() => {
    fetchUsers()
  }, [])

  const fetchUsers = async () => {
    try {
      setLoading(true)
      const response = await axiosInstance.get('/auth/users')
      setUsers(response.data.users || [])
    } catch (error) {
      console.error('获取用户列表失败:', error)
      message.error('获取用户列表失败')
    } finally {
      setLoading(false)
    }
  }

  const handleAddUser = async (values) => {
    try {
      await axiosInstance.post('/auth/register', values)
      message.success('用户注册成功')
      setModalVisible(false)
      form.resetFields()
      fetchUsers()
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || '注册失败'
      message.error(errorMsg)
    }
  }

  const handleResetPassword = async () => {
    if (!resetUsername) {
      message.error('请输入用户名')
      return
    }
    if (!manualPassword) {
      message.error('请输入新密码')
      return
    }
    if (manualPassword.length < 6) {
      message.error('密码长度至少6位')
      return
    }
    try {
      await axiosInstance.post('/auth/reset-password', {
        username: resetUsername,
        new_password: manualPassword
      })
      message.success('密码重置成功')
      setResetModalVisible(false)
      setManualPassword('')
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || '重置失败'
      message.error(errorMsg)
    }
  }

  const handleDeleteUser = async (userId) => {
    try {
      await axiosInstance.delete(`/auth/users/${userId}`)
      message.success('用户删除成功')
      fetchUsers()
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || '删除失败'
      message.error(errorMsg)
    }
  }

  const handleUpdateDisplayName = async (userId) => {
    if (!editingDisplayName.trim()) {
      message.error('持有人姓名不能为空')
      return
    }
    try {
      await axiosInstance.put(`/auth/users/${userId}/display-name`, {
        display_name: editingDisplayName.trim()
      })
      message.success('持有人姓名更新成功')
      setEditingUserId(null)
      setEditingDisplayName('')
      fetchUsers()
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || '更新失败'
      message.error(errorMsg)
    }
  }

  const startEditDisplayName = (record) => {
    setEditingUserId(record.id)
    setEditingDisplayName(record.display_name || '')
  }

  const cancelEditDisplayName = () => {
    setEditingUserId(null)
    setEditingDisplayName('')
  }

  const getRoleTag = (role) => {
    const config = {
      boss: { color: '#EF4444', bg: 'rgba(239,68,68,0.1)', text: 'BOSS' },
      admin: { color: '#8B5CF6', bg: 'rgba(139,92,246,0.1)', text: '管理员' },
      director: { color: '#3B82F6', bg: 'rgba(59,130,246,0.1)', text: '总监' },
      hr: { color: '#10B981', bg: 'rgba(16,185,129,0.1)', text: 'HR' },
      user: { color: '#9CA3AF', bg: 'rgba(156,163,175,0.1)', text: '用户' },
    }
    const c = config[role] || config.user
    return <Tag style={{ borderRadius: '20px', border: 'none', background: c.bg, color: c.color }}>{c.text}</Tag>
  }

  const getRoleAvatarColor = (role) => {
    switch (role) {
      case 'boss': return 'linear-gradient(135deg, #EF4444, #EC4899)'
      case 'admin': return 'linear-gradient(135deg, #8B5CF6, #EC4899)'
      case 'director': return 'linear-gradient(135deg, #3B82F6, #06B6D4)'
      case 'hr': return 'linear-gradient(135deg, #10B981, #3B82F6)'
      default: return 'linear-gradient(135deg, #9CA3AF, #6B7280)'
    }
  }

  const filteredUsers = users.filter(u => {
    if (!searchText) return true
    const search = searchText.toLowerCase()
    return u.username?.toLowerCase().includes(search)
  })

  const columns = [
    {
      title: '用户名',
      dataIndex: 'username',
      key: 'username',
      render: (username, record) => (
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <Avatar style={{ background: getRoleAvatarColor(record.role), fontSize: '12px' }}>
            {username?.charAt(0).toUpperCase()}
          </Avatar>
          <span style={{ fontWeight: 500 }}>{username}</span>
        </div>
      ),
    },
    {
      title: '持有人姓名',
      dataIndex: 'display_name',
      key: 'display_name',
      width: 180,
      render: (display_name, record) => {
        if (editingUserId === record.id) {
          return (
            <Space size="small">
              <Input
                value={editingDisplayName}
                onChange={(e) => setEditingDisplayName(e.target.value)}
                style={{ width: 100 }}
                placeholder="输入姓名"
                onPressEnter={() => handleUpdateDisplayName(record.id)}
              />
              <Tooltip title="保存">
                <Button
                  type="text"
                  icon={<SaveOutlined style={{ color: '#10B981' }} />}
                  onClick={() => handleUpdateDisplayName(record.id)}
                  size="small"
                />
              </Tooltip>
              <Tooltip title="取消">
                <Button
                  type="text"
                  icon={<CloseOutlined style={{ color: '#EF4444' }} />}
                  onClick={cancelEditDisplayName}
                  size="small"
                />
              </Tooltip>
            </Space>
          )
        }
        return (
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <span>{display_name || '-'}</span>
            <Tooltip title="编辑持有人姓名">
              <Button
                type="text"
                icon={<EditOutlined style={{ color: '#6B7280', fontSize: 12 }} />}
                onClick={() => startEditDisplayName(record)}
                size="small"
              />
            </Tooltip>
          </div>
        )
      },
    },
    {
      title: '角色',
      dataIndex: 'role',
      key: 'role',
      render: (role) => getRoleTag(role),
    },
    {
      title: '创建时间',
      dataIndex: 'created_at',
      key: 'created_at',
      render: (text) => text ? dayjs.utc(text).local().format('YYYY-MM-DD HH:mm') : '-',
    },
    {
      title: '操作',
      key: 'action',
      width: 180,
      render: (_, record) => (
        <Space size="small">
          <Button
            type="text"
            icon={<KeyOutlined style={{ color: '#F59E0B' }} />}
            onClick={() => {
              setResetUsername(record.username)
              setManualPassword('')
              setResetModalVisible(true)
            }}
          >
            重置密码
          </Button>
          {record.role !== 'boss' && record.role !== 'admin' && (
            <Popconfirm
              title="确定删除该用户？"
              onConfirm={() => handleDeleteUser(record.id)}
              okText="确定"
              cancelText="取消"
            >
              <Button type="text" danger icon={<DeleteOutlined />}>
                删除
              </Button>
            </Popconfirm>
          )}
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <div>
          <h1 className="page-title">用户管理</h1>
          <p className="page-subtitle">管理系统用户账号</p>
        </div>
        <Button type="primary" icon={<PlusOutlined />} className="btn-gradient" onClick={() => setModalVisible(true)}>
          添加用户
        </Button>
      </div>

      <div className="card" style={{ padding: '16px', marginBottom: 20 }}>
        <Input
          placeholder="搜索用户名..."
          prefix={<SearchOutlined style={{ color: '#9CA3AF' }} />}
          value={searchText}
          onChange={(e) => setSearchText(e.target.value)}
          style={{ width: 280, borderRadius: 12, border: 'none', background: '#F3F4F6' }}
          className="search-box"
        />
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <Table
          columns={columns}
          dataSource={filteredUsers}
          rowKey="id"
          loading={loading}
          pagination={{ pageSize: 10, showTotal: (total) => `共 ${total} 条` }}
          locale={{ emptyText: "暂无用户数据" }}
        />
      </div>

      <Modal
        title="添加用户"
        open={modalVisible}
        onCancel={() => {
          setModalVisible(false)
          form.resetFields()
        }}
        footer={null}
      >
        <Form form={form} onFinish={handleAddUser} layout="vertical">
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: '请输入用户名' },
              { min: 3, message: '用户名至少3个字符' },
              { max: 20, message: '用户名最多20个字符' },
              { pattern: /^[a-zA-Z0-9_]+$/, message: '只能包含字母、数字和下划线' }
            ]}
          >
            <Input prefix={<UserOutlined />} placeholder="请输入用户名" />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: '请输入密码' }]}
          >
            <Input.Password placeholder="请输入密码" />
          </Form.Item>
          <Form.Item
            name="role"
            label="角色"
            rules={[{ required: true, message: '请选择角色' }]}
            initialValue="hr"
          >
            <Select>
              <Option value="admin">管理员</Option>
              <Option value="hr">HR</Option>
              <Option value="director">总监</Option>
              <Option value="user">普通用户</Option>
            </Select>
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right', display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Button onClick={() => setModalVisible(false)}>取消</Button>
            <Button type="primary" htmlType="submit" className="btn-gradient">注册</Button>
          </Form.Item>
        </Form>
      </Modal>

      <Modal
        title="重置密码"
        open={resetModalVisible}
        onCancel={() => {
          setResetModalVisible(false)
          setResetUsername('')
          setManualPassword('')
        }}
        footer={null}
      >
        <p style={{ marginBottom: 16 }}>将为以下用户重置密码：<strong>{resetUsername}</strong></p>
        <Form layout="vertical">
          <Form.Item
            label="新密码"
            validateStatus={manualPassword.length > 0 && manualPassword.length < 6 ? 'error' : ''}
            help={manualPassword.length > 0 && manualPassword.length < 6 ? '密码长度至少6位' : ''}
          >
            <Input.Password
              value={manualPassword}
              onChange={(e) => setManualPassword(e.target.value)}
              placeholder="请输入至少6位密码"
            />
          </Form.Item>
          <Form.Item style={{ marginBottom: 0, textAlign: 'right', display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
            <Button onClick={() => setResetModalVisible(false)}>关闭</Button>
            <Button
              type="primary"
              className="btn-gradient"
              onClick={handleResetPassword}
              disabled={manualPassword.length < 6}
            >
              重置密码
            </Button>
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}

export default Users

import { useState, useEffect, useCallback } from 'react'
import { Card, Row, Col, Progress, List, Tag, Spin, Avatar } from 'antd'
import {
  TeamOutlined, ClockCircleOutlined, CheckCircleOutlined,
  CalendarOutlined, UserOutlined, TrophyOutlined, AuditOutlined
} from '@ant-design/icons'
import dayjs from 'dayjs'
import utc from 'dayjs/plugin/utc'
import axiosInstance from '../../utils/axiosInstance'
import { useWebSocket } from '../../hooks/useWebSocket'
import '../../styles/theme.css'

dayjs.extend(utc)

const Dashboard = () => {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  const fetchStats = useCallback(async () => {
    try {
      const response = await axiosInstance.get('/candidates/stats')
      setStats(response.data)
    } catch (error) {
      console.error('获取统计数据失败:', error)
    } finally {
      setLoading(false)
    }
  }, [])

  useWebSocket({
    'candidate_created': () => fetchStats(),
    'candidate_updated': () => fetchStats(),
    'candidate_deleted': () => fetchStats(),
    'interview_updated': () => fetchStats(),
    'interview_approval_updated': () => fetchStats(),
  });

  useEffect(() => {
    fetchStats()
  }, [fetchStats])

  const getStatusColor = (status) => {
    switch (status) {
      case '待筛选': return '#3B82F6'
      case '通过初筛': return '#8B5CF6'
      case '待淘汰': return '#EF4444'
      case '已安排面试': return '#6366F1'
      case '面试中': return '#EC4899'
      case '已面试': return '#6366F1'
      case '待HR审批': return '#F59E0B'
      case '待总监审批': return '#6366F1'
      case '待老板审批': return '#EF4444'
      case '面试通过': return '#10B981'
      case '面试未通过': return '#EF4444'
      default: return '#9CA3AF'
    }
  }

  if (loading) {
    return (
      <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
        <Spin size="large" />
      </div>
    )
  }

  const total = stats?.total || 0
  const pending = stats?.pending || 0
  const passedInitial = stats?.passed_initial || 0
  const interviewScheduled = stats?.interview_scheduled || 0
  const interviewing = stats?.interviewing || 0
  const interviewed = stats?.interviewed || 0
  const pendingHrApproval = stats?.pending_hr_approval || 0
  const pendingDirectorApproval = stats?.pending_director_approval || 0
  const pendingBossApproval = stats?.pending_boss_approval || 0
  const passedInterview = stats?.passed_interview || 0
  const failedInterview = stats?.failed_interview || 0
  const rejected = stats?.rejected || 0
  const recentCandidates = stats?.recent_candidates || []

  const statCards = [
    {
      title: '总候选人',
      value: total,
      suffix: '',
      icon: <TeamOutlined />,
      bgColor: '#EFF6FF',
      iconClass: 'icon-box-blue',
      color: '#3B82F6',
    },
    {
      title: '待面试',
      value: pending,
      suffix: '',
      icon: <CalendarOutlined />,
      bgColor: '#FFF7ED',
      iconClass: 'icon-box-orange',
      color: '#F59E0B',
    },
    {
      title: '待审批',
      value: pendingHrApproval + pendingDirectorApproval + pendingBossApproval,
      suffix: '',
      icon: <AuditOutlined />,
      bgColor: '#FFF7ED',
      iconClass: 'icon-box-orange',
      color: '#F59E0B',
    },
    {
      title: '已通过面试',
      value: passedInterview,
      suffix: '',
      icon: <CheckCircleOutlined />,
      bgColor: '#ECFDF5',
      iconClass: 'icon-box-green',
      color: '#10B981',
    },
    {
      title: '面试中',
      value: interviewing,
      suffix: '',
      icon: <UserOutlined />,
      bgColor: '#FDF2F8',
      iconClass: 'icon-box-purple',
      color: '#8B5CF6',
    },
    {
      title: '已面试',
      value: interviewed,
      suffix: '',
      icon: <TrophyOutlined />,
      bgColor: '#EEF2FF',
      iconClass: 'icon-box-indigo',
      color: '#6366F1',
    },
    {
      title: '面试通过率',
      value: total > 0 ? `${Math.round((passedInterview / total) * 100)}%` : '0%',
      suffix: '',
      icon: <TrophyOutlined />,
      bgColor: '#FEF2F2',
      iconClass: 'icon-box-red',
      color: '#EF4444',
    },
  ]

  return (
    <div>
      <div style={{ marginBottom: 24 }}>
        <h1 className="page-title">仪表盘</h1>
        <p className="page-subtitle">招聘数据总览与分析</p>
      </div>

      <Row gutter={[20, 20]} style={{ marginBottom: 24 }}>
        {statCards.map((card, index) => (
          <Col xs={24} sm={12} md={8} key={index}>
            <div
              className="card"
              style={{
                background: card.bgColor,
                border: 'none',
                padding: '20px',
                borderRadius: '16px',
              }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <p style={{ margin: 0, color: '#6B7280', fontSize: '14px', marginBottom: '12px' }}>{card.title}</p>
                  <p style={{ margin: 0, fontSize: '32px', fontWeight: 700, color: card.color, lineHeight: 1 }}>
                    {card.value}<span style={{ fontSize: '14px', marginLeft: '4px' }}>{card.suffix}</span>
                  </p>
                </div>
                <div className={`icon-box ${card.iconClass}`} style={{ fontSize: '18px' }}>
                  {card.icon}
                </div>
              </div>
              <div style={{ marginTop: '16px', height: '4px', borderRadius: '2px', background: 'rgba(255,255,255,0.5)' }}>
                <div
                  style={{
                    height: '100%',
                    width: card.value ? `${Math.min((card.value / Math.max(total, 1)) * 100, 100)}%` : '0%',
                    background: `linear-gradient(135deg, ${card.color}, ${card.color}aa)`,
                    borderRadius: '2px',
                    transition: 'width 0.5s ease',
                  }}
                />
              </div>
            </div>
          </Col>
        ))}
      </Row>

      <Row gutter={[20, 20]}>
        <Col xs={24} md={12}>
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '18px', fontWeight: 600 }}>候选人状态分布</h3>
            {total > 0 ? (
              <>
                {[
                  { label: '待筛选', value: pending, color: '#3B82F6' },
                  { label: '通过初筛', value: passedInitial, color: '#8B5CF6' },
                  { label: '已安排面试', value: interviewScheduled, color: '#6366F1' },
                  { label: '面试中', value: interviewing, color: '#EC4899' },
                  { label: '已面试', value: interviewed, color: '#6366F1' },
                  { label: '待HR审批', value: pendingHrApproval, color: '#F59E0B' },
                  { label: '待总监审批', value: pendingDirectorApproval, color: '#6366F1' },
                  { label: '待老板审批', value: pendingBossApproval, color: '#EF4444' },
                  { label: '面试通过', value: passedInterview, color: '#10B981' },
                  { label: '面试未通过', value: failedInterview, color: '#EF4444' },
                  { label: '待淘汰', value: rejected, color: '#EF4444' },
                ].filter(item => item.value > 0).map((item, index) => (
                  <div key={index} style={{ marginBottom: 12 }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                      <span style={{ fontSize: '14px', color: '#374151' }}>{item.label}</span>
                      <span style={{ fontSize: '14px', color: item.color, fontWeight: 500 }}>{item.value}人</span>
                    </div>
                    <div style={{ height: '8px', borderRadius: '4px', background: '#F3F4F6', overflow: 'hidden' }}>
                      <div
                        style={{
                          height: '100%',
                          width: `${(item.value / total) * 100}%`,
                          background: item.color,
                          borderRadius: '4px',
                          transition: 'width 0.5s ease',
                        }}
                      />
                    </div>
                  </div>
                ))}
              </>
            ) : (
              <div style={{ textAlign: 'center', color: '#9CA3AF', padding: '40px 0' }}>
                <div className="empty-state-icon" style={{ width: '60px', height: '60px', fontSize: '24px' }}>
                  <TeamOutlined />
                </div>
                <p>暂无候选人数据</p>
              </div>
            )}
          </div>
        </Col>
        <Col xs={24} md={12}>
          <div className="card" style={{ padding: '20px' }}>
            <h3 style={{ margin: '0 0 16px 0', fontSize: '18px', fontWeight: 600 }}>近期候选人</h3>
            {recentCandidates.length > 0 ? (
              <List
                dataSource={recentCandidates}
                renderItem={(item) => (
                  <List.Item style={{ padding: '12px 0', borderBottom: '1px solid #F3F4F6' }}>
                    <List.Item.Meta
                      avatar={
                        <Avatar style={{ background: 'linear-gradient(135deg, #3B82F6, #8B5CF6)' }}>
                          {item.name.charAt(0)}
                        </Avatar>
                      }
                      title={
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                          <span style={{ fontWeight: 500 }}>{item.name}</span>
                          <Tag style={{ borderRadius: '20px', padding: '2px 8px', fontSize: '12px', border: 'none', color: getStatusColor(item.status), background: `${getStatusColor(item.status)}15` }}>
                            {item.status}
                          </Tag>
                        </div>
                      }
                      description={
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: '#9CA3AF' }}>
                          <span>评分: {item.score !== null && item.score !== undefined ? item.score : '待打分'}</span>
                          <span>{item.created_at ? dayjs.utc(item.created_at).local().format('YYYY-MM-DD HH:mm') : '-'}</span>
                        </div>
                      }
                    />
                  </List.Item>
                )}
              />
            ) : (
              <div style={{ textAlign: 'center', color: '#9CA3AF', padding: '40px 0' }}>
                <div className="empty-state-icon" style={{ width: '60px', height: '60px', fontSize: '24px' }}>
                  <TeamOutlined />
                </div>
                <p>暂无候选人数据</p>
              </div>
            )}
          </div>
        </Col>
      </Row>
    </div>
  )
}

export default Dashboard

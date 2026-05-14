import { useState, useEffect, lazy, Suspense, useCallback, useMemo, useRef } from "react";
import { Layout, Menu, Button, Avatar, message, ConfigProvider, App as AntApp, Spin, Badge, Modal, Alert, List, Tag } from "antd";
import {
  BrowserRouter as Router,
  Routes,
  Route,
  Navigate,
  useLocation,
  useNavigate,
} from "react-router-dom";
import {
  DashboardOutlined, UserOutlined, CalendarOutlined,
  TeamOutlined, SettingOutlined, LogoutOutlined,
  AppstoreOutlined, UploadOutlined, BellOutlined, DatabaseOutlined,
  CloseOutlined, HourglassOutlined, FileTextOutlined
} from "@ant-design/icons";
import axiosInstance from "./utils/axiosInstance";
import { useWebSocket } from "./hooks/useWebSocket";
import { DataProvider } from "./contexts/DataContext";
import ErrorBoundary from "./components/ErrorBoundary";
import ReactQueryProvider from "./components/ReactQueryProvider";
import "./App.css";
import "./styles/theme.css";
import dayjs from "dayjs";
import utc from "dayjs/plugin/utc";

dayjs.extend(utc);

const Dashboard = lazy(() => import("./pages/Dashboard/Dashboard"));
const ResumeUpload = lazy(() => import("./pages/ResumeUpload/ResumeUpload"));
const Candidates = lazy(() => import("./pages/Candidates/Candidates"));
const Interviews = lazy(() => import("./pages/Interviews/Interviews"));
const Jobs = lazy(() => import("./pages/Jobs/Jobs"));
const Users = lazy(() => import("./pages/Users/Users"));
const Login = lazy(() => import("./pages/Login/Login"));
const JobInterviewers = lazy(() => import("./pages/JobInterviewers/JobInterviewers"));
const HRs = lazy(() => import("./pages/HRs/HRs"));
const Announcements = lazy(() => import("./pages/Announcements/Announcements"));
const TalentPool = lazy(() => import("./pages/TalentPool/TalentPool"));

const PageLoader = () => (
  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '60vh' }}>
    <Spin size="large" tip="加载中...">
      <div style={{ padding: 50 }} />
    </Spin>
  </div>
);

const { Header, Content, Sider } = Layout;

const PrivateRoute = ({ children, requiredRole = null }) => {
  const navigate = useNavigate();

  let user = null;
  try {
    const userStr = localStorage.getItem("user");
    user = userStr ? JSON.parse(userStr) : null;
  } catch (error) {
    console.error("解析用户信息失败:", error);
    user = null;
  }

  const token = localStorage.getItem("token");

  if (!token || !user) {
    navigate("/login");
    return <div>正在跳转到登录页面...</div>;
  }

  if (requiredRole && user.role !== requiredRole) {
    message.error("权限不足");
    navigate("/");
    return <div>权限不足，正在跳转...</div>;
  }

  return children;
};

const roleNames = {
  boss: "BOSS",
  admin: "管理员",
  director: "总监",
  hr: "HR",
  user: "用户",
};

const AppContent = () => {
  const { message: antMessage } = AntApp.useApp();
  const [current, setCurrent] = useState("dashboard");
  const navigate = useNavigate();
  const location = useLocation();

  const [todoCounts, setTodoCounts] = useState({ pending_approvals: 0, unread_announcements: 0, new_announcements: 0, personalReminders: [] });
  const [globalReminderVisible, setGlobalReminderVisible] = useState(true);
  const [newAnnouncementModal, setNewAnnouncementModal] = useState({ visible: false, announcement: null });
  const [announcementListModalVisible, setAnnouncementListModalVisible] = useState(false);
  const [announcementList, setAnnouncementList] = useState([]);
  const [announcementListLoading, setAnnouncementListLoading] = useState(false);
  const [selectedAnnouncement, setSelectedAnnouncement] = useState(null);
  const [announcementDetailModalVisible, setAnnouncementDetailModalVisible] = useState(false);
  const [bellBlinking, setBellBlinking] = useState(false);
  const reminderDismissedRef = useRef(false);

  const user = useMemo(() => {
    try {
      const userStr = localStorage.getItem("user");
      return userStr ? JSON.parse(userStr) : null;
    } catch (error) {
      console.error("解析用户信息失败:", error);
      return null;
    }
  }, []);

  const isAdmin = useMemo(() => {
    return user && (user.role === "boss" || user.role === "admin");
  }, [user]);

  const fetchTodoCounts = useCallback(async () => {
    try {
      const response = await axiosInstance.get('/announcements/todo');
      const data = response.data;
      setTodoCounts({
        pending_approvals: data.pending_approvals || 0,
        unread_announcements: data.unread_announcements || data.new_announcements || 0,
        new_announcements: data.new_announcements || data.unread_announcements || 0,
        personalReminders: data.personal_reminders || [],
      });
    } catch (error) {
      console.error("获取待办事项失败:", error);
    }
  }, []);

  const fetchAnnouncementList = useCallback(async () => {
    try {
      setAnnouncementListLoading(true);
      const response = await axiosInstance.get('/announcements/active');
      setAnnouncementList(response.data.slice(0, 10));
    } catch (error) {
      console.error('获取公告列表失败:', error);
    } finally {
      setAnnouncementListLoading(false);
    }
  }, []);

  useWebSocket({
    'announcement_created': (data) => {
      fetchTodoCounts();
      fetchAnnouncementList();
      if (data) {
        setNewAnnouncementModal({
          visible: true,
          announcement: {
            id: data.id,
            title: data.title || '新公告',
          }
        });
      }
    },
    'announcement_updated': () => {
      fetchTodoCounts();
      fetchAnnouncementList();
    },
    'announcement_deleted': () => {
      fetchTodoCounts();
      fetchAnnouncementList();
    },
    'interview_created': () => fetchTodoCounts(),
    'interview_updated': () => fetchTodoCounts(),
    'interview_approval_updated': () => fetchTodoCounts(),
    'personal_reminder': (data) => {
      fetchTodoCounts();
      if (data && data.message) {
        antMessage.info(data.message);
      }
      setBellBlinking(true);
      setTimeout(() => setBellBlinking(false), 5000);
    },
  });

  useEffect(() => {
    fetchTodoCounts();
    fetchAnnouncementList();
    const interval = setInterval(fetchTodoCounts, 120000);
    return () => clearInterval(interval);
  }, [fetchTodoCounts, fetchAnnouncementList]);

  useEffect(() => {
    const fetchUnreadAnnouncementsOnLogin = async () => {
      try {
        const response = await axiosInstance.get('/announcements/unread');
        if (response.data && response.data.length > 0) {
          setTimeout(() => {
            setSelectedAnnouncement(response.data[0]);
            setAnnouncementDetailModalVisible(true);
            if (response.data.length > 1) {
              antMessage.info(`您有${response.data.length}条未读公告`);
            }
          }, 500);
        }
      } catch (error) {
        console.error('获取未读公告失败:', error);
      }
    };

    fetchUnreadAnnouncementsOnLogin();
  }, []);

  useEffect(() => {
    const pendingAnnouncements = localStorage.getItem('pendingAnnouncements');
    if (pendingAnnouncements) {
      try {
        const announcements = JSON.parse(pendingAnnouncements);
        localStorage.removeItem('pendingAnnouncements');
        
        if (announcements && announcements.length > 0) {
          setTimeout(() => {
            setSelectedAnnouncement(announcements[0]);
            setAnnouncementDetailModalVisible(true);
            
            if (announcements.length > 1) {
              antMessage.info(`您有${announcements.length}条未读公告`);
            }
          }, 500);
        }
      } catch (error) {
        console.error('解析待展示公告失败:', error);
        localStorage.removeItem('pendingAnnouncements');
      }
    }
  }, []);

  const handleMenuClick = useCallback((e) => {
    setCurrent(e.key);
    const routeMap = {
      dashboard: "/dashboard",
      resumeUpload: "/resumeUpload",
      candidates: "/candidates",
      interviews: "/interviews",
      jobs: "/jobs",
      jobInterviewers: "/jobInterviewers",
      hrs: "/hrs",
      users: "/users",
      announcements: "/announcements",
      talentPool: "/talentPool",
    };
    if (routeMap[e.key]) {
      navigate(routeMap[e.key]);
    }
  }, [navigate]);

  const handleLogout = useCallback(() => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  }, [navigate]);

  const handleBellClick = useCallback(() => {
    if (isAdmin) {
      navigate('/announcements');
    } else {
      setAnnouncementListModalVisible(true);
    }
  }, [isAdmin, navigate]);

  const handleViewAnnouncement = useCallback((item) => {
    setSelectedAnnouncement(item);
    setAnnouncementDetailModalVisible(true);
    setAnnouncementListModalVisible(false);
    if (!item.is_read && item.id) {
      axiosInstance.post(`/announcements/${item.id}/read`).then(() => {
        fetchTodoCounts();
        fetchAnnouncementList();
      }).catch(() => {});
    }
  }, [fetchTodoCounts, fetchAnnouncementList]);

  const menuItems = useMemo(() => {
    const baseItems = [];

    const renderMenuLabel = (label, count) => {
      if (count > 0) {
        return (
          <span style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', width: '100%' }}>
            <span>{label}</span>
            <Badge count={count} overflowCount={99} size="small" style={{ marginLeft: 8 }} />
          </span>
        );
      }
      return label;
    };

    if (user) {
      if (user.role === "boss" || user.role === "admin") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "announcements", label: renderMenuLabel("公告管理", todoCounts.unread_announcements), icon: <BellOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: renderMenuLabel("面试管理", todoCounts.pending_approvals), icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "岗位面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
          { key: "talentPool", label: "人才库", icon: <DatabaseOutlined /> },
          { key: "users", label: "用户管理", icon: <UserOutlined /> },
        );
      } else if (user.role === "director") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: renderMenuLabel("面试管理", todoCounts.pending_approvals), icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "岗位面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
          { key: "talentPool", label: "人才库", icon: <DatabaseOutlined /> },
        );
      } else if (user.role === "hr") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: renderMenuLabel("面试管理", todoCounts.pending_approvals), icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "岗位面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
          { key: "talentPool", label: "人才库", icon: <DatabaseOutlined /> },
        );
      } else {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
        );
      }
    }

    return baseItems;
  }, [user, todoCounts]);

  useEffect(() => {
    const pathToKeyMap = {
      "/dashboard": "dashboard",
      "/resumeUpload": "resumeUpload",
      "/candidates": "candidates",
      "/interviews": "interviews",
      "/jobs": "jobs",
      "/jobInterviewers": "jobInterviewers",
      "/hrs": "hrs",
      "/users": "users",
      "/announcements": "announcements",
      "/talentPool": "talentPool",
    };
    const currentKey = pathToKeyMap[location.pathname] || "dashboard";
    setCurrent(currentKey);
  }, [location.pathname]);

  const getDefaultRoute = () => {
    if (!user) return "/login";
    if (user.role === "boss" || user.role === "admin") return "/users";
    if (user.role === "director") return "/dashboard";
    if (user.role === "hr") return "/resumeUpload";
    return "/dashboard";
  };

  const hasTodoItems = todoCounts.pending_approvals > 0 || todoCounts.unread_announcements > 0 || (todoCounts.personalReminders && todoCounts.personalReminders.length > 0);

  return (
    <Layout style={{ minHeight: "100vh" }}>
      <Header
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          background: "#fff",
          padding: "0 24px",
          borderBottom: "1px solid #e8e8e8",
          height: "64px",
          position: "sticky",
          top: 0,
          zIndex: 100,
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <img src="/c192b8693eceba002584b08f2f0dfccf_fullsize.jpg" alt="Logo" style={{ height: 40, width: 'auto' }} />
          <span style={{ fontSize: "15px", color: "#374151", fontWeight: 500 }}>智能化人才管理平台</span>
        </div>
        {user && (
          <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
            <Badge count={todoCounts.unread_announcements + todoCounts.pending_approvals} overflowCount={99} size="small">
              <Button
                type="text"
                icon={<BellOutlined style={{ fontSize: '18px', color: '#8B5CF6' }} />}
                onClick={handleBellClick}
                style={{ padding: '4px 8px', ...(bellBlinking ? { animation: 'bell-shake 0.5s ease-in-out 3' } : {}) }}
                title={isAdmin ? "公告管理" : "查看公告"}
              />
            </Badge>
            <Avatar
              style={{
                background: "linear-gradient(135deg, #3B82F6, #8B5CF6)",
                fontSize: "14px",
              }}
            >
              {user.username?.charAt(0).toUpperCase()}
            </Avatar>
            <span style={{ fontSize: "13px", color: "#374151" }}>{user.username}</span>
            <span style={{ fontSize: "12px", color: "#9CA3AF" }}>
              [{roleNames[user.role] || user.role}]
            </span>
            <Button
              type="text"
              icon={<LogoutOutlined style={{ color: "#EF4444" }} />}
              onClick={handleLogout}
              style={{ color: "#EF4444", fontSize: "16px", marginLeft: 8 }}
              title="退出登录"
            />
          </div>
        )}
      </Header>
      <Layout>
        <Sider
          width={220}
          style={{
            background: "#fff",
            borderRight: "1px solid #e8e8e8",
            overflow: "auto",
            height: "calc(100vh - 64px)",
            position: "sticky",
            top: 64,
          }}
        >
          <Menu
            mode="inline"
            selectedKeys={[current]}
            onClick={handleMenuClick}
            style={{
              borderRight: 0,
              padding: "12px 8px",
            }}
            items={menuItems}
          />
        </Sider>
        <Layout style={{ background: "#F5F7FA" }}>
          <Content
            style={{
              padding: 24,
              margin: 0,
              minHeight: 280,
              overflow: "auto",
            }}
          >
            {hasTodoItems && globalReminderVisible && !reminderDismissedRef.current && (
              <Alert
                message="待办事项提醒"
                description={
                  <div style={{ display: 'flex', alignItems: 'center', gap: 16, flexWrap: 'wrap' }}>
                    {todoCounts.pending_approvals > 0 && (
                      <Button
                        size="small"
                        type="link"
                        onClick={() => navigate('/interviews')}
                        style={{ padding: 0, color: '#92400E' }}
                      >
                        <HourglassOutlined style={{ marginRight: 4 }} />
                        {todoCounts.pending_approvals} 项待审批
                      </Button>
                    )}
                    {todoCounts.unread_announcements > 0 && (
                      <Button
                        size="small"
                        type="link"
                        onClick={handleBellClick}
                        style={{ padding: 0, color: '#92400E' }}
                      >
                        <BellOutlined style={{ marginRight: 4 }} />
                        {todoCounts.unread_announcements} 条未读公告
                      </Button>
                    )}
                    {todoCounts.personalReminders && todoCounts.personalReminders.map((reminder, idx) => (
                      <Button
                        key={idx}
                        size="small"
                        type="link"
                        onClick={() => reminder.link && navigate(reminder.link)}
                        style={{ padding: 0, color: '#92400E' }}
                      >
                        {reminder.message}
                      </Button>
                    ))}
                  </div>
                }
                type="warning"
                closable
                onClose={() => {
                  setGlobalReminderVisible(false);
                  reminderDismissedRef.current = true;
                  setTimeout(() => {
                    reminderDismissedRef.current = false;
                    setGlobalReminderVisible(true);
                  }, 600000);
                }}
                style={{ marginBottom: 20 }}
              />
            )}
            <ConfigProvider
              theme={{
                token: {
                  borderRadius: 8,
                  colorPrimary: "#8B5CF6",
                },
              }}
            >
              <Suspense fallback={<PageLoader />}>
              <Routes>
                <Route path="/dashboard" element={<ErrorBoundary><Dashboard /></ErrorBoundary>} />
                <Route path="/resumeUpload" element={<ErrorBoundary><ResumeUpload /></ErrorBoundary>} />
                <Route path="/candidates" element={<ErrorBoundary><Candidates /></ErrorBoundary>} />
                <Route path="/interviews" element={<ErrorBoundary><Interviews /></ErrorBoundary>} />
                <Route path="/jobs" element={<ErrorBoundary><Jobs /></ErrorBoundary>} />
                <Route path="/jobInterviewers" element={<ErrorBoundary><JobInterviewers /></ErrorBoundary>} />
                <Route path="/hrs" element={<ErrorBoundary><HRs /></ErrorBoundary>} />
                <Route path="/users" element={<ErrorBoundary><Users /></ErrorBoundary>} />
                <Route path="/announcements" element={<ErrorBoundary><Announcements /></ErrorBoundary>} />
                <Route path="/talentPool" element={<ErrorBoundary><TalentPool /></ErrorBoundary>} />
                <Route path="/" element={<Navigate to={getDefaultRoute()} />} />
              </Routes>
              </Suspense>
            </ConfigProvider>
          </Content>
        </Layout>
      </Layout>

      <Modal
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BellOutlined style={{ color: '#8B5CF6' }} />
            <span>新公告提醒</span>
          </div>
        }
        open={newAnnouncementModal.visible}
        onCancel={() => setNewAnnouncementModal({ visible: false, announcement: null })}
        footer={[
          <Button key="later" onClick={() => setNewAnnouncementModal({ visible: false, announcement: null })}>
            稍后查看
          </Button>,
          <Button key="view" type="primary" onClick={() => {
            setNewAnnouncementModal({ visible: false, announcement: null });
            handleBellClick();
          }}>
            前往查看
          </Button>,
        ]}
        width={500}
      >
        {newAnnouncementModal.announcement && (
          <div style={{ padding: '16px 0' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
              <div style={{
                width: 48, height: 48, borderRadius: 12,
                background: 'linear-gradient(135deg, #8B5CF6, #EC4899)',
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                color: '#fff', fontSize: 20
              }}>
                <FileTextOutlined />
              </div>
              <div>
                <div style={{ fontSize: 16, fontWeight: 600, color: '#374151' }}>
                  {newAnnouncementModal.announcement.title}
                </div>
                <div style={{ fontSize: 12, color: '#9CA3AF', marginTop: 4 }}>
                  系统发布了新公告，请及时查看
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal
        title={
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <BellOutlined style={{ color: '#8B5CF6' }} />
            <span>公告列表</span>
            {todoCounts.unread_announcements > 0 && (
              <Badge count={todoCounts.unread_announcements} style={{ marginLeft: 8 }} />
            )}
          </div>
        }
        open={announcementListModalVisible}
        onCancel={() => setAnnouncementListModalVisible(false)}
        footer={null}
        width={600}
      >
        <div style={{ maxHeight: 400, overflow: 'auto' }}>
          {todoCounts.personalReminders && todoCounts.personalReminders.length > 0 && (
            <div style={{ marginBottom: 16 }}>
              {todoCounts.personalReminders.map((reminder, idx) => (
                <div
                  key={idx}
                  style={{
                    background: 'linear-gradient(135deg, #FEF3C7, #FDE68A)',
                    borderRadius: 8,
                    padding: '12px 16px',
                    marginBottom: 8,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    border: '1px solid #F59E0B',
                  }}
                >
                  <span style={{ color: '#92400E', fontWeight: 500 }}>{reminder.message}</span>
                  {reminder.link && (
                    <Button
                      size="small"
                      type="primary"
                      onClick={() => {
                        setAnnouncementListModalVisible(false);
                        navigate(reminder.link);
                      }}
                      style={{ marginLeft: 12, flexShrink: 0 }}
                    >
                      前往处理
                    </Button>
                  )}
                </div>
              ))}
            </div>
          )}
          {announcementListLoading ? (
            <div style={{ textAlign: 'center', padding: '40px 0' }}>
              <Spin />
            </div>
          ) : announcementList.length > 0 ? (
            <List
              dataSource={announcementList}
              renderItem={(item) => (
                <List.Item
                  style={{ cursor: 'pointer', padding: '12px 0' }}
                  onClick={() => handleViewAnnouncement(item)}
                >
                  <List.Item.Meta
                    avatar={
                      <Avatar style={{ background: 'linear-gradient(135deg, #8B5CF6, #EC4899)' }}>
                        <FileTextOutlined />
                      </Avatar>
                    }
                    title={
                      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                        <span style={{ fontWeight: item.is_read ? 400 : 600, color: item.is_read ? '#6B7280' : '#374151' }}>
                          {item.title}
                        </span>
                        {!item.is_read && (
                          <Tag color="blue" style={{ borderRadius: '20px', fontSize: '11px' }}>未读</Tag>
                        )}
                      </div>
                    }
                    description={
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', color: '#9CA3AF' }}>
                        <span>{item.content?.substring(0, 50)}{item.content?.length > 50 ? '...' : ''}</span>
                        <span style={{ marginLeft: 8, whiteSpace: 'nowrap' }}>
                          {item.created_at ? dayjs.utc(item.created_at).local().format('MM-DD HH:mm') : '-'}
                        </span>
                      </div>
                    }
                  />
                </List.Item>
              )}
            />
          ) : (
            <div style={{ textAlign: 'center', color: '#9CA3AF', padding: '40px 0' }}>
              <BellOutlined style={{ fontSize: 40, marginBottom: 16 }} />
              <p>暂无公告</p>
            </div>
          )}
        </div>
      </Modal>

      <Modal
        title={selectedAnnouncement?.title}
        open={announcementDetailModalVisible}
        onCancel={() => { setAnnouncementDetailModalVisible(false); setSelectedAnnouncement(null); }}
        footer={[
          <Button key="close" onClick={() => { setAnnouncementDetailModalVisible(false); setSelectedAnnouncement(null); }}>
            关闭
          </Button>,
        ]}
        width={700}
      >
        {selectedAnnouncement && (
          <div>
            <div style={{ marginBottom: 16, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <Tag color="green">有效</Tag>
              {selectedAnnouncement.is_read ? (
                <Tag color="default">已读</Tag>
              ) : (
                <Tag color="blue">未读</Tag>
              )}
              <span style={{ fontSize: '12px', color: '#9CA3AF' }}>
                发布时间: {selectedAnnouncement.created_at ? dayjs.utc(selectedAnnouncement.created_at).local().format('YYYY-MM-DD HH:mm') : '-'}
              </span>
            </div>
            <div style={{ whiteSpace: 'pre-wrap', color: '#374151', lineHeight: 1.8, fontSize: 14 }}>
              {selectedAnnouncement.content}
            </div>
          </div>
        )}
      </Modal>
    </Layout>
  );
};

function App() {
  return (
    <Router>
      <ConfigProvider
        theme={{
          token: {
            borderRadius: 8,
            colorPrimary: "#8B5CF6",
            colorBgContainer: "#ffffff",
            colorBgLayout: "#F5F7FA",
          },
        }}
      >
        <AntApp>
          <ReactQueryProvider>
            <DataProvider>
              <Suspense fallback={<PageLoader />}>
                <Routes>
                  <Route path="/login" element={<Login />} />
                  <Route
                    path="/*"
                    element={
                      <PrivateRoute>
                        <AppContent />
                      </PrivateRoute>
                    }
                  />
                </Routes>
              </Suspense>
            </DataProvider>
          </ReactQueryProvider>
        </AntApp>
      </ConfigProvider>
    </Router>
  );
}

export default App;
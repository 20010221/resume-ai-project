import { useState, useEffect } from "react";
import { Layout, Menu, Button, Avatar, message, ConfigProvider, App as AntApp } from "antd";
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
  AppstoreOutlined, UploadOutlined
} from "@ant-design/icons";
import "./App.css";
import "./styles/theme.css";
import Dashboard from "./pages/Dashboard/Dashboard";
import ResumeUpload from "./pages/ResumeUpload/ResumeUpload";
import Candidates from "./pages/Candidates/Candidates";
import Interviews from "./pages/Interviews/Interviews";
import Jobs from "./pages/Jobs/Jobs";
import Users from "./pages/Users/Users";
import Login from "./pages/Login/Login";
import JobInterviewers from "./pages/JobInterviewers/JobInterviewers";
import HRs from "./pages/HRs/HRs";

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
  const [current, setCurrent] = useState("dashboard");
  const navigate = useNavigate();
  const location = useLocation();

  let user = null;
  try {
    const userStr = localStorage.getItem("user");
    user = userStr ? JSON.parse(userStr) : null;
  } catch (error) {
    console.error("解析用户信息失败:", error);
    user = null;
  }

  const handleMenuClick = (e) => {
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
    };
    if (routeMap[e.key]) {
      navigate(routeMap[e.key]);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("token");
    localStorage.removeItem("user");
    navigate("/login");
  };

  const generateMenuItems = () => {
    const baseItems = [];

    if (user) {
      if (user.role === "boss" || user.role === "admin") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: "面试管理", icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
          { key: "users", label: "用户管理", icon: <UserOutlined /> },
        );
      } else if (user.role === "director") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: "面试管理", icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
        );
      } else if (user.role === "hr") {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
          { key: "resumeUpload", label: "简历上传", icon: <UploadOutlined /> },
          { key: "candidates", label: "候选人管理", icon: <TeamOutlined /> },
          { key: "interviews", label: "面试管理", icon: <CalendarOutlined /> },
          { key: "jobs", label: "岗位管理", icon: <SettingOutlined /> },
          { key: "jobInterviewers", label: "面试官管理", icon: <TeamOutlined /> },
          { key: "hrs", label: "HR管理", icon: <UserOutlined /> },
        );
      } else {
        baseItems.push(
          { key: "dashboard", label: "仪表盘", icon: <AppstoreOutlined /> },
        );
      }
    }

    return baseItems;
  };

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

  return (
    <Layout style={{ minHeight: "100vh" }}>
      {/* Header */}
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
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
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
        {/* Sidebar */}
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
            items={generateMenuItems()}
          />
        </Sider>
        {/* Main Content */}
        <Layout style={{ background: "#F5F7FA" }}>
          <Content
            style={{
              padding: 24,
              margin: 0,
              minHeight: 280,
              overflow: "auto",
            }}
          >
            <ConfigProvider
              theme={{
                token: {
                  borderRadius: 8,
                  colorPrimary: "#8B5CF6",
                },
              }}
            >
              <Routes>
                <Route path="/dashboard" element={<Dashboard />} />
                <Route path="/resumeUpload" element={<ResumeUpload />} />
                <Route path="/candidates" element={<Candidates />} />
                <Route path="/interviews" element={<Interviews />} />
                <Route path="/jobs" element={<Jobs />} />
                <Route path="/jobInterviewers" element={<JobInterviewers />} />
                <Route path="/hrs" element={<HRs />} />
                <Route path="/users" element={<Users />} />
                <Route path="/" element={<Navigate to={getDefaultRoute()} />} />
              </Routes>
            </ConfigProvider>
          </Content>
        </Layout>
      </Layout>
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
        </AntApp>
      </ConfigProvider>
    </Router>
  );
}

export default App;

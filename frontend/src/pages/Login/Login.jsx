import { useState } from "react";
import { Card, Form, Input, Button, message } from "antd";
import { UserOutlined, LockOutlined } from "@ant-design/icons";
import axiosInstance from "../../utils/axiosInstance";
import { useNavigate } from "react-router-dom";

const Login = () => {
  const [loading, setLoading] = useState(false);
  const [form] = Form.useForm();
  const navigate = useNavigate();

  const checkUnreadAnnouncements = async () => {
    try {
      const response = await axiosInstance.get('/announcements/unread');
      if (response.data && response.data.length > 0) {
        localStorage.setItem('pendingAnnouncements', JSON.stringify(response.data));
      }
    } catch (error) {
      console.error('检查未读公告失败:', error);
    }
  };

  const handleSubmit = async (values) => {
    try {
      setLoading(true);
      const response = await axiosInstance.post("/auth/login", values);

      if (response.data.success) {
        localStorage.setItem("token", response.data.token);
        localStorage.setItem(
          "user",
          JSON.stringify({
            id: response.data.user_id,
            username: response.data.username,
            role: response.data.role,
          }),
        );

        await checkUnreadAnnouncements();

        message.success("登录成功");
        navigate("/");
      } else {
        message.error("登录失败: " + response.data.error);
      }
    } catch (error) {
      console.error("登录失败:", error);
      const errorMsg = error.response?.data?.detail || "登录失败，请检查网络连接";
      message.error(errorMsg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        height: "100vh",
      }}
    >
      <Card title="用户登录" style={{ width: 400 }}>
        <Form form={form} layout="vertical" onFinish={handleSubmit}>
          <Form.Item
            name="username"
            label="用户名"
            rules={[
              { required: true, message: "请输入用户名" },
              { min: 3, message: "用户名至少3个字符" },
            ]}
          >
            <Input prefix={<UserOutlined />} placeholder="请输入用户名" />
          </Form.Item>
          <Form.Item
            name="password"
            label="密码"
            rules={[{ required: true, message: "请输入密码" }]}
          >
            <Input.Password
              prefix={<LockOutlined />}
              placeholder="请输入密码"
            />
          </Form.Item>
          <Form.Item style={{ textAlign: "center" }}>
            <Button
              type="primary"
              htmlType="submit"
              loading={loading}
              style={{ width: "100%" }}
            >
              登录
            </Button>
          </Form.Item>
          <Form.Item style={{ textAlign: "center" }}>
            <Button type="link" onClick={() => message.info("请联系BOSS管理员重置密码")}>
              忘记密码？
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
};

export default Login;

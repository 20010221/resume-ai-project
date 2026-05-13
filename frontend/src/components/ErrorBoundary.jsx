import React from 'react';
import { Result, Button, Card } from 'antd';
import { WarningOutlined, ReloadOutlined, HomeOutlined } from '@ant-design/icons';

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { 
      hasError: false, 
      error: null,
      errorInfo: null
    };
  }

  static getDerivedStateFromError(error) {
    // 更新 state 以便下次渲染时显示降级 UI
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    // 记录错误信息
    console.error('ErrorBoundary 捕获到错误:', error, errorInfo);
    this.setState({ errorInfo });
  }

  handleReload = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
    window.location.reload();
  };

  handleGoHome = () => {
    this.setState({ hasError: false, error: null, errorInfo: null });
    window.location.href = '/';
  };

  render() {
    if (this.state.hasError) {
      // 渲染降级 UI
      return (
        <div style={{ 
          display: 'flex', 
          justifyContent: 'center', 
          alignItems: 'center', 
          minHeight: '60vh',
          padding: '24px'
        }}>
          <Card style={{ maxWidth: 500, textAlign: 'center' }}>
            <Result
              status="error"
              icon={<WarningOutlined style={{ color: '#EF4444' }} />}
              title="页面加载失败"
              subTitle="抱歉，页面发生了错误，请尝试刷新页面"
              extra={[
                <Button 
                  key="reload" 
                  type="primary" 
                  icon={<ReloadOutlined />}
                  onClick={this.handleReload}
                >
                  刷新页面
                </Button>,
                <Button 
                  key="home" 
                  icon={<HomeOutlined />}
                  onClick={this.handleGoHome}
                >
                  返回首页
                </Button>
              ]}
            />
            {process.env.NODE_ENV === 'development' && this.state.error && (
              <div style={{ 
                marginTop: 24, 
                textAlign: 'left', 
                padding: 16, 
                background: '#f5f5f5', 
                borderRadius: 8,
                fontSize: 12,
                wordBreak: 'break-all'
              }}>
                <strong>错误信息:</strong>
                <pre style={{ whiteSpace: 'pre-wrap' }}>
                  {this.state.error.toString()}
                </pre>
                {this.state.errorInfo?.componentStack && (
                  <>
                    <strong style={{ marginTop: 12, display: 'block' }}>组件堆栈:</strong>
                    <pre style={{ whiteSpace: 'pre-wrap', color: '#666' }}>
                      {this.state.errorInfo.componentStack}
                    </pre>
                  </>
                )}
              </div>
            )}
          </Card>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
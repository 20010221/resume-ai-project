import axios from "axios";

const axiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 120000,
  headers: {
    "Content-Type": "application/json",
  },
});

let isRedirecting = false;

// [ENHANCE] 请求拦截器 - 添加请求 ID 和取消标记
axiosInstance.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // 生成唯一请求 ID，便于追踪
    config.requestId = `${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    return config;
  },
  (error) => {
    return Promise.reject(error);
  },
);

// [ENHANCE] 响应拦截器 - 统一数据格式处理
axiosInstance.interceptors.response.use(
  (response) => {
    // [FIX] 统一处理 API 响应格式
    // 如果响应是分页格式（{ items: [], total: number }），直接返回
    // 如果响应是数组，直接返回
    // 其他格式也直接返回，让调用方处理
    return response;
  },
  (error) => {
    // 处理 422 错误 - 请求参数错误或认证信息格式不正确
    if (error.response?.status === 422) {
      console.error("请求参数错误或认证信息格式不正确 (422)");
      console.error("请求URL:", error.config?.url);
      console.error("请求参数:", error.config?.params);
      if (!window.location.pathname.includes("/login") && !isRedirecting) {
        console.error("建议：请检查登录状态或刷新页面");
      }
    }
    
    // 处理 401 未授权错误 - 自动跳转登录
    if (error.response && error.response.status === 401) {
      if (!window.location.pathname.includes("/login") && !isRedirecting) {
        isRedirecting = true;
        localStorage.removeItem("token");
        localStorage.removeItem("user");
        window.location.href = "/login";
      }
    }
    
    // [ENHANCE] 增强错误日志，提供更多调试信息
    if (error.config && !error.response) {
      console.error(`网络请求失败 [${error.config.requestId || 'unknown'}]:`, error.message);
      console.error(`URL: ${error.config.url}`);
    }
    
    return Promise.reject(error);
  },
);

// [ENHANCE] 创建可取消请求的辅助函数
export const createCancelableRequest = () => {
  const abortController = new AbortController();
  
  return {
    abort: () => abortController.abort(),
    signal: abortController.signal,
    // 执行带取消功能的请求
    request: async (config) => {
      return axiosInstance({
        ...config,
        signal: abortController.signal,
      });
    },
  };
};

// [ENHANCE] 统一数据解析辅助函数
export const parseListResponse = (response) => {
  // 处理 { items: [], total: number } 格式
  if (response.data && typeof response.data === 'object' && 'items' in response.data) {
    return {
      data: response.data.items || [],
      total: response.data.total || 0,
      raw: response.data,
    };
  }
  // 处理数组格式
  if (Array.isArray(response.data)) {
    return {
      data: response.data,
      total: response.data.length,
      raw: response.data,
    };
  }
  // 其他格式
  return {
    data: response.data,
    total: 1,
    raw: response.data,
  };
};

export default axiosInstance;
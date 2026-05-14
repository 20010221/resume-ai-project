import { QueryClient } from '@tanstack/react-query';

// [ENHANCE] 创建 QueryClient 实例
// 配置说明：
// - staleTime: 数据被认为"新鲜"的时间，期间不会自动重新获取
// - gcTime: 缓存垃圾回收时间
// - refetchOnWindowFocus: 窗口重新聚焦时是否重新获取数据
// - retry: 失败重试次数

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // 数据新鲜度：5分钟内不会自动重新请求
      staleTime: 5 * 60 * 1000, // 5 minutes
      // 缓存保留时间：30分钟
      gcTime: 30 * 60 * 1000, // 30 minutes (formerly cacheTime)
      // 窗口聚焦时重新获取
      refetchOnWindowFocus: true,
      // 失败重试2次
      retry: 2,
      // 错误显示通知
      onError: (error) => {
        console.error('Query Error:', error);
      },
    },
    mutations: {
      // 突变操作的重试次数
      retry: 1,
    },
  },
});

export default queryClient;

// [ENHANCE] 查询键管理器
export const queryKeys = {
  // 候选人相关
  candidates: (filters) => ['candidates', filters],
  candidate: (id) => ['candidate', id],
  candidateStats: () => ['candidateStats'],
  
  // 面试相关
  interviews: () => ['interviews'],
  interview: (id) => ['interview', id],
  
  // 岗位相关
  jobs: () => ['jobs'],
  job: (id) => ['job', id],
  jobInterviewers: (jobId) => ['jobInterviewers', jobId],
  
  // HR相关
  hrs: () => ['hrs'],
  hrNames: () => ['hrNames'],
  
  // 面试官相关
  interviewerNames: () => ['interviewerNames'],
  
  // 公告相关
  announcements: () => ['announcements'],
  announcement: (id) => ['announcement', id],
  todoCounts: () => ['todoCounts'],
  
  // 用户相关
  users: () => ['users'],
  user: (id) => ['user', id],
};
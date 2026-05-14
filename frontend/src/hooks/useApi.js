import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import axiosInstance from '../utils/axiosInstance';
import { queryKeys } from '../utils/queryClient';

// [ENHANCE] 通用 API Hooks
// 这些 Hooks 提供统一的请求管理、缓存和错误处理
// 现有代码可以继续使用原有的 axiosInstance，新的代码可以使用这些 Hooks

/**
 * 通用列表查询 Hook
 * @param {string} queryKey - 查询键
 * @param {string} endpoint - API 端点
 * @param {object} params - 查询参数
 * @param {object} options - useQuery 选项
 */
export const useListQuery = (queryKey, endpoint, params = {}, options = {}) => {
  return useQuery({
    queryKey: queryKey instanceof Array ? queryKey : [queryKey, params],
    queryFn: async () => {
      const response = await axiosInstance.get(endpoint, { params });
      return response.data;
    },
    ...options,
  });
};

/**
 * 通用单项查询 Hook
 * @param {string} queryKey - 查询键
 * @param {string} endpoint - API 端点
 * @param {string|number} id - 资源 ID
 * @param {object} options - useQuery 选项
 */
export const useItemQuery = (queryKey, endpoint, id, options = {}) => {
  return useQuery({
    queryKey: [queryKey, id],
    queryFn: async () => {
      const response = await axiosInstance.get(`${endpoint}/${id}`);
      return response.data;
    },
    enabled: !!id,
    ...options,
  });
};

/**
 * 通用创建/更新/删除 mutation Hook
 * @param {string} invalidateKey - 需要失效的查询键
 * @param {string} endpoint - API 端点
 * @param {string} method - HTTP 方法 ('post', 'put', 'delete')
 * @param {object} options - useMutation 选项
 */
export const useMutate = (invalidateKey, endpoint, method = 'post', options = {}) => {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn: async (data) => {
      const config = method === 'delete' 
        ? axiosInstance.delete(`${endpoint}/${data}`)
        : axiosInstance[method](endpoint, data);
      return config;
    },
    onSuccess: (_, variables) => {
      // 失效相关查询
      if (invalidateKey) {
        queryClient.invalidateQueries({ queryKey: invalidateKey });
      }
    },
    ...options,
  });
};

// [ENHANCE] 预定义的业务 Hooks
// 这些是项目中常用的 API 调用封装

// 候选人 Hooks
export const useCandidates = (params = {}, options = {}) => {
  return useListQuery(queryKeys.candidates(params), '/candidates/', params, options);
};

export const useCandidateStats = (options = {}) => {
  return useQuery({
    queryKey: queryKeys.candidateStats(),
    queryFn: async () => {
      const response = await axiosInstance.get('/candidates/stats');
      return response.data;
    },
    ...options,
  });
};

export const useCreateCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data) => axiosInstance.post('/candidates/', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
    },
    ...options,
  });
};

export const useUpdateCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }) => axiosInstance.put(`/candidates/${id}`, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
      queryClient.invalidateQueries({ queryKey: ['candidate', id] });
    },
    ...options,
  });
};

export const useDeleteCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => axiosInstance.delete(`/candidates/${id}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
    },
    ...options,
  });
};

// 岗位 Hooks
export const useJobs = (options = {}) => {
  return useListQuery(queryKeys.jobs(), '/jobs/', {}, options);
};

export const useJobInterviewers = (jobId, options = {}) => {
  return useListQuery(queryKeys.jobInterviewers(jobId), `/job-interviewers/?job_id=${jobId}`, {}, { enabled: !!jobId, ...options });
};

// HR Hooks
export const useHrNames = (options = {}) => {
  return useQuery({
    queryKey: queryKeys.hrNames(),
    queryFn: async () => {
      const response = await axiosInstance.get('/hrs/names');
      return response.data;
    },
    staleTime: 10 * 60 * 1000, // 10 分钟，因为 HR 列表变更较少
    ...options,
  });
};

// 面试官 Hooks
export const useInterviewerNames = (options = {}) => {
  return useQuery({
    queryKey: queryKeys.interviewerNames(),
    queryFn: async () => {
      const response = await axiosInstance.get('/job-interviewers/names');
      return response.data;
    },
    staleTime: 10 * 60 * 1000, // 10 分钟
    ...options,
  });
};

// 面试 Hooks
export const useInterviews = (options = {}) => {
  return useListQuery(queryKeys.interviews(), '/interviews/', { page_size: 50 }, options);
};

// 公告 Hooks
export const useAnnouncements = (options = {}) => {
  return useQuery({
    queryKey: queryKeys.announcements(),
    queryFn: async () => {
      const response = await axiosInstance.get('/announcements/active');
      return response.data;
    },
    staleTime: 2 * 60 * 1000, // 2 分钟
    ...options,
  });
};

export const useTodoCounts = (options = {}) => {
  return useQuery({
    queryKey: queryKeys.todoCounts(),
    queryFn: async () => {
      const response = await axiosInstance.get('/announcements/todo');
      return response.data;
    },
    staleTime: 1 * 60 * 1000, // 1 分钟
    refetchInterval: 120 * 1000, // 每 2 分钟自动刷新
    ...options,
  });
};

// 用户 Hooks
export const useUsers = (options = {}) => {
  return useListQuery(queryKeys.users(), '/users/', {}, options);
};

// [ENHANCE] 候选人操作 Hooks
// 审批相关
export const useApproveCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => axiosInstance.put(`/candidates/${id}/approve`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
      queryClient.invalidateQueries({ queryKey: queryKeys.candidateStats() });
    },
    ...options,
  });
};

export const useRejectCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => axiosInstance.put(`/candidates/${id}/reject`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
    },
    ...options,
  });
};

export const useReconsiderCandidate = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => axiosInstance.put(`/candidates/${id}/reconsider`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
    },
    ...options,
  });
};

// 入职状态变更
export const useUpdateCandidateStatus = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, status }) => axiosInstance.put(`/candidates/${id}/status`, { status }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
    },
    ...options,
  });
};

export const useNotifyOnboarding = (options = {}) => {
  return useUpdateCandidateStatus(options);
};

export const useConfirmOnboarding = (options = {}) => {
  return useUpdateCandidateStatus(options);
};

export const useMarkOnboarded = (options = {}) => {
  return useUpdateCandidateStatus(options);
};

export const useMarkResigned = (options = {}) => {
  return useUpdateCandidateStatus(options);
};

// 加入人才库
export const useAddToTalentPool = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ candidateId, category = 'hiring_reserve' }) => 
      axiosInstance.post(`/talent-pool/from-candidate/${candidateId}?category=${category}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['candidates'] });
      queryClient.invalidateQueries({ queryKey: ['talentPool'] });
    },
    ...options,
  });
};

// 简历相关
export const useCandidateResume = (candidateId, options = {}) => {
  return useQuery({
    queryKey: ['candidateResume', candidateId],
    queryFn: async () => {
      const response = await axiosInstance.get(`/candidates/${candidateId}/resume-text`);
      return response.data;
    },
    enabled: !!candidateId,
    staleTime: 5 * 60 * 1000,
    ...options,
  });
};

export const useCandidateAttachments = (candidateId, options = {}) => {
  return useQuery({
    queryKey: ['candidateAttachments', candidateId],
    queryFn: async () => {
      const response = await axiosInstance.get(`/candidates/${candidateId}/attachments`);
      return response.data || [];
    },
    enabled: !!candidateId,
    staleTime: 2 * 60 * 1000,
    ...options,
  });
};

// 评分标准
export const useScoringCriteria = (options = {}) => {
  return useQuery({
    queryKey: ['scoringCriteria'],
    queryFn: async () => {
      const response = await axiosInstance.get('/settings/scoring-criteria');
      return response.data;
    },
    staleTime: 30 * 60 * 1000,
    ...options,
  });
};

export const useUpdateScoringCriteria = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data) => axiosInstance.put('/settings/scoring-criteria', data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['scoringCriteria'] });
    },
    ...options,
  });
};

// 公告相关
export const useMarkAnnouncementRead = (options = {}) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => axiosInstance.post(`/announcements/${id}/read`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.todoCounts() });
      queryClient.invalidateQueries({ queryKey: queryKeys.announcements() });
    },
    ...options,
  });
};

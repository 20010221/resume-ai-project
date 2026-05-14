import { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import axiosInstance from '../utils/axiosInstance';
import { queryKeys } from '../utils/queryClient';

const DataContext = createContext(null);

export const useData = () => {
  const context = useContext(DataContext);
  if (!context) {
    throw new Error('useData must be used within a DataProvider');
  }
  return context;
};

export const DataProvider = ({ children }) => {
  const [jobs, setJobs] = useState([]);
  const [interviewerNames, setInterviewerNames] = useState([]);
  const [hrNames, setHrNames] = useState([]);
  const [loaded, setLoaded] = useState(false);
  const queryClient = useQueryClient();

  const refreshAll = useCallback(async () => {
    try {
      const [jobsRes, interviewersRes, hrsRes] = await Promise.all([
        axiosInstance.get('/jobs/').catch(() => ({ data: [] })),
        axiosInstance.get('/job-interviewers/names').catch(() => ({ data: [] })),
        axiosInstance.get('/hrs/names').catch(() => ({ data: [] })),
      ]);
      setJobs(jobsRes.data || []);
      setInterviewerNames(interviewersRes.data || []);
      setHrNames(hrsRes.data || []);
      setLoaded(true);
    } catch (error) {
      console.error('获取共享数据失败:', error);
    }
  }, []);

  const refreshJobs = useCallback(async () => {
    try {
      const response = await axiosInstance.get('/jobs/');
      setJobs(response.data || []);
    } catch (error) {
      console.error('刷新岗位数据失败:', error);
    }
  }, []);

  const refreshInterviewerNames = useCallback(async () => {
    try {
      const response = await axiosInstance.get('/job-interviewers/names');
      setInterviewerNames(response.data || []);
    } catch (error) {
      console.error('刷新面试官名称失败:', error);
    }
  }, []);

  const refreshHrNames = useCallback(async () => {
    try {
      const response = await axiosInstance.get('/hrs/names');
      setHrNames(response.data || []);
    } catch (error) {
      console.error('刷新HR名称失败:', error);
    }
  }, []);

  // [ENHANCE] 失效所有相关查询的辅助方法
  const invalidateAll = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: queryKeys.jobs() });
    queryClient.invalidateQueries({ queryKey: queryKeys.interviewerNames() });
    queryClient.invalidateQueries({ queryKey: queryKeys.hrNames() });
  }, [queryClient]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const value = {
    jobs,
    interviewerNames,
    hrNames,
    loaded,
    refreshAll,
    refreshJobs,
    refreshInterviewerNames,
    refreshHrNames,
    invalidateAll, // [ENHANCE] 新增：失效所有查询
  };

  return (
    <DataContext.Provider value={value}>
      {children}
    </DataContext.Provider>
  );
};

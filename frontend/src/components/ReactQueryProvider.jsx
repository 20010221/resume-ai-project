import { QueryClientProvider } from '@tanstack/react-query';
import queryClient from '../utils/queryClient';

/**
 * React Query Provider 组件
 * 封装 QueryClientProvider
 * 
 * 注意：如需启用 DevTools，请先运行：
 * npm install @tanstack/react-query-devtools
 */
const ReactQueryProvider = ({ children }) => {
  return (
    <QueryClientProvider client={queryClient}>
      {children}
    </QueryClientProvider>
  );
};

export default ReactQueryProvider;

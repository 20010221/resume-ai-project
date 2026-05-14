# React Query 迁移前的备份

本目录包含引入 React Query 之前的原始代码备份。

## 备份内容

- `App.jsx` - 应用主组件（含手动 axios 调用）
- `DataContext.jsx` - 数据共享上下文
- `Candidates.jsx` - 候选人管理页面

## 回滚步骤

如需回滚到迁移前的版本，执行以下命令：

```cmd
copy "frontend\src\_archive\react-query-before\App.jsx" "frontend\src\App.jsx"
copy "frontend\src\_archive\react-query-before\DataContext.jsx" "frontend\src\contexts\DataContext.jsx"
copy "frontend\src\_archive\react-query-before\Candidates.jsx" "frontend\src\pages\Candidates\Candidates.jsx"
```

## 回滚后需删除的文件

- `frontend\src\components\ReactQueryProvider.jsx`
- 从 `package.json` 中移除 `@tanstack/react-query-devtools`

## 迁移日期

2026-05-13
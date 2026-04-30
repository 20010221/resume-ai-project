# DeepSeek 模型测试计划

## 任务目标
在 build.nvidia.com 上查找可免费调用的 DeepSeek 模型，测试其 API 可用性和运行速度。

---

## DeepSeek 模型列表（来自 build.nvidia.com）

| 模型名称 | 类型 | 参数量 | 下载量 | 特点 |
|----------|------|--------|--------|------|
| **deepseek-v3.2** | Free Endpoint | 685B | 14.65M | 长上下文推理模型 |
| **deepseek-v3.1-terminus** | Free Endpoint | - | 12.15M | Think/Non-Think 混合推理 |

---

## 测试计划

### 待测试模型
1. **deepseek-ai/deepseek-v3.2** - 最新685B推理模型
2. **deepseek-ai/deepseek-v3.1-terminus** - 混合推理模型

### 测试步骤
1. API 可用性验证
2. 简历信息提取测试（如可用）
3. 简历评分测试（如可用）
4. 记录运行时间

---

## 限流策略
- API 限制：每分钟 40 次
- 测试间隔：30 秒

---

## 输出文件
- 测试报告：`docs/模型测试报告.md`

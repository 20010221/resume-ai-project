# NVIDIA API 免费模型测试计划

## 任务目标
测试 NVIDIA build.nvidia.com 上可用的免费模型，用于简历信息提取和评分。

## 注意事项
- API 调用限制：**每分钟不超过 40 次**
- 测试完成后**恢复原有模型配置**

---

## 可用的免费模型列表

### Meta 系列
| 模型名称 | 类型 | 特点 | 推荐用途 |
|----------|------|------|----------|
| llama-4-maverick-17b-128e-instruct | Free Endpoint | 128 MoE, 17B活跃参数 | 通用任务 |
| llama-4-scout-17b-16e-instruct | Free Endpoint | 16 MoE, 17B活跃参数 | 通用任务 |
| llama-3.1-nemotron-70b-instruct | Free Endpoint | 70B, 大上下文 | 复杂推理 |
| llama-3.1-405b-instruct | Free Endpoint | 405B, 最大 | 高精度任务 |

### Mistral AI 系列
| 模型名称 | 类型 | 特点 | 推荐用途 |
|----------|------|------|----------|
| mistral-large-3-675b-instruct-2512 | Free Endpoint | 675B MoE | 复杂推理 |
| mistral-nemotron-12b-instruct | Free Endpoint | 12B, 快速 | 信息提取 |
| mistral-small-24b-instruct-2506 | Free Endpoint | 24B, 中等 | 平衡任务 |

### NVIDIA自家模型
| 模型名称 | 类型 | 特点 | 推荐用途 |
|----------|------|------|----------|
| nvidia/nemotron-nano-9b-v2 | Free Endpoint | 9B, 快速 | 轻量任务 |
| nvembed-qa-4 | Free Endpoint | 向量嵌入 | 语义搜索 |

---

## 测试计划

### 待测试模型（按优先级）
1. **mistral-nemotron-12b-instruct** - 快速，适合信息提取
2. **llama-4-scout-17b-16e-instruct** - 平衡性能
3. **mistral-small-24b-instruct-2506** - 中等复杂度
4. **llama-3.1-nemotron-70b-instruct** - 高精度

### 测试步骤
1. 读取简历文件（.docx）
2. 使用不同模型提取简历信息
3. 使用同一模型对简历评分
4. 记录每个步骤的运行时间
5. 整理结果成文档

### 限流策略
- 每分钟最多 40 次 API 调用
- 两次调用间隔至少 1.5 秒
- 使用 asyncio 控制并发

---

## 测试结果记录格式

```
## 模型名称: [模型ID]
### 1. 信息提取
- 运行时间: X.XX 秒
- 提取结果: [姓名/电话/邮箱等]
- 成功率: XX%

### 2. 简历评分
- 运行时间: X.XX 秒
- 评分结果: XX分
- 评语: [推荐/不推荐]

### 3. 总结
- 优点:
- 缺点:
- 推荐指数: ⭐⭐⭐⭐☆
```

---

## 输出文件
- 测试完成后生成: `docs/模型测试报告.md`
- 包含所有模型的对比表格和推荐

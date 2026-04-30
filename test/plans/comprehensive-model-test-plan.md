# NVIDIA API 免费模型全面测试计划

## 任务目标
在 build.nvidia.com 上搜索所有可调用的免费模型（重点关注国产模型），进行简历信息提取和评分测试，记录运行时间并整理成文档。

## 注意事项
- API 调用限制：**每分钟不超过 40 次**
- 测试完成后**恢复原有模型配置**

---

## build.nvidia.com 免费模型列表（重点国产）

### 国产模型（重点测试）

| 模型名称 | 提供商 | 类型 | 特点 |
|----------|--------|------|------|
| **qwen2-7b-instruct** | Qwen (阿里) | Free Endpoint | 7B参数，中英文 |
| **qwen2.5-7b-instruct** | Qwen (阿里) | Free Endpoint | 7B参数，增强版 |
| **qwen2.5-coder-7b-instruct** | Qwen (阿里) | Free Endpoint | 代码模型，中文 |
| **deepseek-v3.1** | DeepSeek | Free Endpoint | 671B MoE，超大上下文 |
| **deepseek-r1-distill-qwen-7b** | DeepSeek | Downloadable | 推理模型 |

### Meta 系列

| 模型名称 | 类型 | 特点 |
|----------|------|------|
| llama-3.3-70b-instruct | Free Endpoint | ✅ 已验证可用 |
| llama-4-maverick-17b-128e-instruct | Free Endpoint | 需权限 |
| llama-4-scout-17b-16e-instruct | Free Endpoint | 需权限 |

### Mistral AI 系列

| 模型名称 | 类型 | 特点 |
|----------|------|------|
| mistral-large-3-675b-instruct-2512 | Free Endpoint | ✅ 已验证可用 |
| mistralai/magistral-small-2506 | Free Endpoint | 高效推理 |

### NVIDIA 自家模型

| 模型名称 | 类型 | 特点 |
|----------|------|------|
| nvidia/nemotron-nano-9b-v2 | Free Endpoint | ❌ 不可用 |
| nvembed-qa-4 | Free Endpoint | 向量嵌入 |

---

## 测试计划

### 待测试模型（按优先级）

#### 第一批：国产模型
1. **qwen2-7b-instruct** - 阿里通义7B，中英文
2. **qwen2.5-7b-instruct** - 阿里通义2.5-7B
3. **qwen2.5-coder-7b-instruct** - 阿里代码模型
4. **deepseek-v3.1** - DeepSeek超大模型

#### 第二批：其他可用免费模型
5. **mistral-large-3-675b-instruct-2512** - Mistral大型
6. **mistralai/magistral-small-2506** - Mistral小型高效

### 测试步骤

1. **API可用性验证**：逐个测试模型是否可调用
2. **简历信息提取**：使用模型提取简历关键信息
3. **简历评分**：使用模型对简历进行评分
4. **运行时间记录**：记录每个步骤的实际耗时
5. **整理报告**：生成对比表格和推荐

### 限流策略
- 每分钟最多 40 次 API 调用
- 测试完一个模型后等待 30 秒
- 使用同步方式避免并发问题

---

## 测试结果记录格式

```markdown
## 模型名称: [模型ID]

### 1. API可用性
- 状态: ✅可用 / ❌不可用
- 错误信息: [如有]

### 2. 信息提取
- 运行时间: X.XX 秒
- 提取结果:
  - 姓名: XXX
  - 电话: XXX
  - 邮箱: XXX
  - 学历: XXX
  - 专业: XXX
- 成功率: XX%

### 3. 简历评分
- 运行时间: X.XX 秒
- 评分结果: XX分
- 评语: [推荐/不推荐]

### 4. 总结
- 优点:
- 缺点:
- 推荐指数: ⭐⭐⭐⭐☆
```

---

## 输出文件

- 测试报告: `docs/模型测试报告.md`
- 包含所有模型的对比表格和最终推荐

---

## 测试前提条件

1. 简历文件需要可正常读取（.docx格式）
2. NVIDIA API Key 有效
3. 网络连接正常

---

## 预计测试时间

- 每个模型测试：约 2-3 分钟（API调用+等待）
- 总计：约 20-30 分钟

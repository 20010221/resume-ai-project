# AI辅助招聘管理系统 - 测试目录

本目录包含项目中所有测试相关的计划和报告。

---

## 目录结构

```
test/
├── reports/          # 测试报告
│   ├── 模型测试报告.md
│   └── 模型对比测试报告.md
└── plans/           # 测试计划
    ├── model-test-plan.md
    ├── comprehensive-model-test-plan.md
    ├── deepseek-model-test-plan.md
    ├── glm-model-test-plan.md
    └── minimax-model-test-plan.md
```

---

## 测试报告 (reports/)

### 模型测试报告.md
- 测试时间：2026-04-16
- 测试内容：NVIDIA build.nvidia.com 免费模型可用性测试
- 测试结果：
  - ✅ 可用：meta/llama-3.3-70b-instruct（当前生产模型）
  - ✅ 可用：mistralai/mistral-large-3-675b-instruct
  - ❌ 超时/不可用：DeepSeek V3.2、MiniMax、Qwen 等

### 模型对比测试报告.md
- 测试时间：2026-04-16
- 测试内容：GLM-4.7-Flash vs Llama-3.3-70B 对比测试
- 测试结果：
  | 模型 | 总耗时 | 推荐度 |
  |------|--------|--------|
  | Llama-3.3-70B | 15.88秒 | ⭐⭐⭐⭐⭐ |
  | GLM-4.7-Flash | 60.34秒 | ⭐⭐ |
  - **结论：Llama 比 GLM 快 3.8 倍，建议继续使用 Llama**

---

## 测试计划 (plans/)

### 模型测试计划
- `model-test-plan.md`：NVIDIA API 免费模型初步测试计划
- `comprehensive-model-test-plan.md`：全面模型测试计划（含国产模型）
- `deepseek-model-test-plan.md`：DeepSeek 模型专项测试计划
- `glm-model-test-plan.md`：智谱AI GLM 模型测试计划
- `minimax-model-test-plan.md`：MiniMax 模型测试计划

---

## 最终结论

### 推荐模型
| 场景 | 推荐模型 | 原因 |
|------|----------|------|
| 简历实时处理 | ✅ Llama-3.3-70B | 速度快3.8倍，准确性相当 |
| 备选 | Mistral-Large-3 | 更大更强，但略慢 |

### 不可用模型（原因）
- **DeepSeek V3.2 (685B)**：响应超时（超过30秒）
- **MiniMax M2.7 (230B)**：响应超时（超过30秒）
- **GLM-4.7-Flash**：虽然可用但速度太慢（60秒）
- **Qwen 系列**：已下线或需要更高权限

---

## 当前生产配置

```env
NVIDIA_MODEL=meta/llama-3.3-70b-instruct
NVIDIA_API_URL=https://integrate.api.nvidia.com/v1/chat/completions
```

---

最后更新：2026-04-16

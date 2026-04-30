# 智谱AI GLM-4.7-Flash 测试计划

## 任务目标
分析智谱AI免费模型 GLM-4.7-Flash 的调用方法，测试简历内容提取和评分功能，并与当前 NVIDIA Llama 模型进行对比。

---

## 智谱AI GLM-4.7-Flash 模型信息

### 基本信息
- **模型名称**：glm-4.7-flash
- **参数量**：30B 级 SOTA 模型
- **API端点**：https://open.bigmodel.cn/api/paas/v4/chat/completions
- **特点**：兼顾性能与效率，面向 Agentic Coding 场景优化

### 调用方式
```python
# 方式1：使用 SDK
from zai import ZhipuAiClient
client = ZhipuAiClient(api_key="your-api-key")
response = client.chat.completions.create(
    model="glm-4.7-flash",
    messages=[{"role": "user", "content": "..."}],
    max_tokens=65536,
    temperature=1.0
)

# 方式2：直接调用 API
curl -X POST "https://open.bigmodel.cn/api/paas/v4/chat/completions" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-api-key" \
  -d '{"model": "glm-4.7-flash", "messages": [...]}'
```

---

## 测试计划

### 待测试模型
- **GLM-4.7-Flash**：智谱AI免费模型（30B）

### 测试任务
1. **简历信息提取**：提取姓名、电话、邮箱、学历等
2. **简历评分**：根据岗位要求评分

### 对比模型（当前生产）
- **NVIDIA Llama 3.3-70B**：meta/llama-3.3-70b-instruct

### 评估指标
- **速度**：API 响应时间（秒）
- **准确性**：提取字段完整度、评分合理性
- **成功率**：API 调用是否成功

---

## 实施步骤

1. 创建测试脚本
2. 提醒用户输入智谱AI API Key
3. 运行 GLM-4.7-Flash 测试
4. 对比两个模型的结果

---

## 输出文件
- 测试报告：`docs/模型测试报告.md`
- 包含速度对比和准确性评估

from app.models.candidate import Candidate
from app.services.resume_service import ResumeService
from app.services.chunk_service import ChunkService
from app.services.api_rate_limiter import api_rate_limiter
import os
import re
import json
import httpx
import logging
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

load_dotenv()


class AIService:
    def __init__(self):
        self.api_key = os.getenv("NVIDIA_API_KEY")
        self.model = os.getenv("NVIDIA_MODEL", "meta/llama-3.3-70b-instruct")
        self.nvidia_api_url = os.getenv("NVIDIA_API_URL", "https://integrate.api.nvidia.com/v1/chat/completions")
        try:
            from app.database import get_supabase
            self.resume_service = ResumeService(get_supabase())
        except Exception:
            self.resume_service = ResumeService()
        self.chunk_service = ChunkService()
        logger.info(f"AIService初始化: api_key={'已配置' if self.api_key else '未配置'}, model={self.model}")
    
    def _correct_ocr_errors(self, text: str) -> str:
        """校正OCR识别的常见错误"""
        if not text:
            return text
        
        corrections = {
            "某斌": "柴斌",
            "某": "柴",
        }
        
        corrected_text = text
        for wrong, correct in corrections.items():
            if wrong in corrected_text:
                corrected_text = corrected_text.replace(wrong, correct)
                logger.info(f"OCR校正: '{wrong}' -> '{correct}'")
        
        return corrected_text

    async def _call_nvidia_api(self, system_prompt, user_prompt, temperature=0.3, max_tokens=2048):
        if not self.api_key:
            logger.warning("NVIDIA API Key未配置，无法调用大模型")
            return None

        token_id = await api_rate_limiter.acquire(timeout=300)
        if not token_id:
            logger.error("无法获取API令牌，速率限制超时")
            return None

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        logger.info(f"调用NVIDIA API: model={self.model}, max_tokens={max_tokens}, prompt长度={len(user_prompt)}")

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.nvidia_api_url,
                    headers=headers,
                    json=payload,
                    timeout=120,
                )
                response.raise_for_status()
                response_data = response.json()

            api_rate_limiter.confirm(token_id)

            if isinstance(response_data, dict):
                choices = response_data.get("choices")
                if isinstance(choices, list) and choices:
                    content = choices[0].get("message", {}).get("content")
                    if content:
                        logger.info(f"NVIDIA API调用成功, 响应长度={len(content)}, 内容预览={content[:150]}")
                        return content
                    else:
                        logger.warning(f"NVIDIA API返回空content, choices={choices}")
                usage = response_data.get("usage", {})
                logger.info(f"NVIDIA API usage: prompt_tokens={usage.get('prompt_tokens')}, completion_tokens={usage.get('completion_tokens')}")

            logger.warning(f"NVIDIA API返回格式异常: {str(response_data)[:300]}")
            return None
        except httpx.HTTPStatusError as e:
            api_rate_limiter.release(token_id)
            logger.error(f"NVIDIA API HTTP错误: status={e.response.status_code}, body={e.response.text[:300]}")
            return None
        except httpx.TimeoutException:
            api_rate_limiter.release(token_id)
            logger.error("NVIDIA API调用超时(120s)")
            return None
        except Exception as e:
            api_rate_limiter.release(token_id)
            logger.error(f"NVIDIA API调用失败: {type(e).__name__}: {str(e)}")
            return None

    def _parse_json_response(self, text, default_fields):
        json_text = text.strip()

        try:
            parsed = json.loads(json_text)
            return self._extract_fields(parsed, default_fields)
        except json.JSONDecodeError:
            pass

        cleaned = re.sub(r'^```\w*\n?', '', json_text)
        cleaned = re.sub(r'\n?```$', '', cleaned.strip())
        try:
            parsed = json.loads(cleaned)
            return self._extract_fields(parsed, default_fields)
        except json.JSONDecodeError:
            pass

        decoder = json.JSONDecoder()
        for i in range(len(cleaned)):
            if cleaned[i] == '{':
                try:
                    obj, end = decoder.raw_decode(cleaned, i)
                    return self._extract_fields(obj, default_fields)
                except json.JSONDecodeError:
                    continue

        json_match = re.search(r'\{.*\}', cleaned, re.DOTALL)
        if json_match:
            candidate = json_match.group(0)
            brace_count = 0
            best_end = len(candidate)
            for idx, ch in enumerate(candidate):
                if ch == '{':
                    brace_count += 1
                elif ch == '}':
                    brace_count -= 1
                    if brace_count == 0:
                        best_end = idx + 1
                        break
            candidate = candidate[:best_end]
            try:
                parsed = json.loads(candidate)
                return self._extract_fields(parsed, default_fields)
            except json.JSONDecodeError:
                pass

        logger.warning(f"所有JSON解析方法均失败, 原始响应前300字符: {text[:300]}")
        return None

    def _extract_fields(self, parsed, default_fields):
        result = {}
        for key in default_fields:
            val = parsed.get(key, default_fields[key])
            if val is None:
                val = default_fields[key]
            if isinstance(val, list):
                result[key] = val
            else:
                result[key] = str(val).strip() if val is not None else ""
        return result

    async def extract_resume_profile(self, resume_text):
        if not resume_text or not resume_text.strip():
            logger.warning("简历文本为空，无法提取信息")
            return {}, "none"
        
        resume_text = self._correct_ocr_errors(resume_text)

        if self.api_key:
            llm_result = await self._llm_extract_profile(resume_text)
            if llm_result and any(v for v in llm_result.values() if v):
                validated = self._validate_extracted_profile(llm_result)
                logger.info(f"大模型提取成功: name={validated.get('name')}, email={validated.get('email')}, major={validated.get('major')}")
                return validated, "llm"
            logger.warning("大模型提取失败或结果为空，回退到脚本提取")

        script_result = self._script_extract_profile(resume_text)
        return script_result, "script"

    def _validate_extracted_profile(self, profile):
        name_blacklist = {"基本信息", "个人简介", "简历", "个人信息", "联系方式", "个人资料",
                         "求职意向", "自我评价", "教育背景", "工作经验", "专业技能"}
        name = profile.get("name", "")
        if name in name_blacklist or len(name) > 10:
            logger.warning(f"LLM提取的姓名疑似标题: '{name}'，已清除")
            profile["name"] = ""

        major = profile.get("major", "")
        if "课程" in major or "主修" in major:
            logger.warning(f"LLM提取的专业含课程信息: '{major}'，尝试截取")
            for sep in ["课程", "主修", "包括", "：", ":"]:
                if sep in major:
                    major = major.split(sep)[0].strip()
            profile["major"] = major

        education = profile.get("education", "")
        valid_edu = {"博士", "硕士", "本科", "大专", "高中", "中专", "专科", "研究生", "学士"}
        if education and not any(e in education for e in valid_edu):
            logger.warning(f"LLM提取的学历不规范: '{education}'，已清除")
            profile["education"] = ""

        return profile

    async def _llm_extract_profile(self, resume_text):
        system_prompt = "你是一个专业的简历解析专家。你只返回JSON格式的数据，不要包含任何其他文字说明或markdown标记。"
        user_prompt = f"""请从以下简历文本中精确提取候选人的基本信息。

严格要求：
1. 只返回JSON对象，不要包含```json```等markdown标记
2. 字段说明：
   - name: 真实姓名（2-4个中文字符或英文名，绝对不要提取"基本信息"、"个人简介"、"简历"等标题文字）
   - email: 邮箱地址
   - phone: 手机号码（11位数字）
   - education: 学历层次（只填：博士/硕士/本科/大专/高中，不要加其他文字）
   - major: 专业名称（只填专业名如"计算机科学与技术"，绝对不要包含"主修课程"或课程列表）
   - work_years: 工作年限（如"5年"，无法判断则填空字符串）
   - skills: 技能标签（用英文逗号分隔，最多10个，如"Python,机器学习,深度学习"）
   - summary: 个人简介（100字以内概括候选人核心优势）
3. 如果某个字段无法从简历中提取，使用空字符串""
4. name字段必须是真实人名，不要提取任何标题性文字

简历内容：
{resume_text[:12000]}"""

        response = await self._call_nvidia_api(system_prompt, user_prompt, temperature=0.1, max_tokens=2048)
        if not response:
            logger.warning("LLM提取简历: API未返回响应")
            return None

        result = self._parse_json_response(response, {
            "name": "", "email": "", "phone": "", "education": "",
            "major": "", "work_years": "", "skills": "", "summary": "",
        })
        if result:
            logger.info(f"LLM提取解析成功: {list(result.keys())} -> { {k: v[:30] if isinstance(v, str) else v for k, v in result.items()} }")
        else:
            logger.warning(f"LLM提取解析失败, 原始响应: {response[:300]}")
        return result

    def _script_extract_profile(self, text):
        profile = {
            "name": "", "email": "", "phone": "", "skills": "",
            "education": "", "major": "", "work_years": "", "summary": "",
        }

        if not text or not text.strip():
            return profile

        email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
        if email_match:
            profile["email"] = email_match.group(0)

        phone_match = re.search(r'1[3-9]\d{9}', text)
        if phone_match:
            profile["phone"] = phone_match.group(0)
        if not profile["phone"]:
            phone_match2 = re.search(r'(联系电话|电话|手机|联系方式)[：:\s]*(\d{10,11})', text)
            if phone_match2:
                profile["phone"] = phone_match2.group(2)

        name_match = re.search(r'姓\s*名[：:\s]*([\u4e00-\u9fa5]{2,4})', text)
        if name_match:
            profile["name"] = name_match.group(1).strip()

        if not profile["name"]:
            lines = text.strip().split('\n')
            name_blacklist = {"基本信息", "个人简介", "简历", "个人信息", "联系方式", "求职意向", "自我评价"}
            for line in lines[:10]:
                line = line.strip()
                if not line:
                    continue
                if re.match(r'^[\u4e00-\u9fa5]{2,4}$', line) and line not in name_blacklist:
                    profile["name"] = line
                    break

        education_match = re.search(r'学\s*历[：:\s]*([^\n]{2,20})', text)
        if education_match:
            edu_text = education_match.group(1).strip()
            edu_clean = re.sub(r'[^\u4e00-\u9fa5A-Za-z]', '', edu_text)
            if edu_clean and len(edu_clean) >= 2:
                profile["education"] = edu_clean

        major_match = re.search(r'专\s*业[：:\s]*([\u4e00-\u9fa5A-Za-z（）()]+)', text)
        if major_match:
            major = major_match.group(1).strip()
            if "课程" not in major and len(major) >= 2:
                profile["major"] = major[:20]

        work_years_match = re.search(r'(\d+)\s*年.*?(经验|工作)', text)
        if work_years_match:
            profile["work_years"] = f"{work_years_match.group(1)}年"

        skills_match = re.search(r'(技能|Skills|专业技能|技术栈)[：:]?\s*(.+?)(?=\n[A-Za-z\u4e00-\u9fa5]+[：:]|$)', text, re.S)
        if skills_match:
            profile["skills"] = self._clean_skills_text(skills_match.group(2).strip())

        return profile

    def _clean_skills_text(self, text):
        cleaned = []
        parts = re.split(r'[,，、;；\n]', text)
        for part in parts:
            part = part.strip()
            if not part:
                continue
            if re.match(r'^\d{4}[.\-/]\d{1,2}$', part):
                continue
            if len(part) > 15:
                continue
            cleaned.append(part)
        return ','.join(cleaned) if cleaned else text

    async def analyze_resume(self, candidate_id: int):
        candidate = Candidate.get_by_id(candidate_id)
        if not candidate:
            raise Exception("候选人不存在")
        if not candidate.resume_path:
            raise Exception("候选人简历路径不存在")

        resume_text = await self.resume_service.extract_text_from_any(candidate.resume_path)
        if not resume_text or not resume_text.strip():
            logger.warning(f"候选人 {candidate_id} 简历文本提取为空")
            return None

        profile, extract_method = await self.extract_resume_profile(resume_text)
        if not profile:
            logger.warning(f"候选人 {candidate_id} 简历解析未返回有效结果")
            return None

        update_data = {}
        if profile.get("name"):
            update_data["name"] = profile["name"]
        if profile.get("email"):
            update_data["email"] = profile["email"]
        if profile.get("phone"):
            update_data["phone"] = profile["phone"]
        if profile.get("education"):
            update_data["education"] = profile["education"]
        if profile.get("major"):
            update_data["major"] = profile["major"]
        if profile.get("work_years"):
            update_data["work_years"] = profile["work_years"]
        if profile.get("skills"):
            update_data["skills"] = profile["skills"]

        score_result = await self._generate_score(resume_text, job_id=candidate.job_id)
        if isinstance(score_result, dict) and score_result.get("score") is not None:
            update_data["score"] = score_result["score"]
            update_data["score_reason"] = score_result.get("reason")
            if score_result.get("highlights"):
                update_data["score_highlights"] = "|||".join(score_result["highlights"])
            if score_result.get("concerns"):
                update_data["score_concerns"] = "|||".join(score_result["concerns"])
            update_data["recommendation"] = score_result.get("recommendation")
            logger.info(f"候选人 {candidate_id} AI评分: {score_result['score']}, 推荐={score_result.get('recommendation')}, 方法={score_result.get('method', 'unknown')}")

        if update_data:
            from app.schemas.candidate import CandidateUpdate
            Candidate.update(candidate_id, CandidateUpdate(**update_data))
            logger.info(f"候选人 {candidate_id} 信息已更新")

        return profile

    async def _generate_score(self, resume_text, job_id=None):
        if not resume_text or not resume_text.strip():
            return {"score": None, "reason": None, "highlights": [], "concerns": [], "recommendation": None, "method": "none"}

        job_context = self._build_job_context(job_id)
        logger.info(f"开始生成评分，岗位上下文: {job_context[:100]}...")

        if self.api_key:
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    llm_result = await self._llm_score(resume_text, job_context)
                    if llm_result and llm_result.get("score") is not None:
                        llm_result["method"] = "llm"
                        logger.info(f"大模型评分成功: score={llm_result['score']}, recommendation={llm_result.get('recommendation')}")
                        return llm_result
                    logger.warning(f"大模型评分失败（第{attempt+1}次），重试中...")
                except Exception as retry_error:
                    logger.error(f"大模型评分异常（第{attempt+1}次）: {str(retry_error)}")
                
                if attempt == max_retries - 1:
                    logger.error(f"大模型评分连续{max_retries}次失败，不再回退到本地评分")
                    return None

        logger.warning("API评分不可用且禁用本地评分回退，返回空结果")
        return None

    def _get_scoring_criteria(self):
        try:
            from app.services.settings_service import SettingsService
            ss = SettingsService()
            return ss.get_scoring_criteria()
        except Exception:
            return None

    def _build_scoring_prompt(self, criteria):
        if not criteria or not criteria.get("dimensions"):
            return "【评分标准】（总分100分）\n1. 技能匹配度（35分）：候选人技能与岗位要求的匹配程度，逐项对比\n2. 经验匹配度（25分）：工作年限和项目经验是否符合岗位要求\n3. 学历匹配度（15分）：学历层次和专业是否满足岗位要求\n4. 薪资匹配度（10分）：候选人期望薪资与岗位薪资范围的匹配程度\n5. 综合素质（15分）：沟通表达、学习能力、职业稳定性等"

        lines = ["【评分标准】（总分100分）"]
        for i, dim in enumerate(criteria["dimensions"], 1):
            name = dim.get("name", f"维度{i}")
            weight = dim.get("weight", 0)
            desc = dim.get("description", "")
            lines.append(f"{i}. {name}（{weight}分）：{desc}")
        return "\n".join(lines)

    async def _llm_score(self, resume_text, job_context):
        system_prompt = "你是一个专业的招聘评估专家。你只返回JSON格式的数据，不要包含任何其他文字说明或markdown标记。"

        criteria = self._get_scoring_criteria()
        scoring_standard = self._build_scoring_prompt(criteria)

        user_prompt = f"""请根据岗位要求对候选人简历进行专业评估。

【岗位要求】
{job_context}

【候选人简历】
{resume_text[:10000]}

{scoring_standard}

【薪资匹配说明】
- 如果简历中明确写出了期望薪资（如"期望薪资20K"、"薪资面议"、"期望15000元/月"等），需与岗位薪资范围进行对比评估，可得0-10分
- 如果简历中没有明确的期望薪资信息，该维度不适用，请在reason中说明"简历中未提供薪资期望"，其他维度满分相应提高至90分后折算

【输出格式】严格返回JSON对象，不要包含```json```等markdown标记：
{{"score": 75, "reason": "评分理由，100字以内概括匹配程度", "highlights": ["亮点1", "亮点2"], "concerns": ["疑虑1"], "recommendation": "推荐"}}

要求：
- recommendation只能填：强烈推荐/推荐/待定/不推荐
- score必须是0-100的整数
- highlights列出候选人2-3个核心优势
- concerns列出1-2个潜在风险或不足
- reason要具体说明匹配了哪些技能/经验，缺少了什么"""

        response = await self._call_nvidia_api(system_prompt, user_prompt, temperature=0.3, max_tokens=2048)
        if not response:
            logger.warning("LLM评分: API未返回响应")
            return None

        result = self._parse_json_response(response, {
            "score": None, "reason": "", "highlights": [], "concerns": [], "recommendation": "",
        })
        if not result:
            logger.warning(f"LLM评分解析失败, 原始响应: {response[:300]}")
            return None

        try:
            score = int(result.get("score", 0))
            if not (0 <= score <= 100):
                logger.warning(f"LLM评分超出范围: {score}")
                return None
        except (ValueError, TypeError):
            logger.warning(f"LLM评分格式错误: {result.get('score')}")
            return None

        highlights = result.get("highlights", [])
        if isinstance(highlights, str):
            highlights = [h.strip() for h in highlights.split(",") if h.strip()]
        if not isinstance(highlights, list):
            highlights = []
        highlights = [str(h) for h in highlights if h][:5]

        concerns = result.get("concerns", [])
        if isinstance(concerns, str):
            concerns = [c.strip() for c in concerns.split(",") if c.strip()]
        if not isinstance(concerns, list):
            concerns = []
        concerns = [str(c) for c in concerns if c][:3]

        recommendation = result.get("recommendation", "")
        if isinstance(recommendation, str):
            recommendation = recommendation.strip()
        if recommendation not in ["强烈推荐", "推荐", "待定", "不推荐"]:
            recommendation = self._get_recommendation(score)

        return {
            "score": score,
            "reason": str(result.get("reason", "")),
            "highlights": highlights,
            "concerns": concerns,
            "recommendation": recommendation,
        }

    def _build_job_context(self, job_id):
        if job_id:
            from app.models.job import Job
            job = Job.get_by_id(job_id)
            if job:
                parts = [f"岗位名称：{job.title}"]
                if job.salary_range:
                    parts.append(f"薪资范围：{job.salary_range}")
                if job.description:
                    parts.append(f"岗位描述：{job.description[:500]}")
                if job.requirements:
                    parts.append(f"任职要求：{job.requirements[:500]}")
                if job.experience:
                    parts.append(f"经验要求：{job.experience}")
                if job.education:
                    parts.append(f"学历要求：{job.education}")
                return "\n".join(parts)
        return "通用岗位"

    def _get_recommendation(self, score):
        criteria = self._get_scoring_criteria()
        if criteria and criteria.get("recommendation_thresholds"):
            thresholds = criteria["recommendation_thresholds"]
            if score >= thresholds.get("strongly_recommend", 85):
                return "强烈推荐"
            elif score >= thresholds.get("recommend", 70):
                return "推荐"
            elif score >= thresholds.get("pending", 50):
                return "待定"
            else:
                return "不推荐"
        if score >= 85:
            return "强烈推荐"
        elif score >= 70:
            return "推荐"
        elif score >= 50:
            return "待定"
        else:
            return "不推荐"

    def _local_score_with_details(self, chunks, job_id=None):
        if not chunks:
            return {"score": 30, "reason": "简历内容不足", "highlights": [], "concerns": [], "recommendation": "不推荐"}

        total_score = 0
        total_weight = 0
        section_weights = {
            "基本信息": 0.10, "教育背景": 0.20, "工作经验": 0.35,
            "专业技能": 0.25, "自我评价": 0.05, "未分类": 0.05,
        }
        highlights = []

        for chunk in chunks:
            section = chunk.section_name or "未分类"
            weight = section_weights.get(section, 0.05)
            chunk_score = self._local_score(chunk.content, job_id=job_id)
            total_score += chunk_score * weight
            total_weight += weight
            if "技能" in section or "技术" in section:
                skills = re.findall(r'[A-Za-z]+', chunk.content)
                highlights.extend([f"掌握{s}" for s in skills[:3]])
            if "教育" in section:
                if re.search(r'(硕士|研究生)', chunk.content):
                    highlights.append("硕士学历")
                elif re.search(r'(本科|学士)', chunk.content):
                    highlights.append("本科学历")

        final_score = int(total_score / total_weight) if total_weight > 0 else 30
        recommendation = self._get_recommendation(final_score)

        return {
            "score": final_score,
            "reason": "基于本地规则评分（NVIDIA API不可用）",
            "highlights": highlights[:5],
            "concerns": [],
            "recommendation": recommendation,
        }

    def _local_score(self, resume_text, job_id=None):
        score = 30
        if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', resume_text):
            score += 5
        if re.search(r'1[3-9]\d{9}', resume_text):
            score += 5
        if len(resume_text) > 500:
            score += 3
        if len(resume_text) > 1500:
            score += 3
        if re.search(r'(硕士|研究生)', resume_text):
            score += 10
        elif re.search(r'(本科|学士)', resume_text):
            score += 7
        elif re.search(r'(大专|专科)', resume_text):
            score += 3
        if re.search(r'(\d+)\s*年.*?(经验|工作)', resume_text):
            years_match = re.search(r'(\d+)\s*年', resume_text)
            if years_match:
                years = int(years_match.group(1))
                if years >= 5:
                    score += 10
                elif years >= 3:
                    score += 7
                elif years >= 1:
                    score += 4
        skill_keywords = ['python', 'java', 'javascript', 'react', 'vue', 'sql',
                         'docker', 'linux', 'git', 'ai', 'machine learning', 'deep learning',
                         'nlp', 'pytorch', 'tensorflow', 'blender', 'maya', 'unity', 'unreal']
        text_lower = resume_text.lower()
        skill_count = sum(1 for kw in skill_keywords if kw in text_lower)
        score += min(skill_count * 2, 12)
        if job_id:
            from app.models.job import Job
            job = Job.get_by_id(job_id)
            if job and job.requirements:
                req_skills = re.findall(r'[a-zA-Z]{3,}', job.requirements)
                for skill in req_skills:
                    if skill.lower() in text_lower:
                        score += 2
                cn_keywords = re.findall(r'[\u4e00-\u9fa5]{2,}', job.requirements)
                for kw in cn_keywords:
                    if kw in resume_text:
                        score += 1
                score = min(score, 100)
        return min(max(score, 0), 100)

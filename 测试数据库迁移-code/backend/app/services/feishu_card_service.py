import httpx
import json
import time
import logging
import os
from typing import Optional, Dict, Any
from app.database import supabase

logger = logging.getLogger(__name__)


class FeishuCardService:
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID", "")
        self.app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.system_url = os.getenv("SYSTEM_URL", "http://localhost:3000")
        self._access_token = None
        self._token_expires_at = 0

    async def get_access_token(self) -> str:
        if self._access_token and time.time() < self._token_expires_at - 60:
            logger.info("[飞书Token] 使用缓存的tenant_access_token")
            return self._access_token

        if not self.app_id or not self.app_secret:
            logger.warning("[飞书Token] 飞书应用配置未设置，无法获取tenant_access_token")
            logger.warning(f"[飞书Token] APP_ID配置状态: {'已配置' if self.app_id else '未配置'}, APP_SECRET配置状态: {'已配置' if self.app_secret else '未配置'}")
            return ""

        try:
            logger.info(f"[飞书Token] 正在获取tenant_access_token, APP_ID: {self.app_id[:8]}...")
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                    json={"app_id": self.app_id, "app_secret": self.app_secret},
                    timeout=10
                )
                data = response.json()
                if data.get("code") == 0:
                    self._access_token = data["tenant_access_token"]
                    self._token_expires_at = time.time() + data.get("expire", 7200)
                    logger.info("[飞书Token] 成功获取飞书tenant_access_token")
                    return self._access_token
                else:
                    logger.error(f"[飞书Token] 获取飞书tenant_access_token失败: code={data.get('code')}, msg={data.get('msg')}")
                    logger.error(f"[飞书Token] 请检查: 1. APP_ID是否正确 2. APP_SECRET是否正确 3. 应用是否已启用")
                    return ""
        except Exception as e:
            logger.error(f"[飞书Token] 获取飞书tenant_access_token异常: {e}")
            return ""

    async def send_card_to_user(self, user_id: str, card_content: dict, id_type: str = "open_id") -> Optional[str]:
        if not user_id:
            logger.warning("[飞书发送] 用户ID为空，无法发送飞书卡片")
            return None

        logger.info(f"[飞书发送] 准备发送卡片到用户: {user_id}, ID类型: {id_type}")

        token = await self.get_access_token()
        if not token:
            logger.error("[飞书发送] 获取token失败，无法发送卡片")
            return None

        payload = {
            "receive_id": user_id,
            "msg_type": "interactive",
            "content": json.dumps(card_content, ensure_ascii=False)
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type={id_type}",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10
                )
                data = response.json()
                if data.get("code") == 0:
                    message_id = data.get("data", {}).get("message_id")
                    logger.info(f"[飞书发送] 卡片发送成功，message_id={message_id}")
                    return message_id
                else:
                    logger.error(f"[飞书发送] 卡片发送失败: code={data.get('code')}, msg={data.get('msg')}")
                    logger.error(f"[飞书发送] 可能原因: 1. 用户ID不正确 2. 用户不在应用可见范围内 3. 应用没有发送消息权限")
                    return None
        except Exception as e:
            logger.error(f"[飞书发送] 卡片发送异常: {e}")
            return None

    async def send_card_to_group(self, chat_id: str, card_content: dict) -> Optional[str]:
        if not chat_id:
            logger.warning("群聊ID为空，无法发送飞书卡片")
            return None

        token = await self.get_access_token()
        if not token:
            return None

        payload = {
            "receive_id": chat_id,
            "msg_type": "interactive",
            "content": json.dumps(card_content, ensure_ascii=False)
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id",
                    json=payload,
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10
                )
                data = response.json()
                if data.get("code") == 0:
                    message_id = data.get("data", {}).get("message_id")
                    logger.info(f"飞书群卡片发送成功，message_id={message_id}")
                    return message_id
                else:
                    logger.error(f"飞书群卡片发送失败: {data}")
                    return None
        except Exception as e:
            logger.error(f"飞书群卡片发送异常: {e}")
            return None

    async def update_card(self, message_id: str, card_content: dict) -> bool:
        if not message_id:
            return False

        token = await self.get_access_token()
        if not token:
            return False

        try:
            async with httpx.AsyncClient() as client:
                response = await client.put(
                    f"https://open.feishu.cn/open-apis/im/v1/messages/{message_id}",
                    json={"msg_type": "interactive", "content": json.dumps(card_content, ensure_ascii=False)},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10
                )
                data = response.json()
                if data.get("code") == 0:
                    logger.info(f"飞书卡片更新成功，message_id={message_id}")
                    return True
                else:
                    logger.error(f"飞书卡片更新失败: {data}")
                    return False
        except Exception as e:
            logger.error(f"飞书卡片更新异常: {e}")
            return False

    def get_feishu_open_id_by_name(self, name: str) -> Optional[str]:
        try:
            response = supabase.table("user_roles").select("feishu_open_id").eq("display_name", name).execute()
            if response.data and response.data[0].get("feishu_open_id"):
                return response.data[0]["feishu_open_id"]
            return None
        except Exception as e:
            logger.warning(f"获取飞书open_id失败: {e}")
            return None

    def get_feishu_open_id_by_role(self, role: str) -> Optional[str]:
        try:
            response = supabase.table("user_roles").select("feishu_open_id").eq("role", role).limit(1).execute()
            if response.data and response.data[0].get("feishu_open_id"):
                return response.data[0]["feishu_open_id"]
            return None
        except Exception as e:
            logger.warning(f"获取飞书open_id失败: {e}")
            return None

    async def search_feishu_user_by_name(self, name: str) -> Optional[str]:
        local_id = self.get_feishu_open_id_by_name(name)
        if local_id:
            return local_id

        token = await self.get_access_token()
        if not token:
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://open.feishu.cn/open-apis/contact/v3/users/find_by_department",
                    params={"department_id": 0, "user_id_type": "open_id", "page_size": 50},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10
                )
                data = response.json()
                logger.info(f"飞书用户列表API响应: {json.dumps(data, ensure_ascii=False)[:500]}")

                if data.get("code") == 0:
                    users = data.get("data", {}).get("items", [])
                    logger.info(f"获取到 {len(users)} 个用户")

                    for user in users:
                        user_name = user.get("name", "")
                        user_id = user.get("open_id", "")
                        logger.info(f"检查用户: {user_name} (open_id: {user_id})")

                        if user_name == name:
                            logger.info(f"找到匹配用户: {name} -> {user_id}")
                            if user_id:
                                await self.cache_feishu_user_id(name, user_id)
                                return user_id
                else:
                    logger.warning(f"飞书API错误: code={data.get('code')}, msg={data.get('msg')}")
        except Exception as e:
            logger.error(f"飞书搜索用户异常: {e}")

        return None

    async def cache_feishu_user_id(self, name: str, user_id: str):
        try:
            response = supabase.table("user_roles").select("id").eq("display_name", name).execute()
            if response.data:
                supabase.table("user_roles").update({"feishu_open_id": user_id}).eq("display_name", name).execute()
            else:
                supabase.table("user_roles").insert({
                    "display_name": name,
                    "feishu_open_id": user_id,
                    "role": "hr"
                }).execute()
        except Exception as e:
            logger.warning(f"缓存飞书用户ID失败: {e}")

    def build_interview_scheduled_card(self, candidate, job, interviewer_name: str, interview_date: str, interview_type: str) -> dict:
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "📅 面试安排通知"},
                "template": "blue"
            },
            "elements": [
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
                ]},
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试时间**\n{interview_date or '待定'}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试类型**\n{interview_type or '未指定'}"}}
                ]},
                {"tag": "hr"},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**学历**: {candidate.education or '未知'} | **专业**: {candidate.major or '未知'} | **工作年限**: {candidate.work_years or '未知'}"}},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**AI评分**: {candidate.score or '待评分'}分 | **推荐意见**: {candidate.recommendation or '待定'}"}},
                {"tag": "action", "elements": [
                    {"tag": "button", "text": {"tag": "plain_text", "content": "查看候选人详情"}, "type": "primary", "url": f"{self.system_url}/candidates/{candidate.id}"}
                ]}
            ]
        }

    async def send_interview_scheduled_notification(self, candidate, job, interviewer_name: str, interview_date: str, interview_type: str):
        logger.info(f"[飞书通知] 开始发送面试安排通知 - 面试官: {interviewer_name}, 候选人: {candidate.name}")
        card = self.build_interview_scheduled_card(candidate, job, interviewer_name, interview_date, interview_type)

        interviewer_id = await self.search_feishu_user_by_name(interviewer_name)
        logger.info(f"[飞书通知] 查找到的面试官飞书ID: {interviewer_id}")

        if interviewer_id:
            result = await self.send_card_to_user(interviewer_id, card, "open_id")
            logger.info(f"[飞书通知] 发送结果: {'成功' if result else '失败'}")
            return result
        else:
            logger.warning(f"[飞书通知] 无法找到面试官 {interviewer_name} 的飞书用户ID")
            logger.warning(f"[飞书通知] 请检查: 1. user_roles表中是否配置了feishu_open_id 2. 飞书应用是否有通讯录权限 3. 用户是否在应用可见范围内")
            return None

    def build_candidate_refresh_card(self, candidate, job) -> dict:
        highlights_text = ""
        if hasattr(candidate, 'score_highlights') and candidate.score_highlights:
            highlights = candidate.score_highlights.split("|||") if "|||" in candidate.score_highlights else [candidate.score_highlights]
            highlights_text = " | ".join(highlights[:3])

        card = {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {"tag": "plain_text", "content": "🤖 候选人AI分析完成"},
                "template": "blue"
            },
            "elements": [
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
                ]},
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**AI评分**\n{candidate.score or '待评分'}分"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**推荐意见**\n{candidate.recommendation or '待定'}"}}
                ]},
                {"tag": "hr"},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**学历**: {candidate.education or '未知'} | **专业**: {candidate.major or '未知'} | **工作年限**: {candidate.work_years or '未知'}"}},
            ]
        }

        if highlights_text:
            card["elements"].append({"tag": "note", "elements": [{"tag": "plain_text", "content": f"亮点: {highlights_text}"}]})

        card["elements"].append({"tag": "action", "elements": [{"tag": "button", "text": {"tag": "plain_text", "content": "查看详情"}, "type": "primary", "url": f"{self.system_url}/candidates/{candidate.id}"}]})

        # ========== [START] AI卡片增强 - 筛选功能 2026-05-07 ==========
        # 功能: 在AI分析完成卡片中添加筛选下拉和简历查看按钮
        # 回滚: 删除此标记块内的代码即可恢复原状
        import json as _json
        card["elements"].append({"tag": "hr"})
        card["elements"].append({
            "tag": "form",
            "name": "candidate_screening_form",
            "elements": [
                {
                    "tag": "select_static",
                    "name": "screening_decision",
                    "placeholder": {"tag": "plain_text", "content": "请选择筛选结果"},
                    "options": [
                        {"text": {"tag": "plain_text", "content": "✅ 通过初筛"}, "value": "approve"},
                        {"text": {"tag": "plain_text", "content": "❌ 待淘汰"}, "value": "reject"}
                    ]
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "提交筛选结果"},
                    "type": "primary",
                    "form_action_type": "submit",
                    "value": _json.dumps({
                        "action": "candidate_screening",
                        "candidate_id": candidate.id
                    })
                }
            ]
        })
        # ========== [END] AI卡片增强 - 筛选功能 ==========

        return card

    def build_hr_approval_card(self, interview, candidate, job) -> dict:
        elements = [
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
            ]},
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试官**\n{interview.interviewer or '未分配'}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试结果**\n{interview.result or '待定'}"}}
            ]},
            {"tag": "hr"}
        ]

        if interview.feedback:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**面试评价**\n{interview.feedback}"}})
            elements.append({"tag": "hr"})

        elements.append({
            "tag": "form",
            "name": "hr_approval_form",
            "elements": [
                {
                    "tag": "input",
                    "name": "hr_comment",
                    "placeholder": {"tag": "plain_text", "content": "请填写您的审批意见（必填）"},
                    "required": True,
                    "input_type": "multiline_text",
                    "rows": 3,
                    "auto_resize": True,
                    "max_rows": 10,
                    "max_length": 500
                },
                {
                    "tag": "select_static",
                    "name": "approval_decision",
                    "placeholder": {"tag": "plain_text", "content": "请选择审批结果"},
                    "options": [
                        {"text": {"tag": "plain_text", "content": "✅ 审批通过"}, "value": "approve"},
                        {"text": {"tag": "plain_text", "content": "❌ 审批驳回"}, "value": "reject"}
                    ]
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "提交审批"},
                    "type": "primary",
                    "form_action_type": "submit",
                    "name": "submit_button",
                    "behaviors": [{
                        "type": "callback",
                        "value": {"action": "hr_approve", "interview_id": str(interview.id)}
                    }]
                }
            ]
        })

        card = {
            "schema": "2.0",
            "header": {
                "title": {"tag": "plain_text", "content": "🔔 面试审批待HR确认"},
                "template": "orange"
            },
            "body": {
                "elements": elements
            }
        }

        return card

    def build_interviewer_approval_card(self, interview, candidate, job, hr_approver: str, hr_comment: str) -> dict:
        elements = [
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
            ]},
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试结果**\n{interview.result or '待定'}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**HR审批**\n{hr_approver or '未知'} 已通过"}}
            ]},
            {"tag": "hr"}
        ]

        if interview.feedback:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**面试评价**\n{interview.feedback}"}})

        if hr_comment:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**HR审批意见**\n{hr_comment}"}})

        elements.append({"tag": "hr"})
        elements.append({
            "tag": "form",
            "name": "interviewer_approval_form",
            "elements": [
                {
                    "tag": "input",
                    "name": "interviewer_comment",
                    "placeholder": {"tag": "plain_text", "content": "请填写您的审批意见（必填）"},
                    "required": True,
                    "input_type": "multiline_text",
                    "rows": 3,
                    "auto_resize": True,
                    "max_rows": 10,
                    "max_length": 500
                },
                {
                    "tag": "select_static",
                    "name": "approval_decision",
                    "placeholder": {"tag": "plain_text", "content": "请选择审批结果"},
                    "options": [
                        {"text": {"tag": "plain_text", "content": "✅ 审批通过"}, "value": "approve"},
                        {"text": {"tag": "plain_text", "content": "❌ 审批驳回"}, "value": "reject"}
                    ]
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "提交审批"},
                    "type": "primary",
                    "form_action_type": "submit",
                    "name": "submit_button",
                    "behaviors": [{
                        "type": "callback",
                        "value": {"action": "interviewer_approve", "interview_id": str(interview.id)}
                    }]
                }
            ]
        })

        card = {
            "schema": "2.0",
            "header": {
                "title": {"tag": "plain_text", "content": "🔔 面试审批待面试官确认"},
                "template": "blue"
            },
            "body": {
                "elements": elements
            }
        }

        return card

    def build_boss_approval_card(self, interview, candidate, job, hr_approver: str, hr_comment: str, interviewer_approver: str, interviewer_comment: str) -> dict:
        elements = [
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
            ]},
            {"tag": "div", "fields": [
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试官**\n{interview.interviewer or '未分配'}"}},
                {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试结果**\n{interview.result or '待定'}"}}
            ]},
            {"tag": "hr"}
        ]

        if interview.feedback:
            elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**面试评价**\n{interview.feedback}"}})
            elements.append({"tag": "hr"})

        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**HR审批**: {hr_approver or '未知'} 已通过" + (f"\n> {hr_comment}" if hr_comment else "")}})
        elements.append({"tag": "div", "text": {"tag": "lark_md", "content": f"**面试官审批**: {interviewer_approver or '未知'} 已通过" + (f"\n> {interviewer_comment}" if interviewer_comment else "")}})
        elements.append({"tag": "hr"})

        elements.append({
            "tag": "form",
            "name": "boss_approval_form",
            "elements": [
                {
                    "tag": "input",
                    "name": "boss_comment",
                    "placeholder": {"tag": "plain_text", "content": "请填写您的审批意见（必填）"},
                    "required": True,
                    "input_type": "multiline_text",
                    "rows": 3,
                    "auto_resize": True,
                    "max_rows": 10,
                    "max_length": 500
                },
                {
                    "tag": "select_static",
                    "name": "approval_decision",
                    "placeholder": {"tag": "plain_text", "content": "请选择审批结果"},
                    "options": [
                        {"text": {"tag": "plain_text", "content": "✅ 审批通过"}, "value": "approve"},
                        {"text": {"tag": "plain_text", "content": "❌ 审批驳回"}, "value": "reject"}
                    ]
                },
                {
                    "tag": "button",
                    "text": {"tag": "plain_text", "content": "提交审批"},
                    "type": "primary",
                    "form_action_type": "submit",
                    "name": "submit_button",
                    "behaviors": [{
                        "type": "callback",
                        "value": {"action": "boss_approve", "interview_id": str(interview.id)}
                    }]
                }
            ]
        })

        card = {
            "schema": "2.0",
            "header": {
                "title": {"tag": "plain_text", "content": "🔔 面试审批待老板确认"},
                "template": "red"
            },
            "body": {
                "elements": elements
            }
        }

        return card

    def build_approval_result_card(self, candidate_name: str, job_title: str, level: str, action: str, approver: str, comment: str = None) -> dict:
        action_text = "✅ 通过" if action == "approve" else "❌ 驳回"
        template = "green" if action == "approve" else "red"

        card = {
            "config": {
                "wide_screen_mode": True
            },
            "header": {
                "title": {"tag": "plain_text", "content": "📋 审批结果通知"},
                "template": template
            },
            "elements": [
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate_name}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job_title or '未分配'}"}}
                ]},
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**审批级别**\n{level}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**审批结果**\n{action_text}"}}
                ]},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**审批人**: {approver}"}},
            ]
        }

        if comment:
            card["elements"].append({"tag": "note", "elements": [{"tag": "plain_text", "content": f"审批意见: {comment}"}]})

        return card

    def build_card_processed_card(self, action_text: str) -> dict:
        return {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "✅ 已处理"},
                "template": "green"
            },
            "elements": [
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**该审批已处理**\n操作: {action_text}\n\n请勿重复操作"}}
            ]
        }

    def build_card_rejected_card(self, comment: str = None) -> dict:
        card = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "❌ 已驳回"},
                "template": "red"
            },
            "elements": [
                {"tag": "div", "text": {"tag": "lark_md", "content": "**该审批已被驳回**"}}
            ]
        }
        if comment:
            card["elements"].append({"tag": "note", "elements": [{"tag": "plain_text", "content": f"驳回意见: {comment}"}]})
        return card

    async def send_candidate_refresh_notification(self, candidate, job, hr_user_id: str = None, boss_user_id: str = None):
        card = self.build_candidate_refresh_card(candidate, job)

        targets = []
        if hr_user_id:
            targets.append(("open_id", hr_user_id))
            logger.info(f"[飞书通知] 使用传入的HR user_id: {hr_user_id}")
        else:
            hr_id = self.get_feishu_open_id_by_role("hr")
            if hr_id:
                targets.append(("open_id", hr_id))
                logger.info(f"[飞书通知] 从数据库获取HR open_id: {hr_id}")
            else:
                logger.warning("[飞书通知] 未找到HR的feishu_open_id，请在user_roles表中配置")

        if boss_user_id:
            targets.append(("open_id", boss_user_id))
            logger.info(f"[飞书通知] 使用传入的Boss user_id: {boss_user_id}")
        else:
            boss_id = self.get_feishu_open_id_by_role("boss")
            if boss_id:
                targets.append(("open_id", boss_id))
                logger.info(f"[飞书通知] 从数据库获取Boss open_id: {boss_id}")
            else:
                logger.warning("[飞书通知] 未找到Boss的feishu_open_id，请在user_roles表中配置")

        logger.info(f"[飞书通知] 发送目标数量: {len(targets)}")
        
        for id_type, user_id in targets:
            await self.send_card_to_user(user_id, card, id_type)

    async def send_hr_approval_notification(self, interview, candidate, job, hr_user_id: str = None):
        card = self.build_hr_approval_card(interview, candidate, job)

        if hr_user_id:
            message_id = await self.send_card_to_user(hr_user_id, card, "open_id")
        else:
            hr_name = interview.hr_name
            if hr_name:
                hr_id = await self.search_feishu_user_by_name(hr_name)
            else:
                hr_id = self.get_feishu_open_id_by_role("hr")

            if hr_id:
                message_id = await self.send_card_to_user(hr_id, card, "open_id")
            else:
                logger.warning(f"无法找到HR的飞书用户ID，面试ID={interview.id}")
                message_id = None

        if message_id:
            try:
                supabase.table("interviews").update({"hr_card_message_id": message_id}).eq("id", interview.id).execute()
            except Exception as e:
                logger.warning(f"更新面试卡片消息ID失败: {e}")

    async def send_interviewer_approval_notification(self, interview, candidate, job, hr_approver: str, hr_comment: str, interviewer_user_id: str = None):
        card = self.build_interviewer_approval_card(interview, candidate, job, hr_approver, hr_comment)

        if interviewer_user_id:
            message_id = await self.send_card_to_user(interviewer_user_id, card, "open_id")
        else:
            interviewer_name = interview.interviewer
            if interviewer_name:
                interviewer_id = await self.search_feishu_user_by_name(interviewer_name)
            else:
                interviewer_id = self.get_feishu_open_id_by_role("director")

            if interviewer_id:
                message_id = await self.send_card_to_user(interviewer_id, card, "open_id")
            else:
                logger.warning(f"无法找到面试官的飞书用户ID，面试ID={interview.id}")
                message_id = None

        if message_id:
            try:
                supabase.table("interviews").update({"interviewer_card_message_id": message_id}).eq("id", interview.id).execute()
            except Exception as e:
                logger.warning(f"更新面试卡片消息ID失败: {e}")

    async def send_boss_approval_notification(self, interview, candidate, job, hr_approver: str, hr_comment: str, interviewer_approver: str, interviewer_comment: str, boss_user_id: str = None):
        card = self.build_boss_approval_card(interview, candidate, job, hr_approver, hr_comment, interviewer_approver, interviewer_comment)

        if boss_user_id:
            message_id = await self.send_card_to_user(boss_user_id, card, "open_id")
        else:
            boss_id = os.getenv("BOSS_FEISHU_USER_ID", "")
            if not boss_id:
                boss_id = self.get_feishu_open_id_by_role("boss")

            if boss_id:
                message_id = await self.send_card_to_user(boss_id, card, "open_id")
            else:
                logger.warning(f"无法找到老板的飞书用户ID，面试ID={interview.id}")
                message_id = None

        if message_id:
            try:
                supabase.table("interviews").update({"boss_card_message_id": message_id}).eq("id", interview.id).execute()
            except Exception as e:
                logger.warning(f"更新面试卡片消息ID失败: {e}")

    async def send_interview_reminder_notification(self, interview, candidate, job, reminder_date: str = None):
        card = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": "⏰ 面试提醒"},
                "template": "orange"
            },
            "elements": [
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**候选人**\n{candidate.name if candidate else '未知'}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**应聘岗位**\n{job.title if job else '未分配'}"}}
                ]},
                {"tag": "div", "fields": [
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**面试官**\n{interview.interviewer if interview else '未分配'}"}},
                    {"is_short": True, "text": {"tag": "lark_md", "content": f"**HR**\n{interview.hr_name if interview else '未知'}"}}
                ]},
                {"tag": "hr"},
                {"tag": "div", "text": {"tag": "lark_md", "content": f"**提醒时间**: {reminder_date or '未知'}\n\n请及时跟进面试安排！"}},
                {"tag": "action", "elements": [
                    {"tag": "button", "text": {"tag": "plain_text", "content": "查看详情"}, "type": "primary", "url": f"{self.system_url}/candidates/{candidate.id if candidate else ''}"}
                ]}
            ]
        }

        hr_name = interview.hr_name if interview else None
        if hr_name:
            hr_id = await self.search_feishu_user_by_name(hr_name)
        else:
            hr_id = self.get_feishu_open_id_by_role("hr")

        if hr_id:
            await self.send_card_to_user(hr_id, card, "open_id")
        else:
            logger.warning(f"无法找到HR的飞书用户ID，面试提醒发送失败")

    async def send_approval_result_notification(self, candidate_name: str, job_title: str, level: str, action: str, approver: str, comment: str = None, target_user_ids: list = None):
        card = self.build_approval_result_card(candidate_name, job_title, level, action, approver, comment)

        if target_user_ids:
            for user_id in target_user_ids:
                await self.send_card_to_user(user_id, card, "open_id")
        else:
            hr_id = self.get_feishu_open_id_by_role("hr")
            if hr_id:
                await self.send_card_to_user(hr_id, card, "open_id")
            interviewer_id = self.get_feishu_open_id_by_role("director")
            if interviewer_id:
                await self.send_card_to_user(interviewer_id, card, "open_id")

    async def update_card_to_processed(self, message_id: str, action_text: str):
        card = self.build_card_processed_card(action_text)
        await self.update_card(message_id, card)

    async def update_card_to_rejected(self, message_id: str, comment: str = None):
        card = self.build_card_rejected_card(comment)
        await self.update_card(message_id, card)


feishu_card_service = FeishuCardService()

import httpx
import asyncio
import logging
import os
import json
import time
from app.database import supabase

logger = logging.getLogger(__name__)


class WebhookService:
    def __init__(self):
        self.feishu_webhook = os.getenv("FEISHU_WEBHOOK", "")
        self.dingtalk_webhook = os.getenv("DINGTALK_WEBHOOK", "")
        self.boss_feishu_user_id = os.getenv("BOSS_FEISHU_USER_ID", "")
        self.feishu_chat_id = os.getenv("FEISHU_CHAT_ID", "")
        self.feishu_app_id = os.getenv("FEISHU_APP_ID", "")
        self.feishu_app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.max_retries = 3
        self.retry_delay = 2
        self._token_cache = {"token": None, "expire_time": 0}
        
        if not self.feishu_chat_id:
            logger.warning("FEISHU_CHAT_ID 未配置，飞书通知将不会发送")
        if not self.feishu_app_id or not self.feishu_app_secret:
            logger.warning("飞书应用凭证未配置，飞书通知将不会发送")

    # ========== 原 Webhook 模式（已禁用，可回退）==========
    # async def send_with_retry(self, webhook_url: str, payload: dict, platform_name: str) -> bool:
    #     if not webhook_url:
    #         return True
    #     for attempt in range(self.max_retries):
    #         try:
    #             async with httpx.AsyncClient() as client:
    #                 response = await client.post(webhook_url, json=payload, timeout=10)
    #                 if response.status_code == 200:
    #                     logger.info(f"{platform_name}通知发送成功")
    #                     return True
    #                 else:
    #                     logger.warning(f"{platform_name}通知发送失败（第{attempt + 1}次）: {response.status_code}")
    #         except Exception as e:
    #             logger.warning(f"{platform_name}通知发送异常（第{attempt + 1}次）: {e}")
    #         if attempt < self.max_retries - 1:
    #             await asyncio.sleep(self.retry_delay * (attempt + 1))
    #     logger.error(f"{platform_name}通知连续{self.max_retries}次失败，放弃发送")
    #     return False
    # 
    # async def send_feishu(self, content: str):
    #     if not self.feishu_webhook:
    #         return
    #     payload = {"msg_type": "text", "content": {"text": content}}
    #     await self.send_with_retry(self.feishu_webhook, payload, "飞书")
    # 
    # async def send_feishu_post(self, title: str, content_lines: list, mention_user_id: str = None):
    #     if not self.feishu_webhook:
    #         return
    #     content_parts = []
    #     for line in content_lines:
    #         if isinstance(line, str):
    #             content_parts.append([{"tag": "text", "text": line}])
    #         elif isinstance(line, list):
    #             content_parts.append(line)
    #     if mention_user_id:
    #         mention_line = [{"tag": "at", "user_id": mention_user_id}, {"tag": "text", "text": " 请审批以下候选人面试结果"}]
    #         content_parts.insert(0, mention_line)
    #     post_content = {"zh_cn": {"title": title, "content": content_parts}}
    #     payload = {"msg_type": "post", "content": {"post": post_content}}
    #     await self.send_with_retry(self.feishu_webhook, payload, "飞书富文本")
    # ========== 原 Webhook 模式结束 ==========

    # ========== 新应用机器人 API 模式 ==========
    async def _get_tenant_access_token(self) -> str:
        if self._token_cache["token"] and self._token_cache["expire_time"] > time.time() + 300:
            return self._token_cache["token"]

        if not self.feishu_app_id or not self.feishu_app_secret:
            logger.warning("飞书应用凭证未配置")
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
                    json={"app_id": self.feishu_app_id, "app_secret": self.feishu_app_secret},
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    if data.get("code") == 0:
                        token = data.get("tenant_access_token")
                        expire = data.get("expire", 7200)
                        self._token_cache["token"] = token
                        self._token_cache["expire_time"] = time.time() + expire
                        logger.info("飞书 tenant_access_token 获取成功")
                        return token
                    else:
                        logger.warning(f"获取飞书 token 失败: {data.get('msg')}")
                else:
                    logger.warning(f"获取飞书 token 请求失败: {response.status_code}")
        except Exception as e:
            logger.error(f"获取飞书 token 异常: {e}")
        return None

    async def send_feishu_message(self, content: str, msg_type: str = "text"):
        if not self.feishu_chat_id:
            logger.warning("FEISHU_CHAT_ID 未配置")
            return None

        token = await self._get_tenant_access_token()
        if not token:
            logger.warning("无法获取飞书 access_token")
            return None

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://open.feishu.cn/open-apis/im/v1/messages?receive_id_type=chat_id",
                    headers={"Authorization": f"Bearer {token}"},
                    json={
                        "receive_id": self.feishu_chat_id,
                        "msg_type": msg_type,
                        "content": content
                    },
                    timeout=10
                )
                if response.status_code == 200:
                    data = response.json()
                    if data.get("code") == 0:
                        logger.info("飞书消息发送成功")
                        return data
                    else:
                        logger.warning(f"飞书消息发送失败: {data.get('msg')}")
                else:
                    logger.warning(f"飞书消息请求失败: {response.status_code}")
        except Exception as e:
            logger.error(f"飞书消息发送异常: {e}")
        return None

    async def send_feishu_card_new(self, title: str, content_lines: list, mention_user_id: str = None):
        elements = []
        if mention_user_id:
            elements.append({
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"<at user_id='{mention_user_id}'></at> 请审批"}
            })
        for line in content_lines:
            elements.append({
                "tag": "div",
                "text": {"tag": "plain_text", "content": line}
            })

        card_content = {
            "config": {"wide_screen_mode": True},
            "header": {"title": {"tag": "plain_text", "content": title}},
            "elements": elements
        }

        return await self.send_feishu_message(json.dumps(card_content), "interactive")

    async def send_feishu_text(self, text: str):
        return await self.send_feishu_message(json.dumps({"text": text}), "text")
    # ========== 新应用机器人 API 模式结束 ==========

    async def send_dingtalk(self, content: str):
        if not self.dingtalk_webhook:
            return
        payload = {"msgtype": "text", "text": {"content": content}}
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(self.dingtalk_webhook, json=payload, timeout=10)
                if response.status_code == 200:
                    logger.info("钉钉通知发送成功")
        except Exception as e:
            logger.warning(f"钉钉通知发送异常: {e}")

    async def notify(self, message: str):
        await self.send_feishu_text(message)
        if self.dingtalk_webhook:
            await self.send_dingtalk(message)

    def get_feishu_user_id_by_name(self, name: str) -> str:
        try:
            response = supabase.table("user_roles").select("feishu_user_id").eq("display_name", name).execute()
            if response.data and response.data[0].get("feishu_user_id"):
                return response.data[0]["feishu_user_id"]
            return None
        except Exception as e:
            logger.warning(f"获取飞书用户ID失败: {e}")
            return None

    def get_feishu_user_id_by_role(self, role: str) -> str:
        try:
            response = supabase.table("user_roles").select("feishu_user_id").eq("role", role).execute()
            if response.data and response.data[0].get("feishu_user_id"):
                return response.data[0]["feishu_user_id"]
            return None
        except Exception as e:
            logger.warning(f"获取飞书用户ID失败: {e}")
            return None

    async def notify_new_candidate(self, name: str, job_title: str = None, score: int = None):
        score_text = f"AI评分：{score}分" if score else "AI评分：待分析"
        message = f"""📢 新候选人提醒
候选人：{name}
岗位：{job_title or '未分配'}
{score_text}
请及时查看处理"""
        await self.notify(message)

    async def notify_status_change(self, name: str, status: str, operator: str = None):
        operator_text = f"\n操作人：{operator}" if operator else ""
        message = f"""📋 候选人状态变更
候选人：{name}
新状态：{status}{operator_text}"""
        await self.notify(message)

    async def notify_interview_change(
        self,
        candidate_name: str,
        job_title: str,
        old_interviewer: str,
        new_interviewer: str,
        interview_date: str,
        interview_type: str,
        operator: str
    ):
        if old_interviewer:
            change_text = f"原面试官：{old_interviewer}\n新面试官：{new_interviewer}"
            title = "🔄 面试官变更通知"
        else:
            change_text = f"面试官：{new_interviewer}"
            title = "🔔 面试安排通知"

        message = f"""{title}
候选人：{candidate_name}
岗位：{job_title or '未分配'}
{change_text}
面试时间：{interview_date or '待定'}
面试形式：{interview_type or '待定'}
操作人：{operator}"""

        await self.notify(message)

    async def notify_ai_completed(
        self,
        candidate_name: str,
        job_title: str,
        score: int,
        recommendation: str,
        highlights: list = None
    ):
        highlights_text = ""
        if highlights:
            highlights_text = f"\n亮点：{', '.join(highlights[:3])}"

        message = f"""🤖 AI分析完成
候选人：{candidate_name}
岗位：{job_title or '未分配'}
AI评分：{score}分
推荐：{recommendation}{highlights_text}"""

        await self.notify(message)

    async def notify_hr_approval_required(
        self,
        candidate_name: str,
        job_title: str,
        interviewer: str,
        interview_result: str,
        feedback: str,
        hr_name: str = None
    ):
        content_lines = [
            f"候选人：{candidate_name}",
            f"应聘岗位：{job_title or '未分配'}",
            f"面试官：{interviewer or '未分配'}",
            f"面试结果：{interview_result}",
        ]
        if feedback:
            content_lines.append(f"面试评价：{feedback}")
        content_lines.append("请及时登录系统进行审批")

        mention_id = None
        if hr_name:
            mention_id = self.get_feishu_user_id_by_name(hr_name)

        await self.send_feishu_card_new(
            title="🔔 面试审批待HR确认",
            content_lines=content_lines,
            mention_user_id=mention_id
        )

        if self.dingtalk_webhook:
            message = f"""🔔 面试审批待HR确认
候选人：{candidate_name}
岗位：{job_title or '未分配'}
面试官：{interviewer or '未分配'}
面试结果：{interview_result}
{'面试评价：' + feedback if feedback else ''}
请及时登录系统进行审批"""
            await self.send_dingtalk(message)

    async def notify_interviewer_approval_required(
        self,
        candidate_name: str,
        job_title: str,
        interviewer: str,
        interview_result: str,
        feedback: str,
        hr_approver: str,
        hr_comment: str
    ):
        content_lines = [
            f"候选人：{candidate_name}",
            f"应聘岗位：{job_title or '未分配'}",
            f"面试结果：{interview_result}",
        ]
        if feedback:
            content_lines.append(f"面试评价：{feedback}")
        content_lines.append(f"HR审批：{hr_approver} 已通过" + (f"（{hr_comment}）" if hr_comment else ""))
        content_lines.append("请及时登录系统进行审批")

        mention_id = self.get_feishu_user_id_by_name(interviewer)
        await self.send_feishu_card_new(
            title="🔔 面试审批待面试官确认",
            content_lines=content_lines,
            mention_user_id=mention_id
        )

        if self.dingtalk_webhook:
            message = f"""🔔 面试审批待面试官确认
候选人：{candidate_name}
岗位：{job_title or '未分配'}
面试结果：{interview_result}
{'面试评价：' + feedback if feedback else ''}
HR审批：{hr_approver} 已通过
请及时登录系统进行审批"""
            await self.send_dingtalk(message)

    async def notify_boss_approval_required(
        self,
        candidate_name: str,
        job_title: str,
        interviewer: str,
        interview_result: str,
        feedback: str,
        hr_approver: str,
        hr_comment: str,
        interviewer_approver: str,
        interviewer_comment: str
    ):
        content_lines = [
            f"候选人：{candidate_name}",
            f"应聘岗位：{job_title or '未分配'}",
            f"面试官：{interviewer or '未分配'}",
            f"面试结果：{interview_result}",
        ]
        if feedback:
            content_lines.append(f"面试评价：{feedback}")
        content_lines.append(f"HR审批：{hr_approver} 已通过" + (f"（{hr_comment}）" if hr_comment else ""))
        content_lines.append(f"面试官审批：{interviewer_approver} 已通过" + (f"（{interviewer_comment}）" if interviewer_comment else ""))
        content_lines.append("请及时登录系统进行审批")

        mention_id = self.boss_feishu_user_id if self.boss_feishu_user_id else None
        await self.send_feishu_card_new(
            title="🔔 面试审批待老板确认",
            content_lines=content_lines,
            mention_user_id=mention_id
        )

        if self.dingtalk_webhook:
            message = f"""🔔 面试审批待老板确认
候选人：{candidate_name}
岗位：{job_title or '未分配'}
面试官：{interviewer or '未分配'}
面试结果：{interview_result}
{'面试评价：' + feedback if feedback else ''}
HR审批：{hr_approver} 已通过
面试官审批：{interviewer_approver} 已通过
请及时登录系统进行审批"""
            await self.send_dingtalk(message)

    async def notify_interview_reminder(self, candidate_name, job_title, interviewer, hr_name, reminder_date):
        message = f"⏰ 面试提醒\n\n候选人：{candidate_name}\n应聘岗位：{job_title or '未知'}\n面试官：{interviewer or '未分配'}\nHR：{hr_name or '未知'}\n提醒时间：{reminder_date}\n\n请及时跟进面试安排！"
        await self.notify(message)

    async def notify_interview_schedule_reminder(self, candidate_name, job_title, reminder_minutes):
        message = f"📅 面试安排提醒\n\n候选人：{candidate_name}\n应聘岗位：{job_title or '未知'}\n\n该候选人通过初筛已超过{reminder_minutes}分钟，请及时安排面试！"
        await self.notify(message)

    async def notify_approval_result(
        self,
        candidate_name: str,
        job_title: str,
        approval_level: str,
        action: str,
        approver: str,
        comment: str = None
    ):
        action_text = "通过" if action == "approve" else "驳回"
        comment_text = f"\n审批意见：{comment}" if comment else ""
        message = f"""📋 面试审批结果通知
候选人：{candidate_name}
岗位：{job_title or '未分配'}
审批级别：{approval_level}
审批结果：{action_text}
审批人：{approver}{comment_text}"""
        await self.notify(message)


webhook_service = WebhookService()

import lark_oapi as lark
from lark_oapi import ws
from lark_oapi.event.callback.model.p2_card_action_trigger import P2CardActionTriggerResponse
import logging
import os
import json
import threading
import asyncio
from typing import Optional

logger = logging.getLogger(__name__)


class FeishuWebSocketService:
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID", "")
        self.app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.client: Optional[ws.Client] = None
        self.running = False

    def _on_card_action(self, data) -> P2CardActionTriggerResponse:
        try:
            logger.info(f"[飞书长连接] ========== 收到卡片回调 ==========")

            event = data.event
            action = event.action
            operator = event.operator

            action_tag = action.tag
            option_value = getattr(action, 'option_value', '') or getattr(action, 'option', '')
            form_value = getattr(action, 'form_value', {}) or {}
            value = action.value

            logger.info(f"[飞书长连接] 操作者: {operator.user_id}, 动作类型: {action_tag}")
            logger.info(f"[飞书长连接] 表单值: {json.dumps(form_value, ensure_ascii=False)}")
            logger.info(f"[飞书长连接] 回传值: {value}")

            if isinstance(value, str):
                try:
                    value_dict = json.loads(value)
                except:
                    value_dict = {}
            else:
                value_dict = value if isinstance(value, dict) else {}

            action_type = value_dict.get("action", "")
            interview_id_str = value_dict.get("interview_id", "")

            if isinstance(form_value, dict) and form_value.get("approval_decision"):
                decision = form_value.get("approval_decision")
            elif action_tag == "select_static":
                decision = option_value
            else:
                decision = value_dict.get("decision", "")

            if action_type == "hr_approve":
                comment = form_value.get("hr_comment", "") or form_value.get("comment", "")
            elif action_type == "interviewer_approve":
                comment = form_value.get("interviewer_comment", "") or form_value.get("comment", "")
            elif action_type == "boss_approve":
                comment = form_value.get("boss_comment", "") or form_value.get("comment", "")
            else:
                comment = form_value.get("comment", "")

            logger.info(f"[飞书长连接] 解析结果: action_type={action_type}, interview_id={interview_id_str}, decision={decision}, comment={comment}")

            try:
                interview_id = int(interview_id_str)
            except (ValueError, TypeError):
                logger.error(f"[飞书长连接] 无效的面试ID: {interview_id_str}")
                return P2CardActionTriggerResponse({"toast": {"type": "error", "content": "无效的面试ID"}})

            if action_type not in ("hr_approve", "interviewer_approve", "boss_approve"):
                logger.error(f"[飞书长连接] 未知的审批类型: {action_type}")
                return P2CardActionTriggerResponse({"toast": {"type": "error", "content": "未知的审批类型"}})

            if decision not in ("approve", "reject"):
                logger.error(f"[飞书长连接] 无效的审批决定: {decision}")
                return P2CardActionTriggerResponse({"toast": {"type": "error", "content": "请选择审批结果"}})

            context = getattr(event, 'context', None)
            message_id = ""
            if context:
                message_id = getattr(context, 'open_message_id', '') or ''

            logger.info(f"[飞书长连接] 快速返回成功，后台处理审批")

            threading.Thread(
                target=self._process_approval_background,
                args=(action_type, interview_id, decision, comment, operator.user_id, message_id),
                daemon=True
            ).start()

            return P2CardActionTriggerResponse({
                "toast": {
                    "type": "info",
                    "content": "审批处理中..."
                }
            })

        except Exception as e:
            logger.error(f"[飞书长连接] 处理卡片回调失败: {e}", exc_info=True)
            return P2CardActionTriggerResponse({
                "toast": {
                    "type": "error",
                    "content": f"处理失败: {str(e)}"
                }
            })

    def _process_approval_background(self, action_type: str, interview_id: int, decision: str,
                                     comment: str, operator_id: str, message_id: str):
        try:
            import httpx
            backend_url = os.getenv("SYSTEM_URL", "http://localhost:8000")

            callback_data = {
                "schema": "2.0",
                "header": {"event_id": "ws_callback", "event_type": "card.action.trigger"},
                "event": {
                    "action": {
                        "value": {"action": action_type, "interview_id": str(interview_id)},
                        "tag": "button",
                        "form_value": {
                            "approval_decision": decision,
                            "comment": comment
                        }
                    },
                    "operator": {"user_id": operator_id},
                    "context": {"open_message_id": message_id}
                }
            }

            with httpx.Client() as client:
                response = client.post(
                    f"{backend_url}/api/feishu/event/callback",
                    json=callback_data,
                    timeout=30
                )
                logger.info(f"[飞书长连接] [后台] 审批处理结果: {response.status_code}")

        except Exception as e:
            logger.error(f"[飞书长连接] [后台] 审批处理失败: {e}", exc_info=True)

    def start(self):
        if not self.app_id or not self.app_secret:
            logger.warning("[飞书长连接] 应用凭证未配置，跳过长连接启动")
            return

        try:
            logger.info(f"[飞书长连接] 正在初始化长连接服务 (App ID: {self.app_id[:10]}...)")

            event_handler = lark.EventDispatcherHandler.builder("", "") \
                .register_p2_card_action_trigger(self._on_card_action) \
                .build()

            self.client = ws.Client(
                self.app_id,
                self.app_secret,
                event_handler=event_handler,
                log_level=lark.LogLevel.DEBUG
            )

            def run_client():
                try:
                    import lark_oapi.ws.client as ws_client_module
                    new_loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(new_loop)
                    ws_client_module.loop = new_loop
                    logger.info("[飞书长连接] 正在建立WebSocket连接...")
                    self.client.start()
                except Exception as e:
                    logger.error(f"[飞书长连接] WebSocket连接异常: {e}", exc_info=True)
                finally:
                    self.running = False
                    logger.info("[飞书长连接] WebSocket连接已断开")

            thread = threading.Thread(target=run_client, daemon=True, name="FeishuWebSocketThread")
            thread.start()

            import time
            time.sleep(3)

            if thread.is_alive():
                self.running = True
                logger.info("[飞书长连接] 服务已启动，可接收卡片交互回调")
            else:
                logger.error("[飞书长连接] 服务启动失败，请检查网络和配置")

        except Exception as e:
            logger.error(f"[飞书长连接] 启动服务失败: {e}", exc_info=True)
            self.running = False

    def stop(self):
        if self.client:
            try:
                self.client.stop()
                logger.info("[飞书长连接] WebSocket客户端已停止")
            except Exception as e:
                logger.error(f"[飞书长连接] 停止WebSocket客户端失败: {e}")

        self.running = False
        logger.info("[飞书长连接] 服务已停止")


feishu_ws_service = FeishuWebSocketService()

import os
import json
import logging
import lark_oapi as lark
from lark_oapi.api.im.v1 import *

logger = logging.getLogger(__name__)


class FeishuMessageService:
    def __init__(self):
        self.app_id = os.getenv("FEISHU_APP_ID", "")
        self.app_secret = os.getenv("FEISHU_APP_SECRET", "")
        self.client = None
        if self.app_id and self.app_secret:
            self.client = lark.Client.builder() \
                .app_id(self.app_id) \
                .app_secret(self.app_secret) \
                .build()

    def send_text_message(self, receive_id: str, text: str, receive_id_type: str = "chat_id"):
        if not self.client:
            logger.warning("飞书客户端未初始化")
            return None

        req = CreateMessageReq.builder() \
            .receive_id_type(receive_id_type) \
            .request_body(CreateMessageReqBody.builder()
                .receive_id(receive_id)
                .msg_type("text")
                .content(json.dumps({"text": text}))
                .build()) \
            .build()

        resp = self.client.im.v1.message.create(req)
        if resp.code == 0:
            logger.info(f"飞书消息发送成功: {receive_id}")
        else:
            logger.warning(f"飞书消息发送失败: {resp.msg}")
        return resp

    def send_card_message(self, receive_id: str, title: str, content_lines: list, mention_user_id: str = None, receive_id_type: str = "chat_id"):
        if not self.client:
            logger.warning("飞书客户端未初始化")
            return None

        elements = []
        if mention_user_id:
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "lark_md",
                    "content": f"<at user_id='{mention_user_id}'></at>"
                }
            })

        for line in content_lines:
            elements.append({
                "tag": "div",
                "text": {
                    "tag": "plain_text",
                    "content": line
                }
            })

        card_content = {
            "config": {"wide_screen_mode": True},
            "header": {
                "title": {"tag": "plain_text", "content": title}
            },
            "elements": elements
        }

        req = CreateMessageReq.builder() \
            .receive_id_type(receive_id_type) \
            .request_body(CreateMessageReqBody.builder()
                .receive_id(receive_id)
                .msg_type("interactive")
                .content(json.dumps(card_content))
                .build()) \
            .build()

        resp = self.client.im.v1.message.create(req)
        if resp.code == 0:
            logger.info(f"飞书卡片消息发送成功: {receive_id}")
        else:
            logger.warning(f"飞书卡片消息发送失败: {resp.msg}")
        return resp

    def send_post_message(self, receive_id: str, title: str, content_lines: list, receive_id_type: str = "chat_id"):
        if not self.client:
            logger.warning("飞书客户端未初始化")
            return None

        content = [[{"tag": "text", "text": line}] for line in content_lines]

        post_content = {
            "zh_cn": {
                "title": title,
                "content": content
            }
        }

        req = CreateMessageReq.builder() \
            .receive_id_type(receive_id_type) \
            .request_body(CreateMessageReqBody.builder()
                .receive_id(receive_id)
                .msg_type("post")
                .content(json.dumps(post_content))
                .build()) \
            .build()

        resp = self.client.im.v1.message.create(req)
        if resp.code == 0:
            logger.info(f"飞书富文本消息发送成功: {receive_id}")
        else:
            logger.warning(f"飞书富文本消息发送失败: {resp.msg}")
        return resp


feishu_msg_service = FeishuMessageService()

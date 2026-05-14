import json
import logging
from fastapi import WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)


class ConnectionManager:
    """WebSocket连接管理器"""

    def __init__(self):
        self.active_connections = {}  # client_id -> [websockets]
        self.subscriptions = {}       # event_type -> [client_ids]
        self.client_subscriptions = {} # client_id -> [event_types]

    async def connect(self, websocket: WebSocket, client_id: str):
        """建立WebSocket连接"""
        await websocket.accept()
        if client_id not in self.active_connections:
            self.active_connections[client_id] = []
        self.active_connections[client_id].append(websocket)
        self.client_subscriptions[client_id] = []
        logger.info(f"WebSocket客户端 {client_id} 已连接，当前连接数: {len(self.active_connections.get(client_id, []))}")

    def disconnect(self, websocket: WebSocket, client_id: str):
        """断开WebSocket连接"""
        if client_id in self.active_connections:
            if websocket in self.active_connections[client_id]:
                self.active_connections[client_id].remove(websocket)
            if not self.active_connections[client_id]:
                del self.active_connections[client_id]

        # 清理订阅
        if client_id in self.client_subscriptions:
            for event_type in self.client_subscriptions[client_id]:
                if event_type in self.subscriptions and client_id in self.subscriptions[event_type]:
                    self.subscriptions[event_type].remove(client_id)
            del self.client_subscriptions[client_id]

        logger.info(f"WebSocket客户端 {client_id} 已断开连接")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        """发送个人消息"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            logger.error(f"发送个人消息失败: {str(e)}")

    async def broadcast(self, event_type: str, data: dict = None):
        """广播事件给订阅者"""
        message = {
            "event": event_type,
            "data": data or {}
        }
        message_str = json.dumps(message)
        logger.info(f"广播事件: {event_type}, 订阅者: {self.subscriptions.get(event_type, [])}")

        disconnected = []

        if event_type in self.subscriptions:
            for client_id in self.subscriptions[event_type]:
                if client_id in self.active_connections:
                    for connection in self.active_connections[client_id]:
                        try:
                            await connection.send_text(message_str)
                        except Exception as e:
                            logger.warning(f"向客户端 {client_id} 广播消息失败: {str(e)}")
                            disconnected.append((connection, client_id))
                else:
                    disconnected.append((None, client_id))

        for connection, client_id in disconnected:
            if connection:
                self.disconnect(connection, client_id)
            else:
                if client_id in self.client_subscriptions:
                    for sub_event_type in self.client_subscriptions[client_id]:
                        if sub_event_type in self.subscriptions and client_id in self.subscriptions[sub_event_type]:
                            self.subscriptions[sub_event_type].remove(client_id)
                    del self.client_subscriptions[client_id]

    async def subscribe(self, client_id: str, event_types: list):
        """订阅事件类型"""
        if client_id not in self.client_subscriptions:
            self.client_subscriptions[client_id] = []

        for event_type in event_types:
            if event_type not in self.subscriptions:
                self.subscriptions[event_type] = []
            if client_id not in self.subscriptions[event_type]:
                self.subscriptions[event_type].append(client_id)
                logger.info(f"客户端 {client_id} 订阅事件: {event_type}")

            if event_type not in self.client_subscriptions[client_id]:
                self.client_subscriptions[client_id].append(event_type)

    async def unsubscribe(self, client_id: str, event_types: list):
        """取消订阅"""
        if client_id not in self.client_subscriptions:
            return

        for event_type in event_types:
            if event_type in self.subscriptions and client_id in self.subscriptions[event_type]:
                self.subscriptions[event_type].remove(client_id)
                logger.info(f"客户端 {client_id} 取消订阅事件: {event_type}")

            if event_type in self.client_subscriptions[client_id]:
                self.client_subscriptions[client_id].remove(event_type)

    def get_status(self):
        """获取连接状态"""
        return {
            "total_connections": sum(len(connections) for connections in self.active_connections.values()),
            "unique_clients": len(self.active_connections),
            "subscriptions": {k: len(v) for k, v in self.subscriptions.items()}
        }


manager = ConnectionManager()

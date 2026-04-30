from pydantic import BaseModel, Field
from typing import Optional


class AISettings(BaseModel):
    """AI设置"""
    api_key: Optional[str] = Field(default="", description="OpenAI API密钥")
    model: str = Field(default="Qwen-2.5-7B-Instruct", description="AI模型名称")
    local_model_url: str = Field(default="http://localhost:8001/v1/chat/completions", description="本地模型地址")


class SystemSettings(BaseModel):
    """系统设置"""
    refresh_interval: int = Field(default=30, description="自动刷新间隔（秒）")
    notification_enabled: bool = Field(default=True, description="是否启用通知")


class Settings(BaseModel):
    """系统设置"""
    ai: AISettings = Field(default_factory=AISettings, description="AI设置")
    system: SystemSettings = Field(default_factory=SystemSettings, description="系统设置")

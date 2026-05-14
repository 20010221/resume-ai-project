from pydantic import BaseModel, Field
from typing import Optional


class AISettings(BaseModel):
    api_key: Optional[str] = Field(default="", description="OpenAI API密钥")
    model: str = Field(default="Qwen-2.5-7B-Instruct", description="AI模型名称")
    local_model_url: str = Field(default="http://localhost:8001/v1/chat/completions", description="本地模型地址")


class SystemSettings(BaseModel):
    refresh_interval: int = Field(default=30, description="自动刷新间隔（秒）")
    notification_enabled: bool = Field(default=True, description="是否启用通知")
    interview_schedule_reminder_minutes: int = Field(default=60, description="面试安排提醒时间（分钟）")
    interview_reminder_hours: int = Field(default=1, description="面试提醒提前时间（小时）")


class ScoringDimension(BaseModel):
    name: str = Field(description="维度名称")
    weight: int = Field(description="权重（分值）")
    description: str = Field(default="", description="维度说明")


class RecommendationThresholds(BaseModel):
    strongly_recommend: int = Field(default=85, description="强烈推荐阈值")
    recommend: int = Field(default=70, description="推荐阈值")
    pending: int = Field(default=50, description="待定阈值")
    not_recommend: int = Field(default=0, description="不推荐阈值")


class ScoringCriteria(BaseModel):
    dimensions: list[ScoringDimension] = Field(description="评分维度列表")
    recommendation_thresholds: RecommendationThresholds = Field(default_factory=RecommendationThresholds, description="推荐等级阈值")


class Settings(BaseModel):
    ai: AISettings = Field(default_factory=AISettings, description="AI设置")
    system: SystemSettings = Field(default_factory=SystemSettings, description="系统设置")
    scoring: ScoringCriteria = Field(default=None, description="评分标准设置")

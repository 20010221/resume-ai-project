import os
import json
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class SettingsService:
    def __init__(self):
        self.settings_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "settings.json")
        self.default_settings = {
            "ai": {
                "api_key": "",
                "model": "Qwen-2.5-7B-Instruct",
                "local_model_url": "http://localhost:8001/v1/chat/completions"
            },
            "system": {
                "refresh_interval": 30,
                "notification_enabled": True,
                "interview_schedule_reminder_minutes": 60,
                "interview_reminder_hours": 1
            },
            "scoring": {
                "dimensions": [
                    {"name": "技能匹配度", "weight": 35, "description": "候选人技能与岗位要求的匹配程度，逐项对比"},
                    {"name": "经验匹配度", "weight": 25, "description": "工作年限和项目经验是否符合岗位要求"},
                    {"name": "学历匹配度", "weight": 15, "description": "学历层次和专业是否满足岗位要求"},
                    {"name": "薪资匹配度", "weight": 10, "description": "候选人期望薪资与岗位薪资范围的匹配程度"},
                    {"name": "综合素质", "weight": 15, "description": "沟通表达、学习能力、职业稳定性等"}
                ],
                "recommendation_thresholds": {
                    "strongly_recommend": 85,
                    "recommend": 70,
                    "pending": 50,
                    "not_recommend": 0
                }
            }
        }
    
    def get_settings(self):
        """获取系统设置"""
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            else:
                # 如果设置文件不存在，返回默认设置
                return self.default_settings
        except Exception as e:
            print(f"读取设置失败: {str(e)}")
            return self.default_settings
    
    def save_settings(self, settings):
        """保存系统设置"""
        try:
            # 合并设置，保留未更新的部分
            current_settings = self.get_settings()
            updated_settings = self._merge_settings(current_settings, settings)
            
            # 保存到文件
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(updated_settings, f, indent=2, ensure_ascii=False)
            
            # 更新环境变量
            if "ai" in updated_settings:
                if "api_key" in updated_settings["ai"]:
                    os.environ["OPENAI_API_KEY"] = updated_settings["ai"]["api_key"]
                if "model" in updated_settings["ai"]:
                    os.environ["OPENAI_MODEL"] = updated_settings["ai"]["model"]
                if "local_model_url" in updated_settings["ai"]:
                    os.environ["LOCAL_MODEL_URL"] = updated_settings["ai"]["local_model_url"]
            
            return updated_settings
        except Exception as e:
            print(f"保存设置失败: {str(e)}")
            raise
    
    def get_scoring_criteria(self):
        try:
            settings = self.get_settings()
            scoring = settings.get("scoring", self.default_settings["scoring"])
            if not scoring.get("dimensions"):
                scoring["dimensions"] = self.default_settings["scoring"]["dimensions"]
            if not scoring.get("recommendation_thresholds"):
                scoring["recommendation_thresholds"] = self.default_settings["scoring"]["recommendation_thresholds"]
            return scoring
        except Exception:
            return self.default_settings["scoring"]

    def save_scoring_criteria(self, criteria):
        try:
            total_weight = sum(d.get("weight", 0) for d in criteria.get("dimensions", []))
            if total_weight != 100:
                raise ValueError(f"评分维度权重总和必须为100，当前为{total_weight}")
            current_settings = self.get_settings()
            current_settings["scoring"] = criteria
            with open(self.settings_file, "w", encoding="utf-8") as f:
                json.dump(current_settings, f, indent=2, ensure_ascii=False)
            return criteria
        except ValueError:
            raise
        except Exception as e:
            print(f"保存评分标准失败: {str(e)}")
            raise

    def _merge_settings(self, current, updated):
        for key, value in updated.items():
            if key in current and isinstance(current[key], dict) and isinstance(value, dict):
                current[key] = self._merge_settings(current[key], value)
            else:
                current[key] = value
        return current

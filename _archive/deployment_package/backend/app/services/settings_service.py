import os
import json
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class SettingsService:
    def __init__(self):
        # 设置文件路径
        self.settings_file = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "settings.json")
        self.default_settings = {
            "ai": {
                "api_key": "",
                "model": "Qwen-2.5-7B-Instruct",
                "local_model_url": "http://localhost:8001/v1/chat/completions"
            },
            "system": {
                "refresh_interval": 30,
                "notification_enabled": True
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
    
    def _merge_settings(self, current, updated):
        """递归合并设置"""
        for key, value in updated.items():
            if key in current and isinstance(current[key], dict) and isinstance(value, dict):
                current[key] = self._merge_settings(current[key], value)
            else:
                current[key] = value
        return current

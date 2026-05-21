

import os
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

class Config:
    """应用配置类，从环境变量读取配置"""
    
    # OpenAI 配置
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    OPENAI_API_BASE = os.getenv("OPENAI_API_BASE")
    MODEL_NAME = os.getenv("MODEL_NAME", "gpt-4o-mini")
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.3"))
    
    # 缘分居 API 配置
    YUANFENJU_API_KEY = os.getenv("YUANFENJU_API_KEY", "")
    YUANFENJU_BASE_URL = os.getenv("YUANFENJU_BASE_URL", "https://api.yuanfenju.com/v1")
    
    # Redis 配置
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    REDIS_CACHE_TTL = int(os.getenv("REDIS_CACHE_TTL", "3600"))      # LLM 缓存 1 小时
    REDIS_SESSION_TTL = int(os.getenv("REDIS_SESSION_TTL", "86400")) # 会话 24 小时
    
    @classmethod
    def validate(cls):
        """验证必需的配置项"""
        if not cls.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is not set in environment variables")
        # YUANFENJU_API_KEY 不是必须的，因为测试接口可能不需要
        print("✅ Configuration validated")
    
    @classmethod
    def display(cls):
        """打印当前配置（隐藏敏感信息）"""
        print("=== Current Configuration ===")
        print(f"OPENAI_API_KEY: {'SET' if cls.OPENAI_API_KEY else 'NOT SET'}")
        print(f"MODEL_NAME: {cls.MODEL_NAME}")
        print(f"TEMPERATURE: {cls.TEMPERATURE}")
        print(f"YUANFENJU_API_KEY: {'SET' if cls.YUANFENJU_API_KEY else 'NOT SET'}")
        print(f"YUANFENJU_BASE_URL: {cls.YUANFENJU_BASE_URL}")
        print(f"REDIS_URL: {cls.REDIS_URL}")
        print(f"REDIS_CACHE_TTL: {cls.REDIS_CACHE_TTL}")
        print(f"REDIS_SESSION_TTL: {cls.REDIS_SESSION_TTL}")
        print("==============================")
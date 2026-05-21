import json
from redis import Redis
from langgraph.checkpoint.redis import RedisSaver
from config import Config

class ShortTermMemory:
    def __init__(self):
        self.redis_client = Redis.from_url(Config.REDIS_URL, decode_responses=True)
        self.checkpointer = RedisSaver(self.redis_client)
        self.checkpointer.setup()
    
    def get_checkpointer(self):
        return self.checkpointer
    
    def get_session_key(self, session_id: str) -> str:
        return f"session:{session_id}:history"
    
    async def get_session_history(self, session_id: str) -> list:
        key = self.get_session_key(session_id)
        history = self.redis_client.lrange(key, -10, -1)
        return [json.loads(msg) for msg in history]
    
    async def add_to_history(self, session_id: str, user_msg: str = None, assistant_msg: str = None):
        key = self.get_session_key(session_id)
        if user_msg is not None and assistant_msg is not None:
            entry = json.dumps({"user": user_msg, "assistant": assistant_msg}, ensure_ascii=False)
            self.redis_client.rpush(key, entry)
            self.redis_client.expire(key, Config.REDIS_SESSION_TTL)
        elif user_msg is not None:
            self.redis_client.set(f"tmp:{session_id}:user", user_msg, ex=300)
        elif assistant_msg is not None:
            user_msg = self.redis_client.get(f"tmp:{session_id}:user")
            if user_msg:
                entry = json.dumps({"user": user_msg, "assistant": assistant_msg}, ensure_ascii=False)
                self.redis_client.rpush(key, entry)
                self.redis_client.expire(key, Config.REDIS_SESSION_TTL)
                self.redis_client.delete(f"tmp:{session_id}:user")
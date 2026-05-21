from redis import Redis
from redisvl.index import SearchIndex
from redisvl.schema import IndexSchema
from typing import Dict, Any, List, Optional
import json
import hashlib
import time
from config import Config

class LongTermMemory:
    def __init__(self):
        self.redis_client = Redis.from_url(Config.REDIS_URL, decode_responses=True)
        self._init_indexes()
    
    def _init_indexes(self):
        semantic_schema = IndexSchema.from_dict({
            "index": {"name": "semantic_memory", "prefix": "mem:semantic:"},
            "fields": [
                {"name": "user_id", "type": "tag"},
                {"name": "key", "type": "text"},
                {"name": "value", "type": "text"},
                {"name": "embedding", "type": "vector", "attrs": {"algorithm": "flat", "dims": 1536, "distance_metric": "cosine"}}
            ]
        })
        self.semantic_index = SearchIndex(semantic_schema, self.redis_client)
        try:
            self.semantic_index.create(overwrite=False)
        except: pass
        
        episodic_schema = IndexSchema.from_dict({
            "index": {"name": "episodic_memory", "prefix": "mem:episodic:"},
            "fields": [
                {"name": "user_id", "type": "tag"},
                {"name": "summary", "type": "text"},
                {"name": "timestamp", "type": "numeric"},
                {"name": "embedding", "type": "vector", "attrs": {"algorithm": "flat", "dims": 1536, "distance_metric": "cosine"}}
            ]
        })
        self.episodic_index = SearchIndex(episodic_schema, self.redis_client)
        try:
            self.episodic_index.create(overwrite=False)
        except: pass
    
    def store_semantic_memory(self, user_id: str, key: str, value: Any):
        doc_id = f"mem:semantic:{user_id}:{hashlib.md5(key.encode()).hexdigest()[:8]}"
        memory_data = {"user_id": user_id, "key": key, "value": json.dumps(value, ensure_ascii=False)}
        self.redis_client.hset(doc_id, mapping=memory_data)
        self.redis_client.expire(doc_id, Config.REDIS_SESSION_TTL * 7)
    
    def get_semantic_memory(self, user_id: str, key: str) -> Optional[Any]:
        doc_id = f"mem:semantic:{user_id}:{hashlib.md5(key.encode()).hexdigest()[:8]}"
        data = self.redis_client.hgetall(doc_id)
        if data and "value" in data:
            return json.loads(data["value"])
        return None
    
    def get_all_user_preferences(self, user_id: str) -> Dict[str, Any]:
        pattern = f"mem:semantic:{user_id}:*"
        keys = self.redis_client.keys(pattern)
        prefs = {}
        for k in keys:
            data = self.redis_client.hgetall(k)
            if data and "key" in data and "value" in data:
                prefs[data["key"]] = json.loads(data["value"])
        return prefs
    
    def store_episodic_memory(self, user_id: str, summary: str):
        doc_id = f"mem:episodic:{user_id}:{int(time.time())}"
        memory_data = {"user_id": user_id, "summary": summary, "timestamp": time.time()}
        self.redis_client.hset(doc_id, mapping=memory_data)
        self.redis_client.expire(doc_id, Config.REDIS_SESSION_TTL * 7)
    
    def get_recent_episodes(self, user_id: str, limit: int = 5) -> List[str]:
        pattern = f"mem:episodic:{user_id}:*"
        keys = self.redis_client.keys(pattern)
        episodes = []
        for k in keys:
            data = self.redis_client.hgetall(k)
            if data and "summary" in data:
                episodes.append((float(data["timestamp"]), data["summary"]))
        episodes.sort(reverse=True)
        return [summary for _, summary in episodes[:limit]]
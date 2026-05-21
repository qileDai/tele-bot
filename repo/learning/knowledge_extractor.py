from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from typing import List, Dict
from config import Config

class KnowledgeExtractor:
    """从对话历史中抽取结构化知识点"""
    
    def __init__(self):
        self.llm = ChatOpenAI(
            model=Config.MODEL_NAME,
            temperature=0.2,
            api_key=Config.OPENAI_API_KEY
        )
    
    async def extract_from_conversation(self, messages: List[Dict]) -> List[str]:
        if len(messages) < 2:
            return []
        
        conv_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages[-4:]])
        prompt = f"""请从以下对话中提取出有价值的、可复用的命理知识或用户偏好，以简洁的陈述句输出，每条知识一行。
只输出纯文本，不要编号，不要额外解释。

对话内容：
{conv_text}

知识点：
"""
        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        lines = response.content.strip().split("\n")
        knowledge_points = [line.strip() for line in lines if line.strip() and not line.startswith("知识点")]
        return knowledge_points
    
    async def extract_feedback_knowledge(self, question: str, answer: str, score: int) -> List[str]:
        if score < 4:
            return []
        
        prompt = f"""用户问题：{question}
助手回答：{answer}
用户评分：{score}/5（高分表示很有帮助）
请从以上问答中提取核心知识或技巧，以一条简洁的陈述句输出。
知识：
"""
        response = await self.llm.ainvoke([HumanMessage(content=prompt)])
        return [response.content.strip()] if response.content.strip() else []
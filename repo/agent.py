from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from typing import Dict, Any, AsyncGenerator
import json
import asyncio

from config import Config
from tools import TOOLS
from memory.short_term import ShortTermMemory
from memory.long_term import LongTermMemory
from learning.knowledge_store import KnowledgeStore
from learning.knowledge_extractor import KnowledgeExtractor

class AgentService:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=Config.MODEL_NAME,
            temperature=Config.TEMPERATURE,
            api_key=Config.OPENAI_API_KEY,
            base_url=Config.OPENAI_API_BASE
        )
        self.short_term_memory = ShortTermMemory()
        self.long_term_memory = LongTermMemory()
        self.knowledge_store = KnowledgeStore()
        self.knowledge_extractor = KnowledgeExtractor()
        
        self.checkpointer = self.short_term_memory.get_checkpointer()
        
        self.agent = create_react_agent(
            model=self.llm,
            tools=TOOLS,
            prompt=self._build_prompt(),
            checkpointer=self.checkpointer
        )
    
    def _build_prompt(self):
        base_prompt = """你是一个专业的命理风水顾问助手。提供八字测算、精盘、未来运势、紫微、起名、打分、百家姓、灵签等服务。
结果仅供参考，保持专业友好。

{retrieved_knowledge}

历史对话请参考上下文。"""
        return ChatPromptTemplate.from_messages([
            SystemMessage(content=base_prompt),
            MessagesPlaceholder(variable_name="messages"),
        ])
    
    async def _retrieve_relevant_knowledge(self, message: str) -> str:
        docs = self.knowledge_store.search_knowledge(message, k=3)
        if not docs:
            return ""
        knowledge_text = "\n".join([f"- {doc.page_content}" for doc in docs])
        return f"【相关历史知识】\n{knowledge_text}\n\n请参考以上知识回答用户问题。"
    
    async def _async_learn_from_conversation(self, session_id: str, user_msg: str, assistant_msg: str):
        try:
            messages = [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": assistant_msg}
            ]
            knowledge_list = await self.knowledge_extractor.extract_from_conversation(messages)
            for knowledge in knowledge_list:
                self.knowledge_store.add_knowledge(
                    knowledge,
                    metadata={"source": f"session:{session_id}", "type": "auto_extract"}
                )
        except Exception as e:
            print(f"Knowledge extraction failed: {e}")
    
    async def process_message(self, user_id: str, session_id: str, message: str, stream: bool = False):
        config = {"configurable": {"thread_id": session_id, "user_id": user_id}}
        
        prefs = self.long_term_memory.get_all_user_preferences(user_id)
        if prefs:
            message = f"用户偏好：{json.dumps(prefs, ensure_ascii=False)}\n\n用户问题：{message}"
        
        retrieved_knowledge = await self._retrieve_relevant_knowledge(message)
        
        await self.short_term_memory.add_to_history(session_id, user_msg=message)
        
        system_prompt = self._build_prompt().messages[0].content.format(retrieved_knowledge=retrieved_knowledge)
        
        if stream:
            return self._stream_response(config, message, system_prompt, session_id)
        else:
            return await self._sync_response(config, message, system_prompt, session_id)
    
    async def _sync_response(self, config: Dict, message: str, system_prompt: str, session_id: str) -> Dict[str, Any]:
        original_prompt = self.agent.prompt
        self.agent.prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt),
            MessagesPlaceholder(variable_name="messages"),
        ])
        
        response = await self.agent.ainvoke(
            {"messages": [HumanMessage(content=message)]},
            config=config
        )
        self.agent.prompt = original_prompt
        
        assistant_msg = response["messages"][-1].content
        await self.short_term_memory.add_to_history(config["configurable"]["thread_id"], assistant_msg=assistant_msg)
        
        asyncio.create_task(self._async_learn_from_conversation(session_id, message, assistant_msg))
        
        return {"response": assistant_msg, "session_id": config["configurable"]["thread_id"]}
    
    async def _stream_response(self, config: Dict, message: str, system_prompt: str, session_id: str) -> AsyncGenerator[str, None]:
        original_prompt = self.agent.prompt
        self.agent.prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=system_prompt),
            MessagesPlaceholder(variable_name="messages"),
        ])
        
        full_response = ""
        async for chunk in self.agent.astream(
            {"messages": [HumanMessage(content=message)]},
            config=config,
            stream_mode="values"
        ):
            if chunk and "messages" in chunk and chunk["messages"]:
                last = chunk["messages"][-1]
                if hasattr(last, "content") and last.content:
                    delta = last.content[len(full_response):] if last.content.startswith(full_response) else last.content
                    full_response = last.content
                    yield delta
        
        self.agent.prompt = original_prompt
        await self.short_term_memory.add_to_history(config["configurable"]["thread_id"], assistant_msg=full_response)
        asyncio.create_task(self._async_learn_from_conversation(session_id, message, full_response))
    
    async def add_feedback_knowledge(self, question: str, answer: str, score: int):
        knowledge = await self.knowledge_extractor.extract_feedback_knowledge(question, answer, score)
        for k in knowledge:
            self.knowledge_store.add_knowledge(k, metadata={"type": "user_feedback", "score": score})

agent_service = AgentService()
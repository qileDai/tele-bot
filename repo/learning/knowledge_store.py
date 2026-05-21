import os
from typing import List, Dict, Any, Optional
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from config import Config

class KnowledgeStore:
    """基于 Chroma 的向量知识库，用于存储和检索从对话中学习到的知识点"""
    
    def __init__(self, collection_name: str = "yuanfenju_knowledge"):
        self.embedding = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=Config.OPENAI_API_KEY
        )
        persist_dir = os.path.join(os.getcwd(), "chroma_data")
        os.makedirs(persist_dir, exist_ok=True)
        
        self.vectorstore = Chroma(
            collection_name=collection_name,
            embedding_function=self.embedding,
            persist_directory=persist_dir
        )
    
    def add_knowledge(self, text: str, metadata: Optional[Dict[str, Any]] = None):
        doc = Document(page_content=text, metadata=metadata or {})
        self.vectorstore.add_documents([doc])
    
    def add_knowledge_batch(self, texts: List[str], metadatas: List[Dict[str, Any]] = None):
        docs = [
            Document(page_content=t, metadata=metadatas[i] if metadatas else {})
            for i, t in enumerate(texts)
        ]
        self.vectorstore.add_documents(docs)
    
    def search_knowledge(self, query: str, k: int = 3) -> List[Document]:
        return self.vectorstore.similarity_search(query, k=k)
    
    def search_with_score(self, query: str, k: int = 3) -> List[tuple]:
        return self.vectorstore.similarity_search_with_relevance_scores(query, k=k)
    
    def delete_collection(self):
        self.vectorstore.delete_collection()
"""
RAG (Retrieval Augmented Generation) chat for meetings.
Uses:
  - HuggingFace embeddings (local, free)
  - ChromaDB (local vector store)
  - Mistral AI (LLM for answering)
  - LangChain LCEL pipeline
"""

import os
import re
import uuid
import textwrap
from typing import Any

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_mistralai import ChatMistralAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough


CHAT_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are a helpful meeting assistant. You have access to the transcript of a meeting and can answer questions about it.

Use ONLY the context below from the meeting to answer questions. Be concise, accurate, and helpful.
If the answer isn't in the context, say so honestly — don't make things up.

Meeting Context:
{context}"""
    ),
    ("human", "{question}")
])


class MeetingRAG:
    """RAG pipeline for chatting with a meeting transcript."""

    EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    COLLECTION = "meeting_" + uuid.uuid4().hex[:8]

    def __init__(self):
        self.embeddings = HuggingFaceEmbeddings(
            model_name=self.EMBED_MODEL,
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
        self.vectorstore = None
        self.retriever = None

    def index_transcript(self, transcript: str, title: str = "Meeting"):
        """Chunk and index a transcript into ChromaDB."""
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=600,
            chunk_overlap=80,
            separators=["\n\n", "\n", ". ", " "],
        )
        chunks = splitter.split_text(transcript)

        # Add title as metadata
        docs_with_meta = [
            {"content": chunk, "metadata": {"source": title, "chunk": i}}
            for i, chunk in enumerate(chunks)
        ]

        self.vectorstore = Chroma.from_texts(
            texts=[d["content"] for d in docs_with_meta],
            metadatas=[d["metadata"] for d in docs_with_meta],
            embedding=self.embeddings,
            collection_name=self.COLLECTION,
            persist_directory="/tmp/meetmind_chroma",
        )

        self.retriever = self.vectorstore.as_retriever(
            search_type="mmr",          # Maximal Marginal Relevance for diversity
            search_kwargs={"k": 5, "fetch_k": 10},
        )

    def chat(self, question: str, history: list[dict], api_key: str) -> str:
        """
        Answer a question about the meeting using RAG.

        Args:
            question: User's question.
            history: Previous chat turns [{"role": ..., "content": ...}].
            api_key: Mistral AI API key.

        Returns:
            Answer string.
        """
        if not self.retriever:
            return "❌ Meeting not indexed yet. Please process a meeting first."

        os.environ["MISTRAL_API_KEY"] = api_key

        # Retrieve relevant chunks
        docs = self.retriever.invoke(question)
        context = "\n\n---\n\n".join([doc.page_content for doc in docs])

        # Build LLM chain
        llm = ChatMistralAI(
            model="mistral-large-latest",
            temperature=0.2,
            max_tokens=1000,
        )

        chain = CHAT_PROMPT | llm | StrOutputParser()

        answer = chain.invoke({
            "context": context,
            "question": question,
        })

        return answer.strip()

    def format_history(self, history: list[dict]) -> str:
        """Format chat history for context injection."""
        lines = []
        for msg in history[-6:]:   # last 3 turns
            role = "User" if msg["role"] == "user" else "Assistant"
            lines.append(f"{role}: {msg['content']}")
        return "\n".join(lines)

from AI.abstractclasses import VectorStore
from AI.abstractclasses import BaseRag
from AI.utils.llm import LLM
from django.conf import settings
import os

class EmbRag(BaseRag):
    def __init__(self, vector_store: VectorStore):
        self.vector_store=vector_store

    def retrieve_memory(self, query: str,context: str = None) -> list[str]:
        chunks=self.vector_store.retrieve_chunks(query)
        return chunks
    
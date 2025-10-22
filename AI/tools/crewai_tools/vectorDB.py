from .validations import VectorDBToolSchema
from crewai.tools import BaseTool
from pydantic import BaseModel
import logging
from AI.tools.tools import Tools

class VectorDBTool(BaseTool):
    name: str = "vector_db"
    description: str = "Query the vector database"
    args_schema: type[BaseModel] = VectorDBToolSchema
    
    def _run(self, query: str) -> str:
        """Search vector database for relevant information"""
        tools=Tools()
        try:
            result = tools.retrieve_memory(query)
            return f"Vector search results: {result}"
        except Exception as e:
            return f"Error searching vector database: {str(e)}"

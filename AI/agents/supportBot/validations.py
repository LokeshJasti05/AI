from pydantic import BaseModel, Field

class MemoryToolSchema(BaseModel):
    enhanced_query: str = Field(..., description="The enhanced query string from perception to search databases with")

class PerceptionToolSchema(BaseModel):
    query: str = Field(..., description="The user query string to analyze (just the text, not a dict)")
    screenshot_url: str = Field(..., description="URL of the screenshot as a string (or 'none' if no screenshot)")
    context: str = Field(..., description="Conversation context as a string")

class SummarizerToolSchema(BaseModel):
    query: str = Field(description="The original user query")
    information: str = Field(description="Information to summarize and format")
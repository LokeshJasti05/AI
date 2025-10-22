from pydantic import BaseModel, Field

class EmailToolSchema(BaseModel):
    escalation_details: str = Field(description="Details about the query and any relevant information found")

class PostgresDBToolSchema(BaseModel):
    application_number: str = Field(description="Application number starting with 'APPL' (e.g., 'APPL00134')")

class VectorDBToolSchema(BaseModel):
            query: str = Field(description="The search query for vector database")
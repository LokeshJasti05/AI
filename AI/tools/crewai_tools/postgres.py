from .validations import PostgresDBToolSchema
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import logging
from AI.tools.tools import Tools

class PostgresDBTool(BaseTool):
    name: str = "postgres_db"
    description: str = "Query the PostgreSQL database"
    args_schema: type[BaseModel] = PostgresDBToolSchema

    def _run(self, application_number: str) -> str:
        """Search PostgreSQL database for application information"""
        tools=Tools()
        try:
            result = tools.get_status(application_number)
            if isinstance(result, list) and len(result) > 0:
                # Format the result for better readability
                formatted_result = []
                for record in result:
                    formatted_record = {}
                    for key, value in record.items():
                        # Handle datetime and Decimal objects
                        if hasattr(value, 'isoformat'):  # datetime object
                            formatted_record[key] = value.isoformat()
                        elif hasattr(value, 'quantize'):  # Decimal object
                            formatted_record[key] = str(value)
                        else:
                            formatted_record[key] = value
                    formatted_result.append(formatted_record)
                
                return f"Found {len(formatted_result)} record(s) for application {application_number}: {formatted_result}"
            else:
                return f"No records found for application {application_number}"
        except Exception as e:
            return f"Error searching database: {str(e)}"

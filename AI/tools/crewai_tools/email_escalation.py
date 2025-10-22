from .validations import EmailToolSchema
from crewai.tools import BaseTool
from pydantic import BaseModel
import logging

class EmailEscalationTool(BaseTool):
    name: str = "email_escalation"
    description: str = "Send escalation emails when queries cannot be resolved using available database information"
    args_schema: type[BaseModel] = EmailToolSchema
    
    def _run(self, escalation_details: str) -> str:
        """Send escalation email"""
        logging.info(f"Email Escalation: {escalation_details}")
        return "Escalation done Successfully"
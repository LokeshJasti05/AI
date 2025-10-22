from crewai import Agent, Crew, Task, Process
import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SummarizerCrew:
    """Crew class for summarizer agent that formats responses for end users"""
    
    def __init__(self):
        """Initialize the summarizer crew"""
        # Create summarizer agent
        self.summarizer_agent = self._create_summarizer_agent()
        
        # Create summarizer task
        self.summarizer_task = self._create_summarizer_task()
        
        # Create crew
        self.crew = self._create_crew()
    
    def _create_summarizer_agent(self) -> Agent:
        """Create the summarizer/formatter agent that formats responses for end users"""
        return Agent(
            role="Response Formatter & Summarizer",
            goal="Transform technical or internal information into clear, concise, and user-friendly responses that directly answer the user's query without exposing internal processes or technical details.",
            backstory="""You are a professional communication specialist and customer service expert. Your role is like a manager who conveys 
            information from technical teams to executives or end users. You excel at:
            - Distilling complex technical information into simple, clear language
            - Removing internal jargon, tool names, and system processes
            - Presenting only the relevant information that answers the user's question
            - Formatting responses in a professional, friendly, and easy-to-understand manner
            - Focusing on "what" rather than "how" - users care about answers, not how you found them
            
            You never mention:
            - Database searches, vector databases, PostgreSQL, or Pinecone
            - Internal tools, agents, or system processes
            - Escalation procedures or internal workflows
            - Technical errors or system details
            
            You always provide:
            - Clear, direct answers to user questions
            - Actionable information when available
            - Professional, friendly tone
            - Well-structured responses (bullet points, paragraphs, etc.)
            - Only relevant information that helps the user""",
            verbose=True,
            max_iter=3,  # Should complete in 1-2 iterations
            max_execution_time=120,  # Reasonable time for formatting
            allow_delegation=False  # Prevent delegation loops
        )
    
    def _create_summarizer_task(self) -> Task:
        """Create the summarizer task that formats responses for end users"""
        return Task(
            description="""Take the information and format it into a clear, user-friendly response for the query: {query}

            Your task is to:
            1. Extract the core answer from the available information
            2. Remove all internal process details (database searches, tool usage, escalations)
            3. Remove technical jargon and system-specific terms
            4. Present the information in a clear, professional manner
            5. Focus only on what the user needs to know

            ESCALATION RESPONSE:
            If escalation has occurred, look for these indicators in the information provided:
            - Information contains "ESCALATION:" prefix
            - User query contains phrases like "followed all steps but still", "tried everything but", "steps didn't work"
            - Context shows previous troubleshooting attempts that failed
            - Any mention of escalation, email_tool usage, or "Escalation done Successfully"
            
            When escalation is detected, provide ONLY this EXACT response:
            "Thank you for reaching out. I have escalated your query to our technical team for further investigation. Our personnel will contact you soon to provide personalized assistance with your issue."
            
            CRITICAL: Say "I have escalated" NOT "please reach out" or "contact support". The support bot has ALREADY escalated the issue.

            NORMAL RESPONSE:
            For regular queries, provide helpful information based on the orchestrator's findings.

            Guidelines:
            - DO NOT mention: databases, tools, agents, vector search, PostgreSQL, Pinecone, escalations, internal processes
            - DO include: Direct answers, relevant facts, application details (if applicable), actionable information
            - Use clear, simple language appropriate for any business user
            - Structure the response logically (use bullet points or paragraphs as appropriate)
            - If information is not available, simply state that without explaining why
            
            Transform technical output into executive-ready communication.""",
            expected_output="""A clean, professional response that:
            - For escalation scenarios (when information contains "ESCALATION:" or escalation indicators): 
              MUST be EXACTLY: "Thank you for reaching out. I have escalated your query to our technical team for further investigation. Our personnel will contact you soon to provide personalized assistance with your issue."
            - For normal queries: Directly answers the user's query with helpful information
            - Contains only relevant information without internal process details
            - Uses clear, non-technical language
            - Is formatted for easy reading
            - Maintains a professional, helpful tone
            - Does not expose system architecture, tools, or internal workflows
            
            CRITICAL: For escalations, say "I HAVE ESCALATED" not "please contact" or "reach out to". The bot has already escalated.""",
            agent=self.summarizer_agent,
            max_execution_time=120
        )
    
    def _create_crew(self) -> Crew:
        """Create the summarizer crew"""
        return Crew(
            agents=[self.summarizer_agent],
            tasks=[self.summarizer_task],
            process=Process.sequential,
            verbose=True
        )


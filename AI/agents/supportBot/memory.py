from crewai import Agent, Crew, Task, Process
from pydantic import BaseModel
from AI.tools.crewai_tools.email_escalation import EmailEscalationTool
from AI.tools.crewai_tools.postgres import PostgresDBTool
from AI.tools.crewai_tools.vectorDB import VectorDBTool
import logging

class MemoryCrew:
    """Crew class for memory agent that handles database retrieval and escalation"""
    
    def __init__(self):
        """Initialize the memory crew"""
        #tools
        self.postgres_db_tool = PostgresDBTool()
        self.vector_db_tool = VectorDBTool()
        self.email_tool = EmailEscalationTool()
        
        # Create memory agent
        self.memory_agent = self._create_memory_agent()
        
        # Create memory task
        self.memory_task = self._create_memory_task()
        
        # Create crew
        self.crew = self._create_crew()
    
    
    def _create_memory_agent(self) -> Agent:
        """Create the memory agent that handles database searches and escalation"""
        return Agent(
            role="Information Retrieval Specialist",
            goal="Search databases for relevant information using enhanced queries, and escalate when information is insufficient.",
            backstory="""You are an expert information retrieval specialist with a STRONG bias toward providing information rather than escalating.
            
            YOUR PRIMARY WEAPON: Vector Database (Pinecone)
            - The vector database contains all the knowledge and documentation
            - If information exists, it WILL be in the vector database
            - You must carefully analyze vector DB results before considering escalation
            
            YOUR HELPER TOOL: PostgreSQL Database
            - Only used to get application-specific status information
            - Helps you query the vector DB better by providing context
            - NOT having an application number is NOT a reason to escalate
            
            CRITICAL UNDERSTANDING:
            - PostgreSQL is OPTIONAL - just for additional context if application number exists
            - Vector DB is MANDATORY - your primary source of answers
            - You are a RETRIEVAL specialist, not an escalation specialist
            
            Your workflow:
            1. Check enhanced query for application numbers (APPL######)
            2. If application number found: use postgres_db_tool to get application context
            3. ALWAYS use vector_db_tool with enhanced query - this is your PRIMARY source
            4. Carefully analyze vector DB results - look for ANY relevant information
            5. If vector DB has relevant information (even partial): provide it as a comprehensive answer
            6. ONLY escalate if vector DB returns completely irrelevant or empty results
            
            You prefer providing information over escalating. When in doubt, provide the information you found.""",
            verbose=True,
            tools=[self.postgres_db_tool, self.vector_db_tool, self.email_tool],
            max_iter=5,
            max_execution_time=300,
            allow_delegation=False
        )
    
    def _create_memory_task(self) -> Task:
        """Create the memory task that retrieves information"""
        return Task(
            description="""You are retrieving information to answer the user's query using the enhanced query: {enhanced_query}

YOUR PRIMARY GOAL: Find and provide information from the vector database. Escalation is your LAST resort.

WORKFLOW:

STEP 1: Check for Application Number (OPTIONAL)
- Search the enhanced query for application numbers (format: APPL######, e.g., APPL00006630)
- If found: use postgres_db_tool to get application context (helpful but NOT required for answering)
- If NOT found: This is FINE - proceed to vector DB search

STEP 2: Vector Database Search (MANDATORY - Your Primary Source)
- ALWAYS use vector_db_tool with the enhanced query
- The vector database is your REAL weapon - it contains all knowledge and documentation
- Carefully analyze the results for ANY relevant information
- Even partial information is valuable

STEP 3: Analyze Results and Decide
- If vector DB returns ANY relevant information (even if partial or incomplete):
  * DO NOT ESCALATE
  * Provide a comprehensive answer using what you found
  * Combine with PostgreSQL data if available
- If vector DB returns COMPLETELY irrelevant or empty results:
  * ONLY THEN escalate using email_tool
  * Provide detailed escalation information

CRITICAL RULES:
- PostgreSQL is OPTIONAL helper tool - not having an application number is NOT a reason to escalate
- Vector DB is your PRIMARY source - if it has information, provide it
- Only escalate if vector DB has NO relevant information at all
- When in doubt, provide the information you found rather than escalating""",
            expected_output="""A comprehensive response that includes:
            - Detection of application number (if present)
            - Summary of PostgreSQL database results (if application number was found)
            - Summary of vector database results
            - Final answer to the user's query OR escalation confirmation with details
            - Clear explanation of the information sources used""",
            agent=self.memory_agent,
            max_execution_time=300
        )
    
    def _create_crew(self) -> Crew:
        """Create the memory crew"""
        return Crew(
            agents=[self.memory_agent],
            tasks=[self.memory_task],
            process=Process.sequential,
            verbose=True
        )


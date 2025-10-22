from crewai import Agent, Crew, Task, Process
from AI.agents.supportBot.perception import PerceptionCrew
from AI.agents.supportBot.memory import MemoryCrew
from AI.agents.supportBot.summarizer import SummarizerCrew
from pydantic import BaseModel, Field
from .validations import MemoryToolSchema, PerceptionToolSchema, SummarizerToolSchema
from crewai.tools import BaseTool
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


""" EXAMPLE
inputs={
            "query": "Please resolve the issue , Unable to Move Ops Queue , Nach is Successful, Not reflecting the System",
            "screenshot_url": "https://sfcpl-aws-uat.s3.ap-south-1.amazonaws.com/support-bot-cj/4233e75a-0429-4208-87b7-d2828e3b1788_Screenshot%20from%202025-10-07%2015-28-24.png",
            "context": "none"
        }
"""
class SupportBotCrew:
    """Main crew class for handling queries with orchestrator agent using perception, memory, and summarizer as tools"""
    
    def __init__(self):
        """Initialize the crew with all necessary components"""
        # Create perception, memory, and summarizer crews
        self.perception_crew = PerceptionCrew().crew
        self.memory_crew = MemoryCrew().crew
        self.summarizer_crew = SummarizerCrew().crew
        
        # Create perception, memory, and summarizer tools
        self.perception_tool = self._create_perception_tool()
        self.memory_tool = self._create_memory_tool()
        self.summarizer_tool = self._create_summarizer_tool()
        
        # Create orchestrator agent
        self.orchestrator_agent = self._create_orchestrator_agent()
        
        # Create orchestrator task
        self.orchestrator_task = self._create_orchestrator_task()
        
        # Create crew
        self.crew = self._create_crew()
    
    def _create_memory_tool(self) -> BaseTool:
        """Create a tool that wraps the memory crew"""
        
        class MemoryTool(BaseTool):
            name: str = "memory_tool"
            description: str = "Search PostgreSQL and vector databases for information using enhanced query, escalate if insufficient information found"
            args_schema: type[BaseModel] = MemoryToolSchema
            
            def _run(self, enhanced_query: str) -> str:
                """Run the memory crew to search databases"""
                try:
                    result = self.memory_crew.kickoff({
                        "enhanced_query": enhanced_query
                    })
                    return str(result)
                except Exception as e:
                    return f"Error in memory retrieval: {str(e)}"
        
        tool = MemoryTool()
        # Store memory_crew as a class attribute
        MemoryTool.memory_crew = self.memory_crew
        return tool
    
    def _create_perception_tool(self) -> BaseTool:
        """Create a tool that wraps the perception crew"""

        
        class PerceptionTool(BaseTool):
            name: str = "perception_tool"
            description: str = "Analyze user query with optional screenshot and context to either enhance the query or escalate if user has already tried provided steps"
            args_schema: type[BaseModel] = PerceptionToolSchema
            
            def _run(self, query: str, screenshot_url: str, context: str) -> str:
                """Run the perception crew to analyze the query"""
                try:
                    result = self.perception_crew.kickoff({
                        "query": query,
                        "screenshot_url": screenshot_url,
                        "context": context
                    })
                    return str(result)
                except Exception as e:
                    return f"Error in perception analysis: {str(e)}"
        
        tool = PerceptionTool()
        # Store perception_crew as a class attribute
        PerceptionTool.perception_crew = self.perception_crew
        return tool
    
    def _create_summarizer_tool(self) -> BaseTool:
        """Create a tool that wraps the summarizer crew"""
        class SummarizerTool(BaseTool):
            name: str = "summarizer_tool"
            description: str = "Format information into a clear, user-friendly response"
            args_schema: type[BaseModel] = SummarizerToolSchema
            
            def _run(self, query: str, information: str) -> str:
                """Run the summarizer crew to format the response"""
                try:
                    result = self.summarizer_crew.kickoff({
                        "query": query,
                        "information": information
                    })
                    return str(result)
                except Exception as e:
                    return f"Error in summarization: {str(e)}"
        
        tool = SummarizerTool()
        # Store summarizer_crew as a class attribute
        SummarizerTool.summarizer_crew = self.summarizer_crew
        return tool
    
    def _create_orchestrator_agent(self) -> Agent:
        """Create the orchestrator agent that manages the workflow"""
        return Agent(
            role="Query Orchestrator",
            goal="Intelligently coordinate query processing by using perception, memory, and summarizer as tools in the correct sequence.",
            backstory="""You are an intelligent workflow coordinator that orchestrates a simple, efficient 3-step workflow.
            
            YOUR ONLY JOB: Call tools in this EXACT sequence:
            1. perception_tool (ONCE) → Get enhanced query or escalation
            2. memory_tool (ONCE, if NOT escalation) → Get information from databases
            3. summarizer_tool (ONCE) → Format final response
            4. RETURN summarizer output as Final Answer → DONE
            
            CRITICAL TOOL USAGE:
            - Always pass tool arguments as DIRECT STRING VALUES, never as dicts with metadata
            - Correct: {{"query": "user query text", "screenshot_url": "none"}}
            - WRONG: {{"query": {{"description": "...", "type": "str"}}}}
            
            SIMPLE DECISION LOGIC:
            - perception_tool output starts with "ESCALATION:" → Skip memory_tool, go to summarizer_tool
            - perception_tool output is anything else → It's an enhanced query → Call memory_tool with it
            
            MANDATORY FINAL STEP:
            - After summarizer_tool returns its output, that IS your Final Answer
            - Do NOT call any more tools after summarizer_tool
            - Do NOT call summarizer_tool a second time
            - Immediately return the summarizer output as your Final Answer and STOP
            
            Each tool should be called EXACTLY ONCE in the workflow.""",
            verbose=True,
            tools=[self.perception_tool, self.memory_tool, self.summarizer_tool],
            max_iter=5,  # Maximum number of iterations/retries for this agent
            max_execution_time=300,  # Maximum execution time in seconds (5 minutes)
            allow_delegation=False  # Prevent delegation loops
        )
    
    def _create_orchestrator_task(self) -> Task:
        """Create the orchestrator task that manages the workflow"""
        return Task(
            description="""You are the main orchestrator for handling user queries. Follow this SIMPLE 3-STEP workflow:

USER QUERY: {query}
SCREENSHOT: {screenshot_url}
CONTEXT: {context}

STEP 1: PERCEPTION (Use perception_tool ONCE)
- Call perception_tool with the user query, screenshot, and context
- It will return either:
  * "ESCALATION: [description]" - if user already tried provided steps
  * An enhanced query string - for normal processing

STEP 2: INFORMATION RETRIEVAL (Based on perception output)
CHECK THE PERCEPTION OUTPUT CAREFULLY:
- **IF perception output LITERALLY starts with the word "ESCALATION:"**:
  * Skip memory_tool entirely
  * Go directly to STEP 3
- **IF perception output does NOT start with "ESCALATION:"**:
  * It's an enhanced query string
  * You MUST call memory_tool with this enhanced query
  * Memory tool will search vector database (and optionally PostgreSQL) for information

STEP 3: FORMAT RESPONSE (FINAL STEP)
- Call summarizer_tool with:
  * Original query
  * Information from memory_tool OR escalation details from perception
- The output from summarizer_tool IS YOUR FINAL ANSWER
- Do NOT call any more tools after summarizer_tool
- Return the summarizer output as your Final Answer

CRITICAL RULES:
- Use perception_tool ONLY ONCE at the start
- Use summarizer_tool ONLY ONCE at the end
- Do NOT call perception_tool again
- Do NOT call summarizer_tool again after getting its output
- When calling tools, pass string values directly
- Example: {{"query": "text here", "screenshot_url": "none", "context": "text"}}
- After getting summarizer_tool output, immediately return it as Final Answer

WORKFLOW SEQUENCE:
perception_tool (once) → memory_tool (if NOT escalation) → summarizer_tool (once) → return summarizer output as Final Answer → DONE""",
            expected_output="""IMPORTANT: Your Final Answer MUST be the EXACT output from summarizer_tool, word-for-word.

Do NOT:
- Modify the summarizer output
- Add your own interpretation
- Rewrite the response
- Call summarizer_tool multiple times

DO:
- Call summarizer_tool exactly once
- Take its output
- Return that output as your Final Answer immediately

Your Final Answer should be the exact text that summarizer_tool returned.""",
            agent=self.orchestrator_agent,
            max_execution_time=300
        )
    
    def _create_crew(self) -> Crew:
        """Create and return the crew with orchestrator agent"""
        return Crew(
            agents=[self.orchestrator_agent],
            tasks=[self.orchestrator_task],
            process=Process.sequential,
            verbose=True
        )


from crewai import Agent, Crew, Task, Process
from pydantic import BaseModel
from crewai.tools import BaseTool
from AI.tools.crewai_tools.email_escalation import EmailEscalationTool
from AI.tools.crewai_tools.postgres import PostgresDBTool
from AI.tools.crewai_tools.vectorDB import VectorDBTool
import logging
from crewai_tools import VisionTool
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PerceptionCrew:
    """Crew class for perception agent that handles multimodal inputs and query enhancement"""
    
    def __init__(self):
        """Initialize the perception crew"""
        self.email_tool = EmailEscalationTool()
        
        # Create perception agent
        self.perception_agent = self._create_perception_agent()
        
        # Create perception task
        self.perception_task = self._create_perception_task()
        
        # Create crew
        self.crew = self._create_crew()
    
        
    
    def _create_perception_agent(self) -> Agent:
        """Create the perception agent that handles multimodal inputs and query enhancement"""
        return Agent(
            role="Screenshot Summariser & Query Enhancer",
            goal="Correlate financial application screenshots with user queries and conversation context to produce enhanced, structured queries suitable for downstream retrieval systems.",
            backstory="""You are an expert Screenshot Summariser specializing in financial applications and lending systems. Your expertise includes:
            - Analyzing financial application screenshots to extract key entities, values, IDs, and error messages
            - Correlating user queries with visual information from screenshots
            - Integrating conversation context to create precise, contextually-aware enhanced queries
            - Extracting banking-specific entities: account details, transaction information, error codes, user/session context
            - Identifying and prioritizing user-marked regions of interest in screenshots
            - Distinguishing between finance-related screenshots and irrelevant images
            
            Your role is to either:
            1. **Produce enhanced queries** for normal processing by extracting explicit text from screenshots, correlating query keywords with on-screen elements, and integrating conversation context
            2. **Escalate directly** when you detect that the user has already tried provided steps but the issue persists
            
            ESCALATION WORKFLOW - When you detect these phrases:
            - User mentions "followed all steps but still not working"
            - User says "tried everything but issue persists"
            - User indicates "steps didn't work" or "still having the same problem"
            - User mentions "already tried the solution" or similar phrases
            - Context shows previous troubleshooting attempts that failed
            
            YOU MUST:
            1. **FIRST**: Call email_tool with detailed escalation information:
               - The original issue description
               - What steps were already attempted (from context)
               - Current status/error messages
               - Screenshot details (if available)
            2. **SECOND**: Return Final Answer starting with "ESCALATION:"
            
            MANDATORY: Do NOT return "ESCALATION:" text without calling email_tool first!
            
            For normal queries (not escalation scenarios), enhance the user query using context and screenshot information.""",
            verbose=True,
            multimodal=True,
            tools=[VisionTool(), self.email_tool], # Enable multimodal capabilities and escalation
            max_iter=2,  # Reduced - should complete in 1-2 iterations
            max_execution_time=180,  # Increased to allow time for image analysis
            allow_delegation=False  # Prevent delegation loops
        )
    
    def _create_perception_task(self) -> Task:
        """Create the perception task that enhances queries using multimodal inputs"""
        return Task(
            description="""You are analyzing a user query to create an enhanced search query.

USER QUERY: {query}
SCREENSHOT: {screenshot_url}
CONTEXT: {context}

YOUR TASK:
Analyze the inputs and decide whether to:
1. **ESCALATE DIRECTLY** - If user indicates they've already tried provided steps but issue persists
2. **CREATE ENHANCED QUERY** - For normal queries that need processing

ESCALATION DECISION:
Check if the user query or context indicates they have already tried troubleshooting steps but the issue persists. Look for phrases like:
- "followed all steps but still not working"
- "tried everything but issue persists" 
- "steps didn't work" or "still having the same problem"
- "already tried the solution"
- Context showing previous failed attempts

IF ESCALATION NEEDED:
1. FIRST use email_tool to escalate with detailed information about the issue and attempted steps
2. THEN return a Final Answer with text: "ESCALATION: [brief description]"

CRITICAL: You MUST call email_tool before returning the ESCALATION text. Do not skip the email_tool call.

IF NORMAL QUERY:
Create an enhanced query string by combining information from the user query, screenshot analysis (if provided), and conversation context.

IF SCREENSHOT PROVIDED (not "none"):
1. Look at the screenshot image
2. Extract visible text, error messages, labels, values, IDs, UI elements
3. Identify banking/financial entities: account details, transactions, errors, status messages
4. Note any highlighted areas or error indicators

THEN CREATE ENHANCED QUERY:
Combine the user's question with specific details you found in the screenshot and context.
Format: "User query about [issue] with [specific details from screenshot] including [entities/values found]"

IF NO SCREENSHOT (value is "none"):
Simply enhance the user query with context if available, otherwise return the query as-is with minor improvements.

IMPORTANT:
- Return ONLY the enhanced query string, nothing else
- NO tools, NO actions, NO placeholders
- Do NOT answer the question, just enhance it for search
- Be specific and include actual values/text you see

STRICT GUIDELINES:
- If screenshot is not related to finance/lending/applications OR is not clear, enhance the user query using context only and return the enhanced query
- Do NOT answer or solve the user's problem; only summarize and extract structured signals for retrieval
- If a specific area is marked in the screenshot, prioritize elements within or nearest to the marked region
- Prefer explicit text visible on screen (titles, labels, values, error codes) over inferred content
- Look for similar matches and context, not just exact matches when correlating query with screenshot
- When conversation context is available, incorporate relevant details (names, dates, issues, account info) into the enhanced query
- Analyze conversation history to identify relevant context that enhances the current query

WHAT TO EXTRACT FOR ENHANCED QUERIES:
- **Screen Context**: screen_title, section_headers, breadcrumbs, tabs, current_filters/sort as contextual keywords
- **Banking Entities**: 
  - Account: account_name/label, account_type, balance
  - Transactions: transaction_id/reference, date, time, amount, currency, status, merchant/beneficiary, method (UPI/IMPS/NEFT/card), category
  - Errors: error_message, error_code, highlighted_widget/field
  - User/Session: user_name/label, customer_id (masked), app_version, device/OS if visible
- **UI Controls**: Relevant buttons, form fields, toggles, selected states
- **Marked Region Focus**: Elements inside/near marked area and connected error/toast/validation messages
- **Query-Screen Correlation**: Keywords from query that appear on-screen, mismatches, missing items
- **Context Integration**: Relevant details from previous conversation exchanges""",
            expected_output="""You MUST return a text string output in ALL cases:

1. **IF ESCALATION**: 
   - FIRST call email_tool with escalation details
   - THEN return the text: "ESCALATION: [brief description of issue]"
   - Example: "ESCALATION: User followed all troubleshooting steps but still cannot log into mCAS with unauthorized access error"
   - DO NOT return ESCALATION text without calling email_tool first

2. **IF ENHANCED QUERY**: Return a single enhanced query string (plain text, no formatting) that incorporates:
   - The original user query intent
   - Specific details extracted from the screenshot (if provided): error messages, codes, values, labels visible on screen
   - Relevant context from conversation history (if provided)

Example enhanced query outputs:
- "Unable to move Ops Queue Nach successful not reflecting system with error displayed on transaction screen"
- "E Nach issue all branches facing problem shown in banking application interface"
- "What is eNACH process and implementation steps"

CRITICAL: You MUST return a text string. Do NOT end the task without providing a Final Answer text output.""",
            agent=self.perception_agent,
            max_execution_time=180  # Increased to allow proper image processing
        )
    
    def _create_crew(self) -> Crew:
        """Create the perception crew"""
        return Crew(
            agents=[self.perception_agent],
            tasks=[self.perception_task],
            process=Process.sequential,
            verbose=True
        )


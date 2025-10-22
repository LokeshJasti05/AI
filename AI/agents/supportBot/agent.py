from AI.abstractclasses import AgentBase
from .orchestrator import SupportBotCrew

class SupportAgent(AgentBase):

    def run(self, input, image_url=None, context=None):
        inputs = {
            "query": input,
            "screenshot_url": image_url,
            "context": context
        }
        sb = SupportBotCrew()
        ans=sb.crew.kickoff(inputs)
        return str(ans)
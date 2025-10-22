from .parser import InvoiceParser
import logging
from AI.abstractclasses import AgentBase

logger = logging.getLogger(__name__)

class InvoiceAgent(AgentBase):
    def __init__(self):
        self.parser = InvoiceParser()

    def run(self, input=None, image_url=None, context=None):
        return self.parser.run(image_url)




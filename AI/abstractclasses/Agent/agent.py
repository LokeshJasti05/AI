from abc import ABC, abstractmethod

class AgentBase(ABC):
    @abstractmethod
    def run(self, input=None, image_url=None, context=None):
        pass
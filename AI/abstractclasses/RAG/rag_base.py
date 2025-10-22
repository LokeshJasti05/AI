from abc import ABC, abstractmethod

class BaseRag(ABC):
    """
        Base class for all RAG pipelines.
            - always initiate the LLM object in the constructor.
            - always initiate the vectorstore object in the constructor.
    """

    @abstractmethod
    def retrieve_memory(self, query: str) -> list[str]:
        pass
    
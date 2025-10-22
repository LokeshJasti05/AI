from abc import ABC, abstractmethod

class VectorEngine(ABC):

    @abstractmethod
    def get_embeddings(self, text: str) -> list[float]:
        pass

    @abstractmethod
    def re_rank(self, query: str, chunks: list[str]) -> list[str]:
        pass
    
    @abstractmethod
    def chunk_text(self, query: str) -> list[str]:
        pass

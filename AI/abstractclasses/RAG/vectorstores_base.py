from abc import ABC, abstractmethod

class VectorStore(ABC):
    """
    Any sort of connection to the vector store is supposed to be done in the constructor.
    """

    @abstractmethod
    def add_documents(self, documents: list[str]) -> None:
        pass

    @abstractmethod
    def delete_documents(self, documents: list[str]) -> None:
        pass

    @abstractmethod
    def auto_update_index(self, docs_path: str, cache_path: str) -> None: #That auto caching and chunking logic here
        pass

    @abstractmethod
    def retrieve_chunks(self, query: str) -> list[str]:
        pass

    @abstractmethod
    def upsert_index(self, chunks: list[str], doc_name: str, metadata_list: list) -> None:
        pass

    @abstractmethod
    def process_pdf(self, i: str,processed_files: list[str],l: list) -> list[str]:
        pass
    
    @abstractmethod
    def process_url(self, i: str,processed_files: list[str],l: list) -> list[str]:
        pass
    
    @abstractmethod
    def process_unknown(self, i: str,processed_files: list[str],l: list) -> list[str]:
        pass

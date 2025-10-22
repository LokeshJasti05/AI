import os
from pathlib import Path
import json
import logging
from trafilatura import fetch_url, extract
import pymupdf4llm
from AI.abstractclasses import VectorStore,VectorEngine
from pinecone import Pinecone
from AI.utils.llm import LLM

# Set up logger
logger = logging.getLogger(__name__)

class PineconeVectorStore(VectorStore):
    def __init__(self, engine: VectorEngine, namespace: str):
        self.llm_obj=LLM()
        self.index=self.llm_obj.pinecone_index
        self.namespace=namespace
        self.engine=engine

    def add_documents(self, documents: list[str]) -> None:
        pass
        
    def process_pdf(self, i: str,processed_files: list[str],l: list) -> str:
        md_text = pymupdf4llm.to_markdown(os.path.join(self.docs, i))
        chunks = self.engine.chunk_text(md_text)
        self.upsert_index(chunks, i, l)
        processed_files.append(i)
        logger.info(f"Processed {i} and added to index")
        return processed_files
    
    def process_url(self, i: str,processed_files: list[str],l: list) -> list[str]:
        with open(os.path.join(self.docs, i), 'r', encoding='utf-8') as f:
            links = f.read()
            self.urls = links.split(',')
                        
        chunks = []
        for j in self.urls:
            downloaded = fetch_url(j)
            result = extract(downloaded)
            if result is None:
                logger.warning(f"Could not access the url {j} because of authentication")
            else:
                chunks.append(result)
                l.append({'doc': f"url{j}", "content": result})
                        
        self.upsert_index(chunks, i, l)
        processed_files.append(i)
        logger.info(f"Processed {i} and added to index")
        return processed_files
    
    def process_unknown(self, i: str,processed_files: list[str],l: list) -> list[str]:
        logger.info(f"Processing {i} which is not a part of [pdf,txt,website] markitdown feature coming soon")
        logger.info(f"Failed to Process {i} and add to index")
        return processed_files
    
    def auto_update_index(self, docs_path: str, cache_path: str) -> None:
        """
        Auto-update Pinecone index with new documents from docs_path.
        Maintains cache.json to track indexed files and metadata.json for chunk information.
        
        Args:
            docs_path (str): Path to directory containing documents to index
            cache_path (str): Path to directory containing cache.json and metadata.json
            
        Returns:
            list[str]: List of processed file names
        """
        # Initialize paths
        self.docs = docs_path
        self.cache_path = cache_path
        self.pth = os.path.join(cache_path, "cache.json")
        self.pth2 = os.path.join(cache_path, "meta_data.json")
        # Ensure cache and metadata files exist
        self.pth_checker(self.pth)
        self.pth_checker1(self.pth2)
        # Load existing cache and metadata
        with open(self.pth, 'r') as f:
            self.cache = json.load(f)
        with open(self.pth2, 'r') as f:
            self.chunks = f.read()
        l = eval(self.chunks) if self.chunks.strip() else []
        self.files = os.listdir(docs_path)
        processed_files = []
        for i in self.files:
            if i not in self.cache:
                try:
                    if (i.endswith('.txt') or i.endswith('.md')) and not i.startswith('url'):
                        with open(os.path.join(self.docs, i), 'r', encoding='utf-8') as f:
                            text = f.read()
                        chunks = self.engine.chunk_text(text)
                        self.upsert_index(chunks, i, l)
                        processed_files.append(i)
                    elif i.endswith('.pdf'):
                        processed_files=self.process_pdf(i,processed_files,l)
                    elif i.endswith('.txt') and i.startswith('url'):
                        processed_files=self.process_url(i,processed_files,l)  
                    else:
                        processed_files=self.process_unknown(i,processed_files,l)
                    self.cache[i] = "True"
                    
                except Exception as e:
                    logger.error(f"Error processing file {i}: {str(e)}")
                    continue
        with open(self.pth, 'w') as f:
            json.dump(self.cache, f, indent=4)
        with open(self.pth2, 'w') as f:
            json.dump(l, f, indent=4)


    def upsert_index(self, chunks: list[str], doc_name: str, metadata_list: list) -> None:
        """
        Process chunks by creating embeddings and adding to Pinecone index.
        
        Args:
            chunks (list[str]): List of text chunks
            doc_name (str): Name of the document
            metadata_list (list): List to append chunk metadata to
        """
        vectors_to_upsert = []
        
        for k in range(len(chunks)):
            # Create metadata dictionary
            dic = {
                'doc': doc_name,
                'id': k,
                'content': chunks[k]
            }
            metadata_list.append(dic)
            
            # Get embedding for the chunk
            embedding = self.engine.get_embeddings(chunks[k])
            
            # Create vector for Pinecone upsert
            vector_id = f"{doc_name}_{k}"
            vectors_to_upsert.append({
                'id': vector_id,
                'values': embedding,
                'metadata': {
                    'doc': doc_name,
                    'chunk_id': k,
                    'content': chunks[k],
                    'namespace': self.namespace
                }
            })
        
        # Upsert vectors to Pinecone index
        if vectors_to_upsert:
            self.index.upsert(vectors=vectors_to_upsert, namespace=self.namespace)

    def pth_checker(self, arge):
        """Create cache.json file if it doesn't exist"""
        file_path = Path(arge)
        if not file_path.exists():
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w') as f:
                json.dump({}, f)
    
    def pth_checker1(self, arge):
        """Create metadata.json file if it doesn't exist"""
        file_path = Path(arge)
        if not file_path.exists():
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w') as f:
                json.dump([], f)


    def delete_documents(self, documents: list[str]) -> None:
        pass

    def retrieve_chunks(self, query: str, reranker: bool = False) -> list[str]:
        if reranker:
            print("Reranker is not implemented yet")
            pass
        else:
            chunks=[]
            q_embed=self.engine.get_embeddings(query)
            ans=self.index.query(namespace=self.namespace,vector=q_embed,top_k=2,include_metadata=True,include_values=False)
            l=ans['matches']
            for i in l:
                chunks.append(i['metadata']['content'])
            return chunks
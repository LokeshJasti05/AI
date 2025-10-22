from sqlalchemy import create_engine, text
from SFCPL_APIS_dj.env_settings import NucleusDBConfig
from AI.RAG import EmbRag, PineconeVectorStore, NomicEngine

class Tools:
    def __init__(self):
        self.engine = create_engine(f"postgresql://{NucleusDBConfig.USER}:{NucleusDBConfig.PASS}@{NucleusDBConfig.HOST}:{NucleusDBConfig.PORT}/{NucleusDBConfig.NAME}")
        self.vector_store=PineconeVectorStore(engine=NomicEngine(), namespace="test")
        self.rag=EmbRag(vector_store=self.vector_store)

    def retrieve_memory(self, query: str):
        return self.rag.retrieve_memory(query)
    
    def get_status(self, application_number):
        if application_number.startswith('APPL'):
            query = text(f"""
                SELECT *
                FROM sf_neo_cas_lms."Application Information"
                WHERE "Application Number" = '{application_number}'
            """)
            
            try:
                with self.engine.connect() as connection:
                    result = connection.execute(query)
                    # Convert result to list of dictionaries
                    records = []
                    for row in result:
                        # Convert row to dictionary
                        record_dict = dict(row._mapping)
                        records.append(record_dict)
                    return records
            except Exception as e:
                return f"Error executing query: {str(e)}"
            
        else:
            return "no information found in DB"
    
    def get_email(self, email: str):
        print("escalation done")
        return "escalation done successfully"

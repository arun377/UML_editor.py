"""
Seperate Script that to work with embedding models as loading them again and again costs time.
"""
from rich.console import Console
from sentence_transformers import SentenceTransformer

console = Console()

class EmbeddingModel:
    _instance = None
    

    @staticmethod
    def get_instance(embedding_model_or_path = "all-MiniLM-L6-v2"):
        if not EmbeddingModel._instance:
            with console.status(f"Loading Embedding model: {embedding_model_or_path}"):
                EmbeddingModel._instance = SentenceTransformer(embedding_model_or_path)
            
        return EmbeddingModel._instance

        
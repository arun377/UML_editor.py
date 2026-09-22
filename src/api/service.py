import os
from typing import List, Dict, Any
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
import chromadb
from chromadb.config import Settings

import json

class ProcessSearchService:
    """Service for indexing and searching process entities"""
    
    def __init__(self, persist_directory: str = "db/process_search_db"):
        self.persist_directory = persist_directory
        self.embedding_model = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            encode_kwargs={"normalize_embeddings": True}
        )
        
        # Create directory if it doesn't exist
        os.makedirs(persist_directory, exist_ok=True)
        
        # Initialize chroma client
        self.chroma_client = None
        
        # Initialize or load vector store
        self._init_vector_store()
    
    def _init_vector_store(self):
        """Initialize or load existing vector store"""
        try:
            # Create persistent client
            self.chroma_client = chromadb.PersistentClient(
                path=self.persist_directory,
                settings=Settings(
                    anonymized_telemetry=False,
                    allow_reset=True
                )
            )
            
            # Initialize vector store with the client
            self.vector_store = Chroma(
                client=self.chroma_client,
                collection_name="process_search",
                embedding_function=self.embedding_model,
                collection_metadata={"hnsw:space": "cosine"}
            )
            print(f"✓ Loaded existing vector store from {self.persist_directory}")
        except Exception as e:
            print(f"✓ Creating new vector store at {self.persist_directory}")
            # Even if it fails, we still have the client for later use
            if self.chroma_client is None:
                self.chroma_client = chromadb.PersistentClient(
                    path=self.persist_directory,
                    settings=Settings(
                        anonymized_telemetry=False,
                        allow_reset=True
                    )
                )
            self.vector_store = None
    
    def _create_entity_chunks(self, process: Dict[str, Any]) -> List[Document]:
        """
        Convert process entities into searchable chunks
        Each entity becomes one or more chunks based on searchable fields
        """
        chunks = []
        process_id = process.get("process_id", "unknown")
        process_name = process.get("process_name", "")
        
        entities = process.get("entities", [])
        
        for entity in entities:
            entity_id = entity.get("id", "")
            sequence = entity.get("sequence", 0)
            
            # Combine searchable fields for rich context
            searchable_content = self._build_searchable_content(entity)
            
            # Create metadata for filtering and retrieval
            metadata = {
                "process_id": process_id,
                "process_name": process_name,
                "entity_id": entity_id,
                "sequence": sequence,
                "entity_type": entity.get("type", "unknown"),
                "name": entity.get("name", "")[:200],
                "lane": entity.get("lane", ""),
                "entity_json": json.dumps(entity)  # Store full entity for retrieval
            }
            
            # Create document
            doc = Document(
                page_content=searchable_content,
                metadata=metadata
            )
            chunks.append(doc)
        
        return chunks
    
    def _build_searchable_content(self, entity: Dict[str, Any]) -> str:
        """Build rich searchable content from entity fields"""
        parts = []
        
        # Entity name (highest weight)
        if "name" in entity:
            parts.append(f"Name: {entity['name']}")
        
        # Original text (main content)
        if "original_text" in entity:
            parts.append(f"Description: {entity['original_text']}")
        
        # Type and lane
        if "type" in entity:
            parts.append(f"Type: {entity['type']}")
        if "lane" in entity:
            parts.append(f"Lane: {entity['lane']}")
        
        # Role and risk
        if "role_type" in entity:
            parts.append(f"Role: {entity['role_type']}")
        if "risk_rating" in entity:
            parts.append(f"Risk: {entity['risk_rating']}")
        
        # Regulatory tags
        if "regulatory_tag" in entity:
            parts.append(f"Regulatory: {entity['regulatory_tag']}")
        
        # Compliance flag
        if entity.get("requires_compliance_log"):
            parts.append("Compliance: Required")
        
        return " | ".join(parts)
    
    def index_processes(self, processes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Index multiple processes into vector store
        Each process is stored in a separate segment using metadata filtering
        """
        all_chunks = []
        process_chunk_counts = {}
        
        for process in processes:
            process_id = process.get("process_id", "unknown")
            chunks = self._create_entity_chunks(process)
            all_chunks.extend(chunks)
            process_chunk_counts[process_id] = len(chunks)
            print(f"✓ Created {len(chunks)} chunks for process: {process_id}")
        
        if not all_chunks:
            raise ValueError("No chunks created from processes")
        
        # Store in Chroma
        if self.vector_store is None:
            self.vector_store = Chroma.from_documents(
                documents=all_chunks,
                embedding=self.embedding_model,
                persist_directory=self.persist_directory,
                collection_metadata={"hnsw:space": "cosine"}
            )
        else:
            # Add to existing store
            self.vector_store.add_documents(all_chunks)
        
        print(f"✓ Indexed {len(all_chunks)} total chunks into vector store")
        
        return {
            "indexed_processes": list(process_chunk_counts.keys()),
            "total_chunks": len(all_chunks),
            "details": process_chunk_counts
        }
    
    def search(
        self,
        query: str,
        process_ids: List[str],
        top_k: int = 5,
        min_similarity: float = 0.6
    ) -> List[Dict[str, Any]]:
        """
        Search for entities matching query within specified processes
        Returns ranked results with similarity scores
        """
        if self.vector_store is None:
            raise ValueError("Vector store not initialized. Index processes first.")
        
        # Search with metadata filtering for process_ids
        # Chroma filter syntax: {"process_id": {"$in": process_ids}}
        results = []
        
        for process_id in process_ids:
            # Search within this specific process
            docs_with_scores = self.vector_store.similarity_search_with_score(
                query=query,
                k=top_k * 2,  # Get more to filter
                filter={"process_id": process_id}
            )
            
            for doc, score in docs_with_scores:
                # Convert distance to similarity (Chroma returns distance, lower is better)
                # For cosine distance: similarity = 1 - distance
                similarity = 1 - score
                
                if similarity >= min_similarity:
                    # Extract entity data from metadata
                    entity_json = json.loads(doc.metadata.get("entity_json", "{}"))
                    
                    # Determine which field matched best
                    matched_field = self._determine_matched_field(query, entity_json)
                    
                    # Create snippet
                    text_snippet = doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content
                    
                    results.append({
                        "process_id": doc.metadata.get("process_id"),
                        "entity_id": doc.metadata.get("entity_id"),
                        "sequence": doc.metadata.get("sequence"),
                        "similarity_score": round(similarity, 4),
                        "entity_type": doc.metadata.get("entity_type"),
                        "name": doc.metadata.get("name"),
                        "lane": doc.metadata.get("lane"),
                        "matched_field": matched_field,
                        "text_snippet": text_snippet,
                        "full_entity": entity_json
                    })
        
        # Sort by similarity score (descending)
        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        # Return top_k results
        return results[:top_k]
    
    def _determine_matched_field(self, query: str, entity: Dict[str, Any]) -> str:
        """Simple heuristic to determine which field matched the query"""
        query_lower = query.lower()
        
        # Check name
        if "name" in entity and query_lower in entity["name"].lower():
            return "name"
        
        # Check original_text
        if "original_text" in entity and query_lower in entity["original_text"].lower():
            return "original_text"
        
        # Check lane
        if "lane" in entity and query_lower in entity["lane"].lower():
            return "lane"
        
        # Default
        return "semantic_match"
    
    
    def delete_db(self) -> Dict[str, Any]:
        """
        Delete the entire vector database and reinitialize
        Returns information about the deletion
        """
        import time
        import gc
        
        try:
            if not hasattr(self, 'chroma_client') or self.chroma_client is None:
                raise Exception("No active Chroma client found")
            
            # Get count before deletion
            count_before = 0
            try:
                if self.vector_store is not None:
                    count_before = self.vector_store._collection.count()
            except:
                pass
            
            try:
                # Try to delete the specific collection first
                self.chroma_client.delete_collection(name="process_search")
                print(f"✓ Deleted collection 'process_search' (removed {count_before} documents)")
                method_used = "delete_collection"
                
            except Exception as delete_error:
                # If delete_collection fails, try reset
                try:
                    self.chroma_client.reset()
                    print(f"✓ Reset database (removed {count_before} documents)")
                    method_used = "reset"
                except Exception as reset_error:
                    raise Exception(f"Could not delete collection or reset: {delete_error}, {reset_error}")
            
            # Clear vector store reference
            self.vector_store = None
            
            # Force garbage collection
            gc.collect()
            time.sleep(0.2)
            
            # Reinitialize with fresh collection
            self._init_vector_store()
            
            # Verify it's empty
            count_after = 0
            try:
                if self.vector_store is not None:
                    count_after = self.vector_store._collection.count()
            except:
                pass
            
            return {
                "deleted": True,
                "message": f"Vector database successfully cleared using {method_used}",
                "directory": self.persist_directory,
                "documents_removed": count_before,
                "documents_after": count_after
            }
                    
        except Exception as e:
            raise Exception(f"Failed to delete vector database: {str(e)}")
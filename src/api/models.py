"""
Pydantic models for API request/response validation
"""
from pydantic import BaseModel, Field, validator
from typing import Any, Dict, Optional, List
from src.comparator.schema import StructuralComparisonType


class ComparisonRequest(BaseModel):
    """Request model for single comparison"""
    process_a: Dict[str, Any] = Field(
        ..., 
        description="First process JSON object with 'entities' and 'flows'"
    )
    process_b: Dict[str, Any] = Field(
        ..., 
        description="Second process JSON object with 'entities' and 'flows'"
    )
    comparison_type: str = Field(
        ..., 
        description="Type of comparison: NodeEdgeAttribute or CommonSubprocessFlows"
    )
    show_plot: Optional[bool] = Field(
        False, 
        description="Whether to generate plots (for local debugging only)"
    )
    similarity_threshold: float = 0.7  
    dissimilarity_threshold: float = 0.5 

    class Config:
        json_schema_extra = {
            "example": {
                "process_a": {
                    "entities": [
                        {"id": "task_1", "type": "task", "name": "Review Document"}
                    ],
                    "flows": [
                        {"from": "task_1", "to": "task_2", "flow_type": "sequence"}
                    ]
                },
                "process_b": {
                    "entities": [
                        {"id": "task_5", "type": "task", "name": "Document Review"}
                    ],
                    "flows": [
                        {"from": "task_5", "to": "task_6", "flow_type": "sequence"}
                    ]
                },
                "comparison_type": "NodeEdgeAttribute",
                "show_plot": False,
                "similarity_threshold":  0.7,
                "dissimilarity_threshold": 0.5 
            }
        }


class ComparisonResponse(BaseModel):
    """Response model for successful comparison"""
    status: str = Field(default="success")
    comparison_type: str
    result: Any = Field(description="Comparison results")


class MultiComparisonRequest(BaseModel):
    """Request model for multiple comparison types on same process pair"""
    process_a: Dict[str, Any] = Field(..., description="First process JSON object")
    process_b: Dict[str, Any] = Field(..., description="Second process JSON object")
    comparison_types: List[str] = Field(
        ..., 
        description="List of comparison types to run"
    )
    show_plot: Optional[bool] = Field(False, description="Whether to generate plots")
    similarity_threshold: float = 0.7  
    dissimilarity_threshold: float = 0.5 
    
    @validator('comparison_types')
    def validate_comparison_types(cls, v):
        if not v:
            raise ValueError("comparison_types cannot be empty")
        valid_types = [t.name for t in StructuralComparisonType]
        for ct in v:
            if ct not in valid_types:
                raise ValueError(f"Invalid comparison_type: {ct}. Must be one of {valid_types}")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "process_a": {
                    "entities": [{"id": "task_1", "type": "task", "name": "Review Document"}],
                    "flows": [{"from": "task_1", "to": "task_2", "flow_type": "sequence"}]
                },
                "process_b": {
                    "entities": [{"id": "task_5", "type": "task", "name": "Document Review"}],
                    "flows": [{"from": "task_5", "to": "task_6", "flow_type": "sequence"}]
                },
                "comparison_types": ["NodeEdgeAttribute", "CommonSubprocessFlows"],
                "show_plot": False,
                "similarity_threshold":  0.7,
                "dissimilarity_threshold": 0.5 
            }
        }


class MultiComparisonResponse(BaseModel):
    """Response for multiple comparisons"""
    status: str = "success"
    results: Dict[str, Any] = Field(description="Results keyed by comparison type")
    
    


class ProcessIndexRequest(BaseModel):
    """Request to index one or more processes"""
    processes: List[Dict[str, Any]] = Field(
        ..., 
        description="List of process JSON objects to index"
    )
    
    @validator('processes')
    def validate_processes(cls, v):
        if not v:
            raise ValueError("processes list cannot be empty")
        for proc in v:
            if "process_id" not in proc:
                raise ValueError("Each process must have a 'process_id' field")
            if "entities" not in proc:
                raise ValueError("Each process must have an 'entities' field")
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "processes": [
                    {
                        "process_id": "PATP-001",
                        "process_name": "Client Asset Transfer",
                        "entities": [
                            {
                                "id": "task_1",
                                "sequence": 1,
                                "type": "task",
                                "name": "Review Document",
                                "original_text": "Review the client documentation..."
                            }
                        ]
                    }
                ]
            }
        }


class ProcessIndexResponse(BaseModel):
    """Response after indexing processes"""
    status: str = "success"
    indexed_processes: List[str] = Field(description="List of indexed process IDs")
    total_chunks: int = Field(description="Total chunks created")
    details: Dict[str, int] = Field(description="Chunks per process")


class ProcessSearchRequest(BaseModel):
    """Request to search across processes"""
    query: str = Field(..., description="Search query/keywords")
    process_ids: List[str] = Field(
        ..., 
        description="List of process IDs to search within"
    )
    top_k: int = Field(
        default=5, 
        ge=1, 
        le=20,
        description="Number of top results to return"
    )
    min_similarity: float = Field(
        default=0.6,
        ge=0.0,
        le=1.0,
        description="Minimum similarity score threshold"
    )
    search_fields: List[str] = Field(
        default=["name", "original_text", "lane"],
        description="Fields to search in"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "compliance review",
                "process_ids": ["PATP-001", "PATP-002"],
                "top_k": 5,
                "min_similarity": 0.6,
                "search_fields": ["name", "original_text", "lane"]
            }
        }


class SearchResult(BaseModel):
    """Individual search result"""
    process_id: str
    entity_id: str
    sequence: int
    similarity_score: float
    entity_type: str
    name: str
    lane: Optional[str] = None
    matched_field: str
    text_snippet: str
    full_entity: Optional[Dict[str, Any]] = None


class ProcessSearchResponse(BaseModel):
    """Response from search endpoint"""
    status: str = "success"
    query: str
    total_results: int
    searched_processes: List[str]
    results: List[SearchResult]
    

class DeleteDatabaseResponse(BaseModel):
    """Response model for database deletion"""
    status: str
    deleted: bool
    message: str
    directory: str
    
    
    
    
    
# Add this to your existing models.py
from pydantic import BaseModel
from typing import Optional

class BIANComparisonRequest(BaseModel):
    process_a: dict                        # Your BPMN JSON
    comparison_type: str = "NODE_EDGE_ATTRIBUTE"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    bian_process_code: Optional[str] = None   # e.g. "BP_CustomerOnboarding"
    bian_capability_code: Optional[str] = None
    show_plot: bool = False
    similarity_threshold: float = 0.65
    dissimilarity_threshold: float = 0.45
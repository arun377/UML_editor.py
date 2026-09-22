from fastapi import APIRouter, HTTPException
import logging

from src.api.models import DeleteDatabaseResponse, ProcessIndexRequest, ProcessIndexResponse, ProcessSearchRequest, ProcessSearchResponse, SearchResult
from src.api.service import ProcessSearchService

logger = logging.getLogger(__name__)

# Initialize search service (singleton)
search_service = ProcessSearchService(persist_directory="db/process_search_db")

# Create router
search_router = APIRouter(prefix="/api/search", tags=["Process Search"])


@search_router.post(
    "/index",
    response_model=ProcessIndexResponse,
    summary="Index processes for semantic search"
)
async def index_processes(request: ProcessIndexRequest):
    """
    Index one or more business processes into the vector database.
    Each process is stored separately and can be searched independently.
    
    
    """
    try:
        logger.info(f"Indexing {len(request.processes)} processes")
        
        result = search_service.index_processes(request.processes)
        
        logger.info(f"Successfully indexed {result['total_chunks']} chunks")
        
        return ProcessIndexResponse(
            status="success",
            indexed_processes=result["indexed_processes"],
            total_chunks=result["total_chunks"],
            details=result["details"]
        )
        
    except Exception as e:
        logger.error(f"Indexing failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Indexing failed: {str(e)}"
        )


@search_router.post(
    "/query",
    response_model=ProcessSearchResponse,
    summary="Search for entities across processes"
)
async def search_processes(request: ProcessSearchRequest):
    """
    Perform semantic search across one or more indexed processes.
    Returns ranked entities that match the search query.
    
    
    """
    try:
        logger.info(f"Searching for '{request.query}' in {len(request.process_ids)} processes")
        
        results = search_service.search(
            query=request.query,
            process_ids=request.process_ids,
            top_k=request.top_k,
            min_similarity=request.min_similarity
        )
        
        logger.info(f"Found {len(results)} matching entities")
        
        # Convert to response model
        search_results = [SearchResult(**r) for r in results]
        
        return ProcessSearchResponse(
            status="success",
            query=request.query,
            total_results=len(search_results),
            searched_processes=request.process_ids,
            results=search_results
        )
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Search failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Search failed: {str(e)}"
        )
        
        


@search_router.delete(
    "/db",
    response_model=DeleteDatabaseResponse,
    summary="Delete entire vector database"
)
async def delete_database():
    """
    Delete the entire vector database and reinitialize it.
    This will remove all indexed processes and their embeddings.
    
    
    """
    try:
        logger.warning("Deleting vector database - this action is irreversible")
        
        result = search_service.delete_db()
        
        logger.info(f"Database deletion completed: {result['message']}")
        
        return DeleteDatabaseResponse(
            status="success",
            deleted=result["deleted"],
            message=result["message"],
            directory=result["directory"]
        )
        
    except Exception as e:
        logger.error(f"Database deletion failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Database deletion failed: {str(e)}"
        )



# @search_router.get("/health", tags=["Health"])
# async def search_health():
#     """Check if search service is healthy"""
#     try:
#         # Simple check - vector store initialized
#         is_healthy = search_service.vector_store is not None
#         return {
#             "status": "healthy" if is_healthy else "not_initialized",
#             "vector_store_ready": is_healthy
#         }
#     except Exception as e:
#         return {
#             "status": "unhealthy",
#             "error": str(e)
#         }
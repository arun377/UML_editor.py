"""
FastAPI application for Process Comparison API
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
import traceback
import logging

from .models import (
    ComparisonRequest,
    ComparisonResponse,
    MultiComparisonRequest,
    MultiComparisonResponse
)

from src.comparator import StructuralComparator
from src.comparator.schema import StructuralComparisonType
from src.api.router import search_router
from src.extractors import BIANOntologyExtractor
from src.api.models import BIANComparisonRequest



# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Process Comparator API",
    description="API for comparing business processes using structural analysis",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - API information"""
    return {
        "service": "Process Comparator API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "single_comparison": "/api/compare",
            "multi_comparison": "/api/compare/multi"
        }
    }


@app.post(
    "/api/compare", 
    response_model=ComparisonResponse,
    tags=["Comparison"],
    summary="Compare two processes with a single comparison type"
)
async def compare_processes(request: ComparisonRequest):
    """
    Compare two business processes using a single comparison method
    
    
    """
    try:
        logger.info(f"Received comparison request: {request.comparison_type}")
        
        # Validate comparison type
        try:
            comparison_type = StructuralComparisonType[request.comparison_type]
        except KeyError:
            available_types = [t.name for t in StructuralComparisonType]
            raise HTTPException(
                status_code=400,
                detail={
                    "message": f"Invalid comparison_type: '{request.comparison_type}'",
                    "available_types": available_types
                }
            )
        
        # Validate process structure
        for process_name, process_data in [("process_a", request.process_a), ("process_b", request.process_b)]:
            if "entities" not in process_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"{process_name} must contain 'entities' field"
                )
            if "flows" not in process_data:
                raise HTTPException(
                    status_code=400,
                    detail=f"{process_name} must contain 'flows' field"
                )
        
        # Create comparator and run comparison
        logger.info("Creating comparator...")
        comparator = StructuralComparator(
            process_list=[request.process_a, request.process_b],
            structural_comparision_type=comparison_type,
            show_plot=request.show_plot,
            similarity_threshold=request.similarity_threshold, 
            dissimilarity_threshold=request.dissimilarity_threshold,
        )
        
        logger.info("Running comparison...")
        result = comparator.compare()
        logger.info("Comparison completed successfully")
        
        return ComparisonResponse(
            status="success",
            comparison_type=request.comparison_type,
            result=result.output
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Comparison failed: {str(e)}")
        logger.error(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "message": f"Comparison failed: {str(e)}",
                "traceback": traceback.format_exc()
            }
        )


@app.post(
    "/api/compare/multi",
    response_model=MultiComparisonResponse,
    tags=["Comparison"],
    summary="Run multiple comparison types on a single process pair"
)
async def compare_processes_multi(request: MultiComparisonRequest):
    """
    Run multiple comparison types on the same process pair
    
    
    """
    try:
        logger.info(f"Received multi-comparison request: {request.comparison_types}")
        
        results = {}
        
        for comparison_type_str in request.comparison_types:
            try:
                logger.info(f"Running {comparison_type_str} comparison...")
                
                comparison_type = StructuralComparisonType[comparison_type_str]
                
                # Create comparator
                comparator = StructuralComparator(
                    process_list=[request.process_a, request.process_b],
                    structural_comparision_type=comparison_type,
                    show_plot=request.show_plot,
                    similarity_threshold=request.similarity_threshold, 
                    dissimilarity_threshold=request.dissimilarity_threshold,
                )
                
                # Run comparison
                result = comparator.compare()
                
                results[comparison_type_str] = {
                    "status": "success",
                    "result": result.output
                }
                
                logger.info(f"{comparison_type_str} comparison completed")
                
            except Exception as e:
                logger.error(f"{comparison_type_str} comparison failed: {str(e)}")
                results[comparison_type_str] = {
                    "status": "error",
                    "message": str(e),
                    "traceback": traceback.format_exc()
                }
        
        return MultiComparisonResponse(
            status="success",
            results=results
        )
        
    except Exception as e:
        logger.error(f"Multi-comparison failed: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail={
                "message": f"Multi-comparison failed: {str(e)}",
                "traceback": traceback.format_exc()
            }
        )
        

app.include_router(search_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
    
    
    
    
    
    
    
# ── BIAN endpoints ────────────────────────────────────────

@app.get("/api/bian/processes", tags=["BIAN"])
async def list_bian_processes(
    neo4j_uri:      str = "bolt://localhost:7687",
    neo4j_user:     str = "neo4j",
    neo4j_password: str = "password"
):
    """List all BIAN processes available in the Neo4j ontology graph."""
    ext = BIANOntologyExtractor(neo4j_uri, neo4j_user, neo4j_password)
    try:
        return {"processes": ext.list_processes()}
    finally:
        ext.close()


@app.get("/api/bian/process/{process_code}", tags=["BIAN"])
async def get_bian_process_details(
    process_code: str,
    capability_code: Optional[str] = None,
    neo4j_uri: str = "bolt://localhost:7687",
    neo4j_user: str = "neo4j",
    neo4j_password: str = "password"
):
    """Return the full extracted JSON for one BIAN process."""
    ext = BIANOntologyExtractor(neo4j_uri, neo4j_user, neo4j_password)
    try:
        bian_process = ext.extract_process(
            process_code=process_code,
            capability_code=capability_code
        )
    finally:
        ext.close()

    if not bian_process.get("entities"):
        raise HTTPException(
            status_code=404,
            detail=f"No activities found for process: '{process_code}'."
        )

    return bian_process


@app.post("/api/compare/bian", response_model=ComparisonResponse, tags=["BIAN"])
async def compare_bpmn_vs_bian(request: BIANComparisonRequest):
    """
    Compare your BPMN process JSON against a BIAN ontology process
    extracted live from Neo4j.
    """
    # 1. Extract BIAN process from Neo4j
    ext = BIANOntologyExtractor(
        request.neo4j_uri,
        request.neo4j_user,
        request.neo4j_password
    )
    try:
        bian_process = ext.extract_process(
            process_code=request.bian_process_code,
            capability_code=request.bian_capability_code
        )
    finally:
        ext.close()

    if not bian_process["entities"]:
        raise HTTPException(
            status_code=404,
            detail=f"No activities found for process: '{request.bian_process_code}'. "
                   f"Call GET /api/bian/processes to see available options."
        )

    # 2. Validate comparison type
    try:
        comparison_type = StructuralComparisonType[request.comparison_type]
    except KeyError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid comparison_type: '{request.comparison_type}'"
        )

    # 3. Run your existing comparator
    comparator = StructuralComparator(
        process_list=[request.process_a, bian_process],
        structural_comparision_type=comparison_type,
        show_plot=request.show_plot,
        similarity_threshold=request.similarity_threshold,
        dissimilarity_threshold=request.dissimilarity_threshold,
    )
    result = comparator.compare()

    return ComparisonResponse(
        status="success",
        comparison_type=request.comparison_type,
        result={
            **result.output,
            "bian_process_used":    bian_process["process_name"],
            "bian_entity_count":    len(bian_process["entities"]),
            "bian_flow_count":      len(bian_process["flows"]),
        }
    )
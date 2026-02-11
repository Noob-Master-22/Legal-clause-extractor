

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List
import logging
from contextlib import asynccontextmanager

from .extractors.legal_extractor import LegalClauseExtractor
from .models import ExtractedClauses
from .config import get_settings



# Global extractor instance
extractor: Optional[LegalClauseExtractor] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global extractor
    logger.info("Initializing Legal Clause Extractor...")
    extractor = LegalClauseExtractor()
    logger.info("Application startup complete")
    yield
    logger.info("Application shutdown")


# Initialize FastAPI app
settings = get_settings()
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="Production-grade legal clause extraction API using spaCy NLP",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class ExtractionRequest(BaseModel):
    """Request model for extraction endpoint."""
    text: str = Field(..., description="Legal text to analyze", min_length=10, max_length=100000)
    document_id: Optional[str] = Field(None, description="Optional document identifier")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "The agreement shall commence on 1 March 2025 and remain in force for 12 months. Early termination will incur a penalty of €5,000. The customer must provide written notice at least 30 days in advance.",
                "document_id": "contract_001"
            }
        }


class BatchExtractionRequest(BaseModel):
    """Request model for batch extraction."""
    texts: List[str] = Field(..., description="List of legal texts to analyze", min_items=1, max_items=100)
    
    class Config:
        json_schema_extra = {
            "example": {
                "texts": [
                    "The agreement shall commence on 1 March 2025...",
                    "Payment is due within 30 days of invoice..."
                ]
            }
        }


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    model_loaded: bool


# Error handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler."""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Internal server error occurred",
            "error": str(exc) if settings.DEBUG else "An error occurred"
        }
    )


# Endpoints
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint."""
    return {
        "message": "Legal Clause Extractor API",
        "version": settings.VERSION,
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy",
        version=settings.VERSION,
        model_loaded=extractor is not None
    )


@app.post("/extract", response_model=ExtractedClauses, tags=["Extraction"])
async def extract_clauses(request: ExtractionRequest):
    """
    Extract legal clauses from text.
    
    Extracts:
    - Dates (start, end, duration)
    - Obligations
    - Penalties
    - Notice periods
    - Monetary values
    
    Returns structured JSON with extracted entities and metadata.
    """
    if not extractor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Extractor not initialized"
        )
    
    try:
        result = extractor.extract(
            text=request.text,
            document_id=request.document_id
        )
        return result
    except Exception as e:
        logger.error(f"Extraction failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Extraction failed: {str(e)}"
        )


@app.post("/extract/batch", response_model=List[ExtractedClauses], tags=["Extraction"])
async def extract_clauses_batch(request: BatchExtractionRequest):
    """
    Extract clauses from multiple texts in batch.
    
    More efficient than multiple single requests.
    Maximum 100 texts per request.
    """
    if not extractor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Extractor not initialized"
        )
    
    try:
        results = extractor.extract_batch(request.texts)
        return results
    except Exception as e:
        logger.error(f"Batch extraction failed: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch extraction failed: {str(e)}"
        )


@app.get("/models/info", tags=["Models"])
async def model_info():
    """Get information about loaded NLP model."""
    if not extractor:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Extractor not initialized"
        )
    
    return {
        "model_name": extractor.model_name,
        "spacy_version": extractor.nlp.meta.get("version", "unknown"),
        "language": extractor.nlp.meta.get("lang", "unknown"),
        "pipeline_components": extractor.nlp.pipe_names,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=settings.DEBUG,
        workers=settings.API_WORKERS
    )

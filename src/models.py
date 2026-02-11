"""
Data models for legal clause extraction.
Production-grade Pydantic models with validation.
"""
from datetime import date, datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, field_validator
from decimal import Decimal


class MonetaryValue(BaseModel):
    """Represents a monetary amount with currency."""
    amount: Decimal = Field(..., description="Monetary amount")
    currency: str = Field(..., description="Currency code (EUR, USD, GBP, etc.)")
    raw_text: str = Field(..., description="Original text representation")

    class Config:
        json_encoders = {
            Decimal: lambda v: float(v)
        }


class DateRange(BaseModel):
    """Represents a date or date range."""
    start_date: Optional[date] = Field(None, description="Start date")
    end_date: Optional[date] = Field(None, description="End date")
    raw_text: str = Field(..., description="Original text representation")


class Obligation(BaseModel):
    """Represents a contractual obligation."""
    description: str = Field(..., description="Obligation description")
    party: Optional[str] = Field(None, description="Obligated party")
    deadline: Optional[date] = Field(None, description="Deadline if specified")
    raw_text: str = Field(..., description="Original text representation")


class Penalty(BaseModel):
    """Represents a penalty clause."""
    type: str = Field(..., description="Type of penalty (termination, late payment, etc.)")
    amount: Optional[MonetaryValue] = Field(None, description="Penalty amount if monetary")
    condition: str = Field(..., description="Condition triggering penalty")
    raw_text: str = Field(..., description="Original text representation")


class NoticePeriod(BaseModel):
    """Represents a notice period requirement."""
    days: int = Field(..., description="Number of days notice required")
    context: str = Field(..., description="Context (termination, renewal, etc.)")
    raw_text: str = Field(..., description="Original text representation")


class ExtractedClauses(BaseModel):
    """Complete extraction result for a legal document."""
    document_id: Optional[str] = Field(None, description="Unique document identifier")
    processed_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Extracted entities
    dates: List[DateRange] = Field(default_factory=list, description="Extracted dates")
    obligations: List[Obligation] = Field(default_factory=list, description="Extracted obligations")
    penalties: List[Penalty] = Field(default_factory=list, description="Extracted penalties")
    notice_periods: List[NoticePeriod] = Field(default_factory=list, description="Extracted notice periods")
    monetary_values: List[MonetaryValue] = Field(default_factory=list, description="All monetary values")
    
    # Simplified output for backwards compatibility
    start_date: Optional[date] = Field(None, description="Agreement start date")
    end_date: Optional[date] = Field(None, description="Agreement end date")
    duration_months: Optional[int] = Field(None, description="Agreement duration in months")
    termination_penalty: Optional[str] = Field(None, description="Termination penalty (simplified)")
    notice_period_days: Optional[int] = Field(None, description="Notice period in days")
    
    # Metadata
    confidence_scores: Dict[str, float] = Field(default_factory=dict, description="Confidence scores by entity type")
    raw_text: str = Field(..., description="Original input text")
    processing_time_ms: Optional[float] = Field(None, description="Processing time in milliseconds")

    @field_validator('duration_months')
    @classmethod
    def validate_duration(cls, v):
        """Validate duration is positive."""
        if v is not None and v <= 0:
            raise ValueError("Duration must be positive")
        return v

    @field_validator('notice_period_days')
    @classmethod
    def validate_notice_period(cls, v):
        """Validate notice period is positive."""
        if v is not None and v <= 0:
            raise ValueError("Notice period must be positive")
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "start_date": "2025-03-01",
                "duration_months": 12,
                "termination_penalty": "€5,000",
                "notice_period_days": 30,
                "obligations": ["written notice required"]
            }
        }

"""
Configuration management for legal clause extractor.
Environment-based configuration with sensible defaults.
"""
import os
from typing import Optional, Set
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings with environment variable support."""
    
    # Application
    APP_NAME: str = "Legal Clause Extractor"
    VERSION: str = "1.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    
    # SpaCy Configuration
    SPACY_MODEL: str = "en_core_web_lg"
    SPACY_DISABLE_COMPONENTS: Set[str] = set()
    MAX_TEXT_LENGTH: int = 1000000  # 1M characters
    
    # Extraction Thresholds
    MIN_CONFIDENCE_SCORE: float = 0.65
    DATE_CONFIDENCE_THRESHOLD: float = 0.7
    MONEY_CONFIDENCE_THRESHOLD: float = 0.8
    
    # Pattern Matching
    ENABLE_RULE_BASED: bool = True
    ENABLE_ML_BASED: bool = True
    
    # Performance
    BATCH_SIZE: int = 50
    N_PROCESS: int = 1  # Number of processes for batch processing
    
    # API Settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    API_WORKERS: int = 4
    CORS_ORIGINS: list = ["*"]
    
    # Cache Settings
    ENABLE_CACHING: bool = True
    CACHE_TTL_SECONDS: int = 3600
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


# Regex patterns for extraction
PATTERNS = {
    "date": [
        r"\b\d{1,2}\s+(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b",
        r"\b\d{4}-\d{2}-\d{2}\b",
        r"\b\d{1,2}/\d{1,2}/\d{4}\b",
    ],
    "duration": [
        r"\b(\d+)\s*(?:month|months)\b",
        r"\b(\d+)\s*(?:year|years)\b",
        r"\b(\d+)\s*(?:day|days)\b",
    ],
    "money": [
        r"(?:€|EUR)\s*[\d,]+(?:\.\d{2})?",
        r"(?:\$|USD)\s*[\d,]+(?:\.\d{2})?",
        r"(?:£|GBP)\s*[\d,]+(?:\.\d{2})?",
        r"[\d,]+(?:\.\d{2})?\s*(?:euros|dollars|pounds)",
    ],
    "notice_period": [
        r"(\d+)\s*days?\s*(?:notice|in advance|prior notice)",
        r"notice\s*(?:of|period)\s*(\d+)\s*days?",
    ],
    "penalty": [
        r"penalty\s*of\s*(?:€|EUR|\$|USD|£|GBP)\s*[\d,]+",
        r"(?:termination|cancellation)\s*(?:fee|penalty|charge)",
        r"incur\s*a\s*penalty",
    ],
    "obligation": [
        r"(?:must|shall|required to|obligated to)\s+([^.]+)",
        r"(?:customer|client|party|vendor)\s+(?:must|shall)\s+([^.]+)",
    ],
}


# Entity labels for spaCy
ENTITY_LABELS = {
    "DATE": "date",
    "MONEY": "monetary_value",
    "CARDINAL": "number",
    "ORDINAL": "order",
    "PERCENT": "percentage",
    "QUANTITY": "quantity",
}


# Keywords for context detection
KEYWORDS = {
    "termination": ["terminate", "termination", "cancel", "cancellation", "early termination"],
    "renewal": ["renew", "renewal", "extend", "extension"],
    "payment": ["payment", "pay", "invoice", "fee", "charge"],
    "notice": ["notice", "notification", "inform", "notify"],
    "obligation": ["must", "shall", "required", "obligated", "duty", "responsibility"],
    "penalty": ["penalty", "fine", "fee", "charge", "forfeit", "damages"],
}

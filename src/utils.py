"""
Utility functions for text processing and entity extraction.
Production-grade helpers with comprehensive error handling.
"""
import re
from datetime import datetime, date
from typing import Optional, List, Tuple, Dict
from dateutil import parser as date_parser
from decimal import Decimal, InvalidOperation
import logging

logger = logging.getLogger(__name__)


def parse_date(text: str) -> Optional[date]:
    """
    Parse a date string into a date object.
    Handles multiple formats and edge cases.
    
    Args:
        text: Date string to parse
        
    Returns:
        Parsed date or None if parsing fails
    """
    if not text:
        return None
    
    try:
        # Try dateutil parser (handles most formats)
        parsed = date_parser.parse(text, fuzzy=True)
        return parsed.date()
    except (ValueError, TypeError, OverflowError) as e:
        logger.debug(f"Failed to parse date '{text}': {e}")
        return None


def parse_duration_to_months(text: str) -> Optional[int]:
    """
    Parse duration text into months.
    
    Args:
        text: Duration string (e.g., "12 months", "2 years", "90 days")
        
    Returns:
        Duration in months or None
    """
    text = text.lower()
    
    # Extract number
    number_match = re.search(r'(\d+)', text)
    if not number_match:
        return None
    
    number = int(number_match.group(1))
    
    # Determine unit
    if 'year' in text:
        return number * 12
    elif 'month' in text:
        return number
    elif 'day' in text:
        return max(1, number // 30)  # Approximate
    elif 'week' in text:
        return max(1, number // 4)  # Approximate
    
    return None


def parse_monetary_value(text: str) -> Optional[Tuple[Decimal, str]]:
    """
    Parse monetary value from text.
    
    Args:
        text: Text containing monetary value
        
    Returns:
        Tuple of (amount, currency) or None
    """
    # Currency symbols and codes
    currency_map = {
        '€': 'EUR', 'EUR': 'EUR',
        '$': 'USD', 'USD': 'USD',
        '£': 'GBP', 'GBP': 'GBP',
        '¥': 'JPY', 'JPY': 'JPY',
    }
    
    # Clean text
    text = text.strip()
    
    # Find currency
    currency = None
    for symbol, code in currency_map.items():
        if symbol in text:
            currency = code
            text = text.replace(symbol, '').strip()
            break
    
    if not currency:
        # Try to find currency in text
        for word in ['euros', 'euro', 'dollars', 'dollar', 'pounds', 'pound']:
            if word in text.lower():
                if 'euro' in word:
                    currency = 'EUR'
                elif 'dollar' in word:
                    currency = 'USD'
                elif 'pound' in word:
                    currency = 'GBP'
                break
    
    if not currency:
        currency = 'EUR'  # Default
    
    # Extract number
    # Remove all non-digit, non-decimal, non-comma characters
    number_text = re.sub(r'[^\d.,]', '', text)
    
    # Handle different decimal separators
    if ',' in number_text and '.' in number_text:
        # Determine which is decimal separator
        if number_text.rindex(',') > number_text.rindex('.'):
            # European format: 1.234,56
            number_text = number_text.replace('.', '').replace(',', '.')
        else:
            # US format: 1,234.56
            number_text = number_text.replace(',', '')
    elif ',' in number_text:
        # Could be either 1,234 or 1,23
        if len(number_text.split(',')[1]) == 2:
            # Likely decimal: 1,23
            number_text = number_text.replace(',', '.')
        else:
            # Likely thousands separator: 1,234
            number_text = number_text.replace(',', '')
    
    try:
        amount = Decimal(number_text)
        return (amount, currency)
    except (InvalidOperation, ValueError) as e:
        logger.debug(f"Failed to parse monetary value '{text}': {e}")
        return None


def extract_notice_period_days(text: str) -> Optional[int]:
    """
    Extract notice period in days from text.
    
    Args:
        text: Text containing notice period
        
    Returns:
        Number of days or None
    """
    # Look for patterns like "30 days notice", "notice of 30 days"
    patterns = [
        r'(\d+)\s*days?\s*(?:notice|in advance|prior notice)',
        r'notice\s*(?:of|period)\s*(?:of\s*)?(\d+)\s*days?',
        r'(\d+)\s*days?\s*prior',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return int(match.group(1))
    
    return None


def clean_text(text: str) -> str:
    """
    Clean and normalize text for processing.
    
    Args:
        text: Raw text
        
    Returns:
        Cleaned text
    """
    # Replace multiple spaces with single space
    text = re.sub(r'\s+', ' ', text)
    
    # Remove leading/trailing whitespace
    text = text.strip()
    
    return text


def split_sentences(text: str) -> List[str]:
    """
    Split text into sentences.
    
    Args:
        text: Input text
        
    Returns:
        List of sentences
    """
    # Simple sentence splitter (spaCy will do better)
    sentences = re.split(r'[.!?]+', text)
    return [s.strip() for s in sentences if s.strip()]


def get_context_window(text: str, position: int, window_size: int = 50) -> str:
    """
    Get context window around a position in text.
    
    Args:
        text: Input text
        position: Position in text
        window_size: Number of characters on each side
        
    Returns:
        Context window
    """
    start = max(0, position - window_size)
    end = min(len(text), position + window_size)
    return text[start:end]


def calculate_confidence(entity_type: str, context: str, patterns_matched: int) -> float:
    """
    Calculate confidence score for extracted entity.
    
    Args:
        entity_type: Type of entity
        context: Surrounding context
        patterns_matched: Number of patterns that matched
        
    Returns:
        Confidence score (0-1)
    """
    base_score = 0.5
    
    # Increase confidence based on patterns matched
    pattern_score = min(0.3, patterns_matched * 0.1)
    
    # Increase confidence based on context keywords
    context_score = 0.0
    from .config import KEYWORDS
    
    if entity_type in KEYWORDS:
        keywords_found = sum(1 for kw in KEYWORDS[entity_type] if kw in context.lower())
        context_score = min(0.2, keywords_found * 0.05)
    
    return min(1.0, base_score + pattern_score + context_score)

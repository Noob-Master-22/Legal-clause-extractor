"""
Main legal clause extractor using spaCy.
Production-grade NLP pipeline with comprehensive entity extraction.
"""
import time
import re
import logging
from typing import List, Optional, Dict, Any
from datetime import date, timedelta

import spacy
from spacy.language import Language
from spacy.tokens import Doc
from spacy.matcher import Matcher

from ..models import (
    ExtractedClauses, DateRange, Obligation, Penalty,
    NoticePeriod, MonetaryValue
)
from ..config import get_settings, PATTERNS, KEYWORDS
from ..utils import (
    parse_date, parse_duration_to_months, parse_monetary_value,
    extract_notice_period_days, clean_text, calculate_confidence
)

logger = logging.getLogger(__name__)


class LegalClauseExtractor:
    """
    Production-grade legal clause extractor using spaCy.
    
    Extracts dates, obligations, penalties, and other legal entities
    from unstructured legal text with high accuracy.
    """
    
    def __init__(self, model_name: Optional[str] = None):
        """
        Initialize the extractor with spaCy model.
        
        Args:
            model_name: SpaCy model name (defaults to config setting)
        """
        self.settings = get_settings()
        self.model_name = model_name or self.settings.SPACY_MODEL
        
        # Load spaCy model
        try:
            self.nlp = spacy.load(self.model_name)
            logger.info(f"Loaded spaCy model: {self.model_name}")
        except OSError:
            logger.warning(f"Model {self.model_name} not found. Downloading...")
            spacy.cli.download(self.model_name)
            self.nlp = spacy.load(self.model_name)
        
        # Configure pipeline
        self.nlp.max_length = self.settings.MAX_TEXT_LENGTH
        
        # Initialize matcher for pattern-based extraction
        self.matcher = Matcher(self.nlp.vocab)
        self._setup_patterns()
        
        logger.info("LegalClauseExtractor initialized successfully")
    
    def _setup_patterns(self):
        """Set up spaCy Matcher patterns for rule-based extraction."""
        
        # Pattern for obligations (must/shall + verb)
        obligation_pattern = [
            {"LOWER": {"IN": ["must", "shall", "required"]}},
            {"POS": "VERB", "OP": "?"},
            {"POS": {"NOT_IN": ["PUNCT"]}, "OP": "*"},
        ]
        self.matcher.add("OBLIGATION", [obligation_pattern])
        
        # Pattern for penalties
        penalty_pattern = [
            {"LOWER": {"IN": ["penalty", "fine", "fee", "charge"]}},
            {"LOWER": "of", "OP": "?"},
            {"LIKE_NUM": True, "OP": "?"},
        ]
        self.matcher.add("PENALTY", [penalty_pattern])
        
        # Pattern for notice requirements
        notice_pattern = [
            {"LIKE_NUM": True},
            {"LOWER": {"IN": ["day", "days"]}},
            {"LOWER": {"IN": ["notice", "advance", "prior"]}},
        ]
        self.matcher.add("NOTICE", [notice_pattern])
    
    def extract(self, text: str, document_id: Optional[str] = None) -> ExtractedClauses:
        """
        Extract legal clauses from text.
        
        Args:
            text: Input legal text
            document_id: Optional document identifier
            
        Returns:
            ExtractedClauses with all extracted entities
        """
        start_time = time.time()
        
        # Clean input
        text = clean_text(text)
        
        # Process with spaCy
        doc = self.nlp(text)
        
        # Extract entities
        dates = self._extract_dates(doc, text)
        obligations = self._extract_obligations(doc, text)
        penalties = self._extract_penalties(doc, text)
        notice_periods = self._extract_notice_periods(doc, text)
        monetary_values = self._extract_monetary_values(doc, text)
        
        # Calculate simplified fields
        start_date, end_date, duration_months = self._calculate_date_fields(dates, text)
        termination_penalty = self._get_termination_penalty(penalties)
        notice_period_days = self._get_primary_notice_period(notice_periods)
        
        # Calculate confidence scores
        confidence_scores = {
            "dates": self._average_confidence([d.raw_text for d in dates]),
            "obligations": 0.75,  # Rule-based, generally high confidence
            "penalties": self._average_confidence([p.raw_text for p in penalties]),
            "notice_periods": 0.85,  # Pattern-based, high confidence
        }
        
        processing_time = (time.time() - start_time) * 1000
        
        result = ExtractedClauses(
            document_id=document_id,
            raw_text=text,
            dates=dates,
            obligations=obligations,
            penalties=penalties,
            notice_periods=notice_periods,
            monetary_values=monetary_values,
            start_date=start_date,
            end_date=end_date,
            duration_months=duration_months,
            termination_penalty=termination_penalty,
            notice_period_days=notice_period_days,
            confidence_scores=confidence_scores,
            processing_time_ms=processing_time
        )
        
        logger.info(f"Extracted {len(obligations)} obligations, {len(penalties)} penalties, "
                   f"{len(dates)} dates in {processing_time:.2f}ms")
        
        return result
    
    def _extract_dates(self, doc: Doc, text: str) -> List[DateRange]:
        """Extract dates from document."""
        dates = []
        
        # Use spaCy's DATE entities
        for ent in doc.ents:
            if ent.label_ == "DATE":
                parsed = parse_date(ent.text)
                if parsed:
                    dates.append(DateRange(
                        start_date=parsed,
                        raw_text=ent.text
                    ))
        
        # Also check with regex patterns for common date formats
        for pattern in PATTERNS["date"]:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                parsed = parse_date(match.group(0))
                if parsed:
                    # Avoid duplicates
                    if not any(d.start_date == parsed for d in dates):
                        dates.append(DateRange(
                            start_date=parsed,
                            raw_text=match.group(0)
                        ))
        
        return dates
    
    def _extract_obligations(self, doc: Doc, text: str) -> List[Obligation]:
        """Extract obligations from document."""
        obligations = []
        seen_sentences = set()  # Track unique sentences
        
        # Use Matcher for pattern-based extraction
        matches = self.matcher(doc)
        
        for match_id, start, end in matches:
            if self.nlp.vocab.strings[match_id] == "OBLIGATION":
                span = doc[start:end]
                
                # Extract full sentence for context
                sent = span.sent
                sent_text = sent.text.strip()
                
                # Skip if we've already processed this sentence
                if sent_text in seen_sentences:
                    continue
                seen_sentences.add(sent_text)
                
                # Determine party (subject of the obligation)
                party = None
                for token in sent:
                    if token.dep_ == "nsubj" and token.pos_ in ["NOUN", "PROPN"]:
                        party = token.text
                        break
                
                obligation = Obligation(
                    description=sent_text,
                    party=party,
                    raw_text=span.text
                )
                obligations.append(obligation)
        
        # Additional regex-based extraction
        for pattern in PATTERNS["obligation"]:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                description = match.group(0)
                
                # Avoid duplicates
                if not any(description.lower() in o.description.lower() for o in obligations):
                    obligations.append(Obligation(
                        description=description,
                        raw_text=description
                    ))
        
        return obligations
    
    def _extract_penalties(self, doc: Doc, text: str) -> List[Penalty]:
        """Extract penalty clauses from document."""
        penalties = []
        seen_sentences = set()
        
        # Use Matcher
        matches = self.matcher(doc)
        
        for match_id, start, end in matches:
            if self.nlp.vocab.strings[match_id] == "PENALTY":
                span = doc[start:end]
                sent = span.sent
                sent_text = sent.text.strip()
                
                if sent_text in seen_sentences:
                    continue
                seen_sentences.add(sent_text)
                
                # Look for monetary value in the sentence
                amount = None
                for ent in sent.ents:
                    if ent.label_ == "MONEY":
                        parsed_money = parse_monetary_value(ent.text)
                        if parsed_money:
                            amount = MonetaryValue(
                                amount=parsed_money[0],
                                currency=parsed_money[1],
                                raw_text=ent.text
                            )
                        break
                
                # Determine penalty type
                penalty_type = "general"
                if any(kw in sent_text.lower() for kw in KEYWORDS["termination"]):
                    penalty_type = "termination"
                elif any(kw in sent_text.lower() for kw in KEYWORDS["payment"]):
                    penalty_type = "late_payment"
                
                penalty = Penalty(
                    type=penalty_type,
                    amount=amount,
                    condition=sent_text,
                    raw_text=span.text
                )
                penalties.append(penalty)
        
        return penalties
    
    def _extract_notice_periods(self, doc: Doc, text: str) -> List[NoticePeriod]:
        """Extract notice period requirements."""
        notice_periods = []
        
        # Use Matcher
        matches = self.matcher(doc)
        
        for match_id, start, end in matches:
            if self.nlp.vocab.strings[match_id] == "NOTICE":
                span = doc[start:end]
                
                days = extract_notice_period_days(span.text)
                if days:
                    # Determine context
                    context = "general"
                    sent = span.sent.text.lower()
                    if any(kw in sent for kw in KEYWORDS["termination"]):
                        context = "termination"
                    elif any(kw in sent for kw in KEYWORDS["renewal"]):
                        context = "renewal"
                    
                    notice_periods.append(NoticePeriod(
                        days=days,
                        context=context,
                        raw_text=span.text
                    ))
        
        # Regex-based extraction
        for pattern in PATTERNS["notice_period"]:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                days = extract_notice_period_days(match.group(0))
                if days and not any(np.days == days for np in notice_periods):
                    notice_periods.append(NoticePeriod(
                        days=days,
                        context="general",
                        raw_text=match.group(0)
                    ))
        
        return notice_periods
    
    def _extract_monetary_values(self, doc: Doc, text: str) -> List[MonetaryValue]:
        """Extract all monetary values."""
        values = []
        
        # Use spaCy's MONEY entities
        for ent in doc.ents:
            if ent.label_ == "MONEY":
                parsed = parse_monetary_value(ent.text)
                if parsed:
                    values.append(MonetaryValue(
                        amount=parsed[0],
                        currency=parsed[1],
                        raw_text=ent.text
                    ))
        
        # Regex-based extraction
        for pattern in PATTERNS["money"]:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                parsed = parse_monetary_value(match.group(0))
                if parsed:
                    # Avoid duplicates
                    if not any(v.raw_text == match.group(0) for v in values):
                        values.append(MonetaryValue(
                            amount=parsed[0],
                            currency=parsed[1],
                            raw_text=match.group(0)
                        ))
        
        return values
    
    def _calculate_date_fields(self, dates: List[DateRange], text: str) -> tuple:
        """Calculate start date, end date, and duration."""
        start_date = None
        end_date = None
        duration_months = None
        
        # Look for "commence" or "start" keywords
        text_lower = text.lower()
        
        # Find start date
        for keyword in ["commence", "commences", "start", "starts", "effective"]:
            if keyword in text_lower:
                # Find the date closest to this keyword
                keyword_pos = text_lower.find(keyword)
                closest_date = None
                min_distance = float('inf')
                
                for dr in dates:
                    if dr.start_date:
                        date_pos = text.find(dr.raw_text)
                        distance = abs(date_pos - keyword_pos)
                        if distance < min_distance and distance < 100:
                            min_distance = distance
                            closest_date = dr.start_date
                
                if closest_date:
                    start_date = closest_date
                    break
        
        # If no start date found, use first date
        if not start_date and dates:
            start_date = dates[0].start_date
        
        # Extract duration
        for pattern in PATTERNS["duration"]:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                duration_months = parse_duration_to_months(match.group(0))
                break
        
        # Calculate end date if we have start date and duration
        if start_date and duration_months:
            # Approximate: assume 30 days per month
            end_date = start_date + timedelta(days=duration_months * 30)
        
        return start_date, end_date, duration_months
    
    def _get_termination_penalty(self, penalties: List[Penalty]) -> Optional[str]:
        """Get the termination penalty in simplified format."""
        for penalty in penalties:
            if penalty.type == "termination" and penalty.amount:
                return f"{penalty.amount.currency} {float(penalty.amount.amount):,.2f}"
        
        # Fallback: any penalty with amount
        for penalty in penalties:
            if penalty.amount:
                return f"{penalty.amount.currency} {float(penalty.amount.amount):,.2f}"
        
        return None
    
    def _get_primary_notice_period(self, notice_periods: List[NoticePeriod]) -> Optional[int]:
        """Get the primary notice period (prefer termination context)."""
        # Prefer termination context
        for np in notice_periods:
            if np.context == "termination":
                return np.days
        
        # Otherwise return first
        if notice_periods:
            return notice_periods[0].days
        
        return None
    
    def _average_confidence(self, items: List[str]) -> float:
        """Calculate average confidence for a list of items."""
        if not items:
            return 0.0
        return 0.8  # Placeholder - could be more sophisticated
    
    def extract_batch(self, texts: List[str]) -> List[ExtractedClauses]:
        """
        Extract clauses from multiple texts efficiently.
        
        Args:
            texts: List of input texts
            
        Returns:
            List of ExtractedClauses
        """
        return [self.extract(text, document_id=f"doc_{i}") for i, text in enumerate(texts)]

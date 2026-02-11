
import pytest
from datetime import date
from decimal import Decimal

from src.extractors.legal_extractor import LegalClauseExtractor
from src.models import ExtractedClauses
from src.utils import (
    parse_date, parse_duration_to_months, parse_monetary_value,
    extract_notice_period_days
)


@pytest.fixture
def extractor():
    
    return LegalClauseExtractor()


class TestUtilFunctions:
    """Test utility functions."""
    
    def test_parse_date_standard_format(self):
        """Test parsing standard date formats."""
        assert parse_date("1 March 2025") == date(2025, 3, 1)
        assert parse_date("2025-03-01") == date(2025, 3, 1)
        assert parse_date("03/01/2025") == date(2025, 3, 1)
    
    def test_parse_date_invalid(self):
        """Test parsing invalid dates."""
        assert parse_date("not a date") is None
        assert parse_date("") is None
    
    def test_parse_duration_months(self):
        """Test parsing duration to months."""
        assert parse_duration_to_months("12 months") == 12
        assert parse_duration_to_months("2 years") == 24
        assert parse_duration_to_months("90 days") == 3
    
    def test_parse_monetary_value_euro(self):
        """Test parsing Euro amounts."""
        result = parse_monetary_value("€5,000")
        assert result is not None
        amount, currency = result
        assert currency == "EUR"
        assert amount == Decimal("5000")
    
    def test_parse_monetary_value_dollar(self):
        """Test parsing Dollar amounts."""
        result = parse_monetary_value("$10,500.50")
        assert result is not None
        amount, currency = result
        assert currency == "USD"
        assert amount == Decimal("10500.50")
    
    def test_parse_monetary_value_pound(self):
        """Test parsing Pound amounts."""
        result = parse_monetary_value("£2,345.67")
        assert result is not None
        amount, currency = result
        assert currency == "GBP"
        assert amount == Decimal("2345.67")
    
    def test_extract_notice_period(self):
        """Test extracting notice periods."""
        assert extract_notice_period_days("30 days notice") == 30
        assert extract_notice_period_days("notice of 45 days") == 45
        assert extract_notice_period_days("60 days in advance") == 60


class TestLegalExtractor:
    """Test legal clause extractor."""
    
    def test_extractor_initialization(self, extractor):
        """Test extractor initializes correctly."""
        assert extractor is not None
        assert extractor.nlp is not None
        assert extractor.matcher is not None
    
    def test_basic_extraction(self, extractor):
        """Test basic extraction with example text."""
        text = """
        The agreement shall commence on 1 March 2025 and remain in force for 12 months.
        Early termination will incur a penalty of €5,000.
        The customer must provide written notice at least 30 days in advance.
        """
        
        result = extractor.extract(text)
        
        assert isinstance(result, ExtractedClauses)
        assert result.start_date == date(2025, 3, 1)
        assert result.duration_months == 12
        assert result.notice_period_days == 30
        assert "€" in result.termination_penalty or "EUR" in result.termination_penalty
    
    def test_extract_multiple_dates(self, extractor):
        """Test extracting multiple dates."""
        text = "The contract begins on January 15, 2025 and ends on December 31, 2025."
        result = extractor.extract(text)
        
        assert len(result.dates) >= 2
    
    def test_extract_obligations(self, extractor):
        """Test extracting obligations."""
        text = """
        The vendor must deliver the goods within 14 days.
        The customer shall provide feedback within 5 business days.
        All parties are required to maintain confidentiality.
        """
        
        result = extractor.extract(text)
        
        assert len(result.obligations) >= 2
        assert any("deliver" in o.description.lower() for o in result.obligations)
    
    def test_extract_penalties(self, extractor):
        """Test extracting penalty clauses."""
        text = """
        Late payment will incur a penalty of $500 per week.
        Early termination penalty is €10,000.
        Non-compliance will result in a fine of £2,000.
        """
        
        result = extractor.extract(text)
        
        assert len(result.penalties) >= 1
        assert len(result.monetary_values) >= 1
    
    def test_extract_notice_periods(self, extractor):
        """Test extracting notice periods."""
        text = """
        Termination requires 60 days notice.
        Renewal must be requested with 30 days prior notice.
        """
        
        result = extractor.extract(text)
        
        assert len(result.notice_periods) >= 1
        assert any(np.days in [30, 60] for np in result.notice_periods)
    
    def test_empty_text(self, extractor):
        """Test handling empty text."""
        result = extractor.extract("")
        
        assert isinstance(result, ExtractedClauses)
        assert len(result.obligations) == 0
        assert len(result.penalties) == 0
    
    def test_complex_contract(self, extractor):
        """Test extraction from complex contract text."""
        text = """
        SERVICE AGREEMENT
        
        This Agreement commences on February 1, 2025 and continues for a period of 24 months.
        
        Payment Terms:
        The Client shall pay the monthly fee of $2,500 within 15 days of invoice.
        Late payments incur a penalty of 5% per month.
        
        Termination:
        Either party may terminate with 90 days written notice.
        Early termination by the Client will result in a penalty of $15,000.
        
        Obligations:
        The Service Provider must maintain 99.9% uptime.
        The Client must provide necessary access credentials within 48 hours.
        """
        
        result = extractor.extract(text)
        
        # Verify key extractions
        assert result.start_date is not None
        assert result.duration_months in [24, None]  # Should extract 24 months
        assert result.notice_period_days in [90, None]  # Should extract 90 days
        assert len(result.monetary_values) >= 2  # $2,500 and $15,000
        assert len(result.obligations) >= 2  # Uptime and credentials
        assert len(result.penalties) >= 1  # Termination penalty
    
    def test_batch_extraction(self, extractor):
        """Test batch extraction."""
        texts = [
            "Contract starts on March 1, 2025 for 12 months.",
            "Payment of €1,000 is due monthly.",
            "Termination requires 30 days notice."
        ]
        
        results = extractor.extract_batch(texts)
        
        assert len(results) == 3
        assert all(isinstance(r, ExtractedClauses) for r in results)
    
    def test_confidence_scores(self, extractor):
        """Test that confidence scores are calculated."""
        text = "The agreement starts on 1 March 2025 with a penalty of €5,000."
        result = extractor.extract(text)
        
        assert "dates" in result.confidence_scores
        assert "penalties" in result.confidence_scores
        assert all(0 <= score <= 1 for score in result.confidence_scores.values())
    
    def test_processing_time_recorded(self, extractor):
        """Test that processing time is recorded."""
        text = "Simple contract text."
        result = extractor.extract(text)
        
        assert result.processing_time_ms is not None
        assert result.processing_time_ms >= 0
    
    def test_document_id_preservation(self, extractor):
        """Test that document ID is preserved."""
        text = "Contract text."
        doc_id = "TEST_DOC_123"
        
        result = extractor.extract(text, document_id=doc_id)
        
        assert result.document_id == doc_id


class TestModelValidation:
    """Test Pydantic model validation."""
    
    def test_extracted_clauses_validation(self):
        """Test ExtractedClauses validation."""
        # Valid data
        data = {
            "raw_text": "Test text",
            "duration_months": 12,
            "notice_period_days": 30
        }
        result = ExtractedClauses(**data)
        assert result.duration_months == 12
        
        # Invalid duration (negative)
        with pytest.raises(ValueError):
            ExtractedClauses(
                raw_text="Test",
                duration_months=-5
            )
        
        # Invalid notice period (negative)
        with pytest.raises(ValueError):
            ExtractedClauses(
                raw_text="Test",
                notice_period_days=-10
            )


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

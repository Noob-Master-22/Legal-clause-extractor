#!/usr/bin/env python3
"""
Demo script showing the Legal Clause Extractor in action.
Demonstrates the exact example from the requirements.
"""
import json
from src.extractors.legal_extractor import LegalClauseExtractor


def print_separator():
    print("\n" + "=" * 80 + "\n")


def demo_basic_extraction():
    """Demo with the exact example from requirements."""
    print_separator()
    print("🎯 LEGAL CLAUSE EXTRACTOR - DEMO")
    print_separator()
    
    # The exact example from requirements
    input_text = """
    The agreement shall commence on 1 March 2025 and remain in force for 12 months.
    Early termination will incur a penalty of €5,000.
    The customer must provide written notice at least 30 days in advance.
    """
    
    print("📄 INPUT TEXT:")
    print(input_text.strip())
    print_separator()
    
    # Initialize extractor
    print("🔧 Initializing spaCy-based Legal Clause Extractor...")
    extractor = LegalClauseExtractor()
    print("✅ Extractor initialized successfully!")
    print_separator()
    
    # Extract
    print("🔍 Extracting legal clauses...")
    result = extractor.extract(input_text)
    print(f"✅ Extraction completed in {result.processing_time_ms:.2f}ms")
    print_separator()
    
    # Show simplified output (as per requirements)
    print("📊 STRUCTURED JSON OUTPUT (Simplified):")
    simplified = {
        "start_date": result.start_date.isoformat() if result.start_date else None,
        "duration_months": result.duration_months,
        "termination_penalty": result.termination_penalty,
        "notice_period_days": result.notice_period_days,
        "obligations": [o.description for o in result.obligations]
    }
    print(json.dumps(simplified, indent=2))
    print_separator()
    
    # Show detailed output
    print("🔍 DETAILED EXTRACTION RESULTS:")
    print(f"\n📅 DATES:")
    print(f"  Start Date: {result.start_date}")
    print(f"  End Date: {result.end_date}")
    print(f"  Duration: {result.duration_months} months")
    
    print(f"\n⚠️ PENALTIES ({len(result.penalties)} found):")
    for i, penalty in enumerate(result.penalties, 1):
        print(f"  {i}. Type: {penalty.type}")
        if penalty.amount:
            print(f"     Amount: {penalty.amount.currency} {float(penalty.amount.amount):,.2f}")
        print(f"     Condition: {penalty.condition[:80]}...")
    
    print(f"\n📋 OBLIGATIONS ({len(result.obligations)} found):")
    for i, obligation in enumerate(result.obligations, 1):
        print(f"  {i}. {obligation.description[:80]}...")
        if obligation.party:
            print(f"     Party: {obligation.party}")
    
    print(f"\n⏰ NOTICE PERIODS ({len(result.notice_periods)} found):")
    for i, notice in enumerate(result.notice_periods, 1):
        print(f"  {i}. {notice.days} days ({notice.context})")
    
    print(f"\n💰 MONETARY VALUES ({len(result.monetary_values)} found):")
    for i, value in enumerate(result.monetary_values, 1):
        print(f"  {i}. {value.currency} {float(value.amount):,.2f} ({value.raw_text})")
    
    print_separator()
    print("📈 CONFIDENCE SCORES:")
    for entity_type, score in result.confidence_scores.items():
        bars = "█" * int(score * 20)
        print(f"  {entity_type:20s}: {bars:20s} {score:.2%}")
    
    print_separator()


def demo_complex_contract():
    """Demo with a more complex contract."""
    print_separator()
    print("🎯 COMPLEX CONTRACT DEMO")
    print_separator()
    
    complex_text = """
    SERVICE AGREEMENT
    
    This Service Agreement ("Agreement") is entered into on February 15, 2025,
    between TechCorp Inc. ("Provider") and ClientCo Ltd. ("Client").
    
    1. TERM AND TERMINATION
    This Agreement shall commence on March 1, 2025, and continue for a period of 
    24 months. Either party may terminate this Agreement with 90 days written notice.
    Early termination by the Client will result in a termination fee of $15,000.
    
    2. PAYMENT TERMS
    The Client shall pay a monthly fee of $2,500 USD within 15 days of invoice.
    Late payments will incur a penalty of 5% per month, up to a maximum of €1,000.
    
    3. OBLIGATIONS
    The Provider must maintain a service uptime of at least 99.9%.
    The Client must provide necessary access credentials within 48 hours of request.
    Both parties shall maintain strict confidentiality of all proprietary information.
    
    4. RENEWAL
    This Agreement will automatically renew for additional 12-month periods unless
    either party provides notice of non-renewal at least 60 days before the end date.
    """
    
    print("📄 COMPLEX CONTRACT TEXT:")
    print(complex_text[:300] + "...")
    print_separator()
    
    extractor = LegalClauseExtractor()
    result = extractor.extract(complex_text)
    
    print(f"✅ Extracted in {result.processing_time_ms:.2f}ms")
    print(f"\n📊 SUMMARY:")
    print(f"  Dates: {len(result.dates)}")
    print(f"  Obligations: {len(result.obligations)}")
    print(f"  Penalties: {len(result.penalties)}")
    print(f"  Notice Periods: {len(result.notice_periods)}")
    print(f"  Monetary Values: {len(result.monetary_values)}")
    
    print(f"\n💼 KEY TERMS:")
    print(f"  Start Date: {result.start_date}")
    print(f"  Duration: {result.duration_months} months")
    print(f"  Termination Penalty: {result.termination_penalty}")
    print(f"  Notice Period: {result.notice_period_days} days")
    
    print_separator()


def demo_batch_processing():
    """Demo batch processing."""
    print_separator()
    print("🎯 BATCH PROCESSING DEMO")
    print_separator()
    
    contracts = [
        "Agreement starts January 1, 2025 for 12 months with €1,000 penalty.",
        "Contract effective February 1, 2025 for 24 months. Termination fee: $5,000.",
        "Service begins March 15, 2025 for 18 months with 60 days notice required."
    ]
    
    print(f"📄 Processing {len(contracts)} contracts...")
    
    extractor = LegalClauseExtractor()
    results = extractor.extract_batch(contracts)
    
    print(f"\n✅ Batch processing complete!")
    print(f"\n📊 RESULTS:")
    for i, result in enumerate(results, 1):
        print(f"\n  Contract {i}:")
        print(f"    Start: {result.start_date}")
        print(f"    Duration: {result.duration_months} months")
        print(f"    Penalty: {result.termination_penalty}")
        print(f"    Notice: {result.notice_period_days} days")
    
    print_separator()


if __name__ == "__main__":
    try:
        # Run all demos
        demo_basic_extraction()
        demo_complex_contract()
        demo_batch_processing()
        
        print("\n✨ ALL DEMOS COMPLETED SUCCESSFULLY! ✨\n")
        print("To run the API server:")
        print("  uvicorn src.api:app --reload")
        print("\nTo use the CLI:")
        print("  python cli.py --file contract.txt --pretty")
        print("\nFor more info, see README.md")
        print()
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

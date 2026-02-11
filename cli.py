#!/usr/bin/env python3
"""
Command-line interface for legal clause extraction.
Production-grade CLI with multiple input/output formats.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from src.extractors.legal_extractor import LegalClauseExtractor
from src.models import ExtractedClauses


def setup_parser() -> argparse.ArgumentParser:
    """Set up command-line argument parser."""
    parser = argparse.ArgumentParser(
        description="Extract legal clauses from text",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract from text
  %(prog)s --text "The agreement starts on March 1, 2025..."
  
  # Extract from file
  %(prog)s --file contract.txt
  
  # Save to file
  %(prog)s --file contract.txt --output result.json
  
  # Pretty print
  %(prog)s --text "..." --pretty
  
  # Only show simplified output
  %(prog)s --text "..." --simple
        """
    )
    
    # Input options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--text', '-t',
        type=str,
        help='Legal text to analyze'
    )
    input_group.add_argument(
        '--file', '-f',
        type=Path,
        help='Path to text file to analyze'
    )
    
    # Output options
    parser.add_argument(
        '--output', '-o',
        type=Path,
        help='Output file path (default: stdout)'
    )
    parser.add_argument(
        '--pretty', '-p',
        action='store_true',
        help='Pretty print JSON output'
    )
    parser.add_argument(
        '--simple', '-s',
        action='store_true',
        help='Show only simplified output (start_date, duration, etc.)'
    )
    
    # Model options
    parser.add_argument(
        '--model',
        type=str,
        default='en_core_web_lg',
        help='SpaCy model to use (default: en_core_web_lg)'
    )
    
    # Processing options
    parser.add_argument(
        '--document-id',
        type=str,
        help='Document identifier'
    )
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Verbose output'
    )
    
    return parser


def format_simple_output(result: ExtractedClauses) -> dict:
    """Format result as simplified output."""
    return {
        "start_date": result.start_date.isoformat() if result.start_date else None,
        "end_date": result.end_date.isoformat() if result.end_date else None,
        "duration_months": result.duration_months,
        "termination_penalty": result.termination_penalty,
        "notice_period_days": result.notice_period_days,
        "obligations": [o.description for o in result.obligations],
        "processing_time_ms": result.processing_time_ms
    }


def main():
    """Main CLI function."""
    parser = setup_parser()
    args = parser.parse_args()
    
    # Read input
    if args.text:
        text = args.text
    else:
        try:
            text = args.file.read_text(encoding='utf-8')
        except Exception as e:
            print(f"Error reading file: {e}", file=sys.stderr)
            sys.exit(1)
    
    # Initialize extractor
    if args.verbose:
        print("Initializing extractor...", file=sys.stderr)
    
    try:
        extractor = LegalClauseExtractor(model_name=args.model)
    except Exception as e:
        print(f"Error initializing extractor: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Extract
    if args.verbose:
        print("Extracting clauses...", file=sys.stderr)
    
    try:
        result = extractor.extract(text, document_id=args.document_id)
    except Exception as e:
        print(f"Error during extraction: {e}", file=sys.stderr)
        sys.exit(1)
    
    # Format output
    if args.simple:
        output_data = format_simple_output(result)
    else:
        output_data = result.model_dump(mode='json')
    
    # Convert dates to strings for JSON serialization
    output_json = json.dumps(
        output_data,
        indent=2 if args.pretty else None,
        default=str
    )
    
    # Write output
    if args.output:
        try:
            args.output.write_text(output_json, encoding='utf-8')
            if args.verbose:
                print(f"Output written to {args.output}", file=sys.stderr)
        except Exception as e:
            print(f"Error writing output: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(output_json)
    
    if args.verbose:
        print(f"Processing completed in {result.processing_time_ms:.2f}ms", file=sys.stderr)


if __name__ == "__main__":
    main()

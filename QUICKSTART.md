# 🚀 Quick Start Guide

Get up and running with Legal Clause Extractor in under 5 minutes!

## 📦 Installation (30 seconds)

```bash
# Clone and enter directory
git clone <your-repo-url>
cd legal-clause-extractor

# Quick install
make install

# OR manually:
pip install -r requirements.txt
python -m spacy download en_core_web_lg
```

## ⚡ Test It (30 seconds)

```bash
# Run the demo
python demo.py
```

You should see structured JSON output like:
```json
{
  "start_date": "2025-03-01",
  "duration_months": 12,
  "termination_penalty": "EUR 5000.00",
  "notice_period_days": 30,
  "obligations": ["written notice required"]
}
```

## 🎯 Use It (3 options)

### Option 1: REST API
```bash
# Start server
make run

# Test with curl
curl -X POST "http://localhost:8000/extract" \
  -H "Content-Type: application/json" \
  -d '{"text": "Agreement starts March 1, 2025 for 12 months with €5,000 penalty."}'
```

### Option 2: Command Line
```bash
python cli.py --text "Your contract text here..." --pretty
```

### Option 3: Python Code
```python
from src.extractors.legal_extractor import LegalClauseExtractor

extractor = LegalClauseExtractor()
result = extractor.extract("Your contract text...")
print(result.start_date)
```

## 🐳 Docker (1 command)

```bash
docker-compose up -d
# API available at http://localhost:8000
```

## 📚 Next Steps

- Read full documentation: [README.md](README.md)
- API docs: http://localhost:8000/docs (after starting server)
- Run tests: `make test`
- See examples: Check out `demo.py`

## 💡 Common Use Cases

### Extract from a file
```bash
python cli.py --file contract.txt --output result.json --pretty
```

### Process multiple contracts
```python
extractor = LegalClauseExtractor()
results = extractor.extract_batch([text1, text2, text3])
```

### Get specific entities only
```python
result = extractor.extract(text)
penalties = result.penalties  # List of all penalties
obligations = result.obligations  # List of all obligations
```

## 🆘 Troubleshooting

**Error: No module named 'spacy'**
```bash
pip install -r requirements.txt
```

**Error: Can't find model en_core_web_lg**
```bash
python -m spacy download en_core_web_lg
```

**Port 8000 already in use**
```bash
# Use different port
uvicorn src.api:app --port 8001
```

## ✅ Verify Installation

```bash
# Run tests
make test

# Should see: ===== X passed in X.XXs =====
```

---

**That's it! You're ready to extract legal clauses! 🎉**

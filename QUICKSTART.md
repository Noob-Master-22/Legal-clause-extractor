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

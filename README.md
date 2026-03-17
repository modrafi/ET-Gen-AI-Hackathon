# 🔬 MF Portfolio X-Ray — ET AI Hackathon 2026

**AI Money Mentor** — Problem Statement 9  
Upload your CAMS/KFintech mutual fund statement and get a complete portfolio analysis in under 10 seconds.

---

## 🚀 What it does

- **Parses** CAMS / KFintech PDF statements automatically
- **Calculates** true XIRR (not just point-to-point returns)
- **Detects** stock-level overlap between your funds
- **Compares** each fund vs its benchmark
- **Flags** high expense ratios and suggests Direct plan switches
- **Generates** AI-powered plain-English rebalancing plan
- **Identifies** LTCG/STCG tax harvesting opportunities

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TailwindCSS |
| Backend | Python 3.11 + FastAPI |
| PDF Parsing | pdfplumber + PyMuPDF |
| AI Analysis | Google Gemini API (free tier) |
| Fund Data | AMFI India open data (free) |
| NAV Data | mfapi.in (free) |
| Benchmark | Yahoo Finance (yfinance) |
| Database | SQLite (local) |

---

## 📦 Setup Instructions

### 1. Clone the repo
```bash
git clone https://github.com/YOUR_USERNAME/mf-portfolio-xray.git
cd mf-portfolio-xray
```

### 2. Backend setup
```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Add your free Gemini API key
cp .env.example .env
# Edit .env and add: GEMINI_API_KEY=your_key_here
# Get free key at: https://aistudio.google.com/apikey

python main.py
# Backend runs at http://localhost:8000
```

### 3. Frontend setup
```bash
cd frontend
npm install
npm run dev
# Frontend runs at http://localhost:5173
```

---

## 🗂️ Project Structure

```
mf-portfolio-xray/
├── backend/
│   ├── main.py                 # FastAPI app entry point
│   ├── requirements.txt
│   ├── .env.example
│   ├── agents/
│   │   ├── parser_agent.py     # PDF parsing + data extraction
│   │   ├── xirr_agent.py       # XIRR calculation engine
│   │   ├── overlap_agent.py    # Stock overlap detection
│   │   ├── benchmark_agent.py  # Fund vs benchmark comparison
│   │   └── ai_agent.py         # Gemini AI narrative generator
│   ├── api/
│   │   └── routes.py           # All API endpoints
│   └── utils/
│       ├── amfi_data.py        # AMFI fund data fetcher
│       └── nav_fetcher.py      # Historical NAV fetcher
├── frontend/
│   ├── index.html
│   ├── package.json
│   └── src/
│       ├── App.jsx
│       ├── components/
│       │   ├── UploadZone.jsx
│       │   ├── ScoreCards.jsx
│       │   ├── FundTable.jsx
│       │   ├── Charts.jsx
│       │   ├── AIReport.jsx
│       │   └── ActionItems.jsx
│       └── utils/
│           └── api.js
└── README.md
```

---

## 📊 Impact Model

- **14 crore+** demat accounts in India
- **30%** hold mutual funds = 4.2 crore target users
- Financial advisor cost: ₹25,000/year
- This tool: Free, instant (10 seconds)
- ET revenue via cross-sell: ₹500/user/year
- **Total addressable opportunity: ₹2,100 crore/year**

---

## 🎯 Hackathon Submission

- **Problem Statement:** PS 9 — AI Money Mentor
- **Feature built:** Mutual Fund Portfolio X-Ray
- **Team:** [Your team name]
- **Event:** ET AI Hackathon 2026 | Unstop
# ET-Gen-AI-Hackathon

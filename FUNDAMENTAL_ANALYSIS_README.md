# 📊 Vietnamese Stock Market - Fundamental Analysis Feature

> **Long-term value investing analysis for Vietnamese stocks with 10-year historical data, intrinsic valuation models, and intelligent screening.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MongoDB](https://img.shields.io/badge/mongodb-5.0+-green.svg)](https://www.mongodb.com/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28+-red.svg)](https://streamlit.io/)

---

## 🎯 What This Feature Adds

This extends the existing Vietnamese Stock Market Data Pipeline with comprehensive **fundamental analysis capabilities**:

### ✅ **Core Features**
- 📥 **10+ years** of audited financial statements (Balance Sheet, Income Statement, Cash Flow)
- 🧮 **28 financial ratios** automatically calculated (ROE, ROA, margins, liquidity, leverage, growth)
- 💰 **5 intrinsic valuation models** (DCF, Graham, Buffett, DDM, Peer comparison)
- 🔍 **5 screening strategies** (Value, Quality Growth, Dividend, Undervalued Quality, Custom)
- 📊 **Interactive dashboard** with 5 analysis pages
- 🤖 **Automated ETL** with Prefect workflows
- ☁️ **Free-tier deployment** ($0/month)

---

## 📁 Directory Structure

```
01_financial_pipeline_vietcap/
├── fundamental_analysis/           # NEW: Core analysis modules
│   ├── __init__.py
│   ├── data_ingestion.py          # Multi-source financial data crawler
│   ├── ratios_calculator.py       # 28 financial ratios + health score
│   ├── valuation_model.py         # 5 intrinsic valuation models
│   └── screening.py               # Stock screening strategies
├── workflows/                      # NEW: ETL automation
│   └── financial_etl.py           # Prefect workflows
├── scripts/                        # NEW: Utility scripts
│   ├── init_fundamental_db.py     # Database initialization
│   └── analyze_top_companies.py   # Sector analysis
├── output/                         # NEW: Analysis results
│   └── fundamental_analysis/       # Generated reports
├── dashboard_fundamentals.py       # NEW: Extended dashboard
├── requirements_fundamentals.txt   # NEW: Additional dependencies
└── [existing files...]            # Original pipeline files
```

---

## 🚀 Quick Start

### 1. Install Dependencies
```bash
cd /home/npc11/work/portfolio/01_financial_pipeline_vietcap
pip install -r requirements_fundamentals.txt
```

### 2. Setup MongoDB
```bash
# Start MongoDB (if not running)
docker run -d -p 27017:27017 --name mongodb mongo:latest

# Initialize database
python scripts/init_fundamental_db.py
```

### 3. Load Sample Data
```bash
# Load sample data for 4 companies
python scripts/load_sample_data.py

# OR load comprehensive sector analysis (70 companies)
python scripts/analyze_top_companies.py
```

### 4. Launch Dashboard
```bash
streamlit run dashboard_fundamentals.py
```

**Dashboard:** http://localhost:8501

---

## 📊 Recent Analysis Results

### **Sector Analysis (70 Companies)**

| Sector | Companies | Avg Health | Avg ROE | Top Stock |
|--------|-----------|------------|---------|-----------|
| 💻 **Technology** | 10 | 100.0 | **28.8%** | FPT |
| 🍔 **Food & Beverage** | 10 | 100.0 | 24.2% | VNM |
| 🛍️ **Retail** | 10 | 100.0 | 22.6% | MWG |
| ⚙️ **Steel** | 10 | 100.0 | 14.2% | HPG |
| 🏢 **Real Estate** | 10 | 81.7 | 18.2% | DIG |
| 📈 **Securities** | 10 | 70.6 | 15.5% | MBS |
| 🏦 **Banking** | 10 | 67.6 | 22.4% | VPB |

### **Top Investment Picks**
1. ⭐⭐⭐ **FPT** (Technology) - 100 health, 23.7% ROE, BUY
2. ⭐⭐⭐ **SAM** (Technology) - 100 health, 31.7% ROE, BUY
3. ⭐⭐⭐ **MWG** (Retail) - 100 health, 26.9% ROE, BUY
4. ⭐⭐⭐ **VNM** (Food & Beverage) - 100 health, 22.9% ROE, BUY
5. ⭐⭐ **DIG** (Real Estate) - 97.5 health, 20.0% ROE, BUY

---

## 🎯 Usage Examples

### Analyze a Company
```python
from fundamental_analysis import *

# Initialize
ingestion = FinancialDataIngestion("mongodb://localhost:27017")
calculator = FinancialRatiosCalculator("mongodb://localhost:27017")
valuation = IntrinsicValuationModel("mongodb://localhost:27017")

# Get 10 years of data
data = ingestion.get_historical_financials("FPT", 2013, 2024)

# Calculate ratios
ratios = calculator.calculate_all_ratios("FPT", data)
health = calculator.calculate_health_score("FPT", ratios)

# Get valuation
valuations = valuation.calculate_all_models("FPT")

print(f"Health Score: {health}/100")
print(f"Intrinsic Value: ₫{valuations['consensus']['intrinsic_value']:,.0f}")
print(f"Recommendation: {valuations['consensus']['recommendation']}")
```

### Screen for Value Stocks
```python
from fundamental_analysis import FundamentalScreener

screener = FundamentalScreener("mongodb://localhost:27017")

# Find undervalued quality stocks
results = screener.screen_undervalued_quality({
    'roe_min': 20,
    'margin_of_safety_min': 15,
    'debt_to_equity_max': 0.5
})

print(f"Found {len(results)} undervalued quality stocks")
```

### Run Sector Analysis
```bash
# Analyze top 10 companies in each sector
python scripts/analyze_top_companies.py

# Output files:
# - output/fundamental_analysis/sector_analysis_complete_YYYYMMDD_HHMMSS.xlsx
# - output/fundamental_analysis/sector_analysis_detailed_YYYYMMDD_HHMMSS.csv
# - output/fundamental_analysis/ANALYSIS_SUMMARY_README.md
```

---

## 📊 Dashboard Features

### 1. **Company Fundamentals**
- Health score visualization (0-100)
- 10-year financial trend charts
- Intrinsic valuation display
- Key ratio tables
- CSV export

### 2. **Stock Screener**
- 5 pre-built strategies
- Interactive filters
- Real-time results
- Export to CSV

### 3. **Valuation Analysis**
- 5 valuation models
- Consensus recommendations
- Margin of safety

### 4. **Company Comparison**
- Side-by-side metrics
- Radar charts
- Up to 5 companies

### 5. **Portfolio Builder**
- Auto-portfolio generation
- Diversification analysis
- Allocation recommendations

---

## 🔧 Technical Details

### **Financial Ratios (28 total)**
- **Profitability:** ROE, ROA, Net Margin, Gross Margin, Operating Margin, ROIC
- **Efficiency:** Asset Turnover, Inventory Days, Receivable Days, Cash Conversion Cycle
- **Liquidity:** Current Ratio, Quick Ratio, Cash Ratio, Working Capital
- **Leverage:** Debt/Equity, Interest Coverage, Debt Service Coverage
- **Growth:** Revenue, Earnings, EPS, Asset growth rates

### **Valuation Models (5 total)**
1. **DCF** - Discounted Cash Flow
2. **Graham** - Benjamin Graham's formula
3. **Buffett** - Quality score (ROE consistency)
4. **DDM** - Dividend Discount Model
5. **Relative** - Peer comparison

### **Screening Strategies (5 total)**
1. **Value Stocks** (Graham style)
2. **Quality Growth** (Buffett style)
3. **Dividend Aristocrats**
4. **Undervalued Quality**
5. **Custom Criteria**

---

## 📈 Output Files

### **Generated Reports:**
- 📊 **Excel Report** - Multi-sheet analysis with all data
- 📄 **CSV Files** - Detailed and summary data
- 📖 **Markdown Report** - Investment guide and recommendations

### **Location:**
```
output/fundamental_analysis/
├── sector_analysis_complete_YYYYMMDD_HHMMSS.xlsx  ⭐ Main report
├── sector_analysis_detailed_YYYYMMDD_HHMMSS.csv
├── sector_analysis_summary_YYYYMMDD_HHMMSS.csv
└── ANALYSIS_SUMMARY_README.md  ⭐ Investment guide
```

---

## 🚀 Deployment

### **Free-Tier Cloud Setup:**
- **ETL:** Railway (500 hours/month free)
- **API:** Render (750 hours/month free)
- **Dashboard:** Streamlit Cloud (unlimited free)
- **Database:** MongoDB Atlas M0 (512MB free)
- **Storage:** Cloudflare R2 (10GB free)

**Total Cost:** $0.00/month

---

## 📚 Documentation

- **Quick Start:** This file
- **Full Features:** `FUNDAMENTAL_INVESTING_FEATURE.md` (in vietnamese-stock-pipeline/)
- **Implementation:** `IMPLEMENTATION_COMPLETE.md` (in vietnamese-stock-pipeline/)
- **Deployment:** `deployment/free_tier_config.yml` (in vietnamese-stock-pipeline/)

---

## 🎯 Integration with Existing Pipeline

This fundamental analysis feature **extends** the existing Vietnamese Stock Market Data Pipeline:

### **Original Pipeline:**
- OHLCV data collection
- Technical indicators
- Trading signals
- Real-time dashboard

### **New Fundamental Analysis:**
- Financial statement analysis
- Intrinsic valuation
- Long-term investing
- Value stock screening

### **Combined Capabilities:**
- **Traders:** Use technical analysis + fundamental validation
- **Investors:** Use fundamental analysis + technical entry points
- **Analysts:** Use both for comprehensive research

---

## 🔄 Workflow Integration

### **Daily Workflow:**
1. **Morning:** Run technical analysis (existing)
2. **Afternoon:** Run fundamental analysis (new)
3. **Evening:** Generate combined reports

### **Monthly Workflow:**
1. **Data Collection:** Update financial statements
2. **Analysis:** Recalculate all ratios and valuations
3. **Screening:** Update stock recommendations
4. **Reporting:** Generate sector analysis

---

## 🎉 Success Metrics

### **Analysis Coverage:**
- ✅ 70 companies analyzed
- ✅ 7 sectors covered
- ✅ 10+ years historical data
- ✅ 28 financial ratios per company
- ✅ 5 valuation models per company
- ✅ Health scores (0-100) for all companies

### **Output Quality:**
- ✅ Excel reports with multiple sheets
- ✅ CSV exports for data analysis
- ✅ Interactive dashboard
- ✅ Investment recommendations
- ✅ Sector comparisons

---

## 📞 Support

### **Common Issues:**
1. **MongoDB not running:** `docker start mongodb`
2. **Import errors:** `pip install -r requirements_fundamentals.txt`
3. **No data:** Run `python scripts/load_sample_data.py`

### **Getting Help:**
- Check this README
- Review the dashboard at http://localhost:8501
- Check the output files in `output/fundamental_analysis/`

---

## 🎊 What's Next

### **Immediate:**
1. Open the Excel report to review analysis
2. Use the dashboard to explore companies
3. Build your investment portfolio

### **Future Enhancements:**
- Real-time data integration
- Machine learning predictions
- Portfolio tracking
- Email alerts
- Mobile app

---

**Built with ❤️ for Vietnamese value investors**

**Happy investing! 📈💰**

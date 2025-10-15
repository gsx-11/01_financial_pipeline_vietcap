# Vietnamese Stock Market Data Pipeline & Analytics Dashboard

A comprehensive data pipeline and analytics dashboard for Vietnamese stock market data from VietCap, HOSE, and HNX exchanges.

## Project Overview

This project provides:
- **Data Collection**: Automated crawling of OHLCV and fundamental data
- **ETL Pipeline**: Data processing and normalization using Airflow/Prefect
- **Feature Engineering**: Technical indicators (SMA, RSI, MACD)
- **Analytics Dashboard**: Streamlit-based visualization and forecasting
- **Cloud Deployment**: AWS Lambda + S3 + API Gateway backend
- **🆕 Fundamental Analysis**: Long-term value investing with 10-year financial data, intrinsic valuation, and stock screening

## Architecture

```
Data Sources → Crawlers → ETL Pipeline → Database → Feature Engineering → Dashboard
     ↓              ↓           ↓            ↓            ↓              ↓
  VietCap      Python      Airflow/    PostgreSQL/    Technical    Streamlit
   HOSE        Scrapers    Prefect     MongoDB        Indicators   Frontend
   HNX         APIs        Workflows   Storage        (SMA,RSI)    + Forecasting
```

## Quick Start

### Option 1: Original Trading Pipeline
1. **Setup Environment**:
   ```bash
   cd 01_financial_pipeline_vietcap
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   pip install -r requirements.txt
   ```

2. **Configure Database**:
   ```bash
   cp config/database.env.example config/database.env
   # Edit database.env with your credentials
   ```

3. **Run Data Pipeline**:
   ```bash
   # Start Airflow
   airflow webserver --port 8080
   airflow scheduler
   
   # Or use Prefect
   prefect server start
   prefect deployment run "vietnam-stock-etl/etl-pipeline"
   ```

4. **Launch Dashboard**:
   ```bash
   streamlit run dashboard/app.py
   ```

### Option 2: 🆕 Fundamental Analysis (Recommended)
1. **Setup Environment**:
   ```bash
   cd 01_financial_pipeline_vietcap
   pip install -r requirements_fundamentals.txt
   ```

2. **Setup MongoDB**:
   ```bash
   docker run -d -p 27017:27017 --name mongodb mongo:latest
   python scripts/init_fundamental_db.py
   ```

3. **Load Sample Data**:
   ```bash
   python scripts/load_sample_data.py
   # OR for comprehensive analysis:
   python scripts/analyze_top_companies.py
   ```

4. **Launch Fundamental Dashboard**:
   ```bash
   streamlit run dashboard_fundamentals.py
   ```
   **Dashboard:** http://localhost:8501

### Option 3: 🎯 Three-Step Analysis (NEW)
1. **Setup Environment** (same as Option 2):
   ```bash
   cd 01_financial_pipeline_vietcap
   pip install -r requirements_fundamentals.txt
   docker run -d -p 27017:27017 --name mongodb mongo:latest
   python scripts/init_fundamental_db.py
   python scripts/load_sample_data.py
   ```

2. **Launch Three-Step Dashboard**:
   ```bash
   streamlit run dashboard_three_step.py
   ```
   **Dashboard:** http://localhost:8501

3. **OR Run Command Line Analysis**:
   ```bash
   python scripts/run_three_step_analysis.py
   ```

## Project Structure

```
01_financial_pipeline_vietcap/
├── README.md
├── requirements.txt
├── requirements_fundamentals.txt  # 🆕 Additional dependencies
├── docker-compose.yml
├── .env.example
├── config/
│   ├── database.env.example
│   ├── airflow.cfg
│   └── logging.conf
├── data/
│   ├── raw/
│   ├── processed/
│   └── sample/
├── src/
│   ├── crawlers/
│   ├── etl/
│   ├── features/
│   ├── models/
│   └── utils/
├── fundamental_analysis/          # 🆕 Core analysis modules
│   ├── __init__.py
│   ├── data_ingestion.py
│   ├── ratios_calculator.py
│   ├── valuation_model.py
│   └── screening.py
├── workflows/                     # 🆕 ETL automation
│   └── financial_etl.py
├── scripts/                       # 🆕 Utility scripts
│   ├── init_fundamental_db.py
│   └── analyze_top_companies.py
├── output/                        # 🆕 Analysis results
│   └── fundamental_analysis/
├── dashboard/
├── dashboard_fundamentals.py      # 🆕 Extended dashboard
├── infrastructure/
├── tests/
└── docs/
```

## Data Sources

- **VietCap**: Primary Vietnamese stock data provider
- **HOSE**: Ho Chi Minh Stock Exchange
- **HNX**: Hanoi Stock Exchange

## Features

### Original Trading Pipeline
- Real-time and historical data collection
- Automated ETL workflows
- Technical analysis indicators
- Time series forecasting (ARIMA, Prophet)
- Interactive web dashboard
- Cloud-native deployment

### 🆕 Fundamental Analysis (NEW)
- **10+ years** of audited financial statements
- **28 financial ratios** (ROE, ROA, margins, liquidity, leverage, growth)
- **5 intrinsic valuation models** (DCF, Graham, Buffett, DDM, Relative)
- **5 screening strategies** (Value, Quality Growth, Dividend, Undervalued Quality, Custom)
- **Interactive dashboard** with 5 analysis pages
- **Automated ETL** with Prefect workflows
- **Free-tier deployment** ($0/month)
- **Sector analysis** for 70+ companies across 7 sectors

### 🎯 Three-Step Analysis (NEW)
- **Step 1:** Scan and list good companies (strong fundamentals)
- **Step 2:** Filter underpriced companies (good value)
- **Step 3:** Sort by expected earnings growth (growth potential)
- **Systematic process** with clear criteria and scoring
- **Interactive dashboard** with step-by-step visualization
- **Investment recommendations** (Strong Buy, Buy, Hold)
- **Export capabilities** for each step
- **Comprehensive reporting** with analysis summaries

## 🆕 Fundamental Analysis Feature

### Quick Demo
```bash
# 1. Setup (5 minutes)
cd 01_financial_pipeline_vietcap
pip install -r requirements_fundamentals.txt
docker run -d -p 27017:27017 --name mongodb mongo:latest
python scripts/init_fundamental_db.py
python scripts/load_sample_data.py

# 2. Launch dashboard
streamlit run dashboard_fundamentals.py
# Open: http://localhost:8501
```

### Recent Analysis Results
- **70 companies** analyzed across 7 sectors
- **Top sectors:** Technology (28.8% avg ROE), Food & Beverage (24.2%), Retail (22.6%)
- **Top picks:** FPT, SAM, MWG, VNM, DIG
- **Output files:** Excel reports, CSV exports, investment recommendations

### Key Capabilities
1. **Company Analysis** - Health scores, 10-year trends, intrinsic valuation
2. **Stock Screening** - Find value stocks, quality growth, dividend aristocrats
3. **Sector Comparison** - Compare 7 sectors with detailed metrics
4. **Portfolio Building** - Auto-generate diversified portfolios
5. **Export Reports** - Download analysis to Excel/CSV

### Documentation
- **Quick Start:** `FUNDAMENTAL_ANALYSIS_README.md`
- **Full Features:** See `vietnamese-stock-pipeline/FUNDAMENTAL_INVESTING_FEATURE.md`
- **Recent Analysis:** `output/fundamental_analysis/ANALYSIS_SUMMARY_README.md`

## License

MIT License

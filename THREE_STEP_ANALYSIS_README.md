# 🎯 Three-Step Fundamental Analysis

> **A systematic approach to fundamental analysis that filters companies through three clear steps: fundamentals → value → growth.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MongoDB](https://img.shields.io/badge/mongodb-5.0+-green.svg)](https://www.mongodb.com/)
[![Streamlit](https://img.shields.io/badge/streamlit-1.28+-red.svg)](https://streamlit.io/)

---

## 🎯 What This Feature Does

The Three-Step Analysis provides a **systematic, methodical approach** to fundamental analysis that filters companies through three distinct phases:

### **Step 1: Scan Good Companies** 📊
**Purpose:** Identify companies with strong fundamentals
- ✅ Health Score ≥ 70
- ✅ ROE ≥ 15%
- ✅ Debt/Equity ≤ 1.0
- ✅ Current Ratio ≥ 1.2
- ✅ Revenue Growth ≥ 5%

### **Step 2: Filter Underpriced** 💰
**Purpose:** Find companies trading below intrinsic value
- ✅ Margin of Safety ≥ 10%
- ✅ P/E Ratio ≤ 20
- ✅ P/B Ratio ≤ 3.0
- ✅ Current Price < Intrinsic Value

### **Step 3: Sort by Growth** 📈
**Purpose:** Prioritize companies with high earnings growth potential
- ✅ Earnings Growth ≥ 10%
- ✅ Revenue Growth ≥ 8%
- ✅ Growth Consistency Analysis
- ✅ Growth Trend Analysis

---

## 🚀 Quick Start

### **Option 1: Interactive Dashboard**
```bash
cd /home/npc11/work/portfolio/01_financial_pipeline_vietcap

# 1. Setup (if not done already)
pip install -r requirements_fundamentals.txt
docker run -d -p 27017:27017 --name mongodb mongo:latest
python scripts/init_fundamental_db.py
python scripts/load_sample_data.py

# 2. Launch dashboard
streamlit run dashboard_three_step.py
```

**Dashboard:** http://localhost:8501

### **Option 2: Command Line Analysis**
```bash
cd /home/npc11/work/portfolio/01_financial_pipeline_vietcap

# Run complete analysis
python scripts/run_three_step_analysis.py
```

---

## 📊 How It Works

### **Step 1: Fundamental Quality Filter**

The system scans all companies and applies strict fundamental criteria:

| Criteria | Threshold | Weight |
|----------|-----------|--------|
| **Health Score** | ≥ 70 | 25% |
| **ROE** | ≥ 15% | 30% |
| **Debt/Equity** | ≤ 1.0 | 20% |
| **Current Ratio** | ≥ 1.2 | 15% |
| **Revenue Growth** | ≥ 5% | 10% |

**Output:** Companies with strong fundamentals and calculated fundamental score (0-100)

### **Step 2: Value Filter**

From Step 1 companies, filter for those trading at attractive valuations:

| Criteria | Threshold | Weight |
|----------|-----------|--------|
| **Margin of Safety** | ≥ 10% | 40% |
| **P/E Ratio** | ≤ 20 | 30% |
| **P/B Ratio** | ≤ 3.0 | 30% |

**Output:** Underpriced companies with calculated value score (0-100)

### **Step 3: Growth Filter**

From Step 2 companies, prioritize those with strong growth potential:

| Criteria | Threshold | Weight |
|----------|-----------|--------|
| **Earnings Growth** | ≥ 10% | 40% |
| **Revenue Growth** | ≥ 8% | 30% |
| **Growth Consistency** | High | 20% |
| **Growth Trend** | Positive | 10% |

**Output:** High-growth companies with investment recommendations

---

## 🎛️ Dashboard Features

### **Interactive Parameter Control**
- **Step 1 Sliders:** Adjust fundamental criteria thresholds
- **Step 2 Sliders:** Modify value criteria requirements
- **Step 3 Sliders:** Set growth criteria expectations
- **Real-time Analysis:** See results update as you adjust parameters

### **Step-by-Step Visualization**
- **Step 1:** ROE vs Health Score scatter plot by sector
- **Step 2:** P/E Ratio vs Margin of Safety visualization
- **Step 3:** Earnings Growth vs Investment Score with recommendations

### **Comprehensive Results**
- **Summary Cards:** Count of companies at each step
- **Detailed Tables:** Full metrics for each step
- **Top Recommendations:** Strong Buy and Buy recommendations
- **Export Options:** Download CSV files for each step

---

## 📈 Example Analysis Results

### **Sample Run Results:**

```
================================================================================
THREE-STEP FUNDAMENTAL ANALYSIS REPORT
================================================================================
Analysis Date: 2025-10-15 14:30:00

STEP 1: GOOD COMPANIES (Strong Fundamentals)
--------------------------------------------------
Companies Found: 25
Average Health Score: 78.5
Average ROE: 22.3%
Top 3 Companies:
  1. FPT - Health: 88.5, ROE: 28.5%
  2. VNM - Health: 85.0, ROE: 26.2%
  3. MWG - Health: 82.1, ROE: 24.8%

STEP 2: UNDERPRICED COMPANIES (Good Value)
--------------------------------------------------
Companies Found: 12
Average Margin of Safety: 18.2%
Average P/E Ratio: 15.4
Top 3 Companies:
  1. FPT - Margin: 22.5%, P/E: 14.2
  2. VNM - Margin: 19.8%, P/E: 16.1
  3. MWG - Margin: 17.3%, P/E: 13.8

STEP 3: HIGH GROWTH COMPANIES (Growth Potential)
--------------------------------------------------
Companies Found: 8
Average Earnings Growth: 18.7%
Average Investment Score: 82.3
Top 3 Companies:
  1. FPT - Score: 89.5, Growth: 22.1%
  2. SAM - Score: 87.2, Growth: 25.3%
  3. MWG - Score: 84.6, Growth: 19.8%

FINAL RECOMMENDATIONS
--------------------------------------------------
STRONG BUY: 5 companies
BUY: 3 companies

STRONG BUY Recommendations:
  1. FPT (Technology) - Score: 89.5
  2. SAM (Technology) - Score: 87.2
  3. MWG (Retail) - Score: 84.6
  4. VNM (Food & Beverage) - Score: 82.1
  5. DIG (Real Estate) - Score: 81.8
```

---

## 🔧 Technical Implementation

### **Core Module: `three_step_analyzer.py`**

```python
from fundamental_analysis.three_step_analyzer import ThreeStepAnalyzer

# Initialize
analyzer = ThreeStepAnalyzer("mongodb://localhost:27017")

# Run complete analysis
results = analyzer.run_complete_analysis(
    step1_params={'min_health_score': 70, 'min_roe': 15},
    step2_params={'min_margin_of_safety': 10, 'max_pe_ratio': 20},
    step3_params={'min_earnings_growth': 10, 'min_revenue_growth': 8}
)

# Access results
step1_companies = results['step1']  # Good companies
step2_companies = results['step2']  # Underpriced companies
step3_companies = results['step3']  # High growth companies
```

### **Scoring System**

Each step uses a weighted scoring system (0-100):

- **Fundamental Score:** ROE (30%) + Health (25%) + Low Debt (20%) + Liquidity (15%) + Growth (10%)
- **Value Score:** Margin of Safety (40%) + Low P/E (30%) + Low P/B (30%)
- **Growth Score:** Earnings Growth (40%) + Revenue Growth (30%) + Consistency (20%) + Trend (10%)
- **Investment Score:** Fundamental (40%) + Value (30%) + Growth (30%)

---

## 📊 Output Files

### **Generated Reports:**

| File | Description | Format |
|------|-------------|--------|
| `step1_good_companies_YYYYMMDD_HHMMSS.csv` | Step 1 results | CSV |
| `step2_underpriced_YYYYMMDD_HHMMSS.csv` | Step 2 results | CSV |
| `step3_high_growth_YYYYMMDD_HHMMSS.csv` | Step 3 results | CSV |
| `three_step_analysis_complete_YYYYMMDD_HHMMSS.xlsx` | All steps in Excel | Excel |
| `analysis_report_YYYYMMDD_HHMMSS.txt` | Text report | TXT |

### **Location:**
```
output/three_step_analysis/
├── step1_good_companies_20251015_143000.csv
├── step2_underpriced_20251015_143000.csv
├── step3_high_growth_20251015_143000.csv
├── three_step_analysis_complete_20251015_143000.xlsx
└── analysis_report_20251015_143000.txt
```

---

## 🎯 Use Cases

### **For Individual Investors**
- **Systematic Stock Selection:** Follow a clear 3-step process
- **Risk Management:** Each step filters out higher-risk companies
- **Growth Focus:** Prioritize companies with strong earnings growth
- **Value Investing:** Find underpriced quality companies

### **For Portfolio Managers**
- **Screening Tool:** Quickly identify investment candidates
- **Due Diligence:** Systematic approach to fundamental analysis
- **Client Reporting:** Clear step-by-step analysis for clients
- **Risk Assessment:** Multi-layered filtering reduces risk

### **For Analysts**
- **Research Framework:** Standardized approach to stock analysis
- **Comparative Analysis:** Compare companies across all three steps
- **Documentation:** Clear criteria and scoring methodology
- **Reproducibility:** Consistent results with same parameters

---

## ⚙️ Customization

### **Adjustable Parameters**

**Step 1 - Fundamental Criteria:**
```python
step1_params = {
    'min_health_score': 70.0,      # 50-90
    'min_roe': 15.0,               # 10-25
    'max_debt_equity': 1.0,        # 0.5-2.0
    'min_current_ratio': 1.2,      # 1.0-2.0
    'min_revenue_growth': 5.0      # 0-15
}
```

**Step 2 - Value Criteria:**
```python
step2_params = {
    'min_margin_of_safety': 10.0,  # 5-30
    'max_pe_ratio': 20.0,          # 10-30
    'max_pb_ratio': 3.0            # 1.0-5.0
}
```

**Step 3 - Growth Criteria:**
```python
step3_params = {
    'min_earnings_growth': 10.0,   # 5-20
    'min_revenue_growth': 8.0      # 5-20
}
```

### **Custom Scoring Weights**

Modify the scoring functions in `three_step_analyzer.py`:
- `_calculate_fundamental_score()`
- `_calculate_value_score()`
- `_calculate_growth_score()`

---

## 📚 Integration with Existing Features

### **Works with Fundamental Analysis**
- Uses the same database and financial ratios
- Leverages existing health scores and valuations
- Extends the comprehensive analysis framework

### **Complements Trading Pipeline**
- **Trading:** Technical analysis for entry/exit timing
- **Three-Step:** Fundamental analysis for stock selection
- **Combined:** Complete investment decision framework

### **Dashboard Options**
- **`dashboard_fundamentals.py`:** Comprehensive fundamental analysis
- **`dashboard_three_step.py`:** Systematic 3-step process
- **`dashboard/app.py`:** Original trading dashboard

---

## 🎊 Benefits

### **Systematic Approach**
- ✅ Clear, repeatable process
- ✅ Objective criteria and scoring
- ✅ Reduces emotional decision-making
- ✅ Consistent results

### **Risk Management**
- ✅ Multi-layered filtering
- ✅ Quality, value, and growth checks
- ✅ Reduces investment risk
- ✅ Focuses on best opportunities

### **Time Efficiency**
- ✅ Automated screening process
- ✅ Quick identification of candidates
- ✅ Focused research on top picks
- ✅ Reduced analysis time

### **Investment Performance**
- ✅ Quality companies (Step 1)
- ✅ Good valuations (Step 2)
- ✅ Growth potential (Step 3)
- ✅ Higher probability of success

---

## 🚀 Next Steps

### **Immediate Use**
1. **Run the analysis** with default parameters
2. **Review the results** and top recommendations
3. **Adjust parameters** based on your investment style
4. **Export results** for further analysis

### **Customization**
1. **Modify criteria** in the dashboard sliders
2. **Adjust scoring weights** in the code
3. **Add new criteria** to the analysis
4. **Create custom reports** and visualizations

### **Integration**
1. **Combine with technical analysis** for entry timing
2. **Set up automated runs** with Prefect workflows
3. **Create alerts** for new recommendations
4. **Track performance** of recommended stocks

---

## 📞 Support

### **Common Issues**
1. **No companies in Step 1:** Relax fundamental criteria
2. **No companies in Step 2:** Adjust value criteria or check valuations
3. **No companies in Step 3:** Lower growth requirements
4. **Database errors:** Ensure MongoDB is running

### **Getting Help**
- Check the dashboard for parameter suggestions
- Review the sample analysis with relaxed criteria
- Adjust parameters gradually to find the right balance
- Use the export features to analyze results offline

---

**Built with ❤️ for systematic value investors**

**Happy investing! 📈💰**

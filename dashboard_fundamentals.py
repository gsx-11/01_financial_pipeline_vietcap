"""
Vietnamese Stock Market Analytics Dashboard - Extended with Fundamentals
Streamlit application with long-term fundamental investing features
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime, date, timedelta
import sys
import os

# Add modules to path
sys.path.append(os.path.dirname(__file__))

from modules.fundamental_analysis import (
    FinancialDataIngestion,
    FinancialRatiosCalculator,
    IntrinsicValuationModel,
    FundamentalScreener
)

# Page configuration
st.set_page_config(
    page_title="Vietnamese Stock Market - Fundamental Analysis",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
        margin: 1rem 0;
    }
    .health-score-excellent {
        color: #28a745;
        font-weight: bold;
    }
    .health-score-good {
        color: #6c757d;
        font-weight: bold;
    }
    .health-score-poor {
        color: #dc3545;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# MongoDB connection
MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')

@st.cache_resource
def get_fundamental_tools():
    """Initialize fundamental analysis tools"""
    try:
        ingestion = FinancialDataIngestion(MONGO_URI)
        calculator = FinancialRatiosCalculator(MONGO_URI)
        valuation = IntrinsicValuationModel(MONGO_URI)
        screener = FundamentalScreener(MONGO_URI)
        
        return ingestion, calculator, valuation, screener
    except Exception as e:
        st.error(f"Error connecting to database: {e}")
        return None, None, None, None

def main():
    """Main dashboard application"""
    
    # Header
    st.markdown('<h1 class="main-header">📊 Vietnamese Stock Market - Fundamental Analysis</h1>', unsafe_allow_html=True)
    
    # Initialize tools
    ingestion, calculator, valuation, screener = get_fundamental_tools()
    
    if not all([ingestion, calculator, valuation, screener]):
        st.error("Failed to initialize fundamental analysis tools")
        return
    
    # Sidebar navigation
    st.sidebar.title("🧭 Navigation")
    
    page = st.sidebar.radio(
        "Select Analysis Type",
        [
            "📊 Company Fundamentals",
            "🔍 Stock Screener",
            "💰 Valuation Analysis",
            "⚖️ Company Comparison",
            "📈 Portfolio Builder"
        ]
    )
    
    # Page routing
    if page == "📊 Company Fundamentals":
        show_company_fundamentals(ingestion, calculator, valuation)
    elif page == "🔍 Stock Screener":
        show_stock_screener(screener)
    elif page == "💰 Valuation Analysis":
        show_valuation_analysis(valuation, calculator)
    elif page == "⚖️ Company Comparison":
        show_company_comparison(screener, calculator)
    elif page == "📈 Portfolio Builder":
        show_portfolio_builder(screener, valuation)

def show_company_fundamentals(ingestion, calculator, valuation):
    """Display comprehensive fundamental analysis for a company"""
    
    st.header("📊 Company Fundamental Analysis")
    
    # Stock selection
    col1, col2 = st.columns([2, 1])
    
    with col1:
        symbol = st.text_input("Enter Stock Symbol (e.g., FPT, VCB, MWG)", value="FPT")
    
    with col2:
        years = st.slider("Historical Years", 3, 10, 10)
    
    if not symbol:
        st.info("Please enter a stock symbol to begin analysis")
        return
    
    if st.button("🔍 Analyze Company", type="primary"):
        with st.spinner(f"Analyzing {symbol}..."):
            try:
                # Get financial data
                financial_data = ingestion.get_historical_financials(
                    symbol, 
                    start_year=datetime.now().year - years,
                    end_year=datetime.now().year
                )
                
                if financial_data.empty:
                    st.warning(f"No financial data available for {symbol}")
                    return
                
                # Calculate ratios
                ratios = calculator.calculate_all_ratios(symbol, financial_data)
                
                # Calculate health score
                health_score = calculator.calculate_health_score(symbol, ratios)
                
                # Calculate trends
                trends = calculator.calculate_trend_metrics(symbol, ratios, years=min(years, 5))
                
                # Get valuations
                valuations = valuation.calculate_all_models(symbol)
                
                # Display results
                display_fundamental_analysis(symbol, ratios, health_score, trends, valuations)
                
            except Exception as e:
                st.error(f"Error analyzing {symbol}: {e}")

def display_fundamental_analysis(symbol, ratios, health_score, trends, valuations):
    """Display comprehensive fundamental analysis results"""
    
    # Health Score Card
    st.subheader(f"💚 Financial Health Score: {symbol}")
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    # Overall health score with gauge
    with col1:
        health_class = (
            "health-score-excellent" if health_score > 75
            else "health-score-good" if health_score > 50
            else "health-score-poor"
        )
        st.markdown(f'<div class="metric-card"><h2 class="{health_class}">{health_score:.1f}/100</h2><p>Overall Health</p></div>', unsafe_allow_html=True)
    
    # Category scores (if available in trends)
    categories = ['profitability', 'liquidity', 'efficiency', 'leverage', 'growth']
    for i, category in enumerate(categories[:4], 2):
        with [col2, col3, col4, col5][i-2]:
            score_key = f'{category}_score'
            if score_key in trends:
                score_val = trends[score_key]
                st.metric(category.capitalize(), f"{score_val:.1f}/100")
    
    # Multi-year financial charts
    st.subheader("📈 10-Year Financial Trends")
    
    if not ratios.empty and 'year' in ratios.columns:
        # Create subplot with 4 charts
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=('Return on Equity (ROE)', 'Net Profit Margin', 
                          'Debt-to-Equity Ratio', 'Revenue & Earnings Growth'),
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )
        
        # ROE Trend
        if 'roe' in ratios.columns:
            fig.add_trace(
                go.Scatter(x=ratios['year'], y=ratios['roe'], name='ROE', 
                          line=dict(color='#28a745', width=3)),
                row=1, col=1
            )
            fig.add_hline(y=15, line_dash="dash", line_color="gray", row=1, col=1)
        
        # Net Margin Trend
        if 'net_margin' in ratios.columns:
            fig.add_trace(
                go.Scatter(x=ratios['year'], y=ratios['net_margin'], name='Net Margin',
                          line=dict(color='#007bff', width=3)),
                row=1, col=2
            )
        
        # Debt-to-Equity Trend
        if 'debt_to_equity' in ratios.columns:
            fig.add_trace(
                go.Scatter(x=ratios['year'], y=ratios['debt_to_equity'], name='D/E Ratio',
                          line=dict(color='#dc3545', width=3)),
                row=2, col=1
            )
            fig.add_hline(y=0.5, line_dash="dash", line_color="gray", row=2, col=1)
        
        # Growth Trends
        if 'revenue_growth' in ratios.columns and 'earnings_growth' in ratios.columns:
            fig.add_trace(
                go.Bar(x=ratios['year'], y=ratios['revenue_growth'], name='Revenue Growth',
                      marker_color='lightblue'),
                row=2, col=2
            )
            fig.add_trace(
                go.Bar(x=ratios['year'], y=ratios['earnings_growth'], name='Earnings Growth',
                      marker_color='lightgreen'),
                row=2, col=2
            )
        
        fig.update_layout(height=600, showlegend=True)
        st.plotly_chart(fig, use_container_width=True)
    
    # Valuation Analysis
    st.subheader("💰 Intrinsic Value Analysis")
    
    if valuations:
        val_cols = st.columns(len(valuations))
        
        for i, (model, result) in enumerate(valuations.items()):
            with val_cols[i]:
                st.markdown(f"**{model.upper()} Model**")
                
                if model == 'dcf' and 'intrinsic_value_per_share' in result:
                    st.metric("Intrinsic Value", f"₫{result['intrinsic_value_per_share']:,.0f}")
                    if 'margin_of_safety' in result:
                        st.metric("Margin of Safety", f"{result['margin_of_safety']:.1f}%")
                
                elif model == 'graham' and 'intrinsic_value' in result:
                    st.metric("Intrinsic Value", f"₫{result['intrinsic_value']:,.0f}")
                    if 'margin_of_safety' in result:
                        st.metric("Margin of Safety", f"{result['margin_of_safety']:.1f}%")
                
                elif model == 'buffett' and 'quality_score' in result:
                    st.metric("Quality Score", f"{result['quality_score']:.1f}/100")
                    st.write(f"**{result.get('recommendation', 'N/A')}**")
                
                elif model == 'consensus' and 'intrinsic_value' in result:
                    st.metric("Consensus Value", f"₫{result['intrinsic_value']:,.0f}")
                    st.metric("Current Price", f"₫{result.get('current_price', 0):,.0f}")
                    
                    # Recommendation badge
                    recommendation = result.get('recommendation', 'HOLD')
                    if recommendation == 'STRONG BUY':
                        st.success(f"🚀 {recommendation}")
                    elif recommendation == 'BUY':
                        st.info(f"📈 {recommendation}")
                    elif recommendation == 'HOLD':
                        st.warning(f"⚖️ {recommendation}")
                    else:
                        st.error(f"📉 {recommendation}")
    
    # Key Financial Ratios Table
    st.subheader("📋 Key Financial Ratios")
    
    if not ratios.empty:
        # Latest year data
        latest = ratios.iloc[-1] if len(ratios) > 0 else {}
        
        ratio_data = {
            'Category': [],
            'Metric': [],
            'Value': [],
            'Status': []
        }
        
        # Profitability
        for metric, threshold, higher_better in [
            ('roe', 15, True),
            ('roa', 5, True),
            ('net_margin', 10, True)
        ]:
            if metric in latest:
                value = latest[metric]
                status = "✅ Good" if (value >= threshold if higher_better else value <= threshold) else "⚠️ Check"
                ratio_data['Category'].append('Profitability')
                ratio_data['Metric'].append(metric.upper().replace('_', ' '))
                ratio_data['Value'].append(f"{value:.2f}%")
                ratio_data['Status'].append(status)
        
        # Liquidity
        for metric, threshold, higher_better in [
            ('current_ratio', 1.5, True),
            ('quick_ratio', 1.0, True)
        ]:
            if metric in latest:
                value = latest[metric]
                status = "✅ Good" if (value >= threshold if higher_better else value <= threshold) else "⚠️ Check"
                ratio_data['Category'].append('Liquidity')
                ratio_data['Metric'].append(metric.upper().replace('_', ' '))
                ratio_data['Value'].append(f"{value:.2f}")
                ratio_data['Status'].append(status)
        
        # Leverage
        for metric, threshold, higher_better in [
            ('debt_to_equity', 0.5, False),
            ('interest_coverage', 3, True)
        ]:
            if metric in latest:
                value = latest[metric]
                status = "✅ Good" if (value >= threshold if higher_better else value <= threshold) else "⚠️ Check"
                ratio_data['Category'].append('Leverage')
                ratio_data['Metric'].append(metric.upper().replace('_', ' '))
                ratio_data['Value'].append(f"{value:.2f}")
                ratio_data['Status'].append(status)
        
        ratio_df = pd.DataFrame(ratio_data)
        st.dataframe(ratio_df, use_container_width=True)
    
    # Export button
    if st.button("📥 Export Analysis to CSV"):
        if not ratios.empty:
            csv = ratios.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name=f"{symbol}_fundamental_analysis.csv",
                mime="text/csv"
            )

def show_stock_screener(screener):
    """Display stock screening interface"""
    
    st.header("🔍 Stock Screener")
    
    # Screening strategy selection
    strategy = st.selectbox(
        "Select Screening Strategy",
        [
            "Value Stocks (Graham Style)",
            "Quality Growth (Buffett Style)",
            "Dividend Aristocrats",
            "Undervalued Quality (Best of Both)",
            "Custom Criteria"
        ]
    )
    
    # Strategy-specific inputs
    if strategy == "Value Stocks (Graham Style)":
        st.subheader("📉 Value Stock Criteria")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            max_pe = st.slider("Max P/E Ratio", 5, 30, 15)
            max_pb = st.slider("Max P/B Ratio", 0.5, 5.0, 2.0, 0.1)
        
        with col2:
            min_roe = st.slider("Min ROE (%)", 5, 30, 15)
            max_debt = st.slider("Max Debt/Equity", 0.0, 2.0, 0.5, 0.1)
        
        with col3:
            min_current_ratio = st.slider("Min Current Ratio", 1.0, 3.0, 1.5, 0.1)
            min_margin = st.slider("Min Net Margin (%)", 0, 20, 5)
        
        if st.button("🔍 Screen Value Stocks", type="primary"):
            with st.spinner("Screening..."):
                results = screener.screen_value_stocks({
                    'pe_ratio_max': max_pe,
                    'pb_ratio_max': max_pb,
                    'roe_min': min_roe,
                    'debt_to_equity_max': max_debt,
                    'current_ratio_min': min_current_ratio,
                    'net_margin_min': min_margin
                })
                
                display_screening_results(results, "Value Stocks")
    
    elif strategy == "Quality Growth (Buffett Style)":
        st.subheader("🌟 Quality Growth Criteria")
        
        col1, col2 = st.columns(2)
        
        with col1:
            min_roe = st.slider("Min ROE (%)", 10, 30, 20)
            min_revenue_growth = st.slider("Min Revenue Growth (%)", 5, 30, 15)
            min_earnings_growth = st.slider("Min Earnings Growth (%)", 5, 30, 15)
        
        with col2:
            max_debt = st.slider("Max Debt/Equity", 0.0, 1.0, 0.3, 0.1)
            min_margin = st.slider("Min Net Margin (%)", 5, 25, 10)
            consistency_years = st.slider("Consistency Years", 3, 10, 5)
        
        if st.button("🔍 Screen Quality Growth Stocks", type="primary"):
            with st.spinner("Screening..."):
                results = screener.screen_quality_growth({
                    'roe_min': min_roe,
                    'revenue_growth_min': min_revenue_growth,
                    'earnings_growth_min': min_earnings_growth,
                    'debt_to_equity_max': max_debt,
                    'net_margin_min': min_margin,
                    'roe_consistency': consistency_years
                })
                
                display_screening_results(results, "Quality Growth Stocks")
    
    elif strategy == "Dividend Aristocrats":
        st.subheader("💎 Dividend Stock Criteria")
        
        col1, col2 = st.columns(2)
        
        with col1:
            min_yield = st.slider("Min Dividend Yield (%)", 2.0, 10.0, 4.0, 0.5)
            max_payout = st.slider("Max Payout Ratio (%)", 30, 80, 60)
        
        with col2:
            dividend_years = st.slider("Dividend History (years)", 3, 10, 5)
            max_debt = st.slider("Max Debt/Equity", 0.0, 2.0, 1.0, 0.1)
        
        if st.button("🔍 Screen Dividend Stocks", type="primary"):
            with st.spinner("Screening..."):
                results = screener.screen_dividend_stocks({
                    'dividend_yield_min': min_yield,
                    'payout_ratio_max': max_payout,
                    'dividend_growth_years': dividend_years,
                    'debt_to_equity_max': max_debt
                })
                
                display_screening_results(results, "Dividend Stocks")
    
    elif strategy == "Undervalued Quality (Best of Both)":
        st.subheader("🎯 Undervalued Quality Criteria")
        
        col1, col2 = st.columns(2)
        
        with col1:
            min_roe = st.slider("Min ROE (%)", 10, 30, 18)
            max_debt = st.slider("Max Debt/Equity", 0.0, 1.0, 0.5, 0.1)
            min_margin = st.slider("Min Net Margin (%)", 5, 20, 8)
        
        with col2:
            min_margin_of_safety = st.slider("Min Margin of Safety (%)", 10, 40, 15)
            consistency_years = st.slider("ROE Consistency (years)", 3, 10, 3)
        
        if st.button("🔍 Screen Undervalued Quality Stocks", type="primary"):
            with st.spinner("Screening..."):
                results = screener.screen_undervalued_quality({
                    'roe_min': min_roe,
                    'debt_to_equity_max': max_debt,
                    'net_margin_min': min_margin,
                    'margin_of_safety_min': min_margin_of_safety,
                    'roe_consistency': consistency_years
                })
                
                display_screening_results(results, "Undervalued Quality Stocks")

def display_screening_results(results, title):
    """Display stock screening results"""
    
    if results.empty:
        st.warning("No stocks match the screening criteria")
        return
    
    st.success(f"Found {len(results)} stocks matching criteria")
    
    # Display results table
    st.dataframe(results, use_container_width=True)
    
    # Export button
    csv = results.to_csv(index=False)
    st.download_button(
        label="📥 Download Results (CSV)",
        data=csv,
        file_name=f"{title.lower().replace(' ', '_')}_screening_results.csv",
        mime="text/csv"
    )

def show_valuation_analysis(valuation, calculator):
    """Display detailed valuation analysis"""
    
    st.header("💰 Intrinsic Valuation Analysis")
    
    symbol = st.text_input("Enter Stock Symbol", value="FPT")
    
    if st.button("Calculate Valuations", type="primary"):
        with st.spinner(f"Calculating intrinsic value for {symbol}..."):
            try:
                # Get all valuations
                valuations = valuation.calculate_all_models(symbol)
                
                if not valuations:
                    st.warning(f"Could not calculate valuations for {symbol}")
                    return
                
                # Display consensus
                if 'consensus' in valuations:
                    consensus = valuations['consensus']
                    
                    col1, col2, col3 = st.columns(3)
                    
                    with col1:
                        st.metric("Intrinsic Value", f"₫{consensus['intrinsic_value']:,.0f}")
                    
                    with col2:
                        st.metric("Current Price", f"₫{consensus['current_price']:,.0f}")
                    
                    with col3:
                        margin = consensus['margin_of_safety']
                        st.metric("Margin of Safety", f"{margin:.1f}%", 
                                delta=f"{margin:.1f}%")
                    
                    # Recommendation
                    rec = consensus['recommendation']
                    if rec == 'STRONG BUY':
                        st.success(f"🚀 Recommendation: {rec}")
                    elif rec == 'BUY':
                        st.info(f"📈 Recommendation: {rec}")
                    elif rec == 'HOLD':
                        st.warning(f"⚖️ Recommendation: {rec}")
                    else:
                        st.error(f"📉 Recommendation: {rec}")
                
                # Individual model results
                st.subheader("📊 Individual Valuation Models")
                
                for model_name, result in valuations.items():
                    if model_name != 'consensus':
                        with st.expander(f"{model_name.upper()} Model"):
                            st.json(result)
                
            except Exception as e:
                st.error(f"Error calculating valuations: {e}")

def show_company_comparison(screener, calculator):
    """Display company comparison tool"""
    
    st.header("⚖️ Company Comparison")
    
    st.write("Compare up to 5 companies side by side")
    
    # Symbol input
    symbols_input = st.text_input(
        "Enter stock symbols (comma-separated)",
        value="FPT,MWG,VNM"
    )
    
    symbols = [s.strip().upper() for s in symbols_input.split(',') if s.strip()]
    
    if len(symbols) > 5:
        st.warning("Maximum 5 companies allowed. Using first 5.")
        symbols = symbols[:5]
    
    if st.button("Compare Companies", type="primary"):
        with st.spinner("Loading comparison data..."):
            try:
                comparison = screener.compare_companies(symbols)
                
                if comparison.empty:
                    st.warning("No data available for comparison")
                    return
                
                # Display comparison table
                st.subheader("📊 Comparison Table")
                st.dataframe(comparison, use_container_width=True)
                
                # Radar chart
                st.subheader("🕸️ Performance Radar")
                
                metrics = ['roe', 'net_margin', 'revenue_growth', 'health_score']
                available_metrics = [m for m in metrics if m in comparison.columns]
                
                if available_metrics:
                    fig = go.Figure()
                    
                    for _, row in comparison.iterrows():
                        fig.add_trace(go.Scatterpolar(
                            r=[row[m] for m in available_metrics],
                            theta=available_metrics,
                            fill='toself',
                            name=row['symbol']
                        ))
                    
                    fig.update_layout(
                        polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                        showlegend=True,
                        height=500
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                
            except Exception as e:
                st.error(f"Error comparing companies: {e}")

def show_portfolio_builder(screener, valuation):
    """Display portfolio building tool"""
    
    st.header("📈 Portfolio Builder")
    
    st.info("Build a diversified portfolio based on fundamental criteria")
    
    # Portfolio parameters
    col1, col2 = st.columns(2)
    
    with col1:
        target_allocation = st.number_input(
            "Target Portfolio Value (VND)",
            min_value=10000000,
            value=100000000,
            step=10000000
        )
    
    with col2:
        num_stocks = st.slider("Number of Stocks", 5, 20, 10)
    
    # Screening criteria for portfolio
    st.subheader("Selection Criteria")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        min_health_score = st.slider("Min Health Score", 50, 90, 70)
    
    with col2:
        min_margin_safety = st.slider("Min Margin of Safety (%)", 10, 40, 15)
    
    with col3:
        max_debt = st.slider("Max Debt/Equity", 0.0, 1.0, 0.5, 0.1)
    
    if st.button("🎯 Build Portfolio", type="primary"):
        with st.spinner("Building portfolio..."):
            try:
                # Screen undervalued quality stocks
                candidates = screener.screen_undervalued_quality({
                    'margin_of_safety_min': min_margin_safety,
                    'debt_to_equity_max': max_debt
                })
                
                if candidates.empty:
                    st.warning("No stocks match the criteria")
                    return
                
                # Select top stocks
                portfolio_stocks = candidates.head(num_stocks)
                
                # Equal weight allocation
                allocation_per_stock = target_allocation / len(portfolio_stocks)
                
                portfolio_stocks['allocation_vnd'] = allocation_per_stock
                portfolio_stocks['allocation_pct'] = 100 / len(portfolio_stocks)
                
                # Display portfolio
                st.subheader("🎯 Recommended Portfolio")
                st.dataframe(portfolio_stocks, use_container_width=True)
                
                # Portfolio pie chart
                fig = px.pie(
                    portfolio_stocks,
                    values='allocation_pct',
                    names='symbol',
                    title='Portfolio Allocation'
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Export portfolio
                csv = portfolio_stocks.to_csv(index=False)
                st.download_button(
                    label="📥 Download Portfolio (CSV)",
                    data=csv,
                    file_name="recommended_portfolio.csv",
                    mime="text/csv"
                )
                
            except Exception as e:
                st.error(f"Error building portfolio: {e}")

if __name__ == "__main__":
    main()


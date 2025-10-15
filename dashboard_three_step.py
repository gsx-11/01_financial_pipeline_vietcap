"""
Three-Step Fundamental Analysis Dashboard

A systematic approach to fundamental analysis:
Step 1: Scan and list good companies (strong fundamentals)
Step 2: Filter underpriced companies (good value)
Step 3: Sort by expected earnings growth (growth potential)
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from datetime import datetime
import sys
import os

# Add modules to path
sys.path.append(os.path.dirname(__file__))

from fundamental_analysis.three_step_analyzer import ThreeStepAnalyzer

# Page configuration
st.set_page_config(
    page_title="Three-Step Fundamental Analysis",
    page_icon="🎯",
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
    .step-header {
        font-size: 1.8rem;
        color: #2E8B57;
        margin: 2rem 0 1rem 0;
        padding: 0.5rem;
        background-color: #f0f8ff;
        border-left: 4px solid #2E8B57;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #007bff;
        margin: 0.5rem 0;
    }
    .success-card {
        background-color: #d4edda;
        border-left-color: #28a745;
    }
    .warning-card {
        background-color: #fff3cd;
        border-left-color: #ffc107;
    }
    .info-card {
        background-color: #d1ecf1;
        border-left-color: #17a2b8;
    }
</style>
""", unsafe_allow_html=True)

# MongoDB connection
MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')

@st.cache_resource
def get_analyzer():
    """Initialize the three-step analyzer"""
    try:
        return ThreeStepAnalyzer(MONGO_URI)
    except Exception as e:
        st.error(f"Error connecting to database: {e}")
        return None

def main():
    """Main dashboard application"""
    
    # Header
    st.markdown('<h1 class="main-header">🎯 Three-Step Fundamental Analysis</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    A systematic approach to fundamental analysis:
    1. **Step 1:** Scan and list good companies (strong fundamentals)
    2. **Step 2:** Filter underpriced companies (good value)  
    3. **Step 3:** Sort by expected earnings growth (growth potential)
    """)
    
    # Initialize analyzer
    analyzer = get_analyzer()
    if not analyzer:
        st.error("Failed to initialize analyzer")
        return
    
    # Sidebar controls
    st.sidebar.title("🎛️ Analysis Parameters")
    
    # Step 1 Parameters
    st.sidebar.subheader("Step 1: Fundamental Criteria")
    min_health_score = st.sidebar.slider("Min Health Score", 50, 90, 70)
    min_roe = st.sidebar.slider("Min ROE (%)", 10, 25, 15)
    max_debt_equity = st.sidebar.slider("Max Debt/Equity", 0.5, 2.0, 1.0, 0.1)
    min_current_ratio = st.sidebar.slider("Min Current Ratio", 1.0, 2.0, 1.2, 0.1)
    min_revenue_growth = st.sidebar.slider("Min Revenue Growth (%)", 0, 15, 5)
    
    # Step 2 Parameters
    st.sidebar.subheader("Step 2: Value Criteria")
    min_margin_safety = st.sidebar.slider("Min Margin of Safety (%)", 5, 30, 10)
    max_pe_ratio = st.sidebar.slider("Max P/E Ratio", 10, 30, 20)
    max_pb_ratio = st.sidebar.slider("Max P/B Ratio", 1.0, 5.0, 3.0, 0.1)
    
    # Step 3 Parameters
    st.sidebar.subheader("Step 3: Growth Criteria")
    min_earnings_growth = st.sidebar.slider("Min Earnings Growth (%)", 5, 20, 10)
    min_revenue_growth_step3 = st.sidebar.slider("Min Revenue Growth (%)", 5, 20, 8)
    
    # Run Analysis Button
    if st.sidebar.button("🚀 Run Complete Analysis", type="primary"):
        with st.spinner("Running three-step analysis..."):
            try:
                # Run analysis
                results = analyzer.run_complete_analysis(
                    step1_params={
                        'min_health_score': min_health_score,
                        'min_roe': min_roe,
                        'max_debt_equity': max_debt_equity,
                        'min_current_ratio': min_current_ratio,
                        'min_revenue_growth': min_revenue_growth
                    },
                    step2_params={
                        'min_margin_of_safety': min_margin_safety,
                        'max_pe_ratio': max_pe_ratio,
                        'max_pb_ratio': max_pb_ratio
                    },
                    step3_params={
                        'min_earnings_growth': min_earnings_growth,
                        'min_revenue_growth': min_revenue_growth_step3
                    }
                )
                
                # Store results in session state
                st.session_state['analysis_results'] = results
                st.success("Analysis complete!")
                
            except Exception as e:
                st.error(f"Error running analysis: {e}")
    
    # Display Results
    if 'analysis_results' in st.session_state:
        results = st.session_state['analysis_results']
        display_results(results)
    else:
        st.info("👆 Click 'Run Complete Analysis' to start the three-step process")
        
        # Show sample data if available
        show_sample_analysis(analyzer)

def display_results(results):
    """Display the analysis results"""
    
    step1 = results['step1']
    step2 = results['step2']
    step3 = results['step3']
    
    # Summary Cards
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card info-card">
            <h3>Step 1: Good Companies</h3>
            <h2>{len(step1)}</h2>
            <p>Strong fundamentals</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card warning-card">
            <h3>Step 2: Underpriced</h3>
            <h2>{len(step2)}</h2>
            <p>Good value</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card success-card">
            <h3>Step 3: High Growth</h3>
            <h2>{len(step3)}</h2>
            <p>Growth potential</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        if not step3.empty:
            strong_buy = len(step3[step3['recommendation'] == 'STRONG BUY'])
            buy = len(step3[step3['recommendation'] == 'BUY'])
            st.markdown(f"""
            <div class="metric-card success-card">
                <h3>Recommendations</h3>
                <h2>{strong_buy + buy}</h2>
                <p>{strong_buy} Strong Buy, {buy} Buy</p>
            </div>
            """, unsafe_allow_html=True)
        else:
            st.markdown(f"""
            <div class="metric-card">
                <h3>Recommendations</h3>
                <h2>0</h2>
                <p>No recommendations</p>
            </div>
            """, unsafe_allow_html=True)
    
    # Step 1 Results
    st.markdown('<h2 class="step-header">📊 Step 1: Good Companies (Strong Fundamentals)</h2>', unsafe_allow_html=True)
    
    if not step1.empty:
        # Step 1 Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Average Health Score", f"{step1['health_score'].mean():.1f}")
        with col2:
            st.metric("Average ROE", f"{step1['roe'].mean():.1f}%")
        with col3:
            st.metric("Average Debt/Equity", f"{step1['debt_to_equity'].mean():.2f}")
        with col4:
            st.metric("Average Revenue Growth", f"{step1['revenue_growth'].mean():.1f}%")
        
        # Step 1 Table
        st.subheader("Companies with Strong Fundamentals")
        display_columns = ['symbol', 'sector', 'health_score', 'roe', 'net_margin', 
                          'debt_to_equity', 'current_ratio', 'revenue_growth', 'fundamental_score']
        st.dataframe(step1[display_columns], use_container_width=True)
        
        # Step 1 Chart
        if len(step1) > 1:
            fig = px.scatter(step1, x='roe', y='health_score', 
                           color='sector', size='fundamental_score',
                           hover_data=['symbol', 'net_margin', 'debt_to_equity'],
                           title="Step 1: ROE vs Health Score by Sector")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No companies passed Step 1 criteria")
    
    # Step 2 Results
    st.markdown('<h2 class="step-header">💰 Step 2: Underpriced Companies (Good Value)</h2>', unsafe_allow_html=True)
    
    if not step2.empty:
        # Step 2 Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Average Margin of Safety", f"{step2['margin_of_safety_calc'].mean():.1f}%")
        with col2:
            st.metric("Average P/E Ratio", f"{step2['pe_ratio'].mean():.1f}")
        with col3:
            st.metric("Average P/B Ratio", f"{step2['pb_ratio'].mean():.2f}")
        with col4:
            st.metric("Average Value Score", f"{step2['value_score'].mean():.1f}")
        
        # Step 2 Table
        st.subheader("Underpriced Companies")
        display_columns = ['symbol', 'sector', 'pe_ratio', 'pb_ratio', 
                          'margin_of_safety_calc', 'intrinsic_value', 'current_price', 'value_score']
        st.dataframe(step2[display_columns], use_container_width=True)
        
        # Step 2 Chart
        if len(step2) > 1:
            fig = px.scatter(step2, x='pe_ratio', y='margin_of_safety_calc',
                           color='sector', size='value_score',
                           hover_data=['symbol', 'pb_ratio', 'intrinsic_value'],
                           title="Step 2: P/E Ratio vs Margin of Safety by Sector")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No companies passed Step 2 criteria")
    
    # Step 3 Results
    st.markdown('<h2 class="step-header">📈 Step 3: High Growth Companies (Growth Potential)</h2>', unsafe_allow_html=True)
    
    if not step3.empty:
        # Step 3 Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Average Earnings Growth", f"{step3['avg_earnings_growth'].mean():.1f}%")
        with col2:
            st.metric("Average Revenue Growth", f"{step3['avg_revenue_growth'].mean():.1f}%")
        with col3:
            st.metric("Average Investment Score", f"{step3['investment_score'].mean():.1f}")
        with col4:
            strong_buy = len(step3[step3['recommendation'] == 'STRONG BUY'])
            st.metric("Strong Buy Recommendations", strong_buy)
        
        # Step 3 Table
        st.subheader("High Growth Companies with Investment Recommendations")
        display_columns = ['symbol', 'sector', 'avg_earnings_growth', 'avg_revenue_growth',
                          'fundamental_score', 'value_score', 'growth_score', 'investment_score', 'recommendation']
        st.dataframe(step3[display_columns], use_container_width=True)
        
        # Step 3 Charts
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.scatter(step3, x='avg_earnings_growth', y='investment_score',
                           color='recommendation', size='growth_score',
                           hover_data=['symbol', 'sector', 'fundamental_score'],
                           title="Earnings Growth vs Investment Score")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Investment score distribution
            fig = px.histogram(step3, x='investment_score', color='recommendation',
                             title="Investment Score Distribution by Recommendation")
            st.plotly_chart(fig, use_container_width=True)
        
        # Top Recommendations
        st.subheader("🏆 Top Investment Recommendations")
        
        strong_buy_stocks = step3[step3['recommendation'] == 'STRONG BUY'].head(10)
        buy_stocks = step3[step3['recommendation'] == 'BUY'].head(10)
        
        if not strong_buy_stocks.empty:
            st.markdown("**STRONG BUY Recommendations:**")
            for i, (_, row) in enumerate(strong_buy_stocks.iterrows()):
                st.markdown(f"""
                <div class="metric-card success-card">
                    <strong>{i+1}. {row['symbol']}</strong> ({row['sector']})<br>
                    Investment Score: {row['investment_score']:.1f} | 
                    Earnings Growth: {row['avg_earnings_growth']:.1f}% | 
                    Health Score: {row['health_score']:.1f}
                </div>
                """, unsafe_allow_html=True)
        
        if not buy_stocks.empty:
            st.markdown("**BUY Recommendations:**")
            for i, (_, row) in enumerate(buy_stocks.iterrows()):
                st.markdown(f"""
                <div class="metric-card info-card">
                    <strong>{i+1}. {row['symbol']}</strong> ({row['sector']})<br>
                    Investment Score: {row['investment_score']:.1f} | 
                    Earnings Growth: {row['avg_earnings_growth']:.1f}% | 
                    Health Score: {row['health_score']:.1f}
                </div>
                """, unsafe_allow_html=True)
        
        # Export Options
        st.subheader("📥 Export Results")
        
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("Download Step 1 (CSV)"):
                csv = step1.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"step1_good_companies_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col2:
            if st.button("Download Step 2 (CSV)"):
                csv = step2.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"step2_underpriced_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col3:
            if st.button("Download Step 3 (CSV)"):
                csv = step3.to_csv(index=False)
                st.download_button(
                    label="Download CSV",
                    data=csv,
                    file_name=f"step3_high_growth_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        # Generate Report
        if st.button("📄 Generate Analysis Report"):
            report = analyzer.generate_analysis_report(results)
            st.text_area("Analysis Report", report, height=400)
            
            st.download_button(
                label="Download Report (TXT)",
                data=report,
                file_name=f"three_step_analysis_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )
    
    else:
        st.warning("No companies passed Step 3 criteria")

def show_sample_analysis(analyzer):
    """Show sample analysis if no results available"""
    
    st.markdown("### 📋 Sample Analysis Preview")
    
    try:
        # Run a quick sample analysis with relaxed criteria
        sample_results = analyzer.run_complete_analysis(
            step1_params={
                'min_health_score': 60.0,
                'min_roe': 10.0,
                'max_debt_equity': 1.5,
                'min_current_ratio': 1.0,
                'min_revenue_growth': 0.0
            },
            step2_params={
                'min_margin_of_safety': 5.0,
                'max_pe_ratio': 25.0,
                'max_pb_ratio': 4.0
            },
            step3_params={
                'min_earnings_growth': 5.0,
                'min_revenue_growth': 3.0
            }
        )
        
        if not sample_results['step1'].empty:
            st.info(f"Sample analysis found {len(sample_results['step1'])} companies in Step 1")
            
            # Show sample companies
            sample_df = sample_results['step1'].head(5)
            st.dataframe(sample_df[['symbol', 'sector', 'health_score', 'roe', 'fundamental_score']])
            
            st.markdown("*This is a sample with relaxed criteria. Adjust the parameters in the sidebar and run the full analysis.*")
        else:
            st.info("No sample data available. Please load sample data first.")
    
    except Exception as e:
        st.warning(f"Could not run sample analysis: {e}")

if __name__ == "__main__":
    main()

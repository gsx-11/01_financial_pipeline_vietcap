"""
Vietnamese Stock Market Analytics Dashboard
Streamlit application for visualizing stock data and forecasting
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import sys
import os
from datetime import datetime, date, timedelta
import warnings
warnings.filterwarnings('ignore')

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from src.etl import DatabaseManager
from src.features import TechnicalIndicators, FeatureEngineer
from src.models import ForecastingModel

# Page configuration
st.set_page_config(
    page_title="Vietnamese Stock Market Analytics",
    page_icon="📈",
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
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .sidebar .sidebar-content {
        background-color: #f8f9fa;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data
def load_data():
    """Load data from database"""
    try:
        # Initialize database manager
        database_url = st.secrets.get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/vietnam_stocks")
        db_manager = DatabaseManager(database_url)
        
        # Get stock list
        stocks = db_manager.get_stock_list()
        
        return db_manager, stocks
    except Exception as e:
        st.error(f"Error loading data: {e}")
        return None, []

def main():
    """Main dashboard application"""
    
    # Header
    st.markdown('<h1 class="main-header">📈 Vietnamese Stock Market Analytics</h1>', unsafe_allow_html=True)
    
    # Load data
    db_manager, stocks = load_data()
    
    if db_manager is None:
        st.error("Failed to connect to database. Please check your configuration.")
        return
    
    # Sidebar
    st.sidebar.title("🔧 Dashboard Controls")
    
    # Stock selection
    if stocks:
        stock_options = [f"{stock['symbol']} - {stock['name']}" for stock in stocks]
        selected_stock = st.sidebar.selectbox("Select Stock", stock_options)
        selected_symbol = selected_stock.split(' - ')[0] if selected_stock else None
    else:
        st.sidebar.warning("No stocks available")
        selected_symbol = None
    
    # Date range selection
    st.sidebar.subheader("📅 Date Range")
    end_date = st.sidebar.date_input("End Date", value=date.today())
    start_date = st.sidebar.date_input("Start Date", value=end_date - timedelta(days=365))
    
    # Analysis type
    analysis_type = st.sidebar.selectbox(
        "Analysis Type",
        ["Price Analysis", "Technical Indicators", "Fundamental Analysis", "Forecasting"]
    )
    
    # Main content area
    if selected_symbol:
        if analysis_type == "Price Analysis":
            show_price_analysis(db_manager, selected_symbol, start_date, end_date)
        elif analysis_type == "Technical Indicators":
            show_technical_analysis(db_manager, selected_symbol, start_date, end_date)
        elif analysis_type == "Fundamental Analysis":
            show_fundamental_analysis(db_manager, selected_symbol, start_date, end_date)
        elif analysis_type == "Forecasting":
            show_forecasting_analysis(db_manager, selected_symbol, start_date, end_date)
    else:
        show_market_overview(db_manager)

def show_price_analysis(db_manager, symbol, start_date, end_date):
    """Show price analysis for selected stock"""
    st.header(f"📊 Price Analysis: {symbol}")
    
    # Load OHLCV data
    ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
    
    if ohlcv_data.empty:
        st.warning(f"No price data available for {symbol} in the selected date range")
        return
    
    # Convert date column
    ohlcv_data['date'] = pd.to_datetime(ohlcv_data['date'])
    ohlcv_data = ohlcv_data.sort_values('date')
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        latest_price = ohlcv_data['close'].iloc[-1]
        st.metric("Latest Price", f"₫{latest_price:,.2f}")
    
    with col2:
        price_change = ohlcv_data['close'].iloc[-1] - ohlcv_data['close'].iloc[-2]
        price_change_pct = (price_change / ohlcv_data['close'].iloc[-2]) * 100
        st.metric("Daily Change", f"₫{price_change:,.2f}", f"{price_change_pct:+.2f}%")
    
    with col3:
        volume = ohlcv_data['volume'].iloc[-1]
        st.metric("Volume", f"{volume:,.0f}")
    
    with col4:
        volatility = ohlcv_data['close'].pct_change().std() * np.sqrt(252) * 100
        st.metric("Annualized Volatility", f"{volatility:.2f}%")
    
    # Price chart
    st.subheader("📈 Price Chart")
    
    fig = go.Figure()
    
    # Candlestick chart
    fig.add_trace(go.Candlestick(
        x=ohlcv_data['date'],
        open=ohlcv_data['open'],
        high=ohlcv_data['high'],
        low=ohlcv_data['low'],
        close=ohlcv_data['close'],
        name="Price"
    ))
    
    fig.update_layout(
        title=f"{symbol} Price Chart",
        xaxis_title="Date",
        yaxis_title="Price (₫)",
        height=500,
        showlegend=False
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Volume chart
    st.subheader("📊 Volume Analysis")
    
    fig_volume = go.Figure()
    fig_volume.add_trace(go.Bar(
        x=ohlcv_data['date'],
        y=ohlcv_data['volume'],
        name="Volume",
        marker_color='lightblue'
    ))
    
    fig_volume.update_layout(
        title=f"{symbol} Volume",
        xaxis_title="Date",
        yaxis_title="Volume",
        height=300
    )
    
    st.plotly_chart(fig_volume, use_container_width=True)
    
    # Price statistics
    st.subheader("📋 Price Statistics")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Price Statistics**")
        price_stats = ohlcv_data['close'].describe()
        st.write(price_stats)
    
    with col2:
        st.write("**Returns Statistics**")
        returns = ohlcv_data['close'].pct_change().dropna()
        returns_stats = returns.describe()
        st.write(returns_stats)

def show_technical_analysis(db_manager, symbol, start_date, end_date):
    """Show technical analysis for selected stock"""
    st.header(f"🔧 Technical Analysis: {symbol}")
    
    # Load OHLCV data
    ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
    
    if ohlcv_data.empty:
        st.warning(f"No price data available for {symbol} in the selected date range")
        return
    
    # Convert date column
    ohlcv_data['date'] = pd.to_datetime(ohlcv_data['date'])
    ohlcv_data = ohlcv_data.sort_values('date')
    
    # Calculate technical indicators
    technical_calculator = TechnicalIndicators()
    ohlcv_data = technical_calculator.calculate_all_indicators(ohlcv_data)
    
    # Generate trading signals
    ohlcv_data = technical_calculator.get_trading_signals(ohlcv_data)
    
    # Technical indicators chart
    st.subheader("📈 Technical Indicators")
    
    # Create subplots
    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.05,
        subplot_titles=('Price & Moving Averages', 'RSI', 'MACD', 'Volume'),
        row_heights=[0.4, 0.2, 0.2, 0.2]
    )
    
    # Price and moving averages
    fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['close'], name='Close', line=dict(color='blue')), row=1, col=1)
    
    if 'sma_20' in ohlcv_data.columns:
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['sma_20'], name='SMA 20', line=dict(color='orange')), row=1, col=1)
    
    if 'sma_50' in ohlcv_data.columns:
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['sma_50'], name='SMA 50', line=dict(color='red')), row=1, col=1)
    
    # Bollinger Bands
    if all(col in ohlcv_data.columns for col in ['bollinger_upper', 'bollinger_lower']):
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['bollinger_upper'], name='BB Upper', line=dict(color='gray', dash='dash')), row=1, col=1)
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['bollinger_lower'], name='BB Lower', line=dict(color='gray', dash='dash')), row=1, col=1)
    
    # RSI
    if 'rsi' in ohlcv_data.columns:
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['rsi'], name='RSI', line=dict(color='purple')), row=2, col=1)
        fig.add_hline(y=70, line_dash="dash", line_color="red", row=2, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="green", row=2, col=1)
    
    # MACD
    if 'macd' in ohlcv_data.columns:
        fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['macd'], name='MACD', line=dict(color='blue')), row=3, col=1)
        if 'macd_signal' in ohlcv_data.columns:
            fig.add_trace(go.Scatter(x=ohlcv_data['date'], y=ohlcv_data['macd_signal'], name='Signal', line=dict(color='red')), row=3, col=1)
        if 'macd_histogram' in ohlcv_data.columns:
            fig.add_trace(go.Bar(x=ohlcv_data['date'], y=ohlcv_data['macd_histogram'], name='Histogram', marker_color='gray'), row=3, col=1)
    
    # Volume
    fig.add_trace(go.Bar(x=ohlcv_data['date'], y=ohlcv_data['volume'], name='Volume', marker_color='lightblue'), row=4, col=1)
    
    fig.update_layout(height=800, showlegend=True)
    fig.update_xaxes(title_text="Date", row=4, col=1)
    fig.update_yaxes(title_text="Price", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1)
    fig.update_yaxes(title_text="MACD", row=3, col=1)
    fig.update_yaxes(title_text="Volume", row=4, col=1)
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Trading signals
    st.subheader("🎯 Trading Signals")
    
    if 'signal' in ohlcv_data.columns:
        signals = ohlcv_data[ohlcv_data['signal'] != 0].copy()
        
        if not signals.empty:
            col1, col2, col3 = st.columns(3)
            
            with col1:
                buy_signals = len(signals[signals['signal'] == 1])
                st.metric("Buy Signals", buy_signals)
            
            with col2:
                sell_signals = len(signals[signals['signal'] == -1])
                st.metric("Sell Signals", sell_signals)
            
            with col3:
                if 'signal_strength' in signals.columns:
                    avg_strength = signals['signal_strength'].abs().mean()
                    st.metric("Avg Signal Strength", f"{avg_strength:.2f}")
            
            # Signal table
            st.write("**Recent Signals**")
            recent_signals = signals.tail(10)[['date', 'close', 'signal', 'signal_label', 'signal_strength']]
            st.dataframe(recent_signals, use_container_width=True)
        else:
            st.info("No trading signals generated for the selected period")
    
    # Technical indicators summary
    st.subheader("📊 Technical Indicators Summary")
    
    if not ohlcv_data.empty:
        latest_data = ohlcv_data.iloc[-1]
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if 'rsi' in latest_data:
                rsi_value = latest_data['rsi']
                rsi_status = "Overbought" if rsi_value > 70 else "Oversold" if rsi_value < 30 else "Neutral"
                st.metric("RSI", f"{rsi_value:.2f}", rsi_status)
        
        with col2:
            if 'macd' in latest_data:
                macd_value = latest_data['macd']
                st.metric("MACD", f"{macd_value:.4f}")
        
        with col3:
            if 'sma_20' in latest_data and 'close' in latest_data:
                sma_20 = latest_data['sma_20']
                close_price = latest_data['close']
                sma_position = "Above" if close_price > sma_20 else "Below"
                st.metric("Price vs SMA 20", sma_position)
        
        with col4:
            if 'bollinger_upper' in latest_data and 'bollinger_lower' in latest_data:
                bb_upper = latest_data['bollinger_upper']
                bb_lower = latest_data['bollinger_lower']
                close_price = latest_data['close']
                bb_position = "Upper" if close_price > bb_upper else "Lower" if close_price < bb_lower else "Middle"
                st.metric("Bollinger Position", bb_position)

def show_fundamental_analysis(db_manager, symbol, start_date, end_date):
    """Show fundamental analysis for selected stock"""
    st.header(f"📊 Fundamental Analysis: {symbol}")
    
    # Load fundamental data
    fundamental_data = db_manager.get_fundamental_data(symbol, start_date, end_date)
    
    if fundamental_data.empty:
        st.warning(f"No fundamental data available for {symbol} in the selected date range")
        return
    
    # Convert date column
    fundamental_data['date'] = pd.to_datetime(fundamental_data['date'])
    fundamental_data = fundamental_data.sort_values('date')
    
    # Key financial metrics
    st.subheader("💰 Key Financial Metrics")
    
    latest_data = fundamental_data.iloc[-1]
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if 'revenue' in latest_data and pd.notna(latest_data['revenue']):
            st.metric("Revenue", f"₫{latest_data['revenue']:,.0f}")
    
    with col2:
        if 'net_income' in latest_data and pd.notna(latest_data['net_income']):
            st.metric("Net Income", f"₫{latest_data['net_income']:,.0f}")
    
    with col3:
        if 'eps' in latest_data and pd.notna(latest_data['eps']):
            st.metric("EPS", f"₫{latest_data['eps']:.2f}")
    
    with col4:
        if 'pe_ratio' in latest_data and pd.notna(latest_data['pe_ratio']):
            st.metric("P/E Ratio", f"{latest_data['pe_ratio']:.2f}")
    
    # Financial charts
    st.subheader("📈 Financial Performance")
    
    # Revenue and Net Income
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Revenue', 'Net Income', 'EPS', 'P/E Ratio'),
        vertical_spacing=0.1
    )
    
    if 'revenue' in fundamental_data.columns:
        fig.add_trace(go.Scatter(x=fundamental_data['date'], y=fundamental_data['revenue'], name='Revenue', line=dict(color='blue')), row=1, col=1)
    
    if 'net_income' in fundamental_data.columns:
        fig.add_trace(go.Scatter(x=fundamental_data['date'], y=fundamental_data['net_income'], name='Net Income', line=dict(color='green')), row=1, col=2)
    
    if 'eps' in fundamental_data.columns:
        fig.add_trace(go.Scatter(x=fundamental_data['date'], y=fundamental_data['eps'], name='EPS', line=dict(color='orange')), row=2, col=1)
    
    if 'pe_ratio' in fundamental_data.columns:
        fig.add_trace(go.Scatter(x=fundamental_data['date'], y=fundamental_data['pe_ratio'], name='P/E Ratio', line=dict(color='red')), row=2, col=2)
    
    fig.update_layout(height=600, showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    
    # Financial ratios
    st.subheader("📊 Financial Ratios")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**Profitability Ratios**")
        profitability_ratios = []
        
        if 'roe' in latest_data and pd.notna(latest_data['roe']):
            profitability_ratios.append(("ROE", f"{latest_data['roe']:.2f}%"))
        
        if 'roa' in latest_data and pd.notna(latest_data['roa']):
            profitability_ratios.append(("ROA", f"{latest_data['roa']:.2f}%"))
        
        if profitability_ratios:
            for ratio, value in profitability_ratios:
                st.write(f"**{ratio}:** {value}")
        else:
            st.write("No profitability data available")
    
    with col2:
        st.write("**Leverage Ratios**")
        leverage_ratios = []
        
        if 'debt_to_equity' in latest_data and pd.notna(latest_data['debt_to_equity']):
            leverage_ratios.append(("Debt-to-Equity", f"{latest_data['debt_to_equity']:.2f}"))
        
        if 'current_ratio' in latest_data and pd.notna(latest_data['current_ratio']):
            leverage_ratios.append(("Current Ratio", f"{latest_data['current_ratio']:.2f}"))
        
        if leverage_ratios:
            for ratio, value in leverage_ratios:
                st.write(f"**{ratio}:** {value}")
        else:
            st.write("No leverage data available")
    
    # Financial data table
    st.subheader("📋 Financial Data")
    
    # Select columns to display
    display_columns = ['date', 'revenue', 'net_income', 'eps', 'pe_ratio', 'pb_ratio', 'roe', 'roa']
    available_columns = [col for col in display_columns if col in fundamental_data.columns]
    
    if available_columns:
        st.dataframe(fundamental_data[available_columns], use_container_width=True)
    else:
        st.info("No financial data available for display")

def show_forecasting_analysis(db_manager, symbol, start_date, end_date):
    """Show forecasting analysis for selected stock"""
    st.header(f"🔮 Forecasting Analysis: {symbol}")
    
    # Load OHLCV data
    ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
    
    if ohlcv_data.empty:
        st.warning(f"No price data available for {symbol} in the selected date range")
        return
    
    # Convert date column
    ohlcv_data['date'] = pd.to_datetime(ohlcv_data['date'])
    ohlcv_data = ohlcv_data.sort_values('date')
    
    # Forecasting parameters
    st.subheader("⚙️ Forecasting Parameters")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        forecast_days = st.slider("Forecast Days", min_value=7, max_value=90, value=30)
    
    with col2:
        model_type = st.selectbox("Model Type", ["ARIMA", "Prophet", "Linear Regression"])
    
    with col3:
        confidence_level = st.slider("Confidence Level", min_value=0.8, max_value=0.99, value=0.95, step=0.01)
    
    # Generate forecast
    if st.button("Generate Forecast"):
        with st.spinner("Generating forecast..."):
            try:
                # Initialize forecasting model
                forecasting_model = ForecastingModel()
                
                # Prepare data
                price_data = ohlcv_data[['date', 'close']].copy()
                price_data = price_data.set_index('date')
                
                # Generate forecast
                if model_type == "ARIMA":
                    forecast_result = forecasting_model.arima_forecast(price_data, forecast_days)
                elif model_type == "Prophet":
                    forecast_result = forecasting_model.prophet_forecast(price_data, forecast_days)
                else:
                    forecast_result = forecasting_model.linear_forecast(price_data, forecast_days)
                
                # Display forecast
                show_forecast_results(price_data, forecast_result, model_type, confidence_level)
                
            except Exception as e:
                st.error(f"Error generating forecast: {e}")

def show_forecast_results(historical_data, forecast_result, model_type, confidence_level):
    """Display forecast results"""
    st.subheader(f"📈 {model_type} Forecast Results")
    
    # Create forecast chart
    fig = go.Figure()
    
    # Historical data
    fig.add_trace(go.Scatter(
        x=historical_data.index,
        y=historical_data['close'],
        name='Historical',
        line=dict(color='blue')
    ))
    
    # Forecast
    if 'forecast' in forecast_result:
        fig.add_trace(go.Scatter(
            x=forecast_result['forecast'].index,
            y=forecast_result['forecast'],
            name='Forecast',
            line=dict(color='red', dash='dash')
        ))
    
    # Confidence intervals
    if 'lower_bound' in forecast_result and 'upper_bound' in forecast_result:
        fig.add_trace(go.Scatter(
            x=forecast_result['upper_bound'].index,
            y=forecast_result['upper_bound'],
            fill=None,
            mode='lines',
            line_color='rgba(0,0,0,0)',
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=forecast_result['lower_bound'].index,
            y=forecast_result['lower_bound'],
            fill='tonexty',
            mode='lines',
            line_color='rgba(0,0,0,0)',
            name=f'{confidence_level*100:.0f}% Confidence Interval'
        ))
    
    fig.update_layout(
        title=f"Price Forecast - {model_type}",
        xaxis_title="Date",
        yaxis_title="Price (₫)",
        height=500
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Forecast statistics
    if 'forecast' in forecast_result:
        st.subheader("📊 Forecast Statistics")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            current_price = historical_data['close'].iloc[-1]
            st.metric("Current Price", f"₫{current_price:,.2f}")
        
        with col2:
            forecast_price = forecast_result['forecast'].iloc[-1]
            st.metric("Forecast Price", f"₫{forecast_price:,.2f}")
        
        with col3:
            price_change = forecast_price - current_price
            price_change_pct = (price_change / current_price) * 100
            st.metric("Expected Change", f"₫{price_change:,.2f}", f"{price_change_pct:+.2f}%")
        
        with col4:
            if 'mape' in forecast_result:
                st.metric("MAPE", f"{forecast_result['mape']:.2f}%")
        
        # Forecast table
        st.subheader("📋 Forecast Details")
        
        forecast_df = pd.DataFrame({
            'Date': forecast_result['forecast'].index,
            'Forecast': forecast_result['forecast'].values,
            'Lower Bound': forecast_result.get('lower_bound', pd.Series()).values,
            'Upper Bound': forecast_result.get('upper_bound', pd.Series()).values
        })
        
        st.dataframe(forecast_df, use_container_width=True)

def show_market_overview(db_manager):
    """Show market overview when no stock is selected"""
    st.header("🏢 Market Overview")
    
    # Market summary
    st.subheader("📊 Market Summary")
    
    # Get market data (this would need to be implemented based on available data)
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Stocks", "500+")
    
    with col2:
        st.metric("Market Cap", "₫2.5T+")
    
    with col3:
        st.metric("Avg Volume", "₫1.2B")
    
    with col4:
        st.metric("Market Status", "Open")
    
    # Top movers
    st.subheader("🚀 Top Movers")
    
    # This would be populated with actual data from the database
    st.info("Top movers data will be displayed here when available")
    
    # Market sectors
    st.subheader("🏭 Market Sectors")
    
    # This would show sector performance
    st.info("Sector performance data will be displayed here when available")

if __name__ == "__main__":
    main()

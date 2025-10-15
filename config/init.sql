-- Vietnamese Stock Market Database Schema
-- PostgreSQL initialization script

-- Create database if not exists
CREATE DATABASE IF NOT EXISTS vietnam_stocks;

-- Use the database
\c vietnam_stocks;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Stock symbols table
CREATE TABLE stock_symbols (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(10) NOT NULL UNIQUE,
    name VARCHAR(255) NOT NULL,
    exchange VARCHAR(10) NOT NULL CHECK (exchange IN ('HOSE', 'HNX', 'UPCOM')),
    sector VARCHAR(100),
    industry VARCHAR(100),
    market_cap BIGINT,
    listing_date DATE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- OHLCV data table
CREATE TABLE ohlcv_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    open DECIMAL(12,2),
    high DECIMAL(12,2),
    low DECIMAL(12,2),
    close DECIMAL(12,2),
    volume BIGINT,
    adjusted_close DECIMAL(12,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date)
);

-- Fundamental data table
CREATE TABLE fundamental_data (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    revenue BIGINT,
    net_income BIGINT,
    total_assets BIGINT,
    total_liabilities BIGINT,
    shareholders_equity BIGINT,
    eps DECIMAL(8,2),
    pe_ratio DECIMAL(8,2),
    pb_ratio DECIMAL(8,2),
    roe DECIMAL(8,4),
    roa DECIMAL(8,4),
    debt_to_equity DECIMAL(8,4),
    current_ratio DECIMAL(8,4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date)
);

-- Technical indicators table
CREATE TABLE technical_indicators (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(10) NOT NULL,
    date DATE NOT NULL,
    sma_5 DECIMAL(12,2),
    sma_10 DECIMAL(12,2),
    sma_20 DECIMAL(12,2),
    sma_50 DECIMAL(12,2),
    sma_200 DECIMAL(12,2),
    ema_12 DECIMAL(12,2),
    ema_26 DECIMAL(12,2),
    rsi DECIMAL(8,4),
    macd DECIMAL(12,6),
    macd_signal DECIMAL(12,6),
    macd_histogram DECIMAL(12,6),
    bollinger_upper DECIMAL(12,2),
    bollinger_middle DECIMAL(12,2),
    bollinger_lower DECIMAL(12,2),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(symbol, date)
);

-- Forecasts table
CREATE TABLE forecasts (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symbol VARCHAR(10) NOT NULL,
    forecast_date DATE NOT NULL,
    model_type VARCHAR(50) NOT NULL,
    predicted_price DECIMAL(12,2),
    confidence_interval_lower DECIMAL(12,2),
    confidence_interval_upper DECIMAL(12,2),
    model_parameters JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Market indices table
CREATE TABLE market_indices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    index_name VARCHAR(50) NOT NULL,
    date DATE NOT NULL,
    value DECIMAL(12,2),
    change DECIMAL(12,2),
    change_percent DECIMAL(8,4),
    volume BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(index_name, date)
);

-- Data quality logs table
CREATE TABLE data_quality_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    table_name VARCHAR(50) NOT NULL,
    check_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,
    message TEXT,
    record_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for performance
CREATE INDEX idx_ohlcv_symbol_date ON ohlcv_data(symbol, date DESC);
CREATE INDEX idx_ohlcv_date ON ohlcv_data(date DESC);
CREATE INDEX idx_fundamental_symbol_date ON fundamental_data(symbol, date DESC);
CREATE INDEX idx_technical_symbol_date ON technical_indicators(symbol, date DESC);
CREATE INDEX idx_forecasts_symbol_date ON forecasts(symbol, forecast_date DESC);
CREATE INDEX idx_market_indices_date ON market_indices(date DESC);

-- Create views for common queries
CREATE VIEW latest_prices AS
SELECT 
    s.symbol,
    s.name,
    s.exchange,
    o.date,
    o.close,
    o.volume,
    o.change_percent
FROM stock_symbols s
JOIN LATERAL (
    SELECT date, close, volume, 
           ((close - LAG(close) OVER (ORDER BY date)) / LAG(close) OVER (ORDER BY date) * 100) as change_percent
    FROM ohlcv_data 
    WHERE symbol = s.symbol 
    ORDER BY date DESC 
    LIMIT 1
) o ON true;

CREATE VIEW top_gainers AS
SELECT 
    symbol,
    name,
    exchange,
    close,
    change_percent
FROM latest_prices
WHERE change_percent > 0
ORDER BY change_percent DESC
LIMIT 20;

CREATE VIEW top_losers AS
SELECT 
    symbol,
    name,
    exchange,
    close,
    change_percent
FROM latest_prices
WHERE change_percent < 0
ORDER BY change_percent ASC
LIMIT 20;

-- Create functions for data quality checks
CREATE OR REPLACE FUNCTION check_data_completeness()
RETURNS TABLE(table_name TEXT, missing_records BIGINT) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        'ohlcv_data'::TEXT,
        COUNT(*)::BIGINT
    FROM stock_symbols s
    LEFT JOIN ohlcv_data o ON s.symbol = o.symbol 
        AND o.date = CURRENT_DATE - INTERVAL '1 day'
    WHERE o.symbol IS NULL;
END;
$$ LANGUAGE plpgsql;

-- Create triggers for updated_at
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER update_stock_symbols_updated_at 
    BEFORE UPDATE ON stock_symbols 
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

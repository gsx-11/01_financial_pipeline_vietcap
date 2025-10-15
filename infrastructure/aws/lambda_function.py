"""
AWS Lambda function for Vietnamese Stock Market Data API
"""

import json
import boto3
import pandas as pd
import numpy as np
from datetime import datetime, date, timedelta
import os
import sys
from typing import Dict, List, Any, Optional

# Add src directory to path
sys.path.append('/opt/python/src')

from src.etl import DatabaseManager
from src.features import TechnicalIndicators
from src.models import ForecastingModel

# Initialize AWS clients
s3_client = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

# Environment variables
DATABASE_URL = os.environ.get('DATABASE_URL')
S3_BUCKET = os.environ.get('S3_BUCKET', 'vietnam-stock-data')
TABLE_NAME = os.environ.get('TABLE_NAME', 'vietnam-stock-cache')

def lambda_handler(event, context):
    """Main Lambda handler function"""
    try:
        # Parse the HTTP method and path
        http_method = event.get('httpMethod', 'GET')
        path = event.get('path', '/')
        
        # Route requests
        if http_method == 'GET':
            if path == '/health':
                return health_check()
            elif path.startswith('/api/stocks'):
                return get_stocks(event)
            elif path.startswith('/api/ohlcv'):
                return get_ohlcv_data(event)
            elif path.startswith('/api/technical'):
                return get_technical_indicators(event)
            elif path.startswith('/api/forecast'):
                return get_forecast(event)
            elif path.startswith('/api/market'):
                return get_market_data(event)
            else:
                return create_response(404, {'error': 'Not found'})
        
        elif http_method == 'POST':
            if path == '/api/update':
                return update_data(event)
            else:
                return create_response(404, {'error': 'Not found'})
        
        else:
            return create_response(405, {'error': 'Method not allowed'})
    
    except Exception as e:
        print(f"Error: {str(e)}")
        return create_response(500, {'error': 'Internal server error'})

def health_check():
    """Health check endpoint"""
    return create_response(200, {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'service': 'vietnam-stock-api'
    })

def get_stocks(event):
    """Get list of stocks"""
    try:
        # Get query parameters
        query_params = event.get('queryStringParameters', {}) or {}
        exchange = query_params.get('exchange')
        limit = int(query_params.get('limit', 100))
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        # Get stocks from database
        stocks = db_manager.get_stock_list()
        
        # Filter by exchange if specified
        if exchange:
            stocks = [stock for stock in stocks if stock.get('exchange') == exchange.upper()]
        
        # Limit results
        stocks = stocks[:limit]
        
        return create_response(200, {
            'stocks': stocks,
            'count': len(stocks)
        })
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def get_ohlcv_data(event):
    """Get OHLCV data for a stock"""
    try:
        # Get query parameters
        query_params = event.get('queryStringParameters', {}) or {}
        symbol = query_params.get('symbol')
        
        if not symbol:
            return create_response(400, {'error': 'Symbol parameter is required'})
        
        # Get date range
        start_date_str = query_params.get('start_date')
        end_date_str = query_params.get('end_date')
        
        if not start_date_str or not end_date_str:
            end_date = date.today()
            start_date = end_date - timedelta(days=30)
        else:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        # Get OHLCV data
        ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
        
        # Convert to JSON-serializable format
        ohlcv_json = ohlcv_data.to_dict('records')
        
        return create_response(200, {
            'symbol': symbol,
            'data': ohlcv_json,
            'count': len(ohlcv_json)
        })
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def get_technical_indicators(event):
    """Get technical indicators for a stock"""
    try:
        # Get query parameters
        query_params = event.get('queryStringParameters', {}) or {}
        symbol = query_params.get('symbol')
        
        if not symbol:
            return create_response(400, {'error': 'Symbol parameter is required'})
        
        # Get date range
        start_date_str = query_params.get('start_date')
        end_date_str = query_params.get('end_date')
        
        if not start_date_str or not end_date_str:
            end_date = date.today()
            start_date = end_date - timedelta(days=90)
        else:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').date()
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').date()
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        # Get OHLCV data
        ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
        
        if ohlcv_data.empty:
            return create_response(404, {'error': 'No data found for symbol'})
        
        # Calculate technical indicators
        technical_calculator = TechnicalIndicators()
        ohlcv_data = technical_calculator.calculate_all_indicators(ohlcv_data)
        
        # Convert to JSON-serializable format
        indicators_json = ohlcv_data.to_dict('records')
        
        return create_response(200, {
            'symbol': symbol,
            'data': indicators_json,
            'count': len(indicators_json)
        })
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def get_forecast(event):
    """Get price forecast for a stock"""
    try:
        # Get query parameters
        query_params = event.get('queryStringParameters', {}) or {}
        symbol = query_params.get('symbol')
        model_type = query_params.get('model', 'arima')
        forecast_days = int(query_params.get('days', 30))
        
        if not symbol:
            return create_response(400, {'error': 'Symbol parameter is required'})
        
        # Get historical data
        end_date = date.today()
        start_date = end_date - timedelta(days=365)
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        # Get OHLCV data
        ohlcv_data = db_manager.get_ohlcv_data(symbol, start_date, end_date)
        
        if ohlcv_data.empty:
            return create_response(404, {'error': 'No data found for symbol'})
        
        # Prepare data for forecasting
        price_data = ohlcv_data[['date', 'close']].copy()
        price_data = price_data.set_index('date')
        
        # Initialize forecasting model
        forecasting_model = ForecastingModel()
        
        # Generate forecast
        if model_type == 'arima':
            forecast_result = forecasting_model.arima_forecast(price_data, forecast_days)
        elif model_type == 'prophet':
            forecast_result = forecasting_model.prophet_forecast(price_data, forecast_days)
        elif model_type == 'linear':
            forecast_result = forecasting_model.linear_forecast(price_data, forecast_days)
        else:
            return create_response(400, {'error': 'Invalid model type'})
        
        # Convert to JSON-serializable format
        forecast_json = {
            'forecast': forecast_result['forecast'].to_dict(),
            'lower_bound': forecast_result['lower_bound'].to_dict(),
            'upper_bound': forecast_result['upper_bound'].to_dict(),
            'metrics': {
                'mae': forecast_result.get('mae', 0),
                'mse': forecast_result.get('mse', 0),
                'mape': forecast_result.get('mape', 0)
            }
        }
        
        return create_response(200, {
            'symbol': symbol,
            'model': model_type,
            'forecast_days': forecast_days,
            'forecast': forecast_json
        })
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def get_market_data(event):
    """Get market overview data"""
    try:
        # Get query parameters
        query_params = event.get('queryStringParameters', {}) or {}
        data_type = query_params.get('type', 'overview')
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        if data_type == 'overview':
            # Get market overview
            stocks = db_manager.get_stock_list()
            
            # Calculate basic statistics
            total_stocks = len(stocks)
            exchanges = {}
            for stock in stocks:
                exchange = stock.get('exchange', 'Unknown')
                exchanges[exchange] = exchanges.get(exchange, 0) + 1
            
            market_data = {
                'total_stocks': total_stocks,
                'exchanges': exchanges,
                'last_updated': datetime.now().isoformat()
            }
            
        elif data_type == 'top_movers':
            # Get top movers (this would need to be implemented)
            market_data = {
                'top_gainers': [],
                'top_losers': [],
                'last_updated': datetime.now().isoformat()
            }
        
        else:
            return create_response(400, {'error': 'Invalid data type'})
        
        return create_response(200, market_data)
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def update_data(event):
    """Update stock data (triggered by scheduled events)"""
    try:
        # Parse request body
        body = json.loads(event.get('body', '{}'))
        update_type = body.get('type', 'daily')
        
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_URL)
        
        if update_type == 'daily':
            # Daily data update
            # This would trigger the ETL pipeline
            result = {
                'status': 'success',
                'message': 'Daily update triggered',
                'timestamp': datetime.now().isoformat()
            }
        
        elif update_type == 'technical':
            # Update technical indicators
            result = {
                'status': 'success',
                'message': 'Technical indicators update triggered',
                'timestamp': datetime.now().isoformat()
            }
        
        else:
            return create_response(400, {'error': 'Invalid update type'})
        
        return create_response(200, result)
    
    except Exception as e:
        return create_response(500, {'error': str(e)})

def create_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    """Create HTTP response"""
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Headers': 'Content-Type',
            'Access-Control-Allow-Methods': 'GET, POST, OPTIONS'
        },
        'body': json.dumps(body, default=str)
    }

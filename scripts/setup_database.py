#!/usr/bin/env python3
"""
Database setup script for Vietnamese Stock Market Data Pipeline
"""

import os
import sys
import pandas as pd
from datetime import datetime
import logging

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from src.etl import DatabaseManager

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def setup_database():
    """Setup database with sample data"""
    
    # Database configuration
    database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/vietnam_stocks')
    
    try:
        # Initialize database manager
        db_manager = DatabaseManager(database_url)
        
        # Test connection
        if not db_manager.test_connection():
            logger.error("Failed to connect to database")
            return False
        
        logger.info("Connected to database successfully")
        
        # Load sample data
        data_dir = os.path.join(os.path.dirname(__file__), '../data/sample')
        
        # Load stock symbols
        logger.info("Loading stock symbols...")
        symbols_file = os.path.join(data_dir, 'sample_stock_symbols.csv')
        if os.path.exists(symbols_file):
            symbols_df = pd.read_csv(symbols_file)
            symbols_data = symbols_df.to_dict('records')
            
            # Convert listing_date to datetime
            for symbol in symbols_data:
                if pd.notna(symbol['listing_date']):
                    symbol['listing_date'] = pd.to_datetime(symbol['listing_date']).date()
                else:
                    symbol['listing_date'] = None
            
            inserted_count = db_manager.insert_stock_symbols(symbols_data)
            logger.info(f"Inserted {inserted_count} stock symbols")
        
        # Load OHLCV data
        logger.info("Loading OHLCV data...")
        ohlcv_file = os.path.join(data_dir, 'sample_ohlcv_data.csv')
        if os.path.exists(ohlcv_file):
            ohlcv_df = pd.read_csv(ohlcv_file)
            ohlcv_data = ohlcv_df.to_dict('records')
            
            # Convert date to datetime
            for record in ohlcv_data:
                record['date'] = pd.to_datetime(record['date']).date()
            
            inserted_count = db_manager.insert_ohlcv_data(ohlcv_data)
            logger.info(f"Inserted {inserted_count} OHLCV records")
        
        # Load fundamental data
        logger.info("Loading fundamental data...")
        fundamental_file = os.path.join(data_dir, 'sample_fundamental_data.csv')
        if os.path.exists(fundamental_file):
            fundamental_df = pd.read_csv(fundamental_file)
            fundamental_data = fundamental_df.to_dict('records')
            
            # Convert date to datetime
            for record in fundamental_data:
                record['date'] = pd.to_datetime(record['date']).date()
            
            inserted_count = db_manager.insert_fundamental_data(fundamental_data)
            logger.info(f"Inserted {inserted_count} fundamental records")
        
        logger.info("Database setup completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Database setup failed: {e}")
        return False

def verify_data():
    """Verify that data was loaded correctly"""
    
    database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/vietnam_stocks')
    
    try:
        db_manager = DatabaseManager(database_url)
        
        # Check stock symbols
        stocks = db_manager.get_stock_list()
        logger.info(f"Found {len(stocks)} stocks in database")
        
        # Check OHLCV data
        ohlcv_query = "SELECT COUNT(*) as count FROM ohlcv_data"
        ohlcv_count = db_manager.execute_query(ohlcv_query)
        if not ohlcv_count.empty:
            logger.info(f"Found {ohlcv_count.iloc[0]['count']} OHLCV records")
        
        # Check fundamental data
        fundamental_query = "SELECT COUNT(*) as count FROM fundamental_data"
        fundamental_count = db_manager.execute_query(fundamental_query)
        if not fundamental_count.empty:
            logger.info(f"Found {fundamental_count.iloc[0]['count']} fundamental records")
        
        return True
        
    except Exception as e:
        logger.error(f"Data verification failed: {e}")
        return False

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Setup Vietnamese Stock Market Database")
    parser.add_argument("--verify", action="store_true", help="Verify data after setup")
    
    args = parser.parse_args()
    
    # Setup database
    if setup_database():
        logger.info("Database setup completed successfully")
        
        if args.verify:
            verify_data()
    else:
        logger.error("Database setup failed")
        sys.exit(1)

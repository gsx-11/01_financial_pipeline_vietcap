#!/usr/bin/env python3
"""
ETL Pipeline Runner for Vietnamese Stock Market Data
"""

import os
import sys
import logging
from datetime import datetime, date, timedelta
import argparse

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from src.crawlers import VietCapCrawler, HOSECrawler, HNXCrawler
from src.etl import DatabaseManager, DataProcessor, DataQualityChecker
from src.features import TechnicalIndicators

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_etl_pipeline(start_date=None, end_date=None, symbols=None, exchanges=None):
    """Run the complete ETL pipeline"""
    
    try:
        # Configuration
        database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/vietnam_stocks')
        vietcap_api_key = os.getenv('VIETCAP_API_KEY', '')
        hose_api_key = os.getenv('HOSE_API_KEY', '')
        hnx_api_key = os.getenv('HNX_API_KEY', '')
        
        # Initialize components
        db_manager = DatabaseManager(database_url)
        data_processor = DataProcessor()
        technical_calculator = TechnicalIndicators()
        quality_checker = DataQualityChecker(db_manager)
        
        # Test database connection
        if not db_manager.test_connection():
            logger.error("Failed to connect to database")
            return False
        
        logger.info("Starting ETL pipeline...")
        
        # Set date range
        if not end_date:
            end_date = date.today()
        if not start_date:
            start_date = end_date - timedelta(days=30)
        
        logger.info(f"Processing data from {start_date} to {end_date}")
        
        # Initialize crawlers
        crawlers = {}
        if vietcap_api_key:
            crawlers['vietcap'] = VietCapCrawler(vietcap_api_key)
        if hose_api_key:
            crawlers['hose'] = HOSECrawler(hose_api_key)
        if hnx_api_key:
            crawlers['hnx'] = HNXCrawler(hnx_api_key)
        
        if not crawlers:
            logger.warning("No API keys provided, using sample data")
            return run_sample_etl(db_manager, data_processor, technical_calculator)
        
        # Get stock list
        all_stocks = []
        for exchange, crawler in crawlers.items():
            try:
                stocks = crawler.get_stock_list()
                all_stocks.extend(stocks)
                logger.info(f"Retrieved {len(stocks)} stocks from {exchange}")
            except Exception as e:
                logger.error(f"Failed to get stocks from {exchange}: {e}")
        
        # Filter stocks if specified
        if symbols:
            all_stocks = [stock for stock in all_stocks if stock['symbol'] in symbols]
        if exchanges:
            all_stocks = [stock for stock in all_stocks if stock['exchange'] in exchanges]
        
        logger.info(f"Processing {len(all_stocks)} stocks")
        
        # Process each stock
        total_ohlcv_records = 0
        total_fundamental_records = 0
        
        for i, stock in enumerate(all_stocks):
            symbol = stock['symbol']
            exchange = stock['exchange']
            
            logger.info(f"Processing {symbol} ({i+1}/{len(all_stocks)})")
            
            # Get crawler for this exchange
            crawler = None
            for exchange_name, crawler_instance in crawlers.items():
                if exchange_name.upper() == exchange.upper():
                    crawler = crawler_instance
                    break
            
            if not crawler:
                logger.warning(f"No crawler available for {exchange}")
                continue
            
            try:
                # Extract OHLCV data
                ohlcv_data = crawler.get_ohlcv_data(symbol, start_date, end_date)
                if ohlcv_data:
                    # Transform data
                    normalized_ohlcv = data_processor.normalize_ohlcv_data(ohlcv_data)
                    deduplicated_ohlcv = data_processor.deduplicate_data(normalized_ohlcv, ['symbol', 'date'])
                    
                    # Load data
                    ohlcv_count = db_manager.insert_ohlcv_data(deduplicated_ohlcv)
                    total_ohlcv_records += ohlcv_count
                    
                    # Calculate technical indicators
                    if deduplicated_ohlcv:
                        ohlcv_df = pd.DataFrame(deduplicated_ohlcv)
                        ohlcv_df['date'] = pd.to_datetime(ohlcv_df['date'])
                        ohlcv_df = ohlcv_df.set_index('date')
                        
                        # Calculate indicators
                        indicators_df = technical_calculator.calculate_all_indicators(ohlcv_df)
                        
                        # Convert to records
                        indicators_data = indicators_df.reset_index().to_dict('records')
                        
                        # Load indicators
                        indicators_count = db_manager.insert_technical_indicators(indicators_data)
                        logger.info(f"Loaded {indicators_count} technical indicator records for {symbol}")
                
                # Extract fundamental data
                fundamental_data = crawler.get_fundamental_data(symbol, start_date, end_date)
                if fundamental_data:
                    # Transform data
                    normalized_fundamental = data_processor.normalize_fundamental_data(fundamental_data)
                    deduplicated_fundamental = data_processor.deduplicate_data(normalized_fundamental, ['symbol', 'date'])
                    
                    # Load data
                    fundamental_count = db_manager.insert_fundamental_data(deduplicated_fundamental)
                    total_fundamental_records += fundamental_count
                
            except Exception as e:
                logger.error(f"Error processing {symbol}: {e}")
                continue
        
        # Run data quality checks
        logger.info("Running data quality checks...")
        quality_results = quality_checker.run_all_quality_checks()
        
        # Log quality results
        for check_type, issues in quality_results.items():
            if issues:
                logger.warning(f"{check_type}: {len(issues)} issues found")
                for issue in issues[:5]:  # Log first 5 issues
                    logger.warning(f"  - {issue}")
            else:
                logger.info(f"{check_type}: No issues found")
        
        logger.info(f"ETL pipeline completed successfully")
        logger.info(f"Total OHLCV records: {total_ohlcv_records}")
        logger.info(f"Total fundamental records: {total_fundamental_records}")
        
        return True
        
    except Exception as e:
        logger.error(f"ETL pipeline failed: {e}")
        return False

def run_sample_etl(db_manager, data_processor, technical_calculator):
    """Run ETL with sample data"""
    
    try:
        logger.info("Running ETL with sample data...")
        
        # Load sample data
        data_dir = os.path.join(os.path.dirname(__file__), '../data/sample')
        
        # Load OHLCV data
        ohlcv_file = os.path.join(data_dir, 'sample_ohlcv_data.csv')
        if os.path.exists(ohlcv_file):
            import pandas as pd
            ohlcv_df = pd.read_csv(ohlcv_file)
            ohlcv_data = ohlcv_df.to_dict('records')
            
            # Convert date to datetime
            for record in ohlcv_data:
                record['date'] = pd.to_datetime(record['date']).date()
            
            # Transform and load
            normalized_ohlcv = data_processor.normalize_ohlcv_data(ohlcv_data)
            deduplicated_ohlcv = data_processor.deduplicate_data(normalized_ohlcv, ['symbol', 'date'])
            
            ohlcv_count = db_manager.insert_ohlcv_data(deduplicated_ohlcv)
            logger.info(f"Loaded {ohlcv_count} sample OHLCV records")
            
            # Calculate technical indicators
            if deduplicated_ohlcv:
                ohlcv_df = pd.DataFrame(deduplicated_ohlcv)
                ohlcv_df['date'] = pd.to_datetime(ohlcv_df['date'])
                ohlcv_df = ohlcv_df.set_index('date')
                
                # Calculate indicators
                indicators_df = technical_calculator.calculate_all_indicators(ohlcv_df)
                
                # Convert to records
                indicators_data = indicators_df.reset_index().to_dict('records')
                
                # Load indicators
                indicators_count = db_manager.insert_technical_indicators(indicators_data)
                logger.info(f"Loaded {indicators_count} technical indicator records")
        
        # Load fundamental data
        fundamental_file = os.path.join(data_dir, 'sample_fundamental_data.csv')
        if os.path.exists(fundamental_file):
            fundamental_df = pd.read_csv(fundamental_file)
            fundamental_data = fundamental_df.to_dict('records')
            
            # Convert date to datetime
            for record in fundamental_data:
                record['date'] = pd.to_datetime(record['date']).date()
            
            # Transform and load
            normalized_fundamental = data_processor.normalize_fundamental_data(fundamental_data)
            deduplicated_fundamental = data_processor.deduplicate_data(normalized_fundamental, ['symbol', 'date'])
            
            fundamental_count = db_manager.insert_fundamental_data(deduplicated_fundamental)
            logger.info(f"Loaded {fundamental_count} sample fundamental records")
        
        return True
        
    except Exception as e:
        logger.error(f"Sample ETL failed: {e}")
        return False

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description="Vietnamese Stock Market ETL Pipeline")
    parser.add_argument("--start-date", type=str, help="Start date (YYYY-MM-DD)")
    parser.add_argument("--end-date", type=str, help="End date (YYYY-MM-DD)")
    parser.add_argument("--symbols", nargs="+", help="Stock symbols to process")
    parser.add_argument("--exchanges", nargs="+", help="Exchanges to process")
    parser.add_argument("--sample", action="store_true", help="Run with sample data")
    
    args = parser.parse_args()
    
    # Parse dates
    start_date = None
    end_date = None
    
    if args.start_date:
        start_date = datetime.strptime(args.start_date, '%Y-%m-%d').date()
    if args.end_date:
        end_date = datetime.strptime(args.end_date, '%Y-%m-%d').date()
    
    # Run ETL pipeline
    if args.sample:
        # Run with sample data
        database_url = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/vietnam_stocks')
        db_manager = DatabaseManager(database_url)
        data_processor = DataProcessor()
        technical_calculator = TechnicalIndicators()
        
        success = run_sample_etl(db_manager, data_processor, technical_calculator)
    else:
        # Run with real data
        success = run_etl_pipeline(
            start_date=start_date,
            end_date=end_date,
            symbols=args.symbols,
            exchanges=args.exchanges
        )
    
    if success:
        logger.info("ETL pipeline completed successfully")
        sys.exit(0)
    else:
        logger.error("ETL pipeline failed")
        sys.exit(1)

if __name__ == "__main__":
    main()

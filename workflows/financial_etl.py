"""
Prefect Workflow for Vietnamese Stock Market Fundamental Data ETL

This workflow automates:
1. Financial statement data collection
2. Financial ratio calculations
3. Intrinsic valuation calculations
4. Data quality monitoring
"""

from prefect import flow, task
from prefect.task_runners import ConcurrentTaskRunner
from datetime import datetime, timedelta
import pandas as pd
import logging
import sys
import os

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from modules.fundamental_analysis import (
    FinancialDataIngestion,
    FinancialRatiosCalculator,
    IntrinsicValuationModel,
    FundamentalScreener
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB configuration
MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
DATABASE_NAME = 'vietnam_stocks_fundamentals'

@task(name="get-stock-symbols", retries=3, retry_delay_seconds=60)
def get_stock_symbols() -> list:
    """
    Get list of all Vietnamese stock symbols to process
    
    Returns:
        List of stock symbols
    """
    try:
        logger.info("Fetching stock symbols...")
        
        # TODO: Implement actual API call or database query
        # For now, returning major Vietnamese stocks
        symbols = [
            'VIC', 'VHM', 'VCB', 'FPT', 'MSN', 'HPG', 'TCB', 'VRE',
            'MWG', 'VNM', 'GAS', 'PLX', 'SAB', 'VJC', 'ACB',
            'BID', 'CTG', 'VPB', 'POW', 'SSI', 'HDB', 'MBB',
            'NVL', 'PDR', 'VPI', 'GEX', 'REE', 'DHG', 'PNJ',
            'VGC', 'VHC', 'KDH', 'DXG', 'BCM', 'HNG', 'VCI'
        ]
        
        logger.info(f"Retrieved {len(symbols)} stock symbols")
        return symbols
        
    except Exception as e:
        logger.error(f"Error getting stock symbols: {e}")
        raise

@task(name="extract-financial-data", retries=2, retry_delay_seconds=30)
def extract_financial_data(symbol: str, years: int = 10) -> dict:
    """
    Extract financial statement data for a symbol
    
    Args:
        symbol: Stock symbol
        years: Number of years of historical data
        
    Returns:
        Dict with extraction status
    """
    try:
        logger.info(f"Extracting financial data for {symbol}")
        
        ingestion = FinancialDataIngestion(MONGO_URI, DATABASE_NAME)
        
        # Calculate year range
        end_year = datetime.now().year
        start_year = end_year - years
        
        # Download from multiple sources
        financial_data = ingestion.get_historical_financials(symbol, start_year, end_year)
        
        records_count = len(financial_data) if not financial_data.empty else 0
        
        logger.info(f"Extracted {records_count} financial records for {symbol}")
        
        return {
            'symbol': symbol,
            'status': 'success' if records_count > 0 else 'no_data',
            'records': records_count,
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error extracting data for {symbol}: {e}")
        return {
            'symbol': symbol,
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

@task(name="calculate-financial-ratios", retries=2)
def calculate_financial_ratios(symbol: str) -> dict:
    """
    Calculate comprehensive financial ratios for a symbol
    
    Args:
        symbol: Stock symbol
        
    Returns:
        Dict with calculation status
    """
    try:
        logger.info(f"Calculating financial ratios for {symbol}")
        
        ingestion = FinancialDataIngestion(MONGO_URI, DATABASE_NAME)
        calculator = FinancialRatiosCalculator(MONGO_URI, DATABASE_NAME)
        
        # Get financial data
        end_year = datetime.now().year
        start_year = end_year - 10
        financial_data = ingestion.get_historical_financials(symbol, start_year, end_year)
        
        if financial_data.empty:
            logger.warning(f"No financial data for {symbol}")
            return {
                'symbol': symbol,
                'status': 'no_data',
                'timestamp': datetime.now().isoformat()
            }
        
        # Calculate all ratios
        ratios = calculator.calculate_all_ratios(symbol, financial_data)
        
        # Calculate health score
        health_score = calculator.calculate_health_score(symbol, ratios)
        
        # Calculate trends
        trends = calculator.calculate_trend_metrics(symbol, ratios, years=5)
        
        logger.info(f"Calculated ratios for {symbol} (Health Score: {health_score:.1f})")
        
        return {
            'symbol': symbol,
            'status': 'success',
            'health_score': health_score,
            'ratios_count': len(ratios),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error calculating ratios for {symbol}: {e}")
        return {
            'symbol': symbol,
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

@task(name="calculate-intrinsic-valuations")
def calculate_intrinsic_valuations(symbol: str) -> dict:
    """
    Calculate intrinsic valuations using multiple models
    
    Args:
        symbol: Stock symbol
        
    Returns:
        Dict with valuation status
    """
    try:
        logger.info(f"Calculating intrinsic valuations for {symbol}")
        
        valuation = IntrinsicValuationModel(MONGO_URI, DATABASE_NAME)
        
        # Calculate all valuation models
        valuations = valuation.calculate_all_models(symbol)
        
        if not valuations:
            logger.warning(f"Could not calculate valuations for {symbol}")
            return {
                'symbol': symbol,
                'status': 'no_data',
                'timestamp': datetime.now().isoformat()
            }
        
        # Extract consensus
        consensus = valuations.get('consensus', {})
        intrinsic_value = consensus.get('intrinsic_value', 0)
        margin_of_safety = consensus.get('margin_of_safety', 0)
        recommendation = consensus.get('recommendation', 'HOLD')
        
        logger.info(f"Valuations for {symbol}: ₫{intrinsic_value:,.0f} ({recommendation})")
        
        return {
            'symbol': symbol,
            'status': 'success',
            'intrinsic_value': intrinsic_value,
            'margin_of_safety': margin_of_safety,
            'recommendation': recommendation,
            'models_used': len(valuations),
            'timestamp': datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Error calculating valuations for {symbol}: {e}")
        return {
            'symbol': symbol,
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

@task(name="generate-quality-report")
def generate_quality_report(results: list) -> dict:
    """
    Generate data quality report from ETL results
    
    Args:
        results: List of task results
        
    Returns:
        Dict with quality metrics
    """
    try:
        logger.info("Generating data quality report...")
        
        total_symbols = len(results)
        successful = sum(1 for r in results if r.get('status') == 'success')
        errors = sum(1 for r in results if r.get('status') == 'error')
        no_data = sum(1 for r in results if r.get('status') == 'no_data')
        
        success_rate = (successful / total_symbols * 100) if total_symbols > 0 else 0
        
        report = {
            'total_symbols': total_symbols,
            'successful': successful,
            'errors': errors,
            'no_data': no_data,
            'success_rate': success_rate,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Quality Report: {successful}/{total_symbols} successful ({success_rate:.1f}%)")
        
        return report
        
    except Exception as e:
        logger.error(f"Error generating quality report: {e}")
        return {
            'status': 'error',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }

@flow(name="Monthly Financial Data ETL", task_runner=ConcurrentTaskRunner())
def monthly_financial_etl(symbols: list = None, years: int = 10):
    """
    Monthly ETL workflow for financial data
    
    Args:
        symbols: List of symbols to process (None = all symbols)
        years: Years of historical data to process
    """
    logger.info("=" * 80)
    logger.info("Starting Monthly Financial Data ETL")
    logger.info("=" * 80)
    
    # Get symbols if not provided
    if symbols is None:
        symbols = get_stock_symbols()
    
    logger.info(f"Processing {len(symbols)} symbols")
    
    # Phase 1: Extract financial data
    logger.info("\n📥 Phase 1: Extracting Financial Data")
    extraction_results = []
    for symbol in symbols:
        result = extract_financial_data(symbol, years)
        extraction_results.append(result)
    
    extraction_report = generate_quality_report(extraction_results)
    logger.info(f"Extraction complete: {extraction_report}")
    
    # Phase 2: Calculate financial ratios
    logger.info("\n🧮 Phase 2: Calculating Financial Ratios")
    ratio_results = []
    for symbol in symbols:
        result = calculate_financial_ratios(symbol)
        ratio_results.append(result)
    
    ratio_report = generate_quality_report(ratio_results)
    logger.info(f"Ratio calculation complete: {ratio_report}")
    
    # Phase 3: Calculate intrinsic valuations
    logger.info("\n💰 Phase 3: Calculating Intrinsic Valuations")
    valuation_results = []
    for symbol in symbols:
        result = calculate_intrinsic_valuations(symbol)
        valuation_results.append(result)
    
    valuation_report = generate_quality_report(valuation_results)
    logger.info(f"Valuation calculation complete: {valuation_report}")
    
    # Final summary
    logger.info("\n" + "=" * 80)
    logger.info("ETL Pipeline Complete!")
    logger.info("=" * 80)
    logger.info(f"Extraction Success Rate: {extraction_report['success_rate']:.1f}%")
    logger.info(f"Ratio Calculation Success Rate: {ratio_report['success_rate']:.1f}%")
    logger.info(f"Valuation Success Rate: {valuation_report['success_rate']:.1f}%")
    logger.info("=" * 80)
    
    return {
        'extraction': extraction_report,
        'ratios': ratio_report,
        'valuations': valuation_report,
        'completed_at': datetime.now().isoformat()
    }

@flow(name="Weekly Quick Update")
def weekly_quick_update(symbols: list = None):
    """
    Weekly quick update workflow (only latest year)
    
    Args:
        symbols: List of symbols to update (None = all symbols)
    """
    logger.info("Starting Weekly Quick Update")
    
    # Get symbols if not provided
    if symbols is None:
        symbols = get_stock_symbols()
    
    # Only process last 2 years for weekly updates
    return monthly_financial_etl(symbols, years=2)

@flow(name="Daily Valuation Update")
def daily_valuation_update(symbols: list = None):
    """
    Daily valuation update workflow (recalculate with latest prices)
    
    Args:
        symbols: List of symbols to update (None = all symbols)
    """
    logger.info("Starting Daily Valuation Update")
    
    # Get symbols if not provided
    if symbols is None:
        symbols = get_stock_symbols()
    
    logger.info(f"Updating valuations for {len(symbols)} symbols")
    
    # Only recalculate valuations
    valuation_results = []
    for symbol in symbols:
        result = calculate_intrinsic_valuations(symbol)
        valuation_results.append(result)
    
    report = generate_quality_report(valuation_results)
    logger.info(f"Daily valuation update complete: {report}")
    
    return report

if __name__ == "__main__":
    # Run the monthly ETL workflow
    result = monthly_financial_etl()
    print("ETL Complete:", result)


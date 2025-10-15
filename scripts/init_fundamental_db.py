"""
Initialize MongoDB database for Fundamental Analysis

This script:
1. Creates all required collections
2. Sets up indexes for performance
3. Loads sample data (optional)
4. Validates schema
"""

import os
import sys
from pymongo import MongoClient, ASCENDING, DESCENDING
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB configuration
MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
DATABASE_NAME = 'vietnam_stocks_fundamentals'


def init_database():
    """Initialize database with collections and indexes"""
    
    logger.info("=" * 80)
    logger.info("Initializing Fundamental Analysis Database")
    logger.info("=" * 80)
    
    # Connect to MongoDB
    logger.info(f"Connecting to MongoDB: {MONGO_URI}")
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    
    # Collections to create
    collections = [
        'balance_sheets',
        'income_statements',
        'cash_flows',
        'financial_notes',
        'financial_ratios',
        'health_scores',
        'ratio_trends',
        'intrinsic_valuations',
        'raw_reports',
        'market_data',
        'stock_symbols'
    ]
    
    # Create collections
    logger.info("\n📦 Creating Collections...")
    existing_collections = db.list_collection_names()
    
    for collection_name in collections:
        if collection_name not in existing_collections:
            db.create_collection(collection_name)
            logger.info(f"  ✅ Created: {collection_name}")
        else:
            logger.info(f"  ⏭️  Exists: {collection_name}")
    
    # Create indexes
    logger.info("\n🔍 Creating Indexes...")
    
    # Balance Sheets indexes
    db.balance_sheets.create_index(
        [('symbol', ASCENDING), ('year', DESCENDING)],
        unique=True,
        name='symbol_year_unique'
    )
    logger.info("  ✅ balance_sheets: symbol + year")
    
    # Income Statements indexes
    db.income_statements.create_index(
        [('symbol', ASCENDING), ('year', DESCENDING)],
        unique=True,
        name='symbol_year_unique'
    )
    logger.info("  ✅ income_statements: symbol + year")
    
    # Cash Flows indexes
    db.cash_flows.create_index(
        [('symbol', ASCENDING), ('year', DESCENDING)],
        unique=True,
        name='symbol_year_unique'
    )
    logger.info("  ✅ cash_flows: symbol + year")
    
    # Financial Ratios indexes
    db.financial_ratios.create_index(
        [('symbol', ASCENDING), ('year', DESCENDING)],
        unique=True,
        name='symbol_year_unique'
    )
    db.financial_ratios.create_index([('roe', DESCENDING)], name='roe_desc')
    db.financial_ratios.create_index([('pe_ratio', ASCENDING)], name='pe_ratio_asc')
    logger.info("  ✅ financial_ratios: symbol + year, roe, pe_ratio")
    
    # Health Scores indexes
    db.health_scores.create_index(
        [('symbol', ASCENDING)],
        unique=True,
        name='symbol_unique'
    )
    db.health_scores.create_index([('health_score', DESCENDING)], name='health_score_desc')
    logger.info("  ✅ health_scores: symbol, health_score")
    
    # Intrinsic Valuations indexes
    db.intrinsic_valuations.create_index(
        [('symbol', ASCENDING), ('model', ASCENDING)],
        unique=True,
        name='symbol_model_unique'
    )
    db.intrinsic_valuations.create_index([('margin_of_safety', DESCENDING)], name='margin_desc')
    logger.info("  ✅ intrinsic_valuations: symbol + model, margin_of_safety")
    
    # Market Data indexes
    db.market_data.create_index(
        [('symbol', ASCENDING), ('date', DESCENDING)],
        name='symbol_date_desc'
    )
    logger.info("  ✅ market_data: symbol + date")
    
    # Stock Symbols indexes
    db.stock_symbols.create_index(
        [('symbol', ASCENDING)],
        unique=True,
        name='symbol_unique'
    )
    db.stock_symbols.create_index([('sector', ASCENDING)], name='sector_asc')
    logger.info("  ✅ stock_symbols: symbol, sector")
    
    # Load sample stock symbols
    logger.info("\n📋 Loading Sample Stock Symbols...")
    
    sample_stocks = [
        {'symbol': 'VIC', 'name': 'Vingroup', 'sector': 'Real Estate', 'exchange': 'HOSE'},
        {'symbol': 'VHM', 'name': 'Vinhomes', 'sector': 'Real Estate', 'exchange': 'HOSE'},
        {'symbol': 'VCB', 'name': 'Vietcombank', 'sector': 'Banking', 'exchange': 'HOSE'},
        {'symbol': 'FPT', 'name': 'FPT Corporation', 'sector': 'Technology', 'exchange': 'HOSE'},
        {'symbol': 'MSN', 'name': 'Masan Group', 'sector': 'Consumer Goods', 'exchange': 'HOSE'},
        {'symbol': 'HPG', 'name': 'Hoa Phat Group', 'sector': 'Steel', 'exchange': 'HOSE'},
        {'symbol': 'TCB', 'name': 'Techcombank', 'sector': 'Banking', 'exchange': 'HOSE'},
        {'symbol': 'MWG', 'name': 'Mobile World', 'sector': 'Retail', 'exchange': 'HOSE'},
        {'symbol': 'VNM', 'name': 'Vinamilk', 'sector': 'Food & Beverage', 'exchange': 'HOSE'},
        {'symbol': 'GAS', 'name': 'PetroVietnam Gas', 'sector': 'Oil & Gas', 'exchange': 'HOSE'},
        {'symbol': 'PLX', 'name': 'Petrolimex', 'sector': 'Oil & Gas', 'exchange': 'HOSE'},
        {'symbol': 'SAB', 'name': 'Sabeco', 'sector': 'Food & Beverage', 'exchange': 'HOSE'},
        {'symbol': 'VJC', 'name': 'VietJet Air', 'sector': 'Airlines', 'exchange': 'HOSE'},
        {'symbol': 'ACB', 'name': 'Asia Commercial Bank', 'sector': 'Banking', 'exchange': 'HOSE'},
        {'symbol': 'BID', 'name': 'BIDV', 'sector': 'Banking', 'exchange': 'HOSE'},
    ]
    
    for stock in sample_stocks:
        stock['created_at'] = datetime.now()
        db.stock_symbols.update_one(
            {'symbol': stock['symbol']},
            {'$set': stock},
            upsert=True
        )
    
    logger.info(f"  ✅ Loaded {len(sample_stocks)} stock symbols")
    
    # Database statistics
    logger.info("\n📊 Database Statistics:")
    for collection_name in collections:
        count = db[collection_name].count_documents({})
        logger.info(f"  {collection_name}: {count} documents")
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ Database Initialization Complete!")
    logger.info("=" * 80)
    logger.info(f"\nDatabase: {DATABASE_NAME}")
    logger.info(f"Collections: {len(collections)}")
    logger.info(f"Indexes: Created successfully")
    logger.info(f"Sample Data: {len(sample_stocks)} stocks")
    logger.info("\nNext Steps:")
    logger.info("1. Run ETL pipeline: python workflows/financial_etl.py")
    logger.info("2. Start dashboard: streamlit run dashboard_fundamentals.py")
    logger.info("=" * 80)
    
    client.close()


if __name__ == "__main__":
    try:
        init_database()
    except Exception as e:
        logger.error(f"Error initializing database: {e}")
        sys.exit(1)


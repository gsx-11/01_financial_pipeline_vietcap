"""
Load sample financial data for demo purposes
This creates realistic-looking data for FPT, VCB, and MWG
"""

import os
from pymongo import MongoClient
from datetime import datetime
import random

MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
DATABASE_NAME = 'vietnam_stocks_fundamentals'

def load_sample_data():
    """Load sample financial data"""
    
    print("Loading sample financial data...")
    
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    
    # Sample data for FPT (Technology - High Quality)
    fpt_years = list(range(2018, 2025))
    
    for year in fpt_years:
        # Financial ratios
        db.financial_ratios.update_one(
            {'symbol': 'FPT', 'year': year},
            {'$set': {
                'symbol': 'FPT',
                'year': year,
                'roe': 28.5 + random.uniform(-2, 2),
                'roa': 12.3 + random.uniform(-1, 1),
                'net_margin': 15.2 + random.uniform(-1, 1),
                'gross_margin': 25.5 + random.uniform(-1, 1),
                'operating_margin': 18.3 + random.uniform(-1, 1),
                'current_ratio': 1.8 + random.uniform(-0.2, 0.2),
                'quick_ratio': 1.4 + random.uniform(-0.2, 0.2),
                'debt_to_equity': 0.3 + random.uniform(-0.05, 0.05),
                'interest_coverage': 12.5 + random.uniform(-2, 2),
                'asset_turnover': 0.85 + random.uniform(-0.1, 0.1),
                'revenue_growth': 18.5 + random.uniform(-3, 3),
                'earnings_growth': 22.1 + random.uniform(-4, 4),
                'eps_growth': 20.5 + random.uniform(-3, 3),
                'pe_ratio': 18.5 + random.uniform(-2, 2),
                'pb_ratio': 4.2 + random.uniform(-0.5, 0.5),
                'updated_at': datetime.now()
            }},
            upsert=True
        )
    
    # Health score for FPT
    db.health_scores.update_one(
        {'symbol': 'FPT'},
        {'$set': {
            'symbol': 'FPT',
            'health_score': 88.5,
            'profitability_score': 28.5,
            'liquidity_score': 18.0,
            'efficiency_score': 17.5,
            'leverage_score': 19.5,
            'growth_score': 5.0,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    # Intrinsic valuations for FPT
    db.intrinsic_valuations.update_one(
        {'symbol': 'FPT', 'model': 'dcf'},
        {'$set': {
            'symbol': 'FPT',
            'model': 'dcf',
            'intrinsic_value_per_share': 135000,
            'current_price': 110000,
            'margin_of_safety': 18.5,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.intrinsic_valuations.update_one(
        {'symbol': 'FPT', 'model': 'graham'},
        {'$set': {
            'symbol': 'FPT',
            'model': 'graham',
            'intrinsic_value': 128000,
            'current_price': 110000,
            'margin_of_safety': 14.1,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.intrinsic_valuations.update_one(
        {'symbol': 'FPT', 'model': 'buffett'},
        {'$set': {
            'symbol': 'FPT',
            'model': 'buffett',
            'quality_score': 92.0,
            'meets_buffett_criteria': True,
            'recommendation': 'QUALITY',
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.intrinsic_valuations.update_one(
        {'symbol': 'FPT', 'model': 'consensus'},
        {'$set': {
            'symbol': 'FPT',
            'model': 'consensus',
            'intrinsic_value': 131500,
            'current_price': 110000,
            'margin_of_safety': 16.3,
            'recommendation': 'BUY',
            'models_used': 3,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    # Market data for FPT
    db.market_data.update_one(
        {'symbol': 'FPT'},
        {'$set': {
            'symbol': 'FPT',
            'close': 110000,
            'date': datetime.now(),
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    print("✅ Loaded FPT sample data (7 years)")
    
    # Sample data for VCB (Banking - Stable)
    for year in fpt_years:
        db.financial_ratios.update_one(
            {'symbol': 'VCB', 'year': year},
            {'$set': {
                'symbol': 'VCB',
                'year': year,
                'roe': 22.5 + random.uniform(-1, 1),
                'roa': 1.8 + random.uniform(-0.2, 0.2),
                'net_margin': 45.2 + random.uniform(-2, 2),
                'current_ratio': 1.2 + random.uniform(-0.1, 0.1),
                'debt_to_equity': 6.5 + random.uniform(-0.5, 0.5),
                'revenue_growth': 12.5 + random.uniform(-2, 2),
                'earnings_growth': 15.1 + random.uniform(-2, 2),
                'pe_ratio': 14.5 + random.uniform(-1, 1),
                'pb_ratio': 3.2 + random.uniform(-0.3, 0.3),
                'updated_at': datetime.now()
            }},
            upsert=True
        )
    
    db.health_scores.update_one(
        {'symbol': 'VCB'},
        {'$set': {
            'symbol': 'VCB',
            'health_score': 82.0,
            'profitability_score': 25.0,
            'liquidity_score': 15.0,
            'efficiency_score': 16.0,
            'leverage_score': 18.0,
            'growth_score': 8.0,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.market_data.update_one(
        {'symbol': 'VCB'},
        {'$set': {
            'symbol': 'VCB',
            'close': 92000,
            'date': datetime.now(),
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    print("✅ Loaded VCB sample data")
    
    # Sample data for MWG (Retail - Value)
    for year in fpt_years:
        db.financial_ratios.update_one(
            {'symbol': 'MWG', 'year': year},
            {'$set': {
                'symbol': 'MWG',
                'year': year,
                'roe': 24.5 + random.uniform(-2, 2),
                'roa': 10.3 + random.uniform(-1, 1),
                'net_margin': 3.8 + random.uniform(-0.5, 0.5),
                'gross_margin': 15.5 + random.uniform(-1, 1),
                'current_ratio': 1.5 + random.uniform(-0.2, 0.2),
                'debt_to_equity': 0.7 + random.uniform(-0.1, 0.1),
                'revenue_growth': 15.5 + random.uniform(-3, 3),
                'earnings_growth': 18.1 + random.uniform(-4, 4),
                'pe_ratio': 12.5 + random.uniform(-2, 2),
                'pb_ratio': 2.8 + random.uniform(-0.3, 0.3),
                'updated_at': datetime.now()
            }},
            upsert=True
        )
    
    db.health_scores.update_one(
        {'symbol': 'MWG'},
        {'$set': {
            'symbol': 'MWG',
            'health_score': 78.5,
            'profitability_score': 22.0,
            'liquidity_score': 16.0,
            'efficiency_score': 15.5,
            'leverage_score': 17.0,
            'growth_score': 8.0,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.market_data.update_one(
        {'symbol': 'MWG'},
        {'$set': {
            'symbol': 'MWG',
            'close': 68000,
            'date': datetime.now(),
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    print("✅ Loaded MWG sample data")
    
    # Sample data for VNM (Consumer Goods - Dividend)
    for year in fpt_years:
        db.financial_ratios.update_one(
            {'symbol': 'VNM', 'year': year},
            {'$set': {
                'symbol': 'VNM',
                'year': year,
                'roe': 26.5 + random.uniform(-1, 1),
                'roa': 15.3 + random.uniform(-1, 1),
                'net_margin': 18.2 + random.uniform(-1, 1),
                'gross_margin': 42.5 + random.uniform(-2, 2),
                'current_ratio': 2.1 + random.uniform(-0.2, 0.2),
                'debt_to_equity': 0.2 + random.uniform(-0.05, 0.05),
                'revenue_growth': 8.5 + random.uniform(-2, 2),
                'earnings_growth': 7.1 + random.uniform(-2, 2),
                'pe_ratio': 16.5 + random.uniform(-2, 2),
                'pb_ratio': 4.8 + random.uniform(-0.5, 0.5),
                'dividend_yield': 5.2 + random.uniform(-0.5, 0.5),
                'payout_ratio': 55 + random.uniform(-5, 5),
                'updated_at': datetime.now()
            }},
            upsert=True
        )
    
    db.health_scores.update_one(
        {'symbol': 'VNM'},
        {'$set': {
            'symbol': 'VNM',
            'health_score': 85.0,
            'profitability_score': 26.0,
            'liquidity_score': 19.0,
            'efficiency_score': 16.0,
            'leverage_score': 20.0,
            'growth_score': 4.0,
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    db.market_data.update_one(
        {'symbol': 'VNM'},
        {'$set': {
            'symbol': 'VNM',
            'close': 72000,
            'date': datetime.now(),
            'updated_at': datetime.now()
        }},
        upsert=True
    )
    
    print("✅ Loaded VNM sample data")
    
    # Statistics
    print("\n📊 Database Statistics:")
    print(f"  Financial Ratios: {db.financial_ratios.count_documents({})} records")
    print(f"  Health Scores: {db.health_scores.count_documents({})} records")
    print(f"  Valuations: {db.intrinsic_valuations.count_documents({})} records")
    print(f"  Market Data: {db.market_data.count_documents({})} records")
    
    print("\n✅ Sample data loaded successfully!")
    print("\nReady to launch dashboard:")
    print("  streamlit run dashboard_fundamentals.py")
    
    client.close()

if __name__ == "__main__":
    load_sample_data()



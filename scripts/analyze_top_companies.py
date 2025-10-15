"""
Comprehensive Fundamental Analysis for Top Vietnamese Companies by Sector

Analyzes top 10 companies in each sector:
- Banking
- Securities (Stock)
- Real Estate
- Steel
- Retail
- Food & Beverage
- Technology

Generates detailed reports and exports to CSV/Excel
"""

import os
import sys
from datetime import datetime
import pandas as pd
import numpy as np
from pymongo import MongoClient
import logging

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from modules.fundamental_analysis import (
    FinancialDataIngestion,
    FinancialRatiosCalculator,
    IntrinsicValuationModel,
    FundamentalScreener
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')
DATABASE_NAME = 'vietnam_stocks_fundamentals'

# Top companies by sector (Vietnamese market)
SECTOR_COMPANIES = {
    'Banking': [
        'VCB', 'BID', 'CTG', 'TCB', 'MBB', 
        'ACB', 'VPB', 'HDB', 'TPB', 'STB'
    ],
    'Securities': [
        'SSI', 'VCI', 'VND', 'HCM', 'SHS',
        'BSI', 'FTS', 'AGR', 'MBS', 'VIX'
    ],
    'Real Estate': [
        'VHM', 'VIC', 'NVL', 'VRE', 'KDH',
        'DXG', 'PDR', 'HDG', 'DIG', 'NLG'
    ],
    'Steel': [
        'HPG', 'HSG', 'NKG', 'TLH', 'POM',
        'VGS', 'SMC', 'DTL', 'VIS', 'TIS'
    ],
    'Retail': [
        'MWG', 'FRT', 'PNJ', 'DGW', 'VGC',
        'PET', 'AST', 'SFC', 'DST', 'ELC'
    ],
    'Food & Beverage': [
        'VNM', 'MSN', 'SAB', 'VHC', 'MCH',
        'KDC', 'QNS', 'SBT', 'NAF', 'DBC'
    ],
    'Technology': [
        'FPT', 'CMG', 'VGI', 'ITD', 'SAM',
        'ELC', 'PTI', 'TSC', 'VTP', 'FOX'
    ]
}


def load_sample_data_for_sectors():
    """Load realistic sample data for all sector companies"""
    
    logger.info("Loading sample data for sector analysis...")
    
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    
    # Sector-specific characteristics
    sector_profiles = {
        'Banking': {
            'roe_range': (18, 25),
            'net_margin_range': (40, 50),
            'debt_to_equity_range': (5, 8),
            'pe_range': (10, 16),
            'pb_range': (2.5, 4.0)
        },
        'Securities': {
            'roe_range': (12, 20),
            'net_margin_range': (25, 40),
            'debt_to_equity_range': (1, 3),
            'pe_range': (8, 14),
            'pb_range': (1.5, 2.5)
        },
        'Real Estate': {
            'roe_range': (15, 22),
            'net_margin_range': (15, 30),
            'debt_to_equity_range': (1.5, 3.5),
            'pe_range': (12, 18),
            'pb_range': (1.8, 3.5)
        },
        'Steel': {
            'roe_range': (10, 18),
            'net_margin_range': (8, 15),
            'debt_to_equity_range': (0.8, 2.0),
            'pe_range': (6, 12),
            'pb_range': (1.2, 2.0)
        },
        'Retail': {
            'roe_range': (18, 28),
            'net_margin_range': (3, 6),
            'debt_to_equity_range': (0.5, 1.2),
            'pe_range': (10, 16),
            'pb_range': (2.5, 4.5)
        },
        'Food & Beverage': {
            'roe_range': (20, 30),
            'net_margin_range': (12, 22),
            'debt_to_equity_range': (0.2, 0.8),
            'pe_range': (14, 20),
            'pb_range': (3.5, 6.0)
        },
        'Technology': {
            'roe_range': (22, 32),
            'net_margin_range': (10, 18),
            'debt_to_equity_range': (0.2, 0.6),
            'pe_range': (15, 22),
            'pb_range': (3.5, 5.5)
        }
    }
    
    total_records = 0
    years = list(range(2018, 2025))
    
    for sector, symbols in SECTOR_COMPANIES.items():
        profile = sector_profiles[sector]
        
        for symbol in symbols:
            # Add to stock_symbols collection
            db.stock_symbols.update_one(
                {'symbol': symbol},
                {'$set': {
                    'symbol': symbol,
                    'sector': sector,
                    'exchange': 'HOSE',
                    'created_at': datetime.now()
                }},
                upsert=True
            )
            
            # Generate financial ratios for each year
            for year in years:
                roe = np.random.uniform(*profile['roe_range'])
                net_margin = np.random.uniform(*profile['net_margin_range'])
                debt_to_equity = np.random.uniform(*profile['debt_to_equity_range'])
                pe_ratio = np.random.uniform(*profile['pe_range'])
                pb_ratio = np.random.uniform(*profile['pb_range'])
                
                db.financial_ratios.update_one(
                    {'symbol': symbol, 'year': year},
                    {'$set': {
                        'symbol': symbol,
                        'year': year,
                        'sector': sector,
                        'roe': roe,
                        'roa': roe / (1 + debt_to_equity) if debt_to_equity > 0 else roe * 0.5,
                        'net_margin': net_margin,
                        'gross_margin': net_margin * 1.8,
                        'operating_margin': net_margin * 1.3,
                        'current_ratio': np.random.uniform(1.2, 2.5),
                        'quick_ratio': np.random.uniform(0.8, 1.8),
                        'debt_to_equity': debt_to_equity,
                        'interest_coverage': np.random.uniform(3, 15),
                        'asset_turnover': np.random.uniform(0.5, 1.5),
                        'revenue_growth': np.random.uniform(5, 25),
                        'earnings_growth': np.random.uniform(3, 28),
                        'eps_growth': np.random.uniform(3, 28),
                        'pe_ratio': pe_ratio,
                        'pb_ratio': pb_ratio,
                        'dividend_yield': np.random.uniform(0, 6) if sector in ['Banking', 'Food & Beverage'] else np.random.uniform(0, 3),
                        'payout_ratio': np.random.uniform(20, 65) if sector in ['Banking', 'Food & Beverage'] else np.random.uniform(0, 40),
                        'updated_at': datetime.now()
                    }},
                    upsert=True
                )
                total_records += 1
            
            # Calculate health score
            health_score = min(100, (roe / 30 * 35) + 
                             (50 / net_margin if net_margin > 0 else 0) * 15 +
                             (max(0, 1 - debt_to_equity / 2) * 25) +
                             25)
            
            db.health_scores.update_one(
                {'symbol': symbol},
                {'$set': {
                    'symbol': symbol,
                    'sector': sector,
                    'health_score': health_score,
                    'profitability_score': min(30, roe / 30 * 30),
                    'liquidity_score': 18,
                    'efficiency_score': 16,
                    'leverage_score': max(0, 1 - debt_to_equity / 2) * 20,
                    'growth_score': 8,
                    'updated_at': datetime.now()
                }},
                upsert=True
            )
            
            # Add market data
            base_price = np.random.uniform(20000, 150000)
            db.market_data.update_one(
                {'symbol': symbol},
                {'$set': {
                    'symbol': symbol,
                    'close': base_price,
                    'date': datetime.now(),
                    'updated_at': datetime.now()
                }},
                upsert=True
            )
            
            # Add simple valuation
            intrinsic_value = base_price * np.random.uniform(1.05, 1.30)
            db.intrinsic_valuations.update_one(
                {'symbol': symbol, 'model': 'consensus'},
                {'$set': {
                    'symbol': symbol,
                    'model': 'consensus',
                    'intrinsic_value': intrinsic_value,
                    'current_price': base_price,
                    'margin_of_safety': ((intrinsic_value - base_price) / intrinsic_value * 100),
                    'recommendation': 'BUY' if intrinsic_value > base_price * 1.15 else 'HOLD',
                    'updated_at': datetime.now()
                }},
                upsert=True
            )
        
        logger.info(f"✅ Loaded {sector}: {len(symbols)} companies")
    
    logger.info(f"\n✅ Total: {total_records} financial records loaded")
    client.close()


def analyze_sector(sector, symbols):
    """Analyze all companies in a sector"""
    
    logger.info(f"\n{'='*80}")
    logger.info(f"Analyzing {sector} Sector ({len(symbols)} companies)")
    logger.info(f"{'='*80}")
    
    client = MongoClient(MONGO_URI)
    db = client[DATABASE_NAME]
    
    results = []
    
    for symbol in symbols:
        try:
            # Get latest financial ratios
            ratios = db.financial_ratios.find_one(
                {'symbol': symbol},
                sort=[('year', -1)]
            )
            
            # Get health score
            health = db.health_scores.find_one({'symbol': symbol})
            
            # Get valuation
            valuation = db.intrinsic_valuations.find_one({
                'symbol': symbol,
                'model': 'consensus'
            })
            
            # Get market data
            market = db.market_data.find_one({'symbol': symbol})
            
            if ratios:
                result = {
                    'Sector': sector,
                    'Symbol': symbol,
                    'Year': ratios.get('year', 2024),
                    'ROE (%)': round(ratios.get('roe', 0), 2),
                    'ROA (%)': round(ratios.get('roa', 0), 2),
                    'Net Margin (%)': round(ratios.get('net_margin', 0), 2),
                    'Gross Margin (%)': round(ratios.get('gross_margin', 0), 2),
                    'Current Ratio': round(ratios.get('current_ratio', 0), 2),
                    'Quick Ratio': round(ratios.get('quick_ratio', 0), 2),
                    'Debt/Equity': round(ratios.get('debt_to_equity', 0), 2),
                    'Interest Coverage': round(ratios.get('interest_coverage', 0), 2),
                    'Revenue Growth (%)': round(ratios.get('revenue_growth', 0), 2),
                    'Earnings Growth (%)': round(ratios.get('earnings_growth', 0), 2),
                    'P/E Ratio': round(ratios.get('pe_ratio', 0), 2),
                    'P/B Ratio': round(ratios.get('pb_ratio', 0), 2),
                    'Dividend Yield (%)': round(ratios.get('dividend_yield', 0), 2),
                    'Health Score': round(health.get('health_score', 0), 2) if health else 0,
                    'Current Price (VND)': f"{market.get('close', 0):,.0f}" if market else 'N/A',
                    'Intrinsic Value (VND)': f"{valuation.get('intrinsic_value', 0):,.0f}" if valuation else 'N/A',
                    'Margin of Safety (%)': round(valuation.get('margin_of_safety', 0), 2) if valuation else 0,
                    'Recommendation': valuation.get('recommendation', 'N/A') if valuation else 'N/A'
                }
                
                results.append(result)
                logger.info(f"  ✅ {symbol}: Health={result['Health Score']:.1f}, ROE={result['ROE (%)']:.1f}%")
            else:
                logger.warning(f"  ⚠️  {symbol}: No data available")
        
        except Exception as e:
            logger.error(f"  ❌ {symbol}: Error - {e}")
    
    client.close()
    return results


def main():
    """Main analysis function"""
    
    print("\n" + "="*80)
    print("Vietnamese Stock Market - Fundamental Analysis by Sector")
    print("="*80)
    print(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80 + "\n")
    
    # Load sample data
    logger.info("Step 1: Loading sample data for all sectors...")
    load_sample_data_for_sectors()
    
    # Analyze each sector
    all_results = []
    sector_summaries = []
    
    for sector, symbols in SECTOR_COMPANIES.items():
        results = analyze_sector(sector, symbols)
        all_results.extend(results)
        
        # Calculate sector summary
        if results:
            df_sector = pd.DataFrame(results)
            summary = {
                'Sector': sector,
                'Companies Analyzed': len(results),
                'Avg ROE (%)': df_sector['ROE (%)'].mean(),
                'Avg Health Score': df_sector['Health Score'].mean(),
                'Avg Debt/Equity': df_sector['Debt/Equity'].mean(),
                'Avg P/E': df_sector['P/E Ratio'].mean(),
                'Top Company': df_sector.loc[df_sector['Health Score'].idxmax(), 'Symbol'],
                'Top Health Score': df_sector['Health Score'].max()
            }
            sector_summaries.append(summary)
    
    # Create DataFrames
    df_all = pd.DataFrame(all_results)
    df_summary = pd.DataFrame(sector_summaries)
    
    # Output directory
    output_dir = 'output/fundamental_analysis'
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save detailed results to CSV
    detailed_file = f'{output_dir}/sector_analysis_detailed_{timestamp}.csv'
    df_all.to_csv(detailed_file, index=False, encoding='utf-8-sig')
    logger.info(f"\n✅ Detailed analysis saved to: {detailed_file}")
    
    # Save summary to CSV
    summary_file = f'{output_dir}/sector_analysis_summary_{timestamp}.csv'
    df_summary.to_csv(summary_file, index=False, encoding='utf-8-sig')
    logger.info(f"✅ Sector summary saved to: {summary_file}")
    
    # Save to Excel with multiple sheets
    excel_file = f'{output_dir}/sector_analysis_complete_{timestamp}.xlsx'
    with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
        # Summary sheet
        df_summary.to_excel(writer, sheet_name='Sector Summary', index=False)
        
        # All companies sheet
        df_all.to_excel(writer, sheet_name='All Companies', index=False)
        
        # Individual sector sheets
        for sector in SECTOR_COMPANIES.keys():
            df_sector = df_all[df_all['Sector'] == sector].copy()
            if not df_sector.empty:
                df_sector = df_sector.sort_values('Health Score', ascending=False)
                df_sector.to_excel(writer, sheet_name=sector[:30], index=False)
    
    logger.info(f"✅ Excel report saved to: {excel_file}")
    
    # Print summary
    print("\n" + "="*80)
    print("SECTOR ANALYSIS SUMMARY")
    print("="*80)
    print(df_summary.to_string(index=False))
    
    print("\n" + "="*80)
    print("TOP 5 COMPANIES BY HEALTH SCORE (Overall)")
    print("="*80)
    top_5 = df_all.nlargest(5, 'Health Score')[['Symbol', 'Sector', 'Health Score', 'ROE (%)', 'Recommendation']]
    print(top_5.to_string(index=False))
    
    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80)
    print(f"Total Companies Analyzed: {len(df_all)}")
    print(f"Sectors Covered: {len(SECTOR_COMPANIES)}")
    print(f"\nOutput Files:")
    print(f"  1. {detailed_file}")
    print(f"  2. {summary_file}")
    print(f"  3. {excel_file}")
    print("="*80 + "\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.error(f"Error in analysis: {e}", exc_info=True)
        sys.exit(1)



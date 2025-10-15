"""
Demo Three-Step Fundamental Analysis

This script demonstrates the three-step analysis process using sample data
when MongoDB is not available.
"""

import os
import sys
import pandas as pd
import numpy as np
from datetime import datetime
import logging

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_sample_data():
    """Create sample data for demonstration"""
    
    # Sample companies with various characteristics
    companies = [
        # Strong fundamentals, good value, high growth
        {'symbol': 'FPT', 'sector': 'Technology', 'health_score': 88.5, 'roe': 28.5, 'roa': 15.2, 
         'net_margin': 12.8, 'debt_to_equity': 0.3, 'current_ratio': 2.1, 'revenue_growth': 18.5,
         'earnings_growth': 22.1, 'pe_ratio': 14.2, 'pb_ratio': 2.8, 'intrinsic_value': 85000,
         'current_price': 65000, 'margin_of_safety': 23.5, 'avg_earnings_growth': 22.1,
         'avg_revenue_growth': 18.5, 'growth_consistency': 0.85, 'earnings_growth_trend': 2.1,
         'revenue_growth_trend': 1.8},
        
        # Strong fundamentals, good value, moderate growth
        {'symbol': 'VNM', 'sector': 'Food & Beverage', 'health_score': 85.0, 'roe': 26.2, 'roa': 14.8,
         'net_margin': 11.2, 'debt_to_equity': 0.4, 'current_ratio': 1.8, 'revenue_growth': 12.3,
         'earnings_growth': 15.8, 'pe_ratio': 16.1, 'pb_ratio': 2.5, 'intrinsic_value': 95000,
         'current_price': 78000, 'margin_of_safety': 17.9, 'avg_earnings_growth': 15.8,
         'avg_revenue_growth': 12.3, 'growth_consistency': 0.78, 'earnings_growth_trend': 1.2},
        
        # Strong fundamentals, good value, high growth
        {'symbol': 'MWG', 'sector': 'Retail', 'health_score': 82.1, 'roe': 24.8, 'roa': 13.5,
         'net_margin': 9.8, 'debt_to_equity': 0.5, 'current_ratio': 1.6, 'revenue_growth': 22.1,
         'earnings_growth': 19.8, 'pe_ratio': 13.8, 'pb_ratio': 2.2, 'intrinsic_value': 120000,
         'current_price': 95000, 'margin_of_safety': 20.8, 'avg_earnings_growth': 19.8,
         'avg_revenue_growth': 22.1, 'growth_consistency': 0.82, 'earnings_growth_trend': 1.8},
        
        # Strong fundamentals, overpriced, high growth
        {'symbol': 'SAM', 'sector': 'Technology', 'health_score': 86.2, 'roe': 29.1, 'roa': 16.3,
         'net_margin': 14.2, 'debt_to_equity': 0.2, 'current_ratio': 2.3, 'revenue_growth': 25.8,
         'earnings_growth': 25.3, 'pe_ratio': 28.5, 'pb_ratio': 4.2, 'intrinsic_value': 150000,
         'current_price': 160000, 'margin_of_safety': -6.7, 'avg_earnings_growth': 25.3,
         'avg_revenue_growth': 25.8, 'growth_consistency': 0.88, 'earnings_growth_trend': 2.5},
        
        # Moderate fundamentals, good value, moderate growth
        {'symbol': 'DIG', 'sector': 'Real Estate', 'health_score': 72.3, 'roe': 18.5, 'roa': 8.9,
         'net_margin': 7.2, 'debt_to_equity': 0.8, 'current_ratio': 1.3, 'revenue_growth': 8.5,
         'earnings_growth': 12.1, 'pe_ratio': 12.5, 'pb_ratio': 1.8, 'intrinsic_value': 45000,
         'current_price': 38000, 'margin_of_safety': 15.6, 'avg_earnings_growth': 12.1,
         'avg_revenue_growth': 8.5, 'growth_consistency': 0.65, 'earnings_growth_trend': 0.8},
        
        # Strong fundamentals, overpriced, low growth
        {'symbol': 'VCB', 'sector': 'Banking', 'health_score': 89.2, 'roe': 22.1, 'roa': 1.8,
         'net_margin': 35.2, 'debt_to_equity': 0.1, 'current_ratio': 1.1, 'revenue_growth': 6.8,
         'earnings_growth': 8.2, 'pe_ratio': 25.8, 'pb_ratio': 3.8, 'intrinsic_value': 85000,
         'current_price': 92000, 'margin_of_safety': -8.2, 'avg_earnings_growth': 8.2,
         'avg_revenue_growth': 6.8, 'growth_consistency': 0.72, 'earnings_growth_trend': 0.3},
        
        # Weak fundamentals, good value, high growth
        {'symbol': 'HPG', 'sector': 'Steel', 'health_score': 65.8, 'roe': 12.3, 'roa': 6.2,
         'net_margin': 4.8, 'debt_to_equity': 1.2, 'current_ratio': 1.0, 'revenue_growth': 15.2,
         'earnings_growth': 18.5, 'pe_ratio': 8.5, 'pb_ratio': 1.2, 'intrinsic_value': 28000,
         'current_price': 22000, 'margin_of_safety': 21.4, 'avg_earnings_growth': 18.5,
         'avg_revenue_growth': 15.2, 'growth_consistency': 0.58, 'earnings_growth_trend': 1.5},
        
        # Strong fundamentals, good value, high growth
        {'symbol': 'VIC', 'sector': 'Real Estate', 'health_score': 84.5, 'roe': 25.8, 'roa': 12.1,
         'net_margin': 10.5, 'debt_to_equity': 0.6, 'current_ratio': 1.7, 'revenue_growth': 16.8,
         'earnings_growth': 21.2, 'pe_ratio': 15.2, 'pb_ratio': 2.1, 'intrinsic_value': 75000,
         'current_price': 62000, 'margin_of_safety': 17.3, 'avg_earnings_growth': 21.2,
         'avg_revenue_growth': 16.8, 'growth_consistency': 0.79, 'earnings_growth_trend': 1.6},
        
        # Moderate fundamentals, overpriced, low growth
        {'symbol': 'GAS', 'sector': 'Energy', 'health_score': 68.9, 'roe': 16.2, 'roa': 7.8,
         'net_margin': 6.5, 'debt_to_equity': 1.1, 'current_ratio': 1.2, 'revenue_growth': 4.2,
         'earnings_growth': 6.8, 'pe_ratio': 22.5, 'pb_ratio': 3.2, 'intrinsic_value': 35000,
         'current_price': 38000, 'margin_of_safety': -8.6, 'avg_earnings_growth': 6.8,
         'avg_revenue_growth': 4.2, 'growth_consistency': 0.62, 'earnings_growth_trend': -0.2},
        
        # Strong fundamentals, good value, high growth
        {'symbol': 'MSN', 'sector': 'Food & Beverage', 'health_score': 87.3, 'roe': 27.5, 'roa': 15.8,
         'net_margin': 13.2, 'debt_to_equity': 0.3, 'current_ratio': 2.0, 'revenue_growth': 19.5,
         'earnings_growth': 23.1, 'pe_ratio': 14.8, 'pb_ratio': 2.6, 'intrinsic_value': 68000,
         'current_price': 55000, 'margin_of_safety': 19.1, 'avg_earnings_growth': 23.1,
         'avg_revenue_growth': 19.5, 'growth_consistency': 0.84, 'earnings_growth_trend': 2.0}
    ]
    
    df = pd.DataFrame(companies)
    
    # Add missing columns if not present
    if 'revenue_growth_trend' not in df.columns:
        df['revenue_growth_trend'] = df['earnings_growth_trend'] * 0.8  # Assume revenue trend is 80% of earnings trend
    
    # Calculate scores
    df['fundamental_score'] = calculate_fundamental_score(df)
    
    return df

def calculate_fundamental_score(df):
    """Calculate fundamental quality score (0-100)"""
    score = pd.Series(0, index=df.index)
    
    # ROE score (0-30 points)
    score += (df['roe'] / 30 * 30).clip(0, 30)
    
    # Health score (0-25 points)
    score += (df['health_score'] / 100 * 25).clip(0, 25)
    
    # Low debt score (0-20 points)
    score += ((1 - df['debt_to_equity'] / 2) * 20).clip(0, 20)
    
    # Current ratio score (0-15 points)
    score += ((df['current_ratio'] - 1) / 2 * 15).clip(0, 15)
    
    # Growth score (0-10 points)
    score += (df['revenue_growth'] / 20 * 10).clip(0, 10)
    
    return score.clip(0, 100)

def calculate_value_score(df):
    """Calculate value score (0-100)"""
    score = pd.Series(0, index=df.index)
    
    # Margin of safety score (0-40 points)
    score += (df['margin_of_safety'] / 30 * 40).clip(0, 40)
    
    # Low P/E score (0-30 points)
    score += ((20 - df['pe_ratio']) / 20 * 30).clip(0, 30)
    
    # Low P/B score (0-30 points)
    score += ((3 - df['pb_ratio']) / 3 * 30).clip(0, 30)
    
    return score.clip(0, 100)

def calculate_growth_score(df):
    """Calculate growth score (0-100)"""
    score = pd.Series(0, index=df.index)
    
    # Earnings growth score (0-40 points)
    score += (df['avg_earnings_growth'] / 25 * 40).clip(0, 40)
    
    # Revenue growth score (0-30 points)
    score += (df['avg_revenue_growth'] / 20 * 30).clip(0, 30)
    
    # Growth consistency score (0-20 points)
    score += (df['growth_consistency'] * 20).clip(0, 20)
    
    # Growth trend score (0-10 points)
    trend_score = (df['earnings_growth_trend'] + df['revenue_growth_trend']) / 2
    score += (trend_score / 5 * 10).clip(0, 10)
    
    return score.clip(0, 100)

def step1_scan_good_companies(df, all_companies, min_health_score=70.0, min_roe=15.0, 
                              max_debt_equity=1.0, min_current_ratio=1.2, 
                              min_revenue_growth=5.0):
    """Step 1: Scan and list companies with strong fundamentals"""
    
    print("Step 1: Scanning for companies with strong fundamentals...")
    
    # Apply criteria
    filtered = df[
        (df['health_score'] >= min_health_score) &
        (df['roe'] >= min_roe) &
        (df['debt_to_equity'] <= max_debt_equity) &
        (df['current_ratio'] >= min_current_ratio) &
        (df['revenue_growth'] >= min_revenue_growth)
    ].copy()
    
    if filtered.empty:
        print("No companies meet the fundamental criteria")
        return pd.DataFrame()
    
    # Calculate fundamental score
    filtered['fundamental_score'] = calculate_fundamental_score(filtered)
    
    # Sort by fundamental score
    filtered = filtered.sort_values('fundamental_score', ascending=False)
    
    # Add step 1 status
    filtered['step1_status'] = 'PASSED'
    filtered['step1_reason'] = 'Strong fundamentals'
    
    print(f"Step 1 Complete: {len(filtered)} companies with strong fundamentals")
    
    # Add missing columns for step 2
    filtered['intrinsic_value'] = all_companies.set_index('symbol')['intrinsic_value'].reindex(filtered['symbol']).values
    filtered['current_price'] = all_companies.set_index('symbol')['current_price'].reindex(filtered['symbol']).values
    filtered['margin_of_safety'] = all_companies.set_index('symbol')['margin_of_safety'].reindex(filtered['symbol']).values
    
    return filtered[['symbol', 'sector', 'health_score', 'roe', 'roa', 'net_margin', 
                   'debt_to_equity', 'current_ratio', 'revenue_growth', 'earnings_growth',
                   'pe_ratio', 'pb_ratio', 'intrinsic_value', 'current_price', 'margin_of_safety',
                   'fundamental_score', 'step1_status', 'step1_reason']]

def step2_filter_underpriced(step1_df, all_companies, min_margin_of_safety=10.0, 
                            max_pe_ratio=20.0, max_pb_ratio=3.0):
    """Step 2: Filter underpriced companies from Step 1"""
    
    print("Step 2: Filtering underpriced companies...")
    
    if step1_df.empty:
        print("No companies from Step 1 to filter")
        return pd.DataFrame()
    
    # Add margin of safety calculation if not present
    if 'margin_of_safety' not in step1_df.columns:
        step1_df['margin_of_safety'] = ((step1_df['intrinsic_value'] - step1_df['current_price']) / step1_df['intrinsic_value'] * 100).fillna(0)
    
    # Filter by valuation criteria
    underpriced = step1_df[
        (step1_df['margin_of_safety'] >= min_margin_of_safety) &
        (step1_df['pe_ratio'] <= max_pe_ratio) &
        (step1_df['pb_ratio'] <= max_pb_ratio) &
        (step1_df['intrinsic_value'] > step1_df['current_price'])
    ].copy()
    
    if underpriced.empty:
        print("No underpriced companies found")
        return pd.DataFrame()
    
    # Calculate value score
    underpriced['value_score'] = calculate_value_score(underpriced)
    
    # Add step 2 status
    underpriced['step2_status'] = 'PASSED'
    underpriced['step2_reason'] = 'Underpriced - good value'
    
    # Add missing columns for step 3
    underpriced['avg_earnings_growth'] = all_companies.set_index('symbol')['avg_earnings_growth'].reindex(underpriced['symbol']).values
    underpriced['avg_revenue_growth'] = all_companies.set_index('symbol')['avg_revenue_growth'].reindex(underpriced['symbol']).values
    underpriced['growth_consistency'] = all_companies.set_index('symbol')['growth_consistency'].reindex(underpriced['symbol']).values
    underpriced['earnings_growth_trend'] = all_companies.set_index('symbol')['earnings_growth_trend'].reindex(underpriced['symbol']).values
    underpriced['revenue_growth_trend'] = all_companies.set_index('symbol')['revenue_growth_trend'].reindex(underpriced['symbol']).values
    underpriced['fundamental_score'] = all_companies.set_index('symbol')['fundamental_score'].reindex(underpriced['symbol']).values
    
    # Sort by value score
    underpriced = underpriced.sort_values('value_score', ascending=False)
    
    print(f"Step 2 Complete: {len(underpriced)} underpriced companies")
    
    return underpriced[['symbol', 'sector', 'health_score', 'roe', 'net_margin',
                       'pe_ratio', 'pb_ratio', 'intrinsic_value', 'current_price',
                       'margin_of_safety', 'avg_earnings_growth', 'avg_revenue_growth',
                       'growth_consistency', 'earnings_growth_trend', 'revenue_growth_trend',
                       'fundamental_score', 'value_score', 'step2_status', 'step2_reason']]

def step3_sort_by_earnings_growth(step2_df, min_earnings_growth=10.0, 
                                 min_revenue_growth=8.0):
    """Step 3: Sort companies by expected earnings growth"""
    
    print("Step 3: Sorting by expected earnings growth...")
    
    if step2_df.empty:
        print("No companies from Step 2 to analyze")
        return pd.DataFrame()
    
    # Filter by growth criteria
    high_growth = step2_df[
        (step2_df['avg_earnings_growth'] >= min_earnings_growth) &
        (step2_df['avg_revenue_growth'] >= min_revenue_growth)
    ].copy()
    
    if high_growth.empty:
        print("No high-growth companies found")
        return pd.DataFrame()
    
    # Calculate growth score
    high_growth['growth_score'] = calculate_growth_score(high_growth)
    
    # Calculate overall investment score
    high_growth['investment_score'] = (
        high_growth['fundamental_score'] * 0.4 +
        high_growth['value_score'] * 0.3 +
        high_growth['growth_score'] * 0.3
    )
    
    # Add step 3 status
    high_growth['step3_status'] = 'PASSED'
    high_growth['step3_reason'] = 'High growth potential'
    
    # Add missing status columns
    high_growth['step1_status'] = 'PASSED'
    high_growth['step2_status'] = 'PASSED'
    
    # Sort by investment score
    final_results = high_growth.sort_values('investment_score', ascending=False)
    
    # Add investment recommendation
    final_results['recommendation'] = final_results['investment_score'].apply(
        lambda x: 'STRONG BUY' if x >= 80 else 'BUY' if x >= 70 else 'HOLD'
    )
    
    print(f"Step 3 Complete: {len(final_results)} high-growth companies")
    
    return final_results[['symbol', 'sector', 'health_score', 'roe', 'net_margin',
                         'pe_ratio', 'pb_ratio', 'margin_of_safety',
                         'avg_earnings_growth', 'avg_revenue_growth', 'growth_consistency',
                         'fundamental_score', 'value_score', 'growth_score', 'investment_score',
                         'recommendation', 'step1_status', 'step2_status', 'step3_status']]

def main():
    """Run the demo three-step analysis"""
    
    print("=" * 80)
    print("DEMO: THREE-STEP FUNDAMENTAL ANALYSIS")
    print("=" * 80)
    print(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Create sample data
    print("Creating sample data...")
    all_companies = create_sample_data()
    print(f"✅ Created sample data for {len(all_companies)} companies")
    
    # Define analysis parameters
    step1_params = {
        'min_health_score': 70.0,
        'min_roe': 15.0,
        'max_debt_equity': 1.0,
        'min_current_ratio': 1.2,
        'min_revenue_growth': 5.0
    }
    
    step2_params = {
        'min_margin_of_safety': 10.0,
        'max_pe_ratio': 20.0,
        'max_pb_ratio': 3.0
    }
    
    step3_params = {
        'min_earnings_growth': 10.0,
        'min_revenue_growth': 8.0
    }
    
    print("\n📊 Analysis Parameters:")
    print(f"Step 1 - Min Health Score: {step1_params['min_health_score']}")
    print(f"Step 1 - Min ROE: {step1_params['min_roe']}%")
    print(f"Step 1 - Max Debt/Equity: {step1_params['max_debt_equity']}")
    print(f"Step 2 - Min Margin of Safety: {step2_params['min_margin_of_safety']}%")
    print(f"Step 2 - Max P/E Ratio: {step2_params['max_pe_ratio']}")
    print(f"Step 3 - Min Earnings Growth: {step3_params['min_earnings_growth']}%")
    
    # Run analysis
    print("\n🚀 Running three-step analysis...")
    
    # Step 1: Scan good companies
    step1_results = step1_scan_good_companies(all_companies, all_companies, **step1_params)
    
    if step1_results.empty:
        print("❌ No companies passed Step 1")
        return
    
    # Step 2: Filter underpriced
    step2_results = step2_filter_underpriced(step1_results, all_companies, **step2_params)
    
    if step2_results.empty:
        print("❌ No companies passed Step 2")
        return
    
    # Step 3: Sort by growth
    step3_results = step3_sort_by_earnings_growth(step2_results, **step3_params)
    
    # Display results
    print("\n" + "=" * 80)
    print("RESULTS SUMMARY")
    print("=" * 80)
    
    print(f"\n📊 Step 1 - Good Companies (Strong Fundamentals): {len(step1_results)}")
    if not step1_results.empty:
        print(f"   Average Health Score: {step1_results['health_score'].mean():.1f}")
        print(f"   Average ROE: {step1_results['roe'].mean():.1f}%")
        print(f"   Top 3: {', '.join(step1_results.head(3)['symbol'].tolist())}")
    
    print(f"\n💰 Step 2 - Underpriced Companies (Good Value): {len(step2_results)}")
    if not step2_results.empty:
        print(f"   Average Margin of Safety: {step2_results['margin_of_safety'].mean():.1f}%")
        print(f"   Average P/E Ratio: {step2_results['pe_ratio'].mean():.1f}")
        print(f"   Top 3: {', '.join(step2_results.head(3)['symbol'].tolist())}")
    
    print(f"\n📈 Step 3 - High Growth Companies (Growth Potential): {len(step3_results)}")
    if not step3_results.empty:
        print(f"   Average Earnings Growth: {step3_results['avg_earnings_growth'].mean():.1f}%")
        print(f"   Average Investment Score: {step3_results['investment_score'].mean():.1f}")
        
        strong_buy = step3_results[step3_results['recommendation'] == 'STRONG BUY']
        buy = step3_results[step3_results['recommendation'] == 'BUY']
        
        print(f"   Strong Buy: {len(strong_buy)} companies")
        print(f"   Buy: {len(buy)} companies")
        
        if not strong_buy.empty:
            print(f"   Top Strong Buy: {', '.join(strong_buy.head(3)['symbol'].tolist())}")
    
    # Save results
    output_dir = 'output/three_step_analysis'
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save CSV files
    if not step1_results.empty:
        step1_file = f'{output_dir}/demo_step1_good_companies_{timestamp}.csv'
        step1_results.to_csv(step1_file, index=False)
        print(f"\n💾 Step 1 results saved to: {step1_file}")
    
    if not step2_results.empty:
        step2_file = f'{output_dir}/demo_step2_underpriced_{timestamp}.csv'
        step2_results.to_csv(step2_file, index=False)
        print(f"💾 Step 2 results saved to: {step2_file}")
    
    if not step3_results.empty:
        step3_file = f'{output_dir}/demo_step3_high_growth_{timestamp}.csv'
        step3_results.to_csv(step3_file, index=False)
        print(f"💾 Step 3 results saved to: {step3_file}")
        
        # Save Excel file with all steps
        excel_file = f'{output_dir}/demo_three_step_analysis_complete_{timestamp}.xlsx'
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            step1_results.to_excel(writer, sheet_name='Step1_Good_Companies', index=False)
            step2_results.to_excel(writer, sheet_name='Step2_Underpriced', index=False)
            step3_results.to_excel(writer, sheet_name='Step3_High_Growth', index=False)
        
        print(f"💾 Complete analysis saved to: {excel_file}")
    
    # Display final recommendations
    if not step3_results.empty:
        print("\n" + "=" * 80)
        print("FINAL INVESTMENT RECOMMENDATIONS")
        print("=" * 80)
        
        strong_buy = step3_results[step3_results['recommendation'] == 'STRONG BUY'].sort_values('investment_score', ascending=False)
        buy = step3_results[step3_results['recommendation'] == 'BUY'].sort_values('investment_score', ascending=False)
        
        if not strong_buy.empty:
            print("\n🏆 STRONG BUY RECOMMENDATIONS:")
            for i, (_, row) in enumerate(strong_buy.head(10).iterrows()):
                print(f"  {i+1:2d}. {row['symbol']:4s} ({row['sector']:15s}) - "
                      f"Score: {row['investment_score']:5.1f} | "
                      f"Growth: {row['avg_earnings_growth']:5.1f}% | "
                      f"Health: {row['health_score']:5.1f}")
        
        if not buy.empty:
            print("\n📈 BUY RECOMMENDATIONS:")
            for i, (_, row) in enumerate(buy.head(10).iterrows()):
                print(f"  {i+1:2d}. {row['symbol']:4s} ({row['sector']:15s}) - "
                      f"Score: {row['investment_score']:5.1f} | "
                      f"Growth: {row['avg_earnings_growth']:5.1f}% | "
                      f"Health: {row['health_score']:5.1f}")
    
    print("\n" + "=" * 80)
    print("DEMO ANALYSIS COMPLETE!")
    print("=" * 80)
    print(f"Total companies analyzed: {len(all_companies)}")
    print(f"Step 1 (Good Companies): {len(step1_results)}")
    print(f"Step 2 (Underpriced): {len(step2_results)}")
    print(f"Step 3 (High Growth): {len(step3_results)}")
    print(f"Final recommendations: {len(step3_results)}")
    print(f"Output directory: {output_dir}")
    print("=" * 80)

if __name__ == "__main__":
    main()

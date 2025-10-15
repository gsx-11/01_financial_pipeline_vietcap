"""
Run Three-Step Fundamental Analysis

This script runs the complete three-step analysis process and generates reports.
"""

import os
import sys
from datetime import datetime
import pandas as pd
import logging

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from fundamental_analysis.three_step_analyzer import ThreeStepAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = os.getenv('MONGODB_URI', 'mongodb://localhost:27017')

def main():
    """Run the three-step analysis"""
    
    print("=" * 80)
    print("THREE-STEP FUNDAMENTAL ANALYSIS")
    print("=" * 80)
    print(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Initialize analyzer
    try:
        analyzer = ThreeStepAnalyzer(MONGO_URI)
        print("✅ Connected to database")
    except Exception as e:
        print(f"❌ Error connecting to database: {e}")
        return
    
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
    
    try:
        results = analyzer.run_complete_analysis(
            step1_params=step1_params,
            step2_params=step2_params,
            step3_params=step3_params
        )
        
        print("✅ Analysis complete!")
        
    except Exception as e:
        print(f"❌ Error running analysis: {e}")
        return
    
    # Display results
    step1 = results['step1']
    step2 = results['step2']
    step3 = results['step3']
    
    print("\n" + "=" * 80)
    print("RESULTS SUMMARY")
    print("=" * 80)
    
    print(f"\n📊 Step 1 - Good Companies (Strong Fundamentals): {len(step1)}")
    if not step1.empty:
        print(f"   Average Health Score: {step1['health_score'].mean():.1f}")
        print(f"   Average ROE: {step1['roe'].mean():.1f}%")
        print(f"   Top 3: {', '.join(step1.head(3)['symbol'].tolist())}")
    
    print(f"\n💰 Step 2 - Underpriced Companies (Good Value): {len(step2)}")
    if not step2.empty:
        print(f"   Average Margin of Safety: {step2['margin_of_safety_calc'].mean():.1f}%")
        print(f"   Average P/E Ratio: {step2['pe_ratio'].mean():.1f}")
        print(f"   Top 3: {', '.join(step2.head(3)['symbol'].tolist())}")
    
    print(f"\n📈 Step 3 - High Growth Companies (Growth Potential): {len(step3)}")
    if not step3.empty:
        print(f"   Average Earnings Growth: {step3['avg_earnings_growth'].mean():.1f}%")
        print(f"   Average Investment Score: {step3['investment_score'].mean():.1f}")
        
        strong_buy = step3[step3['recommendation'] == 'STRONG BUY']
        buy = step3[step3['recommendation'] == 'BUY']
        
        print(f"   Strong Buy: {len(strong_buy)} companies")
        print(f"   Buy: {len(buy)} companies")
        
        if not strong_buy.empty:
            print(f"   Top Strong Buy: {', '.join(strong_buy.head(3)['symbol'].tolist())}")
    
    # Save results
    output_dir = 'output/three_step_analysis'
    os.makedirs(output_dir, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save CSV files
    if not step1.empty:
        step1_file = f'{output_dir}/step1_good_companies_{timestamp}.csv'
        step1.to_csv(step1_file, index=False)
        print(f"\n💾 Step 1 results saved to: {step1_file}")
    
    if not step2.empty:
        step2_file = f'{output_dir}/step2_underpriced_{timestamp}.csv'
        step2.to_csv(step2_file, index=False)
        print(f"💾 Step 2 results saved to: {step2_file}")
    
    if not step3.empty:
        step3_file = f'{output_dir}/step3_high_growth_{timestamp}.csv'
        step3.to_csv(step3_file, index=False)
        print(f"💾 Step 3 results saved to: {step3_file}")
        
        # Save Excel file with all steps
        excel_file = f'{output_dir}/three_step_analysis_complete_{timestamp}.xlsx'
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            step1.to_excel(writer, sheet_name='Step1_Good_Companies', index=False)
            step2.to_excel(writer, sheet_name='Step2_Underpriced', index=False)
            step3.to_excel(writer, sheet_name='Step3_High_Growth', index=False)
        
        print(f"💾 Complete analysis saved to: {excel_file}")
    
    # Generate and save report
    report = analyzer.generate_analysis_report(results)
    report_file = f'{output_dir}/analysis_report_{timestamp}.txt'
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"📄 Analysis report saved to: {report_file}")
    
    # Display final recommendations
    if not step3.empty:
        print("\n" + "=" * 80)
        print("FINAL INVESTMENT RECOMMENDATIONS")
        print("=" * 80)
        
        strong_buy = step3[step3['recommendation'] == 'STRONG BUY'].sort_values('investment_score', ascending=False)
        buy = step3[step3['recommendation'] == 'BUY'].sort_values('investment_score', ascending=False)
        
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
    print("ANALYSIS COMPLETE!")
    print("=" * 80)
    print(f"Total companies analyzed: {len(step1) if not step1.empty else 0}")
    print(f"Final recommendations: {len(step3) if not step3.empty else 0}")
    print(f"Output directory: {output_dir}")
    print("=" * 80)

if __name__ == "__main__":
    main()

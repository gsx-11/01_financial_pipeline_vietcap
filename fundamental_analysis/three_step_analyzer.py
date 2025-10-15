"""
Three-Step Fundamental Analysis Process

A systematic approach to fundamental analysis:
Step 1: Scan and list good companies (strong fundamentals)
Step 2: Filter underpriced companies (good value)
Step 3: Sort by expected earnings growth (growth potential)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import logging
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class ThreeStepAnalyzer:
    """
    Three-step fundamental analysis process for systematic stock selection
    """
    
    def __init__(self, mongo_uri: str, database_name: str = "vietnam_stocks_fundamentals"):
        """
        Initialize the three-step analyzer
        
        Args:
            mongo_uri: MongoDB connection string
            database_name: Database name
        """
        self.mongo_client = MongoClient(mongo_uri)
        self.db = self.mongo_client[database_name]
        
        # Collections
        self.ratios_collection = self.db['financial_ratios']
        self.health_scores_collection = self.db['health_scores']
        self.valuations_collection = self.db['intrinsic_valuations']
        self.market_data_collection = self.db['market_data']
        self.stocks_collection = self.db['stock_symbols']
    
    def step1_scan_good_companies(self, 
                                 min_health_score: float = 70.0,
                                 min_roe: float = 15.0,
                                 max_debt_equity: float = 1.0,
                                 min_current_ratio: float = 1.2,
                                 min_revenue_growth: float = 5.0) -> pd.DataFrame:
        """
        Step 1: Scan and list companies with strong fundamentals
        
        Criteria for "good companies":
        - Health Score >= 70
        - ROE >= 15%
        - Debt/Equity <= 1.0
        - Current Ratio >= 1.2
        - Revenue Growth >= 5%
        
        Args:
            min_health_score: Minimum health score (0-100)
            min_roe: Minimum Return on Equity (%)
            max_debt_equity: Maximum Debt-to-Equity ratio
            min_current_ratio: Minimum Current Ratio
            min_revenue_growth: Minimum Revenue Growth (%)
            
        Returns:
            DataFrame with good companies and their metrics
        """
        try:
            logger.info("Step 1: Scanning for companies with strong fundamentals...")
            
            # Get latest financial ratios for all companies
            pipeline = [
                {
                    '$match': {
                        'roe': {'$gte': min_roe},
                        'debt_to_equity': {'$lte': max_debt_equity},
                        'current_ratio': {'$gte': min_current_ratio},
                        'revenue_growth': {'$gte': min_revenue_growth}
                    }
                },
                {
                    '$group': {
                        '_id': '$symbol',
                        'latest_year': {'$max': '$year'},
                        'roe': {'$last': '$roe'},
                        'roa': {'$last': '$roa'},
                        'net_margin': {'$last': '$net_margin'},
                        'debt_to_equity': {'$last': '$debt_to_equity'},
                        'current_ratio': {'$last': '$current_ratio'},
                        'revenue_growth': {'$last': '$revenue_growth'},
                        'earnings_growth': {'$last': '$earnings_growth'},
                        'pe_ratio': {'$last': '$pe_ratio'},
                        'pb_ratio': {'$last': '$pb_ratio'}
                    }
                }
            ]
            
            ratios_data = list(self.ratios_collection.aggregate(pipeline))
            
            if not ratios_data:
                logger.warning("No companies meet the fundamental criteria")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(ratios_data)
            df.rename(columns={'_id': 'symbol'}, inplace=True)
            
            # Get health scores
            health_scores = {}
            for record in self.health_scores_collection.find({}):
                health_scores[record['symbol']] = record.get('health_score', 0)
            
            # Filter by health score
            df['health_score'] = df['symbol'].map(health_scores)
            df = df[df['health_score'] >= min_health_score]
            
            if df.empty:
                logger.warning("No companies meet the health score criteria")
                return pd.DataFrame()
            
            # Add sector information
            sectors = {}
            for record in self.stocks_collection.find({}):
                sectors[record['symbol']] = record.get('sector', 'Unknown')
            
            df['sector'] = df['symbol'].map(sectors)
            
            # Calculate fundamental quality score
            df['fundamental_score'] = self._calculate_fundamental_score(df)
            
            # Sort by fundamental score
            df = df.sort_values('fundamental_score', ascending=False)
            
            # Add step 1 status
            df['step1_status'] = 'PASSED'
            df['step1_reason'] = 'Strong fundamentals'
            
            logger.info(f"Step 1 Complete: {len(df)} companies with strong fundamentals")
            
            return df[['symbol', 'sector', 'health_score', 'roe', 'roa', 'net_margin', 
                     'debt_to_equity', 'current_ratio', 'revenue_growth', 'earnings_growth',
                     'pe_ratio', 'pb_ratio', 'fundamental_score', 'step1_status', 'step1_reason']]
            
        except Exception as e:
            logger.error(f"Error in Step 1: {e}")
            return pd.DataFrame()
    
    def step2_filter_underpriced(self, 
                                step1_companies: pd.DataFrame,
                                min_margin_of_safety: float = 10.0,
                                max_pe_ratio: float = 20.0,
                                max_pb_ratio: float = 3.0) -> pd.DataFrame:
        """
        Step 2: Filter underpriced companies from Step 1
        
        Criteria for "underpriced":
        - Margin of Safety >= 10%
        - P/E Ratio <= 20
        - P/B Ratio <= 3.0
        - Current price < intrinsic value
        
        Args:
            step1_companies: DataFrame from Step 1
            min_margin_of_safety: Minimum margin of safety (%)
            max_pe_ratio: Maximum P/E ratio
            max_pb_ratio: Maximum P/B ratio
            
        Returns:
            DataFrame with underpriced companies
        """
        try:
            logger.info("Step 2: Filtering underpriced companies...")
            
            if step1_companies.empty:
                logger.warning("No companies from Step 1 to filter")
                return pd.DataFrame()
            
            # Get valuations for Step 1 companies
            symbols = step1_companies['symbol'].tolist()
            valuations = {}
            
            for record in self.valuations_collection.find({
                'symbol': {'$in': symbols},
                'model': 'consensus'
            }):
                valuations[record['symbol']] = {
                    'intrinsic_value': record.get('intrinsic_value', 0),
                    'current_price': record.get('current_price', 0),
                    'margin_of_safety': record.get('margin_of_safety', 0)
                }
            
            # Get current market prices
            market_prices = {}
            for record in self.market_data_collection.find({
                'symbol': {'$in': symbols}
            }):
                market_prices[record['symbol']] = record.get('close', 0)
            
            # Add valuation data to Step 1 companies
            df = step1_companies.copy()
            
            df['intrinsic_value'] = df['symbol'].map(lambda x: valuations.get(x, {}).get('intrinsic_value', 0))
            df['current_price'] = df['symbol'].map(lambda x: market_prices.get(x, 0))
            df['margin_of_safety'] = df['symbol'].map(lambda x: valuations.get(x, {}).get('margin_of_safety', 0))
            
            # Calculate margin of safety if not available
            df['margin_of_safety_calc'] = np.where(
                (df['intrinsic_value'] > 0) & (df['current_price'] > 0),
                ((df['intrinsic_value'] - df['current_price']) / df['intrinsic_value'] * 100),
                df['margin_of_safety']
            )
            
            # Filter by valuation criteria
            underpriced = df[
                (df['margin_of_safety_calc'] >= min_margin_of_safety) &
                (df['pe_ratio'] <= max_pe_ratio) &
                (df['pb_ratio'] <= max_pb_ratio) &
                (df['intrinsic_value'] > df['current_price'])
            ].copy()
            
            if underpriced.empty:
                logger.warning("No underpriced companies found")
                return pd.DataFrame()
            
            # Add step 2 status and reason
            underpriced['step2_status'] = 'PASSED'
            underpriced['step2_reason'] = 'Underpriced - good value'
            
            # Calculate value score
            underpriced['value_score'] = self._calculate_value_score(underpriced)
            
            # Sort by value score
            underpriced = underpriced.sort_values('value_score', ascending=False)
            
            logger.info(f"Step 2 Complete: {len(underpriced)} underpriced companies")
            
            return underpriced[['symbol', 'sector', 'health_score', 'roe', 'net_margin',
                               'pe_ratio', 'pb_ratio', 'intrinsic_value', 'current_price',
                               'margin_of_safety_calc', 'value_score', 'step2_status', 'step2_reason']]
            
        except Exception as e:
            logger.error(f"Error in Step 2: {e}")
            return pd.DataFrame()
    
    def step3_sort_by_earnings_growth(self, 
                                     step2_companies: pd.DataFrame,
                                     min_earnings_growth: float = 10.0,
                                     min_revenue_growth: float = 8.0) -> pd.DataFrame:
        """
        Step 3: Sort companies by expected earnings growth
        
        Criteria for "high growth potential":
        - Earnings Growth >= 10%
        - Revenue Growth >= 8%
        - Consistent growth over time
        - Strong growth momentum
        
        Args:
            step2_companies: DataFrame from Step 2
            min_earnings_growth: Minimum earnings growth (%)
            min_revenue_growth: Minimum revenue growth (%)
            
        Returns:
            DataFrame sorted by growth potential
        """
        try:
            logger.info("Step 3: Sorting by expected earnings growth...")
            
            if step2_companies.empty:
                logger.warning("No companies from Step 2 to analyze")
                return pd.DataFrame()
            
            # Get historical growth data for trend analysis
            symbols = step2_companies['symbol'].tolist()
            growth_trends = {}
            
            for symbol in symbols:
                # Get 3-year growth history
                growth_data = list(self.ratios_collection.find(
                    {'symbol': symbol},
                    {'year': 1, 'earnings_growth': 1, 'revenue_growth': 1}
                ).sort('year', -1).limit(3))
                
                if len(growth_data) >= 2:
                    earnings_growths = [d.get('earnings_growth', 0) for d in growth_data if d.get('earnings_growth') is not None]
                    revenue_growths = [d.get('revenue_growth', 0) for d in growth_data if d.get('revenue_growth') is not None]
                    
                    growth_trends[symbol] = {
                        'avg_earnings_growth': np.mean(earnings_growths) if earnings_growths else 0,
                        'avg_revenue_growth': np.mean(revenue_growths) if revenue_growths else 0,
                        'earnings_growth_trend': np.polyfit(range(len(earnings_growths)), earnings_growths, 1)[0] if len(earnings_growths) > 1 else 0,
                        'revenue_growth_trend': np.polyfit(range(len(revenue_growths)), revenue_growths, 1)[0] if len(revenue_growths) > 1 else 0,
                        'growth_consistency': 1 - np.std(earnings_growths) / (np.mean(earnings_growths) + 1e-6) if earnings_growths else 0
                    }
            
            # Add growth data to Step 2 companies
            df = step2_companies.copy()
            
            df['avg_earnings_growth'] = df['symbol'].map(lambda x: growth_trends.get(x, {}).get('avg_earnings_growth', 0))
            df['avg_revenue_growth'] = df['symbol'].map(lambda x: growth_trends.get(x, {}).get('avg_revenue_growth', 0))
            df['earnings_growth_trend'] = df['symbol'].map(lambda x: growth_trends.get(x, {}).get('earnings_growth_trend', 0))
            df['revenue_growth_trend'] = df['symbol'].map(lambda x: growth_trends.get(x, {}).get('revenue_growth_trend', 0))
            df['growth_consistency'] = df['symbol'].map(lambda x: growth_trends.get(x, {}).get('growth_consistency', 0))
            
            # Filter by growth criteria
            high_growth = df[
                (df['avg_earnings_growth'] >= min_earnings_growth) &
                (df['avg_revenue_growth'] >= min_revenue_growth)
            ].copy()
            
            if high_growth.empty:
                logger.warning("No high-growth companies found")
                return pd.DataFrame()
            
            # Calculate growth score
            high_growth['growth_score'] = self._calculate_growth_score(high_growth)
            
            # Calculate overall investment score
            high_growth['investment_score'] = (
                high_growth['fundamental_score'] * 0.4 +
                high_growth['value_score'] * 0.3 +
                high_growth['growth_score'] * 0.3
            )
            
            # Add step 3 status
            high_growth['step3_status'] = 'PASSED'
            high_growth['step3_reason'] = 'High growth potential'
            
            # Sort by investment score
            final_results = high_growth.sort_values('investment_score', ascending=False)
            
            # Add investment recommendation
            final_results['recommendation'] = final_results['investment_score'].apply(
                lambda x: 'STRONG BUY' if x >= 80 else 'BUY' if x >= 70 else 'HOLD'
            )
            
            logger.info(f"Step 3 Complete: {len(final_results)} high-growth companies")
            
            return final_results[['symbol', 'sector', 'health_score', 'roe', 'net_margin',
                                 'pe_ratio', 'pb_ratio', 'margin_of_safety_calc',
                                 'avg_earnings_growth', 'avg_revenue_growth', 'growth_consistency',
                                 'fundamental_score', 'value_score', 'growth_score', 'investment_score',
                                 'recommendation', 'step1_status', 'step2_status', 'step3_status']]
            
        except Exception as e:
            logger.error(f"Error in Step 3: {e}")
            return pd.DataFrame()
    
    def run_complete_analysis(self, 
                            step1_params: Optional[Dict] = None,
                            step2_params: Optional[Dict] = None,
                            step3_params: Optional[Dict] = None) -> Dict[str, pd.DataFrame]:
        """
        Run the complete three-step analysis process
        
        Args:
            step1_params: Parameters for Step 1
            step2_params: Parameters for Step 2
            step3_params: Parameters for Step 3
            
        Returns:
            Dictionary with results from each step
        """
        try:
            logger.info("=" * 80)
            logger.info("Starting Three-Step Fundamental Analysis")
            logger.info("=" * 80)
            
            # Default parameters
            step1_defaults = {
                'min_health_score': 70.0,
                'min_roe': 15.0,
                'max_debt_equity': 1.0,
                'min_current_ratio': 1.2,
                'min_revenue_growth': 5.0
            }
            
            step2_defaults = {
                'min_margin_of_safety': 10.0,
                'max_pe_ratio': 20.0,
                'max_pb_ratio': 3.0
            }
            
            step3_defaults = {
                'min_earnings_growth': 10.0,
                'min_revenue_growth': 8.0
            }
            
            # Merge with provided parameters
            step1_params = {**step1_defaults, **(step1_params or {})}
            step2_params = {**step2_defaults, **(step2_params or {})}
            step3_params = {**step3_defaults, **(step3_params or {})}
            
            # Step 1: Scan good companies
            step1_results = self.step1_scan_good_companies(**step1_params)
            
            if step1_results.empty:
                logger.warning("No companies passed Step 1")
                return {'step1': step1_results, 'step2': pd.DataFrame(), 'step3': pd.DataFrame()}
            
            # Step 2: Filter underpriced
            step2_results = self.step2_filter_underpriced(step1_results, **step2_params)
            
            if step2_results.empty:
                logger.warning("No companies passed Step 2")
                return {'step1': step1_results, 'step2': step2_results, 'step3': pd.DataFrame()}
            
            # Step 3: Sort by growth
            step3_results = self.step3_sort_by_earnings_growth(step2_results, **step3_params)
            
            # Summary
            logger.info("=" * 80)
            logger.info("Analysis Complete!")
            logger.info(f"Step 1 (Good Companies): {len(step1_results)}")
            logger.info(f"Step 2 (Underpriced): {len(step2_results)}")
            logger.info(f"Step 3 (High Growth): {len(step3_results)}")
            logger.info("=" * 80)
            
            return {
                'step1': step1_results,
                'step2': step2_results,
                'step3': step3_results
            }
            
        except Exception as e:
            logger.error(f"Error in complete analysis: {e}")
            return {'step1': pd.DataFrame(), 'step2': pd.DataFrame(), 'step3': pd.DataFrame()}
    
    def _calculate_fundamental_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculate fundamental quality score (0-100)"""
        try:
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
            
        except:
            return pd.Series(50, index=df.index)
    
    def _calculate_value_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculate value score (0-100)"""
        try:
            score = pd.Series(0, index=df.index)
            
            # Margin of safety score (0-40 points)
            score += (df['margin_of_safety_calc'] / 30 * 40).clip(0, 40)
            
            # Low P/E score (0-30 points)
            score += ((20 - df['pe_ratio']) / 20 * 30).clip(0, 30)
            
            # Low P/B score (0-30 points)
            score += ((3 - df['pb_ratio']) / 3 * 30).clip(0, 30)
            
            return score.clip(0, 100)
            
        except:
            return pd.Series(50, index=df.index)
    
    def _calculate_growth_score(self, df: pd.DataFrame) -> pd.Series:
        """Calculate growth score (0-100)"""
        try:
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
            
        except:
            return pd.Series(50, index=df.index)
    
    def generate_analysis_report(self, results: Dict[str, pd.DataFrame]) -> str:
        """Generate a comprehensive analysis report"""
        try:
            report = []
            report.append("=" * 80)
            report.append("THREE-STEP FUNDAMENTAL ANALYSIS REPORT")
            report.append("=" * 80)
            report.append(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            report.append("")
            
            # Step 1 Summary
            step1 = results['step1']
            report.append("STEP 1: GOOD COMPANIES (Strong Fundamentals)")
            report.append("-" * 50)
            report.append(f"Companies Found: {len(step1)}")
            if not step1.empty:
                report.append(f"Average Health Score: {step1['health_score'].mean():.1f}")
                report.append(f"Average ROE: {step1['roe'].mean():.1f}%")
                report.append(f"Top 3 Companies:")
                for i, (_, row) in enumerate(step1.head(3).iterrows()):
                    report.append(f"  {i+1}. {row['symbol']} - Health: {row['health_score']:.1f}, ROE: {row['roe']:.1f}%")
            report.append("")
            
            # Step 2 Summary
            step2 = results['step2']
            report.append("STEP 2: UNDERPRICED COMPANIES (Good Value)")
            report.append("-" * 50)
            report.append(f"Companies Found: {len(step2)}")
            if not step2.empty:
                report.append(f"Average Margin of Safety: {step2['margin_of_safety_calc'].mean():.1f}%")
                report.append(f"Average P/E Ratio: {step2['pe_ratio'].mean():.1f}")
                report.append(f"Top 3 Companies:")
                for i, (_, row) in enumerate(step2.head(3).iterrows()):
                    report.append(f"  {i+1}. {row['symbol']} - Margin: {row['margin_of_safety_calc']:.1f}%, P/E: {row['pe_ratio']:.1f}")
            report.append("")
            
            # Step 3 Summary
            step3 = results['step3']
            report.append("STEP 3: HIGH GROWTH COMPANIES (Growth Potential)")
            report.append("-" * 50)
            report.append(f"Companies Found: {len(step3)}")
            if not step3.empty:
                report.append(f"Average Earnings Growth: {step3['avg_earnings_growth'].mean():.1f}%")
                report.append(f"Average Investment Score: {step3['investment_score'].mean():.1f}")
                report.append(f"Top 3 Companies:")
                for i, (_, row) in enumerate(step3.head(3).iterrows()):
                    report.append(f"  {i+1}. {row['symbol']} - Score: {row['investment_score']:.1f}, Growth: {row['avg_earnings_growth']:.1f}%")
            report.append("")
            
            # Final Recommendations
            if not step3.empty:
                strong_buy = step3[step3['recommendation'] == 'STRONG BUY']
                buy = step3[step3['recommendation'] == 'BUY']
                
                report.append("FINAL RECOMMENDATIONS")
                report.append("-" * 50)
                report.append(f"STRONG BUY: {len(strong_buy)} companies")
                report.append(f"BUY: {len(buy)} companies")
                report.append("")
                
                if not strong_buy.empty:
                    report.append("STRONG BUY Recommendations:")
                    for i, (_, row) in enumerate(strong_buy.head(5).iterrows()):
                        report.append(f"  {i+1}. {row['symbol']} ({row['sector']}) - Score: {row['investment_score']:.1f}")
                
                if not buy.empty:
                    report.append("BUY Recommendations:")
                    for i, (_, row) in enumerate(buy.head(5).iterrows()):
                        report.append(f"  {i+1}. {row['symbol']} ({row['sector']}) - Score: {row['investment_score']:.1f}")
            
            report.append("")
            report.append("=" * 80)
            
            return "\n".join(report)
            
        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return f"Error generating report: {e}"

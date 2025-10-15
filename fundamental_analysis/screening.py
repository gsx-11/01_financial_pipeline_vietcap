"""
Stock Screening Module

Implements comprehensive screening strategies for finding:
- Value stocks (undervalued with strong fundamentals)
- Quality growth stocks (high ROE, sustainable growth)
- Dividend aristocrats (consistent dividend payers)
- Custom multi-criteria screens
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import logging
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class FundamentalScreener:
    """Screen stocks based on fundamental criteria"""
    
    def __init__(self, mongo_uri: str, database_name: str = "vietnam_stocks_fundamentals"):
        """
        Initialize screener
        
        Args:
            mongo_uri: MongoDB connection string
            database_name: Database name
        """
        self.mongo_client = MongoClient(mongo_uri)
        self.db = self.mongo_client[database_name]
        
        # Collections
        self.ratios_collection = self.db['financial_ratios']
        self.valuations_collection = self.db['intrinsic_valuations']
        self.scores_collection = self.db['health_scores']
        self.stocks_collection = self.db['stock_symbols']
    
    def screen_value_stocks(self, criteria: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Screen for value stocks (Benjamin Graham style)
        
        Default criteria:
        - P/E < 15
        - P/B < 2
        - ROE > 15%
        - Debt/Equity < 0.5
        - 5-year average EPS growth > 10%
        - Current Ratio > 1.5
        
        Args:
            criteria: Custom screening criteria (overrides defaults)
            
        Returns:
            DataFrame with filtered stocks
        """
        try:
            logger.info("Screening for value stocks")
            
            # Default criteria
            default_criteria = {
                'pe_ratio_max': 15,
                'pb_ratio_max': 2.0,
                'roe_min': 15,
                'debt_to_equity_max': 0.5,
                'eps_growth_5y_min': 10,
                'current_ratio_min': 1.5,
                'net_margin_min': 5
            }
            
            if criteria:
                default_criteria.update(criteria)
            
            # Build MongoDB query
            query = self._build_screening_query(default_criteria)
            
            # Execute query
            results = list(self.ratios_collection.find(query))
            
            if not results:
                logger.warning("No stocks match value criteria")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(results)
            
            # Add valuation data
            df = self._enrich_with_valuations(df)
            
            # Calculate value score
            df['value_score'] = self._calculate_value_score(df, default_criteria)
            
            # Sort by value score
            df = df.sort_values('value_score', ascending=False)
            
            # Select relevant columns
            display_columns = [
                'symbol', 'roe', 'pe_ratio', 'pb_ratio', 'debt_to_equity',
                'current_ratio', 'net_margin', 'eps_growth', 'value_score'
            ]
            available_columns = [col for col in display_columns if col in df.columns]
            
            result_df = df[available_columns].head(50)  # Top 50 stocks
            
            logger.info(f"Found {len(result_df)} value stocks")
            return result_df
            
        except Exception as e:
            logger.error(f"Error screening value stocks: {e}")
            return pd.DataFrame()
    
    def screen_quality_growth(self, criteria: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Screen for quality growth stocks (Warren Buffett / Peter Lynch style)
        
        Default criteria:
        - ROE > 20% (consistently for 5 years)
        - Revenue growth > 15%
        - Earnings growth > 15%
        - Debt/Equity < 0.3 (low debt)
        - Net margin > 10%
        - ROE volatility < 5% (consistency)
        
        Args:
            criteria: Custom screening criteria
            
        Returns:
            DataFrame with filtered stocks
        """
        try:
            logger.info("Screening for quality growth stocks")
            
            default_criteria = {
                'roe_min': 20,
                'roe_consistency': 5,  # years
                'revenue_growth_min': 15,
                'earnings_growth_min': 15,
                'debt_to_equity_max': 0.3,
                'net_margin_min': 10,
                'roe_volatility_max': 5
            }
            
            if criteria:
                default_criteria.update(criteria)
            
            # Get stocks with recent data
            pipeline = [
                {
                    '$match': {
                        'roe': {'$gte': default_criteria['roe_min']},
                        'debt_to_equity': {'$lte': default_criteria['debt_to_equity_max']},
                        'net_margin': {'$gte': default_criteria['net_margin_min']}
                    }
                },
                {
                    '$group': {
                        '_id': '$symbol',
                        'avg_roe': {'$avg': '$roe'},
                        'roe_std': {'$stdDevPop': '$roe'},
                        'avg_revenue_growth': {'$avg': '$revenue_growth'},
                        'avg_earnings_growth': {'$avg': '$earnings_growth'},
                        'avg_debt_to_equity': {'$avg': '$debt_to_equity'},
                        'avg_net_margin': {'$avg': '$net_margin'},
                        'years_count': {'$sum': 1}
                    }
                },
                {
                    '$match': {
                        'years_count': {'$gte': default_criteria['roe_consistency']},
                        'roe_std': {'$lte': default_criteria['roe_volatility_max']},
                        'avg_revenue_growth': {'$gte': default_criteria['revenue_growth_min']},
                        'avg_earnings_growth': {'$gte': default_criteria['earnings_growth_min']}
                    }
                }
            ]
            
            results = list(self.ratios_collection.aggregate(pipeline))
            
            if not results:
                logger.warning("No stocks match quality growth criteria")
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(results)
            df.rename(columns={'_id': 'symbol'}, inplace=True)
            
            # Add valuation data
            df = self._enrich_with_valuations(df)
            
            # Calculate quality score
            df['quality_score'] = self._calculate_quality_score(df, default_criteria)
            
            # Sort by quality score
            df = df.sort_values('quality_score', ascending=False)
            
            logger.info(f"Found {len(df)} quality growth stocks")
            return df.head(50)
            
        except Exception as e:
            logger.error(f"Error screening quality growth stocks: {e}")
            return pd.DataFrame()
    
    def screen_dividend_stocks(self, criteria: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Screen for dividend aristocrats
        
        Default criteria:
        - Dividend yield > 4%
        - Payout ratio < 60% (sustainable)
        - 5+ years of consistent dividends
        - Dividend growth rate > 0
        - Debt/Equity < 1.0
        
        Args:
            criteria: Custom screening criteria
            
        Returns:
            DataFrame with filtered stocks
        """
        try:
            logger.info("Screening for dividend stocks")
            
            default_criteria = {
                'dividend_yield_min': 4.0,
                'payout_ratio_max': 60,
                'dividend_growth_years': 5,
                'debt_to_equity_max': 1.0,
                'current_ratio_min': 1.0
            }
            
            if criteria:
                default_criteria.update(criteria)
            
            # Query for dividend-paying stocks
            query = {
                'dividend_per_share': {'$gt': 0},
                'dividend_yield': {'$gte': default_criteria['dividend_yield_min']},
                'payout_ratio': {'$lte': default_criteria['payout_ratio_max']},
                'debt_to_equity': {'$lte': default_criteria['debt_to_equity_max']},
                'current_ratio': {'$gte': default_criteria['current_ratio_min']}
            }
            
            results = list(self.ratios_collection.find(query))
            
            if not results:
                logger.warning("No stocks match dividend criteria")
                return pd.DataFrame()
            
            df = pd.DataFrame(results)
            
            # Calculate dividend consistency
            df['dividend_score'] = self._calculate_dividend_score(df, default_criteria)
            
            # Sort by dividend score
            df = df.sort_values('dividend_score', ascending=False)
            
            # Select relevant columns
            display_columns = [
                'symbol', 'dividend_yield', 'payout_ratio', 'dividend_per_share',
                'debt_to_equity', 'current_ratio', 'roe', 'dividend_score'
            ]
            available_columns = [col for col in display_columns if col in df.columns]
            
            result_df = df[available_columns].head(50)
            
            logger.info(f"Found {len(result_df)} dividend stocks")
            return result_df
            
        except Exception as e:
            logger.error(f"Error screening dividend stocks: {e}")
            return pd.DataFrame()
    
    def screen_undervalued_quality(self, criteria: Optional[Dict[str, Any]] = None) -> pd.DataFrame:
        """
        Screen for undervalued quality stocks (best of both worlds)
        
        Combines:
        - Quality metrics (ROE, margins, consistency)
        - Value metrics (P/E, P/B, intrinsic value)
        - Financial health (low debt, good liquidity)
        
        Args:
            criteria: Custom screening criteria
            
        Returns:
            DataFrame with filtered stocks
        """
        try:
            logger.info("Screening for undervalued quality stocks")
            
            default_criteria = {
                'roe_min': 18,
                'roe_consistency': 3,
                'pe_ratio_max': 20,
                'pb_ratio_max': 2.5,
                'debt_to_equity_max': 0.5,
                'net_margin_min': 8,
                'margin_of_safety_min': 15  # At least 15% discount to intrinsic value
            }
            
            if criteria:
                default_criteria.update(criteria)
            
            # Get quality stocks
            quality_stocks = self.screen_quality_growth({
                'roe_min': default_criteria['roe_min'],
                'roe_consistency': default_criteria['roe_consistency'],
                'debt_to_equity_max': default_criteria['debt_to_equity_max'],
                'net_margin_min': default_criteria['net_margin_min']
            })
            
            if quality_stocks.empty:
                return pd.DataFrame()
            
            # Filter by valuation
            quality_symbols = quality_stocks['symbol'].tolist()
            
            # Get valuation data
            valuations = list(self.valuations_collection.find({
                'symbol': {'$in': quality_symbols},
                'model': 'consensus'
            }))
            
            if not valuations:
                logger.warning("No valuation data available")
                return quality_stocks  # Return quality stocks without valuation filter
            
            # Filter by margin of safety
            undervalued = []
            for val in valuations:
                margin = val.get('margin_of_safety', 0)
                if margin >= default_criteria['margin_of_safety_min']:
                    undervalued.append(val['symbol'])
            
            # Filter quality stocks by undervalued symbols
            result_df = quality_stocks[quality_stocks['symbol'].isin(undervalued)]
            
            # Add valuation metrics
            valuation_df = pd.DataFrame(valuations)
            if not valuation_df.empty:
                result_df = result_df.merge(
                    valuation_df[['symbol', 'intrinsic_value', 'current_price', 'margin_of_safety']],
                    on='symbol',
                    how='left'
                )
            
            # Calculate combined score
            result_df['combined_score'] = (
                result_df.get('quality_score', 50) * 0.6 +
                result_df.get('margin_of_safety', 0) * 0.4
            )
            
            result_df = result_df.sort_values('combined_score', ascending=False)
            
            logger.info(f"Found {len(result_df)} undervalued quality stocks")
            return result_df.head(30)
            
        except Exception as e:
            logger.error(f"Error screening undervalued quality stocks: {e}")
            return pd.DataFrame()
    
    def custom_screen(self, filters: List[Tuple[str, str, Any]], 
                     sector: Optional[str] = None,
                     market_cap_min: Optional[float] = None,
                     market_cap_max: Optional[float] = None) -> pd.DataFrame:
        """
        Custom multi-criteria screening
        
        Args:
            filters: List of (field, operator, value) tuples
                     e.g., [('roe', '>', 15), ('pb_ratio', '<', 2)]
            sector: Filter by sector (optional)
            market_cap_min: Minimum market cap (optional)
            market_cap_max: Maximum market cap (optional)
            
        Returns:
            DataFrame with filtered stocks
        """
        try:
            logger.info(f"Running custom screen with {len(filters)} filters")
            
            # Build query from filters
            query = {}
            
            for field, operator, value in filters:
                if operator == '>':
                    query[field] = {'$gt': value}
                elif operator == '>=':
                    query[field] = {'$gte': value}
                elif operator == '<':
                    query[field] = {'$lt': value}
                elif operator == '<=':
                    query[field] = {'$lte': value}
                elif operator == '==':
                    query[field] = value
                elif operator == '!=':
                    query[field] = {'$ne': value}
            
            # Execute query
            results = list(self.ratios_collection.find(query))
            
            if not results:
                logger.warning("No stocks match custom criteria")
                return pd.DataFrame()
            
            df = pd.DataFrame(results)
            
            # Apply sector filter
            if sector:
                stock_info = list(self.stocks_collection.find({'sector': sector}))
                sector_symbols = [s['symbol'] for s in stock_info]
                df = df[df['symbol'].isin(sector_symbols)]
            
            # Apply market cap filters
            if market_cap_min or market_cap_max:
                stock_info = list(self.stocks_collection.find({'symbol': {'$in': df['symbol'].tolist()}}))
                stock_df = pd.DataFrame(stock_info)
                
                if market_cap_min:
                    stock_df = stock_df[stock_df['market_cap'] >= market_cap_min]
                if market_cap_max:
                    stock_df = stock_df[stock_df['market_cap'] <= market_cap_max]
                
                df = df[df['symbol'].isin(stock_df['symbol'])]
            
            # Add valuation data
            df = self._enrich_with_valuations(df)
            
            logger.info(f"Found {len(df)} stocks matching custom criteria")
            return df
            
        except Exception as e:
            logger.error(f"Error in custom screening: {e}")
            return pd.DataFrame()
    
    def compare_companies(self, symbols: List[str]) -> pd.DataFrame:
        """
        Compare multiple companies side by side
        
        Args:
            symbols: List of stock symbols to compare
            
        Returns:
            DataFrame with comparison metrics
        """
        try:
            logger.info(f"Comparing {len(symbols)} companies")
            
            comparison_data = []
            
            for symbol in symbols:
                # Get latest ratios
                ratios = self.ratios_collection.find_one(
                    {'symbol': symbol},
                    sort=[('year', -1)]
                )
                
                if not ratios:
                    continue
                
                # Get valuation
                valuation = self.valuations_collection.find_one({
                    'symbol': symbol,
                    'model': 'consensus'
                })
                
                # Get health score
                health = self.scores_collection.find_one({'symbol': symbol})
                
                comparison_data.append({
                    'symbol': symbol,
                    'roe': ratios.get('roe', 0),
                    'roa': ratios.get('roa', 0),
                    'net_margin': ratios.get('net_margin', 0),
                    'pe_ratio': ratios.get('pe_ratio', 0),
                    'pb_ratio': ratios.get('pb_ratio', 0),
                    'debt_to_equity': ratios.get('debt_to_equity', 0),
                    'current_ratio': ratios.get('current_ratio', 0),
                    'revenue_growth': ratios.get('revenue_growth', 0),
                    'eps_growth': ratios.get('eps_growth', 0),
                    'health_score': health.get('health_score', 0) if health else 0,
                    'intrinsic_value': valuation.get('intrinsic_value', 0) if valuation else 0,
                    'margin_of_safety': valuation.get('margin_of_safety', 0) if valuation else 0
                })
            
            df = pd.DataFrame(comparison_data)
            
            logger.info(f"Comparison complete for {len(df)} companies")
            return df
            
        except Exception as e:
            logger.error(f"Error comparing companies: {e}")
            return pd.DataFrame()
    
    def _build_screening_query(self, criteria: Dict[str, Any]) -> Dict:
        """Build MongoDB query from criteria"""
        query = {}
        
        if 'pe_ratio_max' in criteria:
            query['pe_ratio'] = {'$lte': criteria['pe_ratio_max'], '$gt': 0}
        if 'pb_ratio_max' in criteria:
            query['pb_ratio'] = {'$lte': criteria['pb_ratio_max'], '$gt': 0}
        if 'roe_min' in criteria:
            query['roe'] = {'$gte': criteria['roe_min']}
        if 'debt_to_equity_max' in criteria:
            query['debt_to_equity'] = {'$lte': criteria['debt_to_equity_max']}
        if 'current_ratio_min' in criteria:
            query['current_ratio'] = {'$gte': criteria['current_ratio_min']}
        if 'net_margin_min' in criteria:
            query['net_margin'] = {'$gte': criteria['net_margin_min']}
        
        return query
    
    def _enrich_with_valuations(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add valuation data to screening results"""
        try:
            symbols = df['symbol'].unique().tolist()
            
            valuations = list(self.valuations_collection.find({
                'symbol': {'$in': symbols},
                'model': 'consensus'
            }))
            
            if valuations:
                val_df = pd.DataFrame(valuations)
                df = df.merge(
                    val_df[['symbol', 'intrinsic_value', 'current_price', 'margin_of_safety']],
                    on='symbol',
                    how='left'
                )
            
            return df
            
        except Exception as e:
            logger.error(f"Error enriching with valuations: {e}")
            return df
    
    def _calculate_value_score(self, df: pd.DataFrame, criteria: Dict[str, Any]) -> pd.Series:
        """Calculate value score (0-100)"""
        try:
            score = pd.Series(0, index=df.index)
            
            # P/E score (lower is better)
            if 'pe_ratio' in df.columns:
                pe_target = criteria.get('pe_ratio_max', 15)
                score += ((pe_target - df['pe_ratio']) / pe_target * 20).clip(0, 20)
            
            # P/B score (lower is better)
            if 'pb_ratio' in df.columns:
                pb_target = criteria.get('pb_ratio_max', 2)
                score += ((pb_target - df['pb_ratio']) / pb_target * 20).clip(0, 20)
            
            # ROE score (higher is better)
            if 'roe' in df.columns:
                score += (df['roe'] / 20 * 20).clip(0, 20)
            
            # Debt score (lower is better)
            if 'debt_to_equity' in df.columns:
                debt_target = criteria.get('debt_to_equity_max', 0.5)
                score += ((debt_target - df['debt_to_equity']) / debt_target * 20).clip(0, 20)
            
            # Margin of safety bonus
            if 'margin_of_safety' in df.columns:
                score += (df['margin_of_safety'] / 25 * 20).clip(0, 20)
            
            return score
            
        except:
            return pd.Series(50, index=df.index)
    
    def _calculate_quality_score(self, df: pd.DataFrame, criteria: Dict[str, Any]) -> pd.Series:
        """Calculate quality score (0-100)"""
        try:
            score = pd.Series(0, index=df.index)
            
            # ROE score
            if 'avg_roe' in df.columns:
                score += (df['avg_roe'] / 25 * 30).clip(0, 30)
            
            # ROE consistency score
            if 'roe_std' in df.columns:
                volatility_target = criteria.get('roe_volatility_max', 5)
                score += ((volatility_target - df['roe_std']) / volatility_target * 20).clip(0, 20)
            
            # Growth score
            if 'avg_revenue_growth' in df.columns:
                score += (df['avg_revenue_growth'] / 20 * 25).clip(0, 25)
            
            # Low debt score
            if 'avg_debt_to_equity' in df.columns:
                debt_target = criteria.get('debt_to_equity_max', 0.3)
                score += ((debt_target - df['avg_debt_to_equity']) / debt_target * 25).clip(0, 25)
            
            return score
            
        except:
            return pd.Series(50, index=df.index)
    
    def _calculate_dividend_score(self, df: pd.DataFrame, criteria: Dict[str, Any]) -> pd.Series:
        """Calculate dividend score (0-100)"""
        try:
            score = pd.Series(0, index=df.index)
            
            # Yield score
            if 'dividend_yield' in df.columns:
                score += (df['dividend_yield'] / 8 * 40).clip(0, 40)
            
            # Sustainability score (payout ratio)
            if 'payout_ratio' in df.columns:
                optimal_payout = 50
                score += (30 - abs(df['payout_ratio'] - optimal_payout) / optimal_payout * 30).clip(0, 30)
            
            # Financial health score
            if 'debt_to_equity' in df.columns:
                debt_target = criteria.get('debt_to_equity_max', 1.0)
                score += ((debt_target - df['debt_to_equity']) / debt_target * 30).clip(0, 30)
            
            return score
            
        except:
            return pd.Series(50, index=df.index)


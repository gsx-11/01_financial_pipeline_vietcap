"""
Financial Ratios Calculator Module

Computes comprehensive financial ratios for fundamental analysis including:
- Profitability ratios
- Efficiency ratios
- Liquidity ratios
- Leverage ratios
- Valuation metrics
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class FinancialRatiosCalculator:
    """Calculate and store comprehensive financial ratios"""
    
    def __init__(self, mongo_uri: str, database_name: str = "vietnam_stocks_fundamentals"):
        """
        Initialize ratios calculator
        
        Args:
            mongo_uri: MongoDB connection string
            database_name: Database name
        """
        self.mongo_client = MongoClient(mongo_uri)
        self.db = self.mongo_client[database_name]
        
        # Collections
        self.ratios_collection = self.db['financial_ratios']
        self.trends_collection = self.db['ratio_trends']
        self.scores_collection = self.db['health_scores']
    
    def calculate_all_ratios(self, symbol: str, financial_data: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate all financial ratios for a company
        
        Args:
            symbol: Stock symbol
            financial_data: DataFrame with financial statement data
            
        Returns:
            DataFrame with calculated ratios
        """
        try:
            if financial_data.empty:
                logger.warning(f"No financial data for {symbol}")
                return pd.DataFrame()
            
            ratios_df = financial_data.copy()
            
            # Profitability Ratios
            ratios_df['roe'] = self.calculate_roe(ratios_df)
            ratios_df['roa'] = self.calculate_roa(ratios_df)
            ratios_df['net_margin'] = self.calculate_net_margin(ratios_df)
            ratios_df['gross_margin'] = self.calculate_gross_margin(ratios_df)
            ratios_df['operating_margin'] = self.calculate_operating_margin(ratios_df)
            ratios_df['roic'] = self.calculate_roic(ratios_df)
            
            # Efficiency Ratios
            ratios_df['asset_turnover'] = self.calculate_asset_turnover(ratios_df)
            ratios_df['inventory_turnover'] = self.calculate_inventory_turnover(ratios_df)
            ratios_df['inventory_days'] = self.calculate_inventory_days(ratios_df)
            ratios_df['receivable_turnover'] = self.calculate_receivable_turnover(ratios_df)
            ratios_df['receivable_days'] = self.calculate_receivable_days(ratios_df)
            ratios_df['payable_days'] = self.calculate_payable_days(ratios_df)
            ratios_df['cash_conversion_cycle'] = self.calculate_cash_conversion_cycle(ratios_df)
            
            # Liquidity Ratios
            ratios_df['current_ratio'] = self.calculate_current_ratio(ratios_df)
            ratios_df['quick_ratio'] = self.calculate_quick_ratio(ratios_df)
            ratios_df['cash_ratio'] = self.calculate_cash_ratio(ratios_df)
            ratios_df['working_capital'] = self.calculate_working_capital(ratios_df)
            
            # Leverage Ratios
            ratios_df['debt_to_equity'] = self.calculate_debt_to_equity(ratios_df)
            ratios_df['debt_to_assets'] = self.calculate_debt_to_assets(ratios_df)
            ratios_df['equity_multiplier'] = self.calculate_equity_multiplier(ratios_df)
            ratios_df['interest_coverage'] = self.calculate_interest_coverage(ratios_df)
            ratios_df['debt_service_coverage'] = self.calculate_debt_service_coverage(ratios_df)
            
            # Growth Metrics
            ratios_df['revenue_growth'] = self.calculate_growth_rate(ratios_df, 'revenue')
            ratios_df['earnings_growth'] = self.calculate_growth_rate(ratios_df, 'net_income')
            ratios_df['eps_growth'] = self.calculate_growth_rate(ratios_df, 'eps')
            ratios_df['asset_growth'] = self.calculate_growth_rate(ratios_df, 'total_assets')
            
            # Store in MongoDB
            self._store_ratios(symbol, ratios_df)
            
            return ratios_df
            
        except Exception as e:
            logger.error(f"Error calculating ratios for {symbol}: {e}")
            return pd.DataFrame()
    
    # ======================
    # Profitability Ratios
    # ======================
    
    def calculate_roe(self, df: pd.DataFrame) -> pd.Series:
        """Return on Equity = Net Income / Shareholders' Equity"""
        try:
            roe = (df.get('net_income', 0) / df.get('shareholders_equity', 1)) * 100
            return roe.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_roa(self, df: pd.DataFrame) -> pd.Series:
        """Return on Assets = Net Income / Total Assets"""
        try:
            roa = (df.get('net_income', 0) / df.get('total_assets', 1)) * 100
            return roa.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_net_margin(self, df: pd.DataFrame) -> pd.Series:
        """Net Profit Margin = Net Income / Revenue"""
        try:
            margin = (df.get('net_income', 0) / df.get('revenue', 1)) * 100
            return margin.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_gross_margin(self, df: pd.DataFrame) -> pd.Series:
        """Gross Profit Margin = (Revenue - COGS) / Revenue"""
        try:
            gross_profit = df.get('revenue', 0) - df.get('cost_of_goods_sold', 0)
            margin = (gross_profit / df.get('revenue', 1)) * 100
            return margin.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_operating_margin(self, df: pd.DataFrame) -> pd.Series:
        """Operating Profit Margin = Operating Income / Revenue"""
        try:
            margin = (df.get('operating_income', 0) / df.get('revenue', 1)) * 100
            return margin.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_roic(self, df: pd.DataFrame) -> pd.Series:
        """Return on Invested Capital = NOPAT / Invested Capital"""
        try:
            nopat = df.get('operating_income', 0) * (1 - 0.20)  # Assuming 20% tax rate
            invested_capital = df.get('total_assets', 0) - df.get('current_liabilities', 0)
            roic = (nopat / invested_capital) * 100
            return roic.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    # ====================
    # Efficiency Ratios
    # ====================
    
    def calculate_asset_turnover(self, df: pd.DataFrame) -> pd.Series:
        """Asset Turnover = Revenue / Average Total Assets"""
        try:
            avg_assets = (df.get('total_assets', 0) + df.get('total_assets', 0).shift(1)) / 2
            turnover = df.get('revenue', 0) / avg_assets
            return turnover.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_inventory_turnover(self, df: pd.DataFrame) -> pd.Series:
        """Inventory Turnover = COGS / Average Inventory"""
        try:
            avg_inventory = (df.get('inventory', 0) + df.get('inventory', 0).shift(1)) / 2
            turnover = df.get('cost_of_goods_sold', 0) / avg_inventory
            return turnover.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_inventory_days(self, df: pd.DataFrame) -> pd.Series:
        """Days Inventory Outstanding = 365 / Inventory Turnover"""
        try:
            inventory_turnover = self.calculate_inventory_turnover(df)
            days = 365 / inventory_turnover
            return days.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_receivable_turnover(self, df: pd.DataFrame) -> pd.Series:
        """Receivables Turnover = Revenue / Average Accounts Receivable"""
        try:
            avg_receivables = (df.get('accounts_receivable', 0) + df.get('accounts_receivable', 0).shift(1)) / 2
            turnover = df.get('revenue', 0) / avg_receivables
            return turnover.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_receivable_days(self, df: pd.DataFrame) -> pd.Series:
        """Days Sales Outstanding = 365 / Receivables Turnover"""
        try:
            receivable_turnover = self.calculate_receivable_turnover(df)
            days = 365 / receivable_turnover
            return days.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_payable_days(self, df: pd.DataFrame) -> pd.Series:
        """Days Payable Outstanding = 365 / Payables Turnover"""
        try:
            avg_payables = (df.get('accounts_payable', 0) + df.get('accounts_payable', 0).shift(1)) / 2
            payables_turnover = df.get('cost_of_goods_sold', 0) / avg_payables
            days = 365 / payables_turnover
            return days.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_cash_conversion_cycle(self, df: pd.DataFrame) -> pd.Series:
        """Cash Conversion Cycle = DIO + DSO - DPO"""
        try:
            dio = self.calculate_inventory_days(df)
            dso = self.calculate_receivable_days(df)
            dpo = self.calculate_payable_days(df)
            ccc = dio + dso - dpo
            return ccc.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    # ===================
    # Liquidity Ratios
    # ===================
    
    def calculate_current_ratio(self, df: pd.DataFrame) -> pd.Series:
        """Current Ratio = Current Assets / Current Liabilities"""
        try:
            ratio = df.get('current_assets', 0) / df.get('current_liabilities', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_quick_ratio(self, df: pd.DataFrame) -> pd.Series:
        """Quick Ratio = (Current Assets - Inventory) / Current Liabilities"""
        try:
            quick_assets = df.get('current_assets', 0) - df.get('inventory', 0)
            ratio = quick_assets / df.get('current_liabilities', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_cash_ratio(self, df: pd.DataFrame) -> pd.Series:
        """Cash Ratio = Cash / Current Liabilities"""
        try:
            ratio = df.get('cash_and_equivalents', 0) / df.get('current_liabilities', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_working_capital(self, df: pd.DataFrame) -> pd.Series:
        """Working Capital = Current Assets - Current Liabilities"""
        try:
            wc = df.get('current_assets', 0) - df.get('current_liabilities', 0)
            return wc
        except:
            return pd.Series([np.nan] * len(df))
    
    # ==================
    # Leverage Ratios
    # ==================
    
    def calculate_debt_to_equity(self, df: pd.DataFrame) -> pd.Series:
        """Debt-to-Equity = Total Debt / Shareholders' Equity"""
        try:
            ratio = df.get('total_debt', 0) / df.get('shareholders_equity', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_debt_to_assets(self, df: pd.DataFrame) -> pd.Series:
        """Debt-to-Assets = Total Debt / Total Assets"""
        try:
            ratio = df.get('total_debt', 0) / df.get('total_assets', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_equity_multiplier(self, df: pd.DataFrame) -> pd.Series:
        """Equity Multiplier = Total Assets / Shareholders' Equity"""
        try:
            ratio = df.get('total_assets', 0) / df.get('shareholders_equity', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_interest_coverage(self, df: pd.DataFrame) -> pd.Series:
        """Interest Coverage = EBIT / Interest Expense"""
        try:
            ratio = df.get('ebit', 0) / df.get('interest_expense', 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    def calculate_debt_service_coverage(self, df: pd.DataFrame) -> pd.Series:
        """Debt Service Coverage = Operating Income / Debt Service"""
        try:
            debt_service = df.get('interest_expense', 0) + df.get('principal_payments', 0)
            ratio = df.get('operating_income', 0) / debt_service.replace(0, 1)
            return ratio.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    # ==================
    # Growth Metrics
    # ==================
    
    def calculate_growth_rate(self, df: pd.DataFrame, column: str) -> pd.Series:
        """Calculate YoY growth rate for a metric"""
        try:
            if column not in df.columns:
                return pd.Series([np.nan] * len(df))
            
            growth = df[column].pct_change() * 100
            return growth.replace([np.inf, -np.inf], np.nan)
        except:
            return pd.Series([np.nan] * len(df))
    
    # ===========================
    # Multi-Year Trend Analysis
    # ===========================
    
    def calculate_trend_metrics(self, symbol: str, ratios_df: pd.DataFrame, 
                               years: int = 5) -> Dict[str, Any]:
        """
        Calculate multi-year trend metrics
        
        Args:
            symbol: Stock symbol
            ratios_df: DataFrame with calculated ratios
            years: Number of years for trend analysis
            
        Returns:
            Dict with trend metrics
        """
        try:
            if len(ratios_df) < years:
                years = len(ratios_df)
            
            recent_data = ratios_df.tail(years)
            
            trend_metrics = {
                'symbol': symbol,
                'analysis_years': years,
                'calculated_at': datetime.now()
            }
            
            # Key ratios for trend analysis
            key_ratios = [
                'roe', 'roa', 'net_margin', 'current_ratio', 
                'debt_to_equity', 'revenue_growth', 'eps_growth'
            ]
            
            for ratio in key_ratios:
                if ratio in recent_data.columns:
                    values = recent_data[ratio].dropna()
                    if len(values) > 0:
                        trend_metrics[f'{ratio}_avg'] = float(values.mean())
                        trend_metrics[f'{ratio}_median'] = float(values.median())
                        trend_metrics[f'{ratio}_std'] = float(values.std())
                        trend_metrics[f'{ratio}_min'] = float(values.min())
                        trend_metrics[f'{ratio}_max'] = float(values.max())
                        
                        # Trend direction (linear regression slope)
                        if len(values) >= 3:
                            x = np.arange(len(values))
                            slope, _ = np.polyfit(x, values, 1)
                            trend_metrics[f'{ratio}_trend'] = 'improving' if slope > 0 else 'declining'
                            trend_metrics[f'{ratio}_slope'] = float(slope)
            
            # Store trends
            self.trends_collection.update_one(
                {'symbol': symbol},
                {'$set': trend_metrics},
                upsert=True
            )
            
            return trend_metrics
            
        except Exception as e:
            logger.error(f"Error calculating trend metrics for {symbol}: {e}")
            return {}
    
    def calculate_health_score(self, symbol: str, ratios_df: pd.DataFrame) -> float:
        """
        Calculate overall financial health score (0-100)
        
        Weights:
        - Profitability: 30%
        - Liquidity: 20%
        - Efficiency: 20%
        - Leverage: 20%
        - Growth: 10%
        """
        try:
            if ratios_df.empty:
                return 0.0
            
            latest = ratios_df.iloc[-1]
            score = 0.0
            
            # Profitability Score (30%)
            prof_score = 0
            if 'roe' in latest and pd.notna(latest['roe']):
                prof_score += min(latest['roe'] / 20 * 10, 10)  # Max 10 points for ROE >= 20%
            if 'net_margin' in latest and pd.notna(latest['net_margin']):
                prof_score += min(latest['net_margin'] / 15 * 10, 10)  # Max 10 points for margin >= 15%
            if 'roa' in latest and pd.notna(latest['roa']):
                prof_score += min(latest['roa'] / 10 * 10, 10)  # Max 10 points for ROA >= 10%
            score += prof_score
            
            # Liquidity Score (20%)
            liq_score = 0
            if 'current_ratio' in latest and pd.notna(latest['current_ratio']):
                if latest['current_ratio'] >= 1.5:
                    liq_score += 10
                elif latest['current_ratio'] >= 1.0:
                    liq_score += 5
            if 'quick_ratio' in latest and pd.notna(latest['quick_ratio']):
                if latest['quick_ratio'] >= 1.0:
                    liq_score += 10
                elif latest['quick_ratio'] >= 0.7:
                    liq_score += 5
            score += liq_score
            
            # Efficiency Score (20%)
            eff_score = 0
            if 'asset_turnover' in latest and pd.notna(latest['asset_turnover']):
                eff_score += min(latest['asset_turnover'] * 10, 10)
            if 'inventory_days' in latest and pd.notna(latest['inventory_days']):
                if latest['inventory_days'] < 60:
                    eff_score += 10
                elif latest['inventory_days'] < 90:
                    eff_score += 5
            score += eff_score
            
            # Leverage Score (20%)
            lev_score = 0
            if 'debt_to_equity' in latest and pd.notna(latest['debt_to_equity']):
                if latest['debt_to_equity'] < 0.5:
                    lev_score += 10
                elif latest['debt_to_equity'] < 1.0:
                    lev_score += 5
            if 'interest_coverage' in latest and pd.notna(latest['interest_coverage']):
                if latest['interest_coverage'] > 5:
                    lev_score += 10
                elif latest['interest_coverage'] > 2:
                    lev_score += 5
            score += lev_score
            
            # Growth Score (10%)
            growth_score = 0
            if 'revenue_growth' in latest and pd.notna(latest['revenue_growth']):
                if latest['revenue_growth'] > 10:
                    growth_score += 5
                elif latest['revenue_growth'] > 0:
                    growth_score += 3
            if 'earnings_growth' in latest and pd.notna(latest['earnings_growth']):
                if latest['earnings_growth'] > 10:
                    growth_score += 5
                elif latest['earnings_growth'] > 0:
                    growth_score += 2
            score += growth_score
            
            # Store health score
            self.scores_collection.update_one(
                {'symbol': symbol},
                {'$set': {
                    'health_score': score,
                    'profitability_score': prof_score,
                    'liquidity_score': liq_score,
                    'efficiency_score': eff_score,
                    'leverage_score': lev_score,
                    'growth_score': growth_score,
                    'updated_at': datetime.now()
                }},
                upsert=True
            )
            
            return score
            
        except Exception as e:
            logger.error(f"Error calculating health score for {symbol}: {e}")
            return 0.0
    
    def _store_ratios(self, symbol: str, ratios_df: pd.DataFrame):
        """Store calculated ratios in MongoDB"""
        try:
            for _, row in ratios_df.iterrows():
                ratio_data = row.to_dict()
                ratio_data['symbol'] = symbol
                ratio_data['updated_at'] = datetime.now()
                
                self.ratios_collection.update_one(
                    {
                        'symbol': symbol,
                        'year': ratio_data.get('year')
                    },
                    {'$set': ratio_data},
                    upsert=True
                )
            
            logger.info(f"Stored {len(ratios_df)} ratio records for {symbol}")
            
        except Exception as e:
            logger.error(f"Error storing ratios: {e}")


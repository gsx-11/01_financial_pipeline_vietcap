"""
Data quality checks for Vietnamese stock market data
"""

import pandas as pd
from typing import List, Dict, Any, Optional
import logging
from datetime import datetime, date, timedelta
from .database import DatabaseManager

logger = logging.getLogger(__name__)

class DataQualityChecker:
    """Data quality checker for stock market data"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
    
    def check_ohlcv_completeness(self) -> List[Dict[str, Any]]:
        """Check OHLCV data completeness"""
        issues = []
        
        try:
            # Get list of all stocks
            stocks = self.db_manager.get_stock_list()
            
            for stock in stocks:
                symbol = stock['symbol']
                
                # Check if we have recent data
                latest_date = self.db_manager.get_latest_date('ohlcv_data', symbol)
                
                if latest_date is None:
                    issues.append({
                        'symbol': symbol,
                        'issue': 'No OHLCV data found',
                        'severity': 'high'
                    })
                else:
                    # Check if data is recent (within last 5 business days)
                    days_since_latest = (date.today() - latest_date.date()).days
                    if days_since_latest > 5:
                        issues.append({
                            'symbol': symbol,
                            'issue': f'Data is {days_since_latest} days old',
                            'severity': 'medium',
                            'latest_date': latest_date.date()
                        })
                
                # Check for missing required fields
                query = """
                    SELECT COUNT(*) as total_records,
                           COUNT(open) as open_count,
                           COUNT(high) as high_count,
                           COUNT(low) as low_count,
                           COUNT(close) as close_count,
                           COUNT(volume) as volume_count
                    FROM ohlcv_data
                    WHERE symbol = :symbol
                    AND date >= :start_date
                """
                
                start_date = date.today() - timedelta(days=30)
                result = self.db_manager.execute_query(
                    query, 
                    {'symbol': symbol, 'start_date': start_date}
                )
                
                if not result.empty:
                    row = result.iloc[0]
                    total_records = row['total_records']
                    
                    if total_records > 0:
                        missing_fields = []
                        for field in ['open', 'high', 'low', 'close', 'volume']:
                            field_count = row[f'{field}_count']
                            if field_count < total_records:
                                missing_fields.append(field)
                        
                        if missing_fields:
                            issues.append({
                                'symbol': symbol,
                                'issue': f'Missing fields: {", ".join(missing_fields)}',
                                'severity': 'high',
                                'missing_fields': missing_fields
                            })
            
            self.logger.info(f"OHLCV completeness check found {len(issues)} issues")
            return issues
            
        except Exception as e:
            self.logger.error(f"Error in OHLCV completeness check: {e}")
            return []
    
    def check_fundamental_completeness(self) -> List[Dict[str, Any]]:
        """Check fundamental data completeness"""
        issues = []
        
        try:
            # Get list of all stocks
            stocks = self.db_manager.get_stock_list()
            
            for stock in stocks:
                symbol = stock['symbol']
                
                # Check if we have recent fundamental data
                latest_date = self.db_manager.get_latest_date('fundamental_data', symbol)
                
                if latest_date is None:
                    issues.append({
                        'symbol': symbol,
                        'issue': 'No fundamental data found',
                        'severity': 'medium'
                    })
                else:
                    # Check if data is recent (within last 90 days for quarterly data)
                    days_since_latest = (date.today() - latest_date.date()).days
                    if days_since_latest > 90:
                        issues.append({
                            'symbol': symbol,
                            'issue': f'Fundamental data is {days_since_latest} days old',
                            'severity': 'low',
                            'latest_date': latest_date.date()
                        })
                
                # Check for missing key financial metrics
                query = """
                    SELECT COUNT(*) as total_records,
                           COUNT(revenue) as revenue_count,
                           COUNT(net_income) as net_income_count,
                           COUNT(total_assets) as total_assets_count,
                           COUNT(eps) as eps_count,
                           COUNT(pe_ratio) as pe_ratio_count
                    FROM fundamental_data
                    WHERE symbol = :symbol
                    AND date >= :start_date
                """
                
                start_date = date.today() - timedelta(days=365)
                result = self.db_manager.execute_query(
                    query, 
                    {'symbol': symbol, 'start_date': start_date}
                )
                
                if not result.empty:
                    row = result.iloc[0]
                    total_records = row['total_records']
                    
                    if total_records > 0:
                        missing_fields = []
                        for field in ['revenue', 'net_income', 'total_assets', 'eps', 'pe_ratio']:
                            field_count = row[f'{field}_count']
                            if field_count < total_records:
                                missing_fields.append(field)
                        
                        if missing_fields:
                            issues.append({
                                'symbol': symbol,
                                'issue': f'Missing fundamental fields: {", ".join(missing_fields)}',
                                'severity': 'medium',
                                'missing_fields': missing_fields
                            })
            
            self.logger.info(f"Fundamental completeness check found {len(issues)} issues")
            return issues
            
        except Exception as e:
            self.logger.error(f"Error in fundamental completeness check: {e}")
            return []
    
    def check_data_consistency(self) -> List[Dict[str, Any]]:
        """Check data consistency across different sources"""
        issues = []
        
        try:
            # Check for price inconsistencies
            query = """
                SELECT symbol, date, close, 
                       LAG(close) OVER (PARTITION BY symbol ORDER BY date) as prev_close
                FROM ohlcv_data
                WHERE date >= :start_date
                ORDER BY symbol, date
            """
            
            start_date = date.today() - timedelta(days=30)
            result = self.db_manager.execute_query(query, {'start_date': start_date})
            
            if not result.empty:
                # Check for unrealistic price changes (>50% in one day)
                result['price_change_pct'] = (
                    (result['close'] - result['prev_close']) / result['prev_close'] * 100
                )
                
                unrealistic_changes = result[
                    (result['price_change_pct'].abs() > 50) & 
                    (result['prev_close'].notna())
                ]
                
                for _, row in unrealistic_changes.iterrows():
                    issues.append({
                        'symbol': row['symbol'],
                        'date': row['date'],
                        'issue': f'Unrealistic price change: {row["price_change_pct"]:.2f}%',
                        'severity': 'high',
                        'price_change': row['price_change_pct']
                    })
            
            # Check for negative prices
            query = """
                SELECT symbol, date, close
                FROM ohlcv_data
                WHERE close <= 0
                AND date >= :start_date
            """
            
            negative_prices = self.db_manager.execute_query(query, {'start_date': start_date})
            
            for _, row in negative_prices.iterrows():
                issues.append({
                    'symbol': row['symbol'],
                    'date': row['date'],
                    'issue': f'Negative or zero price: {row["close"]}',
                    'severity': 'high'
                })
            
            # Check for high > low violations
            query = """
                SELECT symbol, date, high, low
                FROM ohlcv_data
                WHERE high < low
                AND date >= :start_date
            """
            
            high_low_violations = self.db_manager.execute_query(query, {'start_date': start_date})
            
            for _, row in high_low_violations.iterrows():
                issues.append({
                    'symbol': row['symbol'],
                    'date': row['date'],
                    'issue': f'High < Low: {row["high"]} < {row["low"]}',
                    'severity': 'high'
                })
            
            self.logger.info(f"Data consistency check found {len(issues)} issues")
            return issues
            
        except Exception as e:
            self.logger.error(f"Error in data consistency check: {e}")
            return []
    
    def check_technical_indicators_completeness(self) -> List[Dict[str, Any]]:
        """Check technical indicators completeness"""
        issues = []
        
        try:
            # Get list of all stocks
            stocks = self.db_manager.get_stock_list()
            
            for stock in stocks:
                symbol = stock['symbol']
                
                # Check if we have technical indicators
                latest_date = self.db_manager.get_latest_date('technical_indicators', symbol)
                
                if latest_date is None:
                    issues.append({
                        'symbol': symbol,
                        'issue': 'No technical indicators found',
                        'severity': 'low'
                    })
                else:
                    # Check if indicators are recent
                    days_since_latest = (date.today() - latest_date.date()).days
                    if days_since_latest > 1:
                        issues.append({
                            'symbol': symbol,
                            'issue': f'Technical indicators are {days_since_latest} days old',
                            'severity': 'low',
                            'latest_date': latest_date.date()
                        })
                
                # Check for missing key indicators
                query = """
                    SELECT COUNT(*) as total_records,
                           COUNT(sma_20) as sma_20_count,
                           COUNT(rsi) as rsi_count,
                           COUNT(macd) as macd_count
                    FROM technical_indicators
                    WHERE symbol = :symbol
                    AND date >= :start_date
                """
                
                start_date = date.today() - timedelta(days=30)
                result = self.db_manager.execute_query(
                    query, 
                    {'symbol': symbol, 'start_date': start_date}
                )
                
                if not result.empty:
                    row = result.iloc[0]
                    total_records = row['total_records']
                    
                    if total_records > 0:
                        missing_indicators = []
                        for indicator in ['sma_20', 'rsi', 'macd']:
                            indicator_count = row[f'{indicator}_count']
                            if indicator_count < total_records:
                                missing_indicators.append(indicator)
                        
                        if missing_indicators:
                            issues.append({
                                'symbol': symbol,
                                'issue': f'Missing indicators: {", ".join(missing_indicators)}',
                                'severity': 'low',
                                'missing_indicators': missing_indicators
                            })
            
            self.logger.info(f"Technical indicators completeness check found {len(issues)} issues")
            return issues
            
        except Exception as e:
            self.logger.error(f"Error in technical indicators completeness check: {e}")
            return []
    
    def run_all_quality_checks(self) -> Dict[str, List[Dict[str, Any]]]:
        """Run all data quality checks"""
        results = {
            'ohlcv_completeness': self.check_ohlcv_completeness(),
            'fundamental_completeness': self.check_fundamental_completeness(),
            'data_consistency': self.check_data_consistency(),
            'technical_indicators_completeness': self.check_technical_indicators_completeness()
        }
        
        total_issues = sum(len(issues) for issues in results.values())
        self.logger.info(f"All quality checks completed. Total issues found: {total_issues}")
        
        return results
    
    def generate_quality_report(self) -> Dict[str, Any]:
        """Generate a comprehensive quality report"""
        results = self.run_all_quality_checks()
        
        # Count issues by severity
        severity_counts = {'high': 0, 'medium': 0, 'low': 0}
        
        for check_type, issues in results.items():
            for issue in issues:
                severity = issue.get('severity', 'low')
                severity_counts[severity] += 1
        
        # Get data volume statistics
        volume_stats = self._get_data_volume_stats()
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'total_issues': sum(len(issues) for issues in results.values()),
            'severity_breakdown': severity_counts,
            'check_results': results,
            'data_volume': volume_stats,
            'quality_score': self._calculate_quality_score(results)
        }
        
        return report
    
    def _get_data_volume_stats(self) -> Dict[str, Any]:
        """Get data volume statistics"""
        try:
            stats = {}
            
            # OHLCV data stats
            ohlcv_query = """
                SELECT COUNT(*) as total_records,
                       COUNT(DISTINCT symbol) as unique_symbols,
                       MIN(date) as earliest_date,
                       MAX(date) as latest_date
                FROM ohlcv_data
            """
            ohlcv_stats = self.db_manager.execute_query(ohlcv_query)
            if not ohlcv_stats.empty:
                stats['ohlcv'] = ohlcv_stats.iloc[0].to_dict()
            
            # Fundamental data stats
            fundamental_query = """
                SELECT COUNT(*) as total_records,
                       COUNT(DISTINCT symbol) as unique_symbols,
                       MIN(date) as earliest_date,
                       MAX(date) as latest_date
                FROM fundamental_data
            """
            fundamental_stats = self.db_manager.execute_query(fundamental_query)
            if not fundamental_stats.empty:
                stats['fundamental'] = fundamental_stats.iloc[0].to_dict()
            
            # Technical indicators stats
            technical_query = """
                SELECT COUNT(*) as total_records,
                       COUNT(DISTINCT symbol) as unique_symbols,
                       MIN(date) as earliest_date,
                       MAX(date) as latest_date
                FROM technical_indicators
            """
            technical_stats = self.db_manager.execute_query(technical_query)
            if not technical_stats.empty:
                stats['technical_indicators'] = technical_stats.iloc[0].to_dict()
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting data volume stats: {e}")
            return {}
    
    def _calculate_quality_score(self, results: Dict[str, List[Dict[str, Any]]]) -> float:
        """Calculate overall quality score"""
        total_issues = sum(len(issues) for issues in results.values())
        
        # Weight issues by severity
        weighted_issues = 0
        for check_type, issues in results.items():
            for issue in issues:
                severity = issue.get('severity', 'low')
                if severity == 'high':
                    weighted_issues += 3
                elif severity == 'medium':
                    weighted_issues += 2
                else:
                    weighted_issues += 1
        
        # Calculate score (0-100, higher is better)
        if total_issues == 0:
            return 100.0
        
        # Simple scoring: reduce score based on weighted issues
        score = max(0, 100 - (weighted_issues * 2))
        return round(score, 2)

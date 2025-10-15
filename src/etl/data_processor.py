"""
Data processing utilities for Vietnamese stock market data
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
import logging
from datetime import datetime, date, timedelta
import json

logger = logging.getLogger(__name__)

class DataProcessor:
    """Data processing utilities for stock market data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def normalize_ohlcv_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalize OHLCV data from different sources"""
        normalized_data = []
        
        for record in raw_data:
            try:
                # Standardize field names and types
                normalized_record = {
                    'symbol': str(record.get('symbol', '')).upper().strip(),
                    'date': self._parse_date(record.get('date')),
                    'open': self._clean_numeric(record.get('open')),
                    'high': self._clean_numeric(record.get('high')),
                    'low': self._clean_numeric(record.get('low')),
                    'close': self._clean_numeric(record.get('close')),
                    'volume': self._clean_numeric(record.get('volume'), is_int=True),
                    'adjusted_close': self._clean_numeric(record.get('adjusted_close'))
                }
                
                # Validate required fields
                if normalized_record['symbol'] and normalized_record['date']:
                    normalized_data.append(normalized_record)
                else:
                    self.logger.warning(f"Skipping invalid record: {record}")
                    
            except Exception as e:
                self.logger.error(f"Error normalizing record {record}: {e}")
                continue
        
        self.logger.info(f"Normalized {len(normalized_data)} OHLCV records")
        return normalized_data
    
    def normalize_fundamental_data(self, raw_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Normalize fundamental data from different sources"""
        normalized_data = []
        
        for record in raw_data:
            try:
                # Standardize field names and types
                normalized_record = {
                    'symbol': str(record.get('symbol', '')).upper().strip(),
                    'date': self._parse_date(record.get('date')),
                    'revenue': self._clean_numeric(record.get('revenue'), is_int=True),
                    'net_income': self._clean_numeric(record.get('net_income'), is_int=True),
                    'total_assets': self._clean_numeric(record.get('total_assets'), is_int=True),
                    'total_liabilities': self._clean_numeric(record.get('total_liabilities'), is_int=True),
                    'shareholders_equity': self._clean_numeric(record.get('shareholders_equity'), is_int=True),
                    'eps': self._clean_numeric(record.get('eps')),
                    'pe_ratio': self._clean_numeric(record.get('pe_ratio')),
                    'pb_ratio': self._clean_numeric(record.get('pb_ratio')),
                    'roe': self._clean_numeric(record.get('roe')),
                    'roa': self._clean_numeric(record.get('roa')),
                    'debt_to_equity': self._clean_numeric(record.get('debt_to_equity')),
                    'current_ratio': self._clean_numeric(record.get('current_ratio'))
                }
                
                # Validate required fields
                if normalized_record['symbol'] and normalized_record['date']:
                    normalized_data.append(normalized_record)
                else:
                    self.logger.warning(f"Skipping invalid fundamental record: {record}")
                    
            except Exception as e:
                self.logger.error(f"Error normalizing fundamental record {record}: {e}")
                continue
        
        self.logger.info(f"Normalized {len(normalized_data)} fundamental records")
        return normalized_data
    
    def deduplicate_data(self, data: List[Dict[str, Any]], 
                        key_fields: List[str]) -> List[Dict[str, Any]]:
        """Remove duplicate records based on key fields"""
        seen = set()
        deduplicated_data = []
        
        for record in data:
            # Create a key from the specified fields
            key = tuple(record.get(field) for field in key_fields)
            
            if key not in seen:
                seen.add(key)
                deduplicated_data.append(record)
            else:
                self.logger.debug(f"Removing duplicate record: {record}")
        
        removed_count = len(data) - len(deduplicated_data)
        if removed_count > 0:
            self.logger.info(f"Removed {removed_count} duplicate records")
        
        return deduplicated_data
    
    def validate_data_quality(self, data: List[Dict[str, Any]], 
                            data_type: str) -> Dict[str, Any]:
        """Validate data quality and return quality metrics"""
        if not data:
            return {
                'total_records': 0,
                'valid_records': 0,
                'invalid_records': 0,
                'quality_score': 0.0,
                'issues': ['No data provided']
            }
        
        total_records = len(data)
        valid_records = 0
        issues = []
        
        for record in data:
            is_valid = True
            
            if data_type == 'ohlcv':
                # Validate OHLCV data
                if not record.get('symbol'):
                    issues.append(f"Missing symbol: {record}")
                    is_valid = False
                
                if not record.get('date'):
                    issues.append(f"Missing date: {record}")
                    is_valid = False
                
                close_price = record.get('close')
                if close_price is None or close_price <= 0:
                    issues.append(f"Invalid close price: {record}")
                    is_valid = False
                
                # Check for price consistency
                high = record.get('high')
                low = record.get('low')
                if high and low and high < low:
                    issues.append(f"High < Low: {record}")
                    is_valid = False
            
            elif data_type == 'fundamental':
                # Validate fundamental data
                if not record.get('symbol'):
                    issues.append(f"Missing symbol: {record}")
                    is_valid = False
                
                if not record.get('date'):
                    issues.append(f"Missing date: {record}")
                    is_valid = False
            
            if is_valid:
                valid_records += 1
        
        invalid_records = total_records - valid_records
        quality_score = (valid_records / total_records) * 100 if total_records > 0 else 0
        
        return {
            'total_records': total_records,
            'valid_records': valid_records,
            'invalid_records': invalid_records,
            'quality_score': quality_score,
            'issues': issues[:10]  # Limit to first 10 issues
        }
    
    def fill_missing_data(self, df: pd.DataFrame, 
                         method: str = 'forward') -> pd.DataFrame:
        """Fill missing data in DataFrame"""
        if df.empty:
            return df
        
        original_count = df.isnull().sum().sum()
        
        if method == 'forward':
            df_filled = df.fillna(method='ffill')
        elif method == 'backward':
            df_filled = df.fillna(method='bfill')
        elif method == 'interpolate':
            df_filled = df.interpolate()
        elif method == 'mean':
            df_filled = df.fillna(df.mean())
        else:
            df_filled = df
        
        filled_count = original_count - df_filled.isnull().sum().sum()
        if filled_count > 0:
            self.logger.info(f"Filled {filled_count} missing values using {method} method")
        
        return df_filled
    
    def detect_outliers(self, df: pd.DataFrame, 
                       columns: List[str], 
                       method: str = 'iqr') -> pd.DataFrame:
        """Detect outliers in specified columns"""
        if df.empty:
            return df
        
        outlier_mask = pd.Series([False] * len(df), index=df.index)
        
        for column in columns:
            if column not in df.columns:
                continue
            
            if method == 'iqr':
                Q1 = df[column].quantile(0.25)
                Q3 = df[column].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                column_outliers = (df[column] < lower_bound) | (df[column] > upper_bound)
            
            elif method == 'zscore':
                z_scores = np.abs((df[column] - df[column].mean()) / df[column].std())
                column_outliers = z_scores > 3
            
            outlier_mask |= column_outliers
        
        outlier_count = outlier_mask.sum()
        if outlier_count > 0:
            self.logger.info(f"Detected {outlier_count} outliers in columns: {columns}")
        
        return df[~outlier_mask]
    
    def calculate_returns(self, df: pd.DataFrame, 
                         price_column: str = 'close') -> pd.DataFrame:
        """Calculate returns for price data"""
        if df.empty or price_column not in df.columns:
            return df
        
        df = df.copy()
        df = df.sort_values('date')
        
        # Calculate simple returns
        df['simple_return'] = df[price_column].pct_change()
        
        # Calculate log returns
        df['log_return'] = np.log(df[price_column] / df[price_column].shift(1))
        
        # Calculate cumulative returns
        df['cumulative_return'] = (1 + df['simple_return']).cumprod() - 1
        
        return df
    
    def resample_data(self, df: pd.DataFrame, 
                     frequency: str = 'D') -> pd.DataFrame:
        """Resample time series data to different frequency"""
        if df.empty or 'date' not in df.columns:
            return df
        
        df = df.copy()
        df['date'] = pd.to_datetime(df['date'])
        df = df.set_index('date')
        
        # Resample with appropriate aggregation
        resampled = df.resample(frequency).agg({
            'open': 'first',
            'high': 'max',
            'low': 'min',
            'close': 'last',
            'volume': 'sum'
        }).dropna()
        
        resampled = resampled.reset_index()
        return resampled
    
    def _parse_date(self, date_value: Any) -> Optional[date]:
        """Parse date value to date object"""
        if date_value is None:
            return None
        
        if isinstance(date_value, date):
            return date_value
        
        if isinstance(date_value, datetime):
            return date_value.date()
        
        if isinstance(date_value, str):
            try:
                # Try different date formats
                for fmt in ['%Y-%m-%d', '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d %H:%M:%S']:
                    try:
                        return datetime.strptime(date_value, fmt).date()
                    except ValueError:
                        continue
            except:
                pass
        
        return None
    
    def _clean_numeric(self, value: Any, is_int: bool = False) -> Optional[float]:
        """Clean and convert numeric values"""
        if value is None or value == '' or value == '-':
            return None
        
        try:
            if isinstance(value, str):
                # Remove common formatting
                value = value.replace(',', '').replace('%', '').replace('$', '')
                value = value.strip()
            
            if is_int:
                return int(float(value))
            else:
                return float(value)
                
        except (ValueError, TypeError):
            return None

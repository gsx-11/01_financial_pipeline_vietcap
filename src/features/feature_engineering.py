"""
Feature engineering utilities for Vietnamese stock market data
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import logging
from datetime import datetime, date, timedelta
from sklearn.preprocessing import StandardScaler, MinMaxScaler, RobustScaler
from sklearn.feature_selection import SelectKBest, f_regression, mutual_info_regression
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class FeatureEngineer:
    """Feature engineering utilities for stock market data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.scalers = {}
        self.feature_importance = {}
    
    def create_lag_features(self, df: pd.DataFrame, columns: List[str], 
                           lags: List[int]) -> pd.DataFrame:
        """Create lag features for specified columns"""
        result_df = df.copy()
        
        for column in columns:
            if column not in df.columns:
                self.logger.warning(f"Column {column} not found in DataFrame")
                continue
            
            for lag in lags:
                lag_column = f"{column}_lag_{lag}"
                result_df[lag_column] = df[column].shift(lag)
        
        self.logger.info(f"Created lag features for {len(columns)} columns with {len(lags)} lags each")
        return result_df
    
    def create_rolling_features(self, df: pd.DataFrame, columns: List[str], 
                               windows: List[int], functions: List[str]) -> pd.DataFrame:
        """Create rolling window features"""
        result_df = df.copy()
        
        for column in columns:
            if column not in df.columns:
                self.logger.warning(f"Column {column} not found in DataFrame")
                continue
            
            for window in windows:
                for func in functions:
                    feature_name = f"{column}_rolling_{func}_{window}"
                    
                    if func == 'mean':
                        result_df[feature_name] = df[column].rolling(window=window).mean()
                    elif func == 'std':
                        result_df[feature_name] = df[column].rolling(window=window).std()
                    elif func == 'min':
                        result_df[feature_name] = df[column].rolling(window=window).min()
                    elif func == 'max':
                        result_df[feature_name] = df[column].rolling(window=window).max()
                    elif func == 'median':
                        result_df[feature_name] = df[column].rolling(window=window).median()
                    elif func == 'skew':
                        result_df[feature_name] = df[column].rolling(window=window).skew()
                    elif func == 'kurt':
                        result_df[feature_name] = df[column].rolling(window=window).kurt()
        
        self.logger.info(f"Created rolling features for {len(columns)} columns")
        return result_df
    
    def create_technical_ratio_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create technical ratio features"""
        result_df = df.copy()
        
        # Price ratios
        if 'close' in df.columns:
            if 'sma_20' in df.columns:
                result_df['price_to_sma20_ratio'] = df['close'] / df['sma_20']
            if 'sma_50' in df.columns:
                result_df['price_to_sma50_ratio'] = df['close'] / df['sma_50']
            if 'sma_200' in df.columns:
                result_df['price_to_sma200_ratio'] = df['close'] / df['sma_200']
            
            # Bollinger Band position
            if 'bollinger_upper' in df.columns and 'bollinger_lower' in df.columns:
                bb_range = df['bollinger_upper'] - df['bollinger_lower']
                result_df['bb_position'] = (df['close'] - df['bollinger_lower']) / bb_range
                result_df['bb_width'] = bb_range / df['close']
        
        # Volume ratios
        if 'volume' in df.columns:
            if 'volume_sma_20' in df.columns:
                result_df['volume_ratio'] = df['volume'] / df['volume_sma_20']
        
        # MACD ratios
        if 'macd' in df.columns and 'macd_signal' in df.columns:
            result_df['macd_ratio'] = df['macd'] / (df['macd_signal'] + 1e-8)
        
        # RSI normalized
        if 'rsi' in df.columns:
            result_df['rsi_normalized'] = (df['rsi'] - 50) / 50
        
        self.logger.info("Created technical ratio features")
        return result_df
    
    def create_momentum_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create momentum-based features"""
        result_df = df.copy()
        
        if 'close' not in df.columns:
            return result_df
        
        # Price momentum
        for period in [1, 3, 5, 10, 20]:
            result_df[f'momentum_{period}d'] = df['close'].pct_change(periods=period)
            result_df[f'momentum_{period}d_abs'] = abs(result_df[f'momentum_{period}d'])
        
        # Acceleration (rate of change of momentum)
        for period in [5, 10, 20]:
            momentum_col = f'momentum_{period}d'
            if momentum_col in result_df.columns:
                result_df[f'acceleration_{period}d'] = result_df[momentum_col].diff()
        
        # Volatility momentum
        if 'volatility_20d' in df.columns:
            result_df['volatility_momentum'] = df['volatility_20d'].pct_change()
        
        # Volume momentum
        if 'volume' in df.columns:
            for period in [1, 5, 10]:
                result_df[f'volume_momentum_{period}d'] = df['volume'].pct_change(periods=period)
        
        self.logger.info("Created momentum features")
        return result_df
    
    def create_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create volatility-based features"""
        result_df = df.copy()
        
        if 'close' not in df.columns:
            return result_df
        
        # Historical volatility
        for window in [5, 10, 20, 30]:
            returns = df['close'].pct_change()
            result_df[f'volatility_{window}d'] = returns.rolling(window=window).std() * np.sqrt(252)
        
        # Parkinson volatility (using high-low data)
        if 'high' in df.columns and 'low' in df.columns:
            for window in [5, 10, 20]:
                parkinson_vol = np.sqrt(
                    0.25 * np.log(df['high'] / df['low']) ** 2
                ).rolling(window=window).mean() * np.sqrt(252)
                result_df[f'parkinson_vol_{window}d'] = parkinson_vol
        
        # Garman-Klass volatility
        if all(col in df.columns for col in ['high', 'low', 'open', 'close']):
            for window in [5, 10, 20]:
                gk_vol = np.sqrt(
                    0.5 * (np.log(df['high'] / df['low']) ** 2) -
                    (2 * np.log(2) - 1) * (np.log(df['close'] / df['open']) ** 2)
                ).rolling(window=window).mean() * np.sqrt(252)
                result_df[f'gk_vol_{window}d'] = gk_vol
        
        # Volatility of volatility
        if 'volatility_20d' in result_df.columns:
            result_df['vol_of_vol'] = result_df['volatility_20d'].rolling(window=20).std()
        
        self.logger.info("Created volatility features")
        return result_df
    
    def create_time_features(self, df: pd.DataFrame, date_column: str = 'date') -> pd.DataFrame:
        """Create time-based features"""
        result_df = df.copy()
        
        if date_column not in df.columns:
            self.logger.warning(f"Date column {date_column} not found")
            return result_df
        
        # Convert to datetime if not already
        if not pd.api.types.is_datetime64_any_dtype(df[date_column]):
            result_df[date_column] = pd.to_datetime(df[date_column])
        
        # Extract time components
        result_df['year'] = result_df[date_column].dt.year
        result_df['month'] = result_df[date_column].dt.month
        result_df['day'] = result_df[date_column].dt.day
        result_df['dayofweek'] = result_df[date_column].dt.dayofweek
        result_df['dayofyear'] = result_df[date_column].dt.dayofyear
        result_df['quarter'] = result_df[date_column].dt.quarter
        result_df['week'] = result_df[date_column].dt.isocalendar().week
        
        # Cyclical encoding for time features
        result_df['month_sin'] = np.sin(2 * np.pi * result_df['month'] / 12)
        result_df['month_cos'] = np.cos(2 * np.pi * result_df['month'] / 12)
        result_df['dayofweek_sin'] = np.sin(2 * np.pi * result_df['dayofweek'] / 7)
        result_df['dayofweek_cos'] = np.cos(2 * np.pi * result_df['dayofweek'] / 7)
        result_df['dayofyear_sin'] = np.sin(2 * np.pi * result_df['dayofyear'] / 365)
        result_df['dayofyear_cos'] = np.cos(2 * np.pi * result_df['dayofyear'] / 365)
        
        # Market session features
        result_df['is_monday'] = (result_df['dayofweek'] == 0).astype(int)
        result_df['is_friday'] = (result_df['dayofweek'] == 4).astype(int)
        result_df['is_month_end'] = (result_df['day'] >= 28).astype(int)
        result_df['is_quarter_end'] = result_df['month'].isin([3, 6, 9, 12]).astype(int)
        
        self.logger.info("Created time features")
        return result_df
    
    def create_interaction_features(self, df: pd.DataFrame, 
                                   feature_pairs: List[Tuple[str, str]]) -> pd.DataFrame:
        """Create interaction features between pairs of features"""
        result_df = df.copy()
        
        for feature1, feature2 in feature_pairs:
            if feature1 in df.columns and feature2 in df.columns:
                # Multiplication
                result_df[f'{feature1}_x_{feature2}'] = df[feature1] * df[feature2]
                
                # Division (with small constant to avoid division by zero)
                result_df[f'{feature1}_div_{feature2}'] = df[feature1] / (df[feature2] + 1e-8)
                
                # Difference
                result_df[f'{feature1}_minus_{feature2}'] = df[feature1] - df[feature2]
                
                # Ratio
                result_df[f'{feature1}_ratio_{feature2}'] = df[feature1] / (df[feature2] + 1e-8)
        
        self.logger.info(f"Created interaction features for {len(feature_pairs)} pairs")
        return result_df
    
    def create_polynomial_features(self, df: pd.DataFrame, 
                                  columns: List[str], degree: int = 2) -> pd.DataFrame:
        """Create polynomial features"""
        result_df = df.copy()
        
        for column in columns:
            if column not in df.columns:
                continue
            
            for d in range(2, degree + 1):
                result_df[f'{column}_power_{d}'] = df[column] ** d
        
        self.logger.info(f"Created polynomial features for {len(columns)} columns")
        return result_df
    
    def scale_features(self, df: pd.DataFrame, columns: List[str], 
                      method: str = 'standard') -> pd.DataFrame:
        """Scale features using specified method"""
        result_df = df.copy()
        
        if method not in ['standard', 'minmax', 'robust']:
            self.logger.error(f"Unknown scaling method: {method}")
            return result_df
        
        for column in columns:
            if column not in df.columns:
                continue
            
            # Remove NaN values for scaling
            valid_data = df[column].dropna()
            if len(valid_data) == 0:
                continue
            
            if method == 'standard':
                scaler = StandardScaler()
            elif method == 'minmax':
                scaler = MinMaxScaler()
            elif method == 'robust':
                scaler = RobustScaler()
            
            # Fit scaler and transform
            scaled_data = scaler.fit_transform(valid_data.values.reshape(-1, 1)).flatten()
            
            # Create scaled column
            scaled_column = pd.Series(index=df.index, dtype=float)
            scaled_column.loc[valid_data.index] = scaled_data
            result_df[f'{column}_scaled'] = scaled_column
            
            # Store scaler for later use
            self.scalers[column] = scaler
        
        self.logger.info(f"Scaled {len(columns)} features using {method} method")
        return result_df
    
    def select_features(self, X: pd.DataFrame, y: pd.Series, 
                       method: str = 'f_regression', k: int = 20) -> List[str]:
        """Select top k features using specified method"""
        if method not in ['f_regression', 'mutual_info']:
            self.logger.error(f"Unknown feature selection method: {method}")
            return list(X.columns)
        
        # Remove NaN values
        X_clean = X.dropna()
        y_clean = y.loc[X_clean.index]
        
        if len(X_clean) == 0:
            self.logger.error("No valid data for feature selection")
            return list(X.columns)
        
        # Select features
        if method == 'f_regression':
            selector = SelectKBest(score_func=f_regression, k=min(k, len(X_clean.columns)))
        elif method == 'mutual_info':
            selector = SelectKBest(score_func=mutual_info_regression, k=min(k, len(X_clean.columns)))
        
        try:
            selector.fit(X_clean, y_clean)
            selected_features = X_clean.columns[selector.get_support()].tolist()
            
            # Store feature importance scores
            self.feature_importance[method] = dict(zip(
                X_clean.columns, 
                selector.scores_
            ))
            
            self.logger.info(f"Selected {len(selected_features)} features using {method}")
            return selected_features
            
        except Exception as e:
            self.logger.error(f"Feature selection failed: {e}")
            return list(X.columns)
    
    def create_all_features(self, df: pd.DataFrame, 
                           target_column: str = 'close') -> pd.DataFrame:
        """Create all available features"""
        result_df = df.copy()
        
        # Time features
        result_df = self.create_time_features(result_df)
        
        # Technical ratio features
        result_df = self.create_technical_ratio_features(result_df)
        
        # Momentum features
        result_df = self.create_momentum_features(result_df)
        
        # Volatility features
        result_df = self.create_volatility_features(result_df)
        
        # Lag features for key columns
        key_columns = ['close', 'volume', 'rsi', 'macd']
        available_columns = [col for col in key_columns if col in result_df.columns]
        if available_columns:
            result_df = self.create_lag_features(result_df, available_columns, [1, 2, 3, 5])
        
        # Rolling features for price and volume
        rolling_columns = ['close', 'volume']
        available_rolling = [col for col in rolling_columns if col in result_df.columns]
        if available_rolling:
            result_df = self.create_rolling_features(
                result_df, 
                available_rolling, 
                [5, 10, 20], 
                ['mean', 'std', 'min', 'max']
            )
        
        # Interaction features for key pairs
        interaction_pairs = [
            ('close', 'volume'),
            ('rsi', 'macd'),
            ('sma_20', 'sma_50')
        ]
        available_pairs = [
            (f1, f2) for f1, f2 in interaction_pairs 
            if f1 in result_df.columns and f2 in result_df.columns
        ]
        if available_pairs:
            result_df = self.create_interaction_features(result_df, available_pairs)
        
        # Remove infinite values
        result_df = result_df.replace([np.inf, -np.inf], np.nan)
        
        self.logger.info(f"Created all features. Final shape: {result_df.shape}")
        return result_df
    
    def get_feature_importance(self, method: str = 'f_regression') -> Dict[str, float]:
        """Get feature importance scores"""
        return self.feature_importance.get(method, {})
    
    def get_scaler(self, column: str):
        """Get scaler for a specific column"""
        return self.scalers.get(column)

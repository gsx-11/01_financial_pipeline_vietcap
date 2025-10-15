"""
Technical indicators for Vietnamese stock market analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime, date
import talib

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """Technical indicators calculator for stock market data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def calculate_sma(self, prices: pd.Series, periods: List[int]) -> Dict[str, pd.Series]:
        """Calculate Simple Moving Averages"""
        sma_indicators = {}
        
        for period in periods:
            if len(prices) >= period:
                sma_indicators[f'sma_{period}'] = prices.rolling(window=period).mean()
            else:
                self.logger.warning(f"Not enough data for SMA {period}")
                sma_indicators[f'sma_{period}'] = pd.Series(index=prices.index, dtype=float)
        
        return sma_indicators
    
    def calculate_ema(self, prices: pd.Series, periods: List[int]) -> Dict[str, pd.Series]:
        """Calculate Exponential Moving Averages"""
        ema_indicators = {}
        
        for period in periods:
            if len(prices) >= period:
                ema_indicators[f'ema_{period}'] = prices.ewm(span=period).mean()
            else:
                self.logger.warning(f"Not enough data for EMA {period}")
                ema_indicators[f'ema_{period}'] = pd.Series(index=prices.index, dtype=float)
        
        return ema_indicators
    
    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Relative Strength Index"""
        if len(prices) < period + 1:
            self.logger.warning(f"Not enough data for RSI {period}")
            return pd.Series(index=prices.index, dtype=float)
        
        # Calculate price changes
        delta = prices.diff()
        
        # Separate gains and losses
        gains = delta.where(delta > 0, 0)
        losses = -delta.where(delta < 0, 0)
        
        # Calculate average gains and losses
        avg_gains = gains.rolling(window=period).mean()
        avg_losses = losses.rolling(window=period).mean()
        
        # Calculate RSI
        rs = avg_gains / avg_losses
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    def calculate_macd(self, prices: pd.Series, fast: int = 12, 
                      slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """Calculate MACD (Moving Average Convergence Divergence)"""
        if len(prices) < slow:
            self.logger.warning(f"Not enough data for MACD")
            return {
                'macd': pd.Series(index=prices.index, dtype=float),
                'macd_signal': pd.Series(index=prices.index, dtype=float),
                'macd_histogram': pd.Series(index=prices.index, dtype=float)
            }
        
        # Calculate EMAs
        ema_fast = prices.ewm(span=fast).mean()
        ema_slow = prices.ewm(span=slow).mean()
        
        # Calculate MACD line
        macd_line = ema_fast - ema_slow
        
        # Calculate signal line
        signal_line = macd_line.ewm(span=signal).mean()
        
        # Calculate histogram
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'macd_signal': signal_line,
            'macd_histogram': histogram
        }
    
    def calculate_bollinger_bands(self, prices: pd.Series, period: int = 20, 
                                 std_dev: float = 2) -> Dict[str, pd.Series]:
        """Calculate Bollinger Bands"""
        if len(prices) < period:
            self.logger.warning(f"Not enough data for Bollinger Bands {period}")
            return {
                'bollinger_upper': pd.Series(index=prices.index, dtype=float),
                'bollinger_middle': pd.Series(index=prices.index, dtype=float),
                'bollinger_lower': pd.Series(index=prices.index, dtype=float)
            }
        
        # Calculate middle band (SMA)
        middle_band = prices.rolling(window=period).mean()
        
        # Calculate standard deviation
        std = prices.rolling(window=period).std()
        
        # Calculate upper and lower bands
        upper_band = middle_band + (std * std_dev)
        lower_band = middle_band - (std * std_dev)
        
        return {
            'bollinger_upper': upper_band,
            'bollinger_middle': middle_band,
            'bollinger_lower': lower_band
        }
    
    def calculate_stochastic(self, high: pd.Series, low: pd.Series, 
                           close: pd.Series, k_period: int = 14, 
                           d_period: int = 3) -> Dict[str, pd.Series]:
        """Calculate Stochastic Oscillator"""
        if len(close) < k_period:
            self.logger.warning(f"Not enough data for Stochastic {k_period}")
            return {
                'stoch_k': pd.Series(index=close.index, dtype=float),
                'stoch_d': pd.Series(index=close.index, dtype=float)
            }
        
        # Calculate %K
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        stoch_k = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        
        # Calculate %D (SMA of %K)
        stoch_d = stoch_k.rolling(window=d_period).mean()
        
        return {
            'stoch_k': stoch_k,
            'stoch_d': stoch_d
        }
    
    def calculate_williams_r(self, high: pd.Series, low: pd.Series, 
                           close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Williams %R"""
        if len(close) < period:
            self.logger.warning(f"Not enough data for Williams %R {period}")
            return pd.Series(index=close.index, dtype=float)
        
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()
        
        williams_r = -100 * ((highest_high - close) / (highest_high - lowest_low))
        
        return williams_r
    
    def calculate_atr(self, high: pd.Series, low: pd.Series, 
                     close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average True Range"""
        if len(close) < period:
            self.logger.warning(f"Not enough data for ATR {period}")
            return pd.Series(index=close.index, dtype=float)
        
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate ATR
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    def calculate_adx(self, high: pd.Series, low: pd.Series, 
                     close: pd.Series, period: int = 14) -> pd.Series:
        """Calculate Average Directional Index"""
        if len(close) < period * 2:
            self.logger.warning(f"Not enough data for ADX {period}")
            return pd.Series(index=close.index, dtype=float)
        
        # Calculate True Range
        tr1 = high - low
        tr2 = abs(high - close.shift(1))
        tr3 = abs(low - close.shift(1))
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate Directional Movement
        dm_plus = high.diff()
        dm_minus = -low.diff()
        
        dm_plus = dm_plus.where((dm_plus > dm_minus) & (dm_plus > 0), 0)
        dm_minus = dm_minus.where((dm_minus > dm_plus) & (dm_minus > 0), 0)
        
        # Calculate smoothed values
        atr = true_range.rolling(window=period).mean()
        di_plus = 100 * (dm_plus.rolling(window=period).mean() / atr)
        di_minus = 100 * (dm_minus.rolling(window=period).mean() / atr)
        
        # Calculate ADX
        dx = 100 * abs(di_plus - di_minus) / (di_plus + di_minus)
        adx = dx.rolling(window=period).mean()
        
        return adx
    
    def calculate_cci(self, high: pd.Series, low: pd.Series, 
                     close: pd.Series, period: int = 20) -> pd.Series:
        """Calculate Commodity Channel Index"""
        if len(close) < period:
            self.logger.warning(f"Not enough data for CCI {period}")
            return pd.Series(index=close.index, dtype=float)
        
        # Calculate Typical Price
        typical_price = (high + low + close) / 3
        
        # Calculate SMA of Typical Price
        sma_tp = typical_price.rolling(window=period).mean()
        
        # Calculate Mean Deviation
        mean_deviation = typical_price.rolling(window=period).apply(
            lambda x: np.mean(np.abs(x - x.mean()))
        )
        
        # Calculate CCI
        cci = (typical_price - sma_tp) / (0.015 * mean_deviation)
        
        return cci
    
    def calculate_all_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate all technical indicators for a DataFrame"""
        if df.empty:
            return df
        
        # Ensure we have required columns
        required_columns = ['close']
        if not all(col in df.columns for col in required_columns):
            self.logger.error(f"Missing required columns: {required_columns}")
            return df
        
        result_df = df.copy()
        
        # Calculate moving averages
        sma_periods = [5, 10, 20, 50, 200]
        sma_indicators = self.calculate_sma(df['close'], sma_periods)
        for name, values in sma_indicators.items():
            result_df[name] = values
        
        ema_periods = [12, 26]
        ema_indicators = self.calculate_ema(df['close'], ema_periods)
        for name, values in ema_indicators.items():
            result_df[name] = values
        
        # Calculate RSI
        result_df['rsi'] = self.calculate_rsi(df['close'])
        
        # Calculate MACD
        if 'high' in df.columns and 'low' in df.columns:
            macd_indicators = self.calculate_macd(df['close'])
            for name, values in macd_indicators.items():
                result_df[name] = values
        
        # Calculate Bollinger Bands
        bollinger_indicators = self.calculate_bollinger_bands(df['close'])
        for name, values in bollinger_indicators.items():
            result_df[name] = values
        
        # Calculate additional indicators if high/low data is available
        if 'high' in df.columns and 'low' in df.columns:
            # Stochastic
            stoch_indicators = self.calculate_stochastic(df['high'], df['low'], df['close'])
            for name, values in stoch_indicators.items():
                result_df[name] = values
            
            # Williams %R
            result_df['williams_r'] = self.calculate_williams_r(df['high'], df['low'], df['close'])
            
            # ATR
            result_df['atr'] = self.calculate_atr(df['high'], df['low'], df['close'])
            
            # ADX
            result_df['adx'] = self.calculate_adx(df['high'], df['low'], df['close'])
            
            # CCI
            result_df['cci'] = self.calculate_cci(df['high'], df['low'], df['close'])
        
        # Calculate volume indicators if volume data is available
        if 'volume' in df.columns:
            # Volume SMA
            result_df['volume_sma_20'] = df['volume'].rolling(window=20).mean()
            
            # Volume Rate of Change
            result_df['volume_roc'] = df['volume'].pct_change(periods=10) * 100
        
        # Calculate price-based indicators
        result_df['price_change'] = df['close'].pct_change()
        result_df['price_change_5d'] = df['close'].pct_change(periods=5)
        result_df['price_change_20d'] = df['close'].pct_change(periods=20)
        
        # Calculate volatility
        result_df['volatility_20d'] = df['close'].rolling(window=20).std()
        
        self.logger.info(f"Calculated technical indicators for {len(result_df)} records")
        return result_df
    
    def get_trading_signals(self, df: pd.DataFrame) -> pd.DataFrame:
        """Generate trading signals based on technical indicators"""
        if df.empty:
            return df
        
        signals_df = df.copy()
        
        # Initialize signal columns
        signals_df['signal'] = 0  # 0: hold, 1: buy, -1: sell
        signals_df['signal_strength'] = 0.0
        
        # RSI signals
        if 'rsi' in df.columns:
            rsi_oversold = df['rsi'] < 30
            rsi_overbought = df['rsi'] > 70
            
            signals_df.loc[rsi_oversold, 'signal'] += 1
            signals_df.loc[rsi_overbought, 'signal'] -= 1
            
            # Signal strength based on RSI extreme values
            signals_df.loc[rsi_oversold, 'signal_strength'] += (30 - df['rsi']) / 30
            signals_df.loc[rsi_overbought, 'signal_strength'] += (df['rsi'] - 70) / 30
        
        # MACD signals
        if 'macd' in df.columns and 'macd_signal' in df.columns:
            macd_bullish = (df['macd'] > df['macd_signal']) & (df['macd'].shift(1) <= df['macd_signal'].shift(1))
            macd_bearish = (df['macd'] < df['macd_signal']) & (df['macd'].shift(1) >= df['macd_signal'].shift(1))
            
            signals_df.loc[macd_bullish, 'signal'] += 1
            signals_df.loc[macd_bearish, 'signal'] -= 1
        
        # Moving average signals
        if 'sma_20' in df.columns and 'sma_50' in df.columns:
            ma_bullish = (df['close'] > df['sma_20']) & (df['sma_20'] > df['sma_50'])
            ma_bearish = (df['close'] < df['sma_20']) & (df['sma_20'] < df['sma_50'])
            
            signals_df.loc[ma_bullish, 'signal'] += 1
            signals_df.loc[ma_bearish, 'signal'] -= 1
        
        # Bollinger Bands signals
        if 'bollinger_upper' in df.columns and 'bollinger_lower' in df.columns:
            bb_oversold = df['close'] < df['bollinger_lower']
            bb_overbought = df['close'] > df['bollinger_upper']
            
            signals_df.loc[bb_oversold, 'signal'] += 1
            signals_df.loc[bb_overbought, 'signal'] -= 1
        
        # Normalize signal strength
        signals_df['signal_strength'] = signals_df['signal_strength'].clip(-1, 1)
        
        # Create signal labels
        signals_df['signal_label'] = signals_df['signal'].map({
            1: 'Buy',
            0: 'Hold',
            -1: 'Sell'
        })
        
        self.logger.info(f"Generated trading signals for {len(signals_df)} records")
        return signals_df

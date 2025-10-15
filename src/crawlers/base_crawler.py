"""
Base crawler class for Vietnamese stock market data collection
"""

import requests
import pandas as pd
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from datetime import datetime, date
import time
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class StockData:
    """Data class for stock information"""
    symbol: str
    date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    volume: Optional[int] = None
    adjusted_close: Optional[float] = None

@dataclass
class FundamentalData:
    """Data class for fundamental data"""
    symbol: str
    date: date
    revenue: Optional[int] = None
    net_income: Optional[int] = None
    total_assets: Optional[int] = None
    total_liabilities: Optional[int] = None
    shareholders_equity: Optional[int] = None
    eps: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    roe: Optional[float] = None
    roa: Optional[float] = None
    debt_to_equity: Optional[float] = None
    current_ratio: Optional[float] = None

class BaseCrawler(ABC):
    """Base class for all stock market crawlers"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: str = ""):
        self.api_key = api_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def _make_request(self, url: str, params: Dict[str, Any] = None, 
                     headers: Dict[str, str] = None) -> requests.Response:
        """Make HTTP request with error handling and rate limiting"""
        try:
            if headers:
                self.session.headers.update(headers)
                
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            # Rate limiting
            time.sleep(0.1)
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            raise
    
    def _parse_date(self, date_str: str, format_str: str = "%Y-%m-%d") -> date:
        """Parse date string to date object"""
        try:
            return datetime.strptime(date_str, format_str).date()
        except ValueError:
            logger.warning(f"Could not parse date: {date_str}")
            return date.today()
    
    def _clean_numeric(self, value: Any) -> Optional[float]:
        """Clean and convert numeric values"""
        if value is None or value == '' or value == '-':
            return None
        try:
            # Remove commas and convert to float
            if isinstance(value, str):
                value = value.replace(',', '').replace('%', '')
            return float(value)
        except (ValueError, TypeError):
            return None
    
    @abstractmethod
    def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get list of all available stocks"""
        pass
    
    @abstractmethod
    def get_ohlcv_data(self, symbol: str, start_date: date, 
                      end_date: date) -> List[StockData]:
        """Get OHLCV data for a specific symbol and date range"""
        pass
    
    @abstractmethod
    def get_fundamental_data(self, symbol: str, 
                           start_date: date, end_date: date) -> List[FundamentalData]:
        """Get fundamental data for a specific symbol and date range"""
        pass
    
    def get_latest_price(self, symbol: str) -> Optional[StockData]:
        """Get latest price data for a symbol"""
        today = date.today()
        data = self.get_ohlcv_data(symbol, today, today)
        return data[0] if data else None
    
    def validate_data(self, data: List[StockData]) -> List[StockData]:
        """Validate and clean stock data"""
        validated_data = []
        for item in data:
            # Basic validation
            if item.symbol and item.date:
                # Ensure close price is positive
                if item.close and item.close > 0:
                    validated_data.append(item)
                else:
                    logger.warning(f"Invalid close price for {item.symbol} on {item.date}")
            else:
                logger.warning(f"Missing symbol or date: {item}")
        
        return validated_data
    
    def to_dataframe(self, data: List[StockData]) -> pd.DataFrame:
        """Convert list of StockData to DataFrame"""
        if not data:
            return pd.DataFrame()
        
        df_data = []
        for item in data:
            df_data.append({
                'symbol': item.symbol,
                'date': item.date,
                'open': item.open,
                'high': item.high,
                'low': item.low,
                'close': item.close,
                'volume': item.volume,
                'adjusted_close': item.adjusted_close
            })
        
        return pd.DataFrame(df_data)

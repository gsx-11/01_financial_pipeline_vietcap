"""
VietCap (Vietnam Capital Securities) data crawler
"""

import requests
import json
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
import logging
from .base_crawler import BaseCrawler, StockData, FundamentalData

logger = logging.getLogger(__name__)

class VietCapCrawler(BaseCrawler):
    """Crawler for VietCap data"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            api_key=api_key,
            base_url="https://api.vietcap.com.vn"
        )
        
        if api_key:
            self.session.headers.update({
                'Authorization': f'Bearer {api_key}',
                'Content-Type': 'application/json'
            })
    
    def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get list of all stocks from VietCap"""
        try:
            url = f"{self.base_url}/api/v1/stocks"
            response = self._make_request(url)
            data = response.json()
            
            stocks = []
            for item in data.get('data', []):
                stocks.append({
                    'symbol': item.get('symbol'),
                    'name': item.get('name'),
                    'exchange': item.get('exchange', 'HOSE'),
                    'sector': item.get('sector'),
                    'industry': item.get('industry'),
                    'market_cap': item.get('market_cap'),
                    'listing_date': self._parse_date(item.get('listing_date', ''))
                })
            
            logger.info(f"Retrieved {len(stocks)} stocks from VietCap")
            return stocks
            
        except Exception as e:
            logger.error(f"Failed to get stock list from VietCap: {e}")
            return []
    
    def get_ohlcv_data(self, symbol: str, start_date: date, 
                      end_date: date) -> List[StockData]:
        """Get OHLCV data from VietCap"""
        try:
            url = f"{self.base_url}/api/v1/stocks/{symbol}/ohlcv"
            params = {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d'),
                'interval': '1d'
            }
            
            response = self._make_request(url, params=params)
            data = response.json()
            
            stock_data = []
            for item in data.get('data', []):
                stock_data.append(StockData(
                    symbol=symbol,
                    date=self._parse_date(item.get('date')),
                    open=self._clean_numeric(item.get('open')),
                    high=self._clean_numeric(item.get('high')),
                    low=self._clean_numeric(item.get('low')),
                    close=self._clean_numeric(item.get('close')),
                    volume=self._clean_numeric(item.get('volume')),
                    adjusted_close=self._clean_numeric(item.get('adjusted_close'))
                ))
            
            logger.info(f"Retrieved {len(stock_data)} OHLCV records for {symbol}")
            return self.validate_data(stock_data)
            
        except Exception as e:
            logger.error(f"Failed to get OHLCV data for {symbol}: {e}")
            return []
    
    def get_fundamental_data(self, symbol: str, start_date: date, 
                           end_date: date) -> List[FundamentalData]:
        """Get fundamental data from VietCap"""
        try:
            url = f"{self.base_url}/api/v1/stocks/{symbol}/fundamentals"
            params = {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d')
            }
            
            response = self._make_request(url, params=params)
            data = response.json()
            
            fundamental_data = []
            for item in data.get('data', []):
                fundamental_data.append(FundamentalData(
                    symbol=symbol,
                    date=self._parse_date(item.get('date')),
                    revenue=self._clean_numeric(item.get('revenue')),
                    net_income=self._clean_numeric(item.get('net_income')),
                    total_assets=self._clean_numeric(item.get('total_assets')),
                    total_liabilities=self._clean_numeric(item.get('total_liabilities')),
                    shareholders_equity=self._clean_numeric(item.get('shareholders_equity')),
                    eps=self._clean_numeric(item.get('eps')),
                    pe_ratio=self._clean_numeric(item.get('pe_ratio')),
                    pb_ratio=self._clean_numeric(item.get('pb_ratio')),
                    roe=self._clean_numeric(item.get('roe')),
                    roa=self._clean_numeric(item.get('roa')),
                    debt_to_equity=self._clean_numeric(item.get('debt_to_equity')),
                    current_ratio=self._clean_numeric(item.get('current_ratio'))
                ))
            
            logger.info(f"Retrieved {len(fundamental_data)} fundamental records for {symbol}")
            return fundamental_data
            
        except Exception as e:
            logger.error(f"Failed to get fundamental data for {symbol}: {e}")
            return []
    
    def get_market_indices(self) -> List[Dict[str, Any]]:
        """Get market indices data"""
        try:
            url = f"{self.base_url}/api/v1/indices"
            response = self._make_request(url)
            data = response.json()
            
            indices = []
            for item in data.get('data', []):
                indices.append({
                    'index_name': item.get('name'),
                    'date': self._parse_date(item.get('date')),
                    'value': self._clean_numeric(item.get('value')),
                    'change': self._clean_numeric(item.get('change')),
                    'change_percent': self._clean_numeric(item.get('change_percent')),
                    'volume': self._clean_numeric(item.get('volume'))
                })
            
            logger.info(f"Retrieved {len(indices)} market indices")
            return indices
            
        except Exception as e:
            logger.error(f"Failed to get market indices: {e}")
            return []
    
    def get_real_time_quotes(self, symbols: List[str]) -> List[Dict[str, Any]]:
        """Get real-time quotes for multiple symbols"""
        try:
            url = f"{self.base_url}/api/v1/quotes"
            params = {'symbols': ','.join(symbols)}
            
            response = self._make_request(url, params=params)
            data = response.json()
            
            quotes = []
            for item in data.get('data', []):
                quotes.append({
                    'symbol': item.get('symbol'),
                    'last_price': self._clean_numeric(item.get('last_price')),
                    'change': self._clean_numeric(item.get('change')),
                    'change_percent': self._clean_numeric(item.get('change_percent')),
                    'volume': self._clean_numeric(item.get('volume')),
                    'timestamp': datetime.now()
                })
            
            logger.info(f"Retrieved real-time quotes for {len(quotes)} symbols")
            return quotes
            
        except Exception as e:
            logger.error(f"Failed to get real-time quotes: {e}")
            return []

"""
HNX (Hanoi Stock Exchange) data crawler
"""

import requests
import json
import re
from typing import Dict, List, Optional, Any
from datetime import datetime, date
import logging
from bs4 import BeautifulSoup
from .base_crawler import BaseCrawler, StockData, FundamentalData

logger = logging.getLogger(__name__)

class HNXCrawler(BaseCrawler):
    """Crawler for HNX data"""
    
    def __init__(self, api_key: Optional[str] = None):
        super().__init__(
            api_key=api_key,
            base_url="https://www.hnx.vn"
        )
        
        # HNX specific headers
        self.session.headers.update({
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'vi-VN,vi;q=0.9,en;q=0.8',
            'Referer': 'https://www.hnx.vn/'
        })
    
    def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get list of all stocks from HNX"""
        try:
            # HNX provides stock list via their web interface
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/StockIndexView.aspx"
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            stocks = []
            # Parse the stock table
            stock_table = soup.find('table', {'id': 'ctl00_ctl00_ctl00_ctl00_ContentPlaceHolder1_ContentPlaceHolder1_ContentPlaceHolder1_ContentPlaceHolder1_gvStockIndex'})
            
            if stock_table:
                rows = stock_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 4:
                        stocks.append({
                            'symbol': cells[0].get_text(strip=True),
                            'name': cells[1].get_text(strip=True),
                            'exchange': 'HNX',
                            'sector': cells[2].get_text(strip=True) if len(cells) > 2 else None,
                            'industry': cells[3].get_text(strip=True) if len(cells) > 3 else None,
                            'market_cap': self._clean_numeric(cells[4].get_text(strip=True)) if len(cells) > 4 else None
                        })
            
            logger.info(f"Retrieved {len(stocks)} stocks from HNX")
            return stocks
            
        except Exception as e:
            logger.error(f"Failed to get stock list from HNX: {e}")
            return []
    
    def get_ohlcv_data(self, symbol: str, start_date: date, 
                      end_date: date) -> List[StockData]:
        """Get OHLCV data from HNX"""
        try:
            # HNX historical data endpoint
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/StockIndexView.aspx"
            params = {
                'symbol': symbol,
                'startDate': start_date.strftime('%d/%m/%Y'),
                'endDate': end_date.strftime('%d/%m/%Y')
            }
            
            response = self._make_request(url, params=params)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            stock_data = []
            # Parse historical data table
            data_table = soup.find('table', {'class': 'table'})
            
            if data_table:
                rows = data_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 6:
                        try:
                            date_str = cells[0].get_text(strip=True)
                            parsed_date = datetime.strptime(date_str, '%d/%m/%Y').date()
                            
                            stock_data.append(StockData(
                                symbol=symbol,
                                date=parsed_date,
                                open=self._clean_numeric(cells[1].get_text(strip=True)),
                                high=self._clean_numeric(cells[2].get_text(strip=True)),
                                low=self._clean_numeric(cells[3].get_text(strip=True)),
                                close=self._clean_numeric(cells[4].get_text(strip=True)),
                                volume=self._clean_numeric(cells[5].get_text(strip=True))
                            ))
                        except ValueError as ve:
                            logger.warning(f"Could not parse date {date_str}: {ve}")
                            continue
            
            logger.info(f"Retrieved {len(stock_data)} OHLCV records for {symbol}")
            return self.validate_data(stock_data)
            
        except Exception as e:
            logger.error(f"Failed to get OHLCV data for {symbol}: {e}")
            return []
    
    def get_fundamental_data(self, symbol: str, start_date: date, 
                           end_date: date) -> List[FundamentalData]:
        """Get fundamental data from HNX"""
        try:
            # HNX fundamental data endpoint
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/FinancialStatement.aspx"
            params = {
                'symbol': symbol,
                'startDate': start_date.strftime('%d/%m/%Y'),
                'endDate': end_date.strftime('%d/%m/%Y')
            }
            
            response = self._make_request(url, params=params)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            fundamental_data = []
            # Parse financial statement table
            financial_table = soup.find('table', {'class': 'financial-table'})
            
            if financial_table:
                rows = financial_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 8:
                        try:
                            date_str = cells[0].get_text(strip=True)
                            parsed_date = datetime.strptime(date_str, '%d/%m/%Y').date()
                            
                            fundamental_data.append(FundamentalData(
                                symbol=symbol,
                                date=parsed_date,
                                revenue=self._clean_numeric(cells[1].get_text(strip=True)),
                                net_income=self._clean_numeric(cells[2].get_text(strip=True)),
                                total_assets=self._clean_numeric(cells[3].get_text(strip=True)),
                                total_liabilities=self._clean_numeric(cells[4].get_text(strip=True)),
                                shareholders_equity=self._clean_numeric(cells[5].get_text(strip=True)),
                                eps=self._clean_numeric(cells[6].get_text(strip=True)),
                                pe_ratio=self._clean_numeric(cells[7].get_text(strip=True))
                            ))
                        except ValueError as ve:
                            logger.warning(f"Could not parse date {date_str}: {ve}")
                            continue
            
            logger.info(f"Retrieved {len(fundamental_data)} fundamental records for {symbol}")
            return fundamental_data
            
        except Exception as e:
            logger.error(f"Failed to get fundamental data for {symbol}: {e}")
            return []
    
    def get_market_summary(self) -> Dict[str, Any]:
        """Get HNX market summary"""
        try:
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/StockIndexView.aspx"
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            summary = {}
            # Parse market summary section
            summary_section = soup.find('div', {'class': 'market-summary'})
            
            if summary_section:
                # Extract key metrics
                hnx_index = summary_section.find('span', {'class': 'hnx-index'})
                if hnx_index:
                    summary['hnx_index'] = self._clean_numeric(hnx_index.get_text(strip=True))
                
                change = summary_section.find('span', {'class': 'change'})
                if change:
                    summary['change'] = self._clean_numeric(change.get_text(strip=True))
                
                change_percent = summary_section.find('span', {'class': 'change-percent'})
                if change_percent:
                    summary['change_percent'] = self._clean_numeric(change_percent.get_text(strip=True))
                
                volume = summary_section.find('span', {'class': 'volume'})
                if volume:
                    summary['volume'] = self._clean_numeric(volume.get_text(strip=True))
            
            logger.info("Retrieved HNX market summary")
            return summary
            
        except Exception as e:
            logger.error(f"Failed to get HNX market summary: {e}")
            return {}
    
    def get_top_movers(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get top gainers and losers"""
        try:
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/TopMovers.aspx"
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            movers = []
            # Parse top movers table
            movers_table = soup.find('table', {'class': 'top-movers'})
            
            if movers_table:
                rows = movers_table.find_all('tr')[1:]  # Skip header
                for row in rows[:limit]:
                    cells = row.find_all('td')
                    if len(cells) >= 4:
                        movers.append({
                            'symbol': cells[0].get_text(strip=True),
                            'name': cells[1].get_text(strip=True),
                            'last_price': self._clean_numeric(cells[2].get_text(strip=True)),
                            'change_percent': self._clean_numeric(cells[3].get_text(strip=True))
                        })
            
            logger.info(f"Retrieved {len(movers)} top movers")
            return movers
            
        except Exception as e:
            logger.error(f"Failed to get top movers: {e}")
            return []
    
    def get_upcom_data(self) -> List[Dict[str, Any]]:
        """Get UPCOM (Unlisted Public Company Market) data"""
        try:
            url = f"{self.base_url}/Modules/Listed/Web/StockIndex/UPCOMView.aspx"
            response = self._make_request(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            upcom_data = []
            # Parse UPCOM table
            upcom_table = soup.find('table', {'class': 'upcom-table'})
            
            if upcom_table:
                rows = upcom_table.find_all('tr')[1:]  # Skip header
                for row in rows:
                    cells = row.find_all('td')
                    if len(cells) >= 5:
                        upcom_data.append({
                            'symbol': cells[0].get_text(strip=True),
                            'name': cells[1].get_text(strip=True),
                            'last_price': self._clean_numeric(cells[2].get_text(strip=True)),
                            'change': self._clean_numeric(cells[3].get_text(strip=True)),
                            'change_percent': self._clean_numeric(cells[4].get_text(strip=True))
                        })
            
            logger.info(f"Retrieved {len(upcom_data)} UPCOM records")
            return upcom_data
            
        except Exception as e:
            logger.error(f"Failed to get UPCOM data: {e}")
            return []

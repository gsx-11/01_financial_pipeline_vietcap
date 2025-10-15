"""
Financial Data Ingestion Module

Downloads and parses audited financial statements from multiple sources:
- VietCap API
- SSI Research
- CafeF
- Company IR websites
"""

import requests
import pandas as pd
import numpy as np
from bs4 import BeautifulSoup
from datetime import datetime, date
from typing import Dict, List, Optional, Any
import logging
import re
import json
from pymongo import MongoClient
import PyPDF2
import io

logger = logging.getLogger(__name__)


class FinancialDataIngestion:
    """Download and parse audited financial statements"""
    
    def __init__(self, mongo_uri: str, database_name: str = "vietnam_stocks_fundamentals"):
        """
        Initialize financial data ingestion
        
        Args:
            mongo_uri: MongoDB connection string
            database_name: Database name for storing financial data
        """
        self.mongo_client = MongoClient(mongo_uri)
        self.db = self.mongo_client[database_name]
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
        # Collections
        self.balance_sheet_collection = self.db['balance_sheets']
        self.income_statement_collection = self.db['income_statements']
        self.cash_flow_collection = self.db['cash_flows']
        self.financial_notes_collection = self.db['financial_notes']
        self.raw_reports_collection = self.db['raw_reports']
    
    def download_vietcap_financials(self, symbol: str, years: int = 10) -> Dict[str, Any]:
        """
        Download financial statements from VietCap
        
        Args:
            symbol: Stock symbol
            years: Number of years of historical data
            
        Returns:
            Dict containing balance sheet, income statement, and cash flow data
        """
        try:
            logger.info(f"Downloading VietCap financials for {symbol}")
            
            # VietCap API endpoints (example - adjust based on actual API)
            endpoints = {
                'balance_sheet': f'https://api.vietcap.com.vn/api/v1/financials/{symbol}/balance-sheet',
                'income_statement': f'https://api.vietcap.com.vn/api/v1/financials/{symbol}/income-statement',
                'cash_flow': f'https://api.vietcap.com.vn/api/v1/financials/{symbol}/cash-flow'
            }
            
            financial_data = {}
            
            for statement_type, url in endpoints.items():
                params = {'years': years, 'period': 'annual'}
                response = self.session.get(url, params=params, timeout=30)
                
                if response.status_code == 200:
                    data = response.json()
                    financial_data[statement_type] = data.get('data', [])
                    logger.info(f"Downloaded {len(financial_data[statement_type])} records for {statement_type}")
                else:
                    logger.warning(f"Failed to download {statement_type}: {response.status_code}")
                    financial_data[statement_type] = []
            
            # Store in MongoDB
            self._store_financial_data(symbol, financial_data, 'vietcap')
            
            return financial_data
            
        except Exception as e:
            logger.error(f"Error downloading VietCap financials for {symbol}: {e}")
            return {}
    
    def download_ssi_financials(self, symbol: str, years: int = 10) -> Dict[str, Any]:
        """
        Download financial statements from SSI Research
        
        Args:
            symbol: Stock symbol
            years: Number of years of historical data
            
        Returns:
            Dict containing financial data
        """
        try:
            logger.info(f"Downloading SSI financials for {symbol}")
            
            # SSI web scraping (example structure)
            url = f"https://iboard.ssi.com.vn/dchart/api/1.1/Stock/{symbol}/FinancialStatement"
            
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                
                financial_data = {
                    'balance_sheet': data.get('balanceSheet', []),
                    'income_statement': data.get('incomeStatement', []),
                    'cash_flow': data.get('cashFlow', [])
                }
                
                # Store in MongoDB
                self._store_financial_data(symbol, financial_data, 'ssi')
                
                return financial_data
            else:
                logger.warning(f"Failed to download SSI data: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error downloading SSI financials for {symbol}: {e}")
            return {}
    
    def scrape_cafef_financials(self, symbol: str) -> Dict[str, Any]:
        """
        Scrape financial statements from CafeF
        
        Args:
            symbol: Stock symbol
            
        Returns:
            Dict containing financial data
        """
        try:
            logger.info(f"Scraping CafeF financials for {symbol}")
            
            # CafeF URLs
            urls = {
                'balance_sheet': f'https://s.cafef.vn/bao-cao-tai-chinh/{symbol}/BSheet/2023/4/0/0/ket-qua-hoat-dong-kinh-doanh-cong-ty-co-phan.chn',
                'income_statement': f'https://s.cafef.vn/bao-cao-tai-chinh/{symbol}/IncSta/2023/4/0/0/ket-qua-hoat-dong-kinh-doanh-cong-ty-co-phan.chn',
                'cash_flow': f'https://s.cafef.vn/bao-cao-tai-chinh/{symbol}/CashFlow/2023/4/0/0/luu-chuyen-tien-te.chn'
            }
            
            financial_data = {}
            
            for statement_type, url in urls.items():
                response = self.session.get(url, timeout=30)
                
                if response.status_code == 200:
                    soup = BeautifulSoup(response.content, 'html.parser')
                    
                    # Parse table data
                    table = soup.find('table', {'id': 'tableContent'})
                    if table:
                        df = self._parse_cafef_table(table)
                        financial_data[statement_type] = df.to_dict('records')
                    else:
                        financial_data[statement_type] = []
                else:
                    financial_data[statement_type] = []
            
            # Store in MongoDB
            self._store_financial_data(symbol, financial_data, 'cafef')
            
            return financial_data
            
        except Exception as e:
            logger.error(f"Error scraping CafeF financials for {symbol}: {e}")
            return {}
    
    def download_annual_report_pdf(self, symbol: str, year: int, url: str) -> Dict[str, Any]:
        """
        Download and parse annual report PDF
        
        Args:
            symbol: Stock symbol
            year: Report year
            url: PDF URL
            
        Returns:
            Dict containing extracted text and metadata
        """
        try:
            logger.info(f"Downloading annual report PDF for {symbol} ({year})")
            
            response = self.session.get(url, timeout=60)
            
            if response.status_code == 200:
                # Parse PDF
                pdf_file = io.BytesIO(response.content)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                
                # Extract text from all pages
                text_content = []
                for page in pdf_reader.pages:
                    text_content.append(page.extract_text())
                
                full_text = '\n'.join(text_content)
                
                # Store raw PDF data
                report_data = {
                    'symbol': symbol,
                    'year': year,
                    'source': 'pdf',
                    'url': url,
                    'text_content': full_text,
                    'page_count': len(pdf_reader.pages),
                    'downloaded_at': datetime.now()
                }
                
                self.raw_reports_collection.insert_one(report_data)
                
                # Extract financial data from text
                extracted_data = self._extract_financials_from_text(full_text)
                
                return extracted_data
            else:
                logger.warning(f"Failed to download PDF: {response.status_code}")
                return {}
                
        except Exception as e:
            logger.error(f"Error downloading annual report PDF: {e}")
            return {}
    
    def get_historical_financials(self, symbol: str, start_year: int = 2013, 
                                 end_year: int = 2024) -> pd.DataFrame:
        """
        Get comprehensive historical financial data for a symbol
        
        Args:
            symbol: Stock symbol
            start_year: Start year
            end_year: End year
            
        Returns:
            DataFrame with historical financial metrics
        """
        try:
            # Try multiple sources and combine
            vietcap_data = self.download_vietcap_financials(symbol, end_year - start_year)
            ssi_data = self.download_ssi_financials(symbol, end_year - start_year)
            cafef_data = self.scrape_cafef_financials(symbol)
            
            # Combine and normalize data
            combined_data = self._combine_financial_sources(
                symbol, 
                vietcap_data, 
                ssi_data, 
                cafef_data,
                start_year,
                end_year
            )
            
            return combined_data
            
        except Exception as e:
            logger.error(f"Error getting historical financials for {symbol}: {e}")
            return pd.DataFrame()
    
    def _parse_cafef_table(self, table) -> pd.DataFrame:
        """Parse CafeF HTML table into DataFrame"""
        try:
            rows = []
            
            # Find all rows
            for tr in table.find_all('tr'):
                cells = tr.find_all(['td', 'th'])
                row_data = [cell.get_text(strip=True) for cell in cells]
                if row_data:
                    rows.append(row_data)
            
            if not rows:
                return pd.DataFrame()
            
            # First row is headers
            headers = rows[0]
            data_rows = rows[1:]
            
            df = pd.DataFrame(data_rows, columns=headers)
            
            # Clean numeric values
            for col in df.columns[1:]:  # Skip first column (usually item names)
                df[col] = df[col].apply(self._clean_numeric_value)
            
            return df
            
        except Exception as e:
            logger.error(f"Error parsing CafeF table: {e}")
            return pd.DataFrame()
    
    def _clean_numeric_value(self, value: Any) -> Optional[float]:
        """Clean and convert numeric values"""
        if value is None or value == '' or value == '-':
            return None
        
        try:
            # Remove commas, spaces, and convert
            if isinstance(value, str):
                value = value.replace(',', '').replace(' ', '').replace('₫', '')
                value = value.replace('VND', '').replace('%', '')
            
            return float(value)
        except:
            return None
    
    def _store_financial_data(self, symbol: str, financial_data: Dict[str, Any], 
                             source: str):
        """Store financial data in MongoDB"""
        try:
            timestamp = datetime.now()
            
            # Store balance sheet
            if 'balance_sheet' in financial_data and financial_data['balance_sheet']:
                for record in financial_data['balance_sheet']:
                    record['symbol'] = symbol
                    record['source'] = source
                    record['updated_at'] = timestamp
                    
                    self.balance_sheet_collection.update_one(
                        {
                            'symbol': symbol,
                            'year': record.get('year'),
                            'quarter': record.get('quarter', 4)
                        },
                        {'$set': record},
                        upsert=True
                    )
            
            # Store income statement
            if 'income_statement' in financial_data and financial_data['income_statement']:
                for record in financial_data['income_statement']:
                    record['symbol'] = symbol
                    record['source'] = source
                    record['updated_at'] = timestamp
                    
                    self.income_statement_collection.update_one(
                        {
                            'symbol': symbol,
                            'year': record.get('year'),
                            'quarter': record.get('quarter', 4)
                        },
                        {'$set': record},
                        upsert=True
                    )
            
            # Store cash flow
            if 'cash_flow' in financial_data and financial_data['cash_flow']:
                for record in financial_data['cash_flow']:
                    record['symbol'] = symbol
                    record['source'] = source
                    record['updated_at'] = timestamp
                    
                    self.cash_flow_collection.update_one(
                        {
                            'symbol': symbol,
                            'year': record.get('year'),
                            'quarter': record.get('quarter', 4)
                        },
                        {'$set': record},
                        upsert=True
                    )
            
            logger.info(f"Stored financial data for {symbol} from {source}")
            
        except Exception as e:
            logger.error(f"Error storing financial data: {e}")
    
    def _combine_financial_sources(self, symbol: str, vietcap_data: Dict, 
                                   ssi_data: Dict, cafef_data: Dict,
                                   start_year: int, end_year: int) -> pd.DataFrame:
        """Combine data from multiple sources into unified DataFrame"""
        try:
            # Query MongoDB for stored data
            balance_sheets = list(self.balance_sheet_collection.find({
                'symbol': symbol,
                'year': {'$gte': start_year, '$lte': end_year}
            }))
            
            income_statements = list(self.income_statement_collection.find({
                'symbol': symbol,
                'year': {'$gte': start_year, '$lte': end_year}
            }))
            
            cash_flows = list(self.cash_flow_collection.find({
                'symbol': symbol,
                'year': {'$gte': start_year, '$lte': end_year}
            }))
            
            # Convert to DataFrames
            bs_df = pd.DataFrame(balance_sheets) if balance_sheets else pd.DataFrame()
            is_df = pd.DataFrame(income_statements) if income_statements else pd.DataFrame()
            cf_df = pd.DataFrame(cash_flows) if cash_flows else pd.DataFrame()
            
            # Merge all statements on year
            if not bs_df.empty and not is_df.empty:
                merged_df = pd.merge(
                    bs_df, 
                    is_df, 
                    on=['symbol', 'year'], 
                    how='outer',
                    suffixes=('_bs', '_is')
                )
                
                if not cf_df.empty:
                    merged_df = pd.merge(
                        merged_df,
                        cf_df,
                        on=['symbol', 'year'],
                        how='outer'
                    )
                
                return merged_df.sort_values('year')
            
            return pd.DataFrame()
            
        except Exception as e:
            logger.error(f"Error combining financial sources: {e}")
            return pd.DataFrame()
    
    def _extract_financials_from_text(self, text: str) -> Dict[str, Any]:
        """Extract financial data from PDF text using pattern matching"""
        try:
            extracted = {}
            
            # Common patterns for Vietnamese financial statements
            patterns = {
                'revenue': r'Doanh\s+thu.*?(\d+[\d,\.]*)',
                'net_income': r'Lợi\s+nhuận\s+sau\s+thuế.*?(\d+[\d,\.]*)',
                'total_assets': r'Tổng\s+tài\s+sản.*?(\d+[\d,\.]*)',
                'equity': r'Vốn\s+chủ\s+sở\s+hữu.*?(\d+[\d,\.]*)',
                'debt': r'Nợ\s+phải\s+trả.*?(\d+[\d,\.]*)'
            }
            
            for key, pattern in patterns.items():
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    value_str = match.group(1).replace(',', '').replace('.', '')
                    extracted[key] = float(value_str)
            
            return extracted
            
        except Exception as e:
            logger.error(f"Error extracting financials from text: {e}")
            return {}


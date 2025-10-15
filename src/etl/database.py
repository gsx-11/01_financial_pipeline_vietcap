"""
Database management for Vietnamese stock market data
"""

import pandas as pd
import psycopg2
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from typing import List, Dict, Any, Optional
import logging
from contextlib import contextmanager
import os
from datetime import datetime

logger = logging.getLogger(__name__)

class DatabaseManager:
    """Database manager for PostgreSQL operations"""
    
    def __init__(self, database_url: str):
        self.database_url = database_url
        self.engine = create_engine(database_url, pool_pre_ping=True)
        self.Session = sessionmaker(bind=self.engine)
    
    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            session.close()
    
    def test_connection(self) -> bool:
        """Test database connection"""
        try:
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Database connection successful")
            return True
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            return False
    
    def insert_stock_symbols(self, symbols: List[Dict[str, Any]]) -> int:
        """Insert stock symbols into database"""
        try:
            df = pd.DataFrame(symbols)
            df['created_at'] = datetime.now()
            df['updated_at'] = datetime.now()
            
            # Use pandas to_sql with conflict resolution
            df.to_sql(
                'stock_symbols', 
                self.engine, 
                if_exists='append', 
                index=False,
                method='multi'
            )
            
            logger.info(f"Inserted {len(symbols)} stock symbols")
            return len(symbols)
            
        except Exception as e:
            logger.error(f"Failed to insert stock symbols: {e}")
            return 0
    
    def insert_ohlcv_data(self, ohlcv_data: List[Dict[str, Any]]) -> int:
        """Insert OHLCV data into database"""
        try:
            df = pd.DataFrame(ohlcv_data)
            df['created_at'] = datetime.now()
            
            # Use pandas to_sql with conflict resolution
            df.to_sql(
                'ohlcv_data', 
                self.engine, 
                if_exists='append', 
                index=False,
                method='multi'
            )
            
            logger.info(f"Inserted {len(ohlcv_data)} OHLCV records")
            return len(ohlcv_data)
            
        except Exception as e:
            logger.error(f"Failed to insert OHLCV data: {e}")
            return 0
    
    def insert_fundamental_data(self, fundamental_data: List[Dict[str, Any]]) -> int:
        """Insert fundamental data into database"""
        try:
            df = pd.DataFrame(fundamental_data)
            df['created_at'] = datetime.now()
            
            # Use pandas to_sql with conflict resolution
            df.to_sql(
                'fundamental_data', 
                self.engine, 
                if_exists='append', 
                index=False,
                method='multi'
            )
            
            logger.info(f"Inserted {len(fundamental_data)} fundamental records")
            return len(fundamental_data)
            
        except Exception as e:
            logger.error(f"Failed to insert fundamental data: {e}")
            return 0
    
    def insert_technical_indicators(self, indicators: List[Dict[str, Any]]) -> int:
        """Insert technical indicators into database"""
        try:
            df = pd.DataFrame(indicators)
            df['created_at'] = datetime.now()
            
            # Use pandas to_sql with conflict resolution
            df.to_sql(
                'technical_indicators', 
                self.engine, 
                if_exists='append', 
                index=False,
                method='multi'
            )
            
            logger.info(f"Inserted {len(indicators)} technical indicator records")
            return len(indicators)
            
        except Exception as e:
            logger.error(f"Failed to insert technical indicators: {e}")
            return 0
    
    def insert_forecasts(self, forecasts: List[Dict[str, Any]]) -> int:
        """Insert forecast data into database"""
        try:
            df = pd.DataFrame(forecasts)
            df['created_at'] = datetime.now()
            
            # Use pandas to_sql with conflict resolution
            df.to_sql(
                'forecasts', 
                self.engine, 
                if_exists='append', 
                index=False,
                method='multi'
            )
            
            logger.info(f"Inserted {len(forecasts)} forecast records")
            return len(forecasts)
            
        except Exception as e:
            logger.error(f"Failed to insert forecasts: {e}")
            return 0
    
    def get_latest_date(self, table: str, symbol: str = None) -> Optional[datetime]:
        """Get the latest date for a table/symbol"""
        try:
            query = f"SELECT MAX(date) as latest_date FROM {table}"
            params = {}
            
            if symbol:
                query += " WHERE symbol = :symbol"
                params['symbol'] = symbol
            
            with self.engine.connect() as conn:
                result = conn.execute(text(query), params)
                row = result.fetchone()
                return row[0] if row and row[0] else None
                
        except Exception as e:
            logger.error(f"Failed to get latest date: {e}")
            return None
    
    def get_stock_list(self) -> List[Dict[str, Any]]:
        """Get list of all stocks from database"""
        try:
            query = """
                SELECT symbol, name, exchange, sector, industry, market_cap, listing_date
                FROM stock_symbols
                ORDER BY symbol
            """
            
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                return [dict(row._mapping) for row in result]
                
        except Exception as e:
            logger.error(f"Failed to get stock list: {e}")
            return []
    
    def get_ohlcv_data(self, symbol: str, start_date: datetime, 
                      end_date: datetime) -> pd.DataFrame:
        """Get OHLCV data for a symbol and date range"""
        try:
            query = """
                SELECT * FROM ohlcv_data
                WHERE symbol = :symbol
                AND date BETWEEN :start_date AND :end_date
                ORDER BY date
            """
            
            with self.engine.connect() as conn:
                df = pd.read_sql(
                    text(query), 
                    conn, 
                    params={'symbol': symbol, 'start_date': start_date, 'end_date': end_date}
                )
                return df
                
        except Exception as e:
            logger.error(f"Failed to get OHLCV data: {e}")
            return pd.DataFrame()
    
    def get_fundamental_data(self, symbol: str, start_date: datetime, 
                           end_date: datetime) -> pd.DataFrame:
        """Get fundamental data for a symbol and date range"""
        try:
            query = """
                SELECT * FROM fundamental_data
                WHERE symbol = :symbol
                AND date BETWEEN :start_date AND :end_date
                ORDER BY date
            """
            
            with self.engine.connect() as conn:
                df = pd.read_sql(
                    text(query), 
                    conn, 
                    params={'symbol': symbol, 'start_date': start_date, 'end_date': end_date}
                )
                return df
                
        except Exception as e:
            logger.error(f"Failed to get fundamental data: {e}")
            return pd.DataFrame()
    
    def get_technical_indicators(self, symbol: str, start_date: datetime, 
                               end_date: datetime) -> pd.DataFrame:
        """Get technical indicators for a symbol and date range"""
        try:
            query = """
                SELECT * FROM technical_indicators
                WHERE symbol = :symbol
                AND date BETWEEN :start_date AND :end_date
                ORDER BY date
            """
            
            with self.engine.connect() as conn:
                df = pd.read_sql(
                    text(query), 
                    conn, 
                    params={'symbol': symbol, 'start_date': start_date, 'end_date': end_date}
                )
                return df
                
        except Exception as e:
            logger.error(f"Failed to get technical indicators: {e}")
            return pd.DataFrame()
    
    def execute_query(self, query: str, params: Dict[str, Any] = None) -> pd.DataFrame:
        """Execute a custom query and return results as DataFrame"""
        try:
            with self.engine.connect() as conn:
                df = pd.read_sql(text(query), conn, params=params or {})
                return df
                
        except Exception as e:
            logger.error(f"Failed to execute query: {e}")
            return pd.DataFrame()
    
    def log_data_quality(self, table_name: str, check_type: str, 
                        status: str, message: str, record_count: int = 0):
        """Log data quality check results"""
        try:
            log_data = {
                'table_name': table_name,
                'check_type': check_type,
                'status': status,
                'message': message,
                'record_count': record_count,
                'created_at': datetime.now()
            }
            
            df = pd.DataFrame([log_data])
            df.to_sql('data_quality_logs', self.engine, if_exists='append', index=False)
            
        except Exception as e:
            logger.error(f"Failed to log data quality: {e}")
    
    def cleanup_old_data(self, table: str, days_to_keep: int = 365):
        """Clean up old data from a table"""
        try:
            query = f"""
                DELETE FROM {table}
                WHERE created_at < NOW() - INTERVAL '{days_to_keep} days'
            """
            
            with self.engine.connect() as conn:
                result = conn.execute(text(query))
                conn.commit()
                deleted_count = result.rowcount
                
            logger.info(f"Cleaned up {deleted_count} old records from {table}")
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to cleanup old data: {e}")
            return 0

"""
Airflow DAG for Vietnamese Stock Market Data ETL Pipeline
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.operators.dummy import DummyOperator
from airflow.models import Variable
from airflow.utils.dates import days_ago
import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../..'))

from src.crawlers import VietCapCrawler, HOSECrawler, HNXCrawler
from src.etl import DatabaseManager, DataProcessor, DataQualityChecker

# Default arguments
default_args = {
    'owner': 'vietnam-stock-team',
    'depends_on_past': False,
    'start_date': days_ago(1),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'catchup': False
}

# DAG definition
dag = DAG(
    'vietnam_stock_etl',
    default_args=default_args,
    description='ETL pipeline for Vietnamese stock market data',
    schedule_interval='0 6 * * 1-5',  # Run at 6 AM on weekdays
    max_active_runs=1,
    tags=['vietnam', 'stocks', 'etl']
)

# Configuration
DATABASE_URL = Variable.get("DATABASE_URL", default_var="postgresql://postgres:postgres@localhost:5432/vietnam_stocks")
VIETCAP_API_KEY = Variable.get("VIETCAP_API_KEY", default_var="")
HOSE_API_KEY = Variable.get("HOSE_API_KEY", default_var="")
HNX_API_KEY = Variable.get("HNX_API_KEY", default_var="")

def extract_vietcap_data(**context):
    """Extract data from VietCap"""
    crawler = VietCapCrawler(api_key=VIETCAP_API_KEY)
    
    # Get stock list
    stocks = crawler.get_stock_list()
    
    # Get OHLCV data for last 30 days
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30)
    
    all_ohlcv_data = []
    all_fundamental_data = []
    
    for stock in stocks[:10]:  # Limit to first 10 stocks for demo
        symbol = stock['symbol']
        
        # Get OHLCV data
        ohlcv_data = crawler.get_ohlcv_data(symbol, start_date, end_date)
        all_ohlcv_data.extend(ohlcv_data)
        
        # Get fundamental data (quarterly)
        fundamental_data = crawler.get_fundamental_data(symbol, start_date, end_date)
        all_fundamental_data.extend(fundamental_data)
    
    # Store in XCom for next task
    context['task_instance'].xcom_push(key='vietcap_stocks', value=stocks)
    context['task_instance'].xcom_push(key='vietcap_ohlcv', value=all_ohlcv_data)
    context['task_instance'].xcom_push(key='vietcap_fundamental', value=all_fundamental_data)
    
    return f"Extracted {len(stocks)} stocks, {len(all_ohlcv_data)} OHLCV records, {len(all_fundamental_data)} fundamental records"

def extract_hose_data(**context):
    """Extract data from HOSE"""
    crawler = HOSECrawler(api_key=HOSE_API_KEY)
    
    # Get stock list
    stocks = crawler.get_stock_list()
    
    # Get OHLCV data for last 30 days
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30)
    
    all_ohlcv_data = []
    all_fundamental_data = []
    
    for stock in stocks[:10]:  # Limit to first 10 stocks for demo
        symbol = stock['symbol']
        
        # Get OHLCV data
        ohlcv_data = crawler.get_ohlcv_data(symbol, start_date, end_date)
        all_ohlcv_data.extend(ohlcv_data)
        
        # Get fundamental data
        fundamental_data = crawler.get_fundamental_data(symbol, start_date, end_date)
        all_fundamental_data.extend(fundamental_data)
    
    # Store in XCom for next task
    context['task_instance'].xcom_push(key='hose_stocks', value=stocks)
    context['task_instance'].xcom_push(key='hose_ohlcv', value=all_ohlcv_data)
    context['task_instance'].xcom_push(key='hose_fundamental', value=all_fundamental_data)
    
    return f"Extracted {len(stocks)} stocks, {len(all_ohlcv_data)} OHLCV records, {len(all_fundamental_data)} fundamental records"

def extract_hnx_data(**context):
    """Extract data from HNX"""
    crawler = HNXCrawler(api_key=HNX_API_KEY)
    
    # Get stock list
    stocks = crawler.get_stock_list()
    
    # Get OHLCV data for last 30 days
    end_date = datetime.now().date()
    start_date = end_date - timedelta(days=30)
    
    all_ohlcv_data = []
    all_fundamental_data = []
    
    for stock in stocks[:10]:  # Limit to first 10 stocks for demo
        symbol = stock['symbol']
        
        # Get OHLCV data
        ohlcv_data = crawler.get_ohlcv_data(symbol, start_date, end_date)
        all_ohlcv_data.extend(ohlcv_data)
        
        # Get fundamental data
        fundamental_data = crawler.get_fundamental_data(symbol, start_date, end_date)
        all_fundamental_data.extend(fundamental_data)
    
    # Store in XCom for next task
    context['task_instance'].xcom_push(key='hnx_stocks', value=stocks)
    context['task_instance'].xcom_push(key='hnx_ohlcv', value=all_ohlcv_data)
    context['task_instance'].xcom_push(key='hnx_fundamental', value=all_fundamental_data)
    
    return f"Extracted {len(stocks)} stocks, {len(all_ohlcv_data)} OHLCV records, {len(all_fundamental_data)} fundamental records"

def transform_data(**context):
    """Transform and normalize data"""
    processor = DataProcessor()
    
    # Get data from all sources
    vietcap_ohlcv = context['task_instance'].xcom_pull(key='vietcap_ohlcv')
    hose_ohlcv = context['task_instance'].xcom_pull(key='hose_ohlcv')
    hnx_ohlcv = context['task_instance'].xcom_pull(key='hnx_ohlcv')
    
    vietcap_fundamental = context['task_instance'].xcom_pull(key='vietcap_fundamental')
    hose_fundamental = context['task_instance'].xcom_pull(key='hose_fundamental')
    hnx_fundamental = context['task_instance'].xcom_pull(key='hnx_fundamental')
    
    # Combine all OHLCV data
    all_ohlcv_data = vietcap_ohlcv + hose_ohlcv + hnx_ohlcv
    
    # Combine all fundamental data
    all_fundamental_data = vietcap_fundamental + hose_fundamental + hnx_fundamental
    
    # Normalize data
    normalized_ohlcv = processor.normalize_ohlcv_data(all_ohlcv_data)
    normalized_fundamental = processor.normalize_fundamental_data(all_fundamental_data)
    
    # Deduplicate data
    deduplicated_ohlcv = processor.deduplicate_data(normalized_ohlcv, ['symbol', 'date'])
    deduplicated_fundamental = processor.deduplicate_data(normalized_fundamental, ['symbol', 'date'])
    
    # Validate data quality
    ohlcv_quality = processor.validate_data_quality(deduplicated_ohlcv, 'ohlcv')
    fundamental_quality = processor.validate_data_quality(deduplicated_fundamental, 'fundamental')
    
    # Store transformed data in XCom
    context['task_instance'].xcom_push(key='transformed_ohlcv', value=deduplicated_ohlcv)
    context['task_instance'].xcom_push(key='transformed_fundamental', value=deduplicated_fundamental)
    context['task_instance'].xcom_push(key='ohlcv_quality', value=ohlcv_quality)
    context['task_instance'].xcom_push(key='fundamental_quality', value=fundamental_quality)
    
    return f"Transformed {len(deduplicated_ohlcv)} OHLCV records, {len(deduplicated_fundamental)} fundamental records"

def load_data(**context):
    """Load data into database"""
    db_manager = DatabaseManager(DATABASE_URL)
    
    # Test database connection
    if not db_manager.test_connection():
        raise Exception("Database connection failed")
    
    # Get transformed data
    transformed_ohlcv = context['task_instance'].xcom_pull(key='transformed_ohlcv')
    transformed_fundamental = context['task_instance'].xcom_pull(key='transformed_fundamental')
    
    # Load data into database
    ohlcv_count = db_manager.insert_ohlcv_data(transformed_ohlcv)
    fundamental_count = db_manager.insert_fundamental_data(transformed_fundamental)
    
    # Log data quality results
    ohlcv_quality = context['task_instance'].xcom_pull(key='ohlcv_quality')
    fundamental_quality = context['task_instance'].xcom_pull(key='fundamental_quality')
    
    db_manager.log_data_quality(
        'ohlcv_data', 'completeness', 'success',
        f"Loaded {ohlcv_count} records with quality score {ohlcv_quality['quality_score']:.2f}%",
        ohlcv_count
    )
    
    db_manager.log_data_quality(
        'fundamental_data', 'completeness', 'success',
        f"Loaded {fundamental_count} records with quality score {fundamental_quality['quality_score']:.2f}%",
        fundamental_count
    )
    
    return f"Loaded {ohlcv_count} OHLCV records and {fundamental_count} fundamental records"

def data_quality_check(**context):
    """Perform data quality checks"""
    db_manager = DatabaseManager(DATABASE_URL)
    quality_checker = DataQualityChecker(db_manager)
    
    # Run quality checks
    ohlcv_issues = quality_checker.check_ohlcv_completeness()
    fundamental_issues = quality_checker.check_fundamental_completeness()
    
    # Log results
    if ohlcv_issues:
        db_manager.log_data_quality(
            'ohlcv_data', 'completeness', 'warning',
            f"Found {len(ohlcv_issues)} completeness issues", len(ohlcv_issues)
        )
    
    if fundamental_issues:
        db_manager.log_data_quality(
            'fundamental_data', 'completeness', 'warning',
            f"Found {len(fundamental_issues)} completeness issues", len(fundamental_issues)
        )
    
    return f"Quality check completed: {len(ohlcv_issues)} OHLCV issues, {len(fundamental_issues)} fundamental issues"

# Task definitions
start_task = DummyOperator(
    task_id='start',
    dag=dag
)

extract_vietcap_task = PythonOperator(
    task_id='extract_vietcap_data',
    python_callable=extract_vietcap_data,
    dag=dag
)

extract_hose_task = PythonOperator(
    task_id='extract_hose_data',
    python_callable=extract_hose_data,
    dag=dag
)

extract_hnx_task = PythonOperator(
    task_id='extract_hnx_data',
    python_callable=extract_hnx_data,
    dag=dag
)

transform_task = PythonOperator(
    task_id='transform_data',
    python_callable=transform_data,
    dag=dag
)

load_task = PythonOperator(
    task_id='load_data',
    python_callable=load_data,
    dag=dag
)

quality_check_task = PythonOperator(
    task_id='data_quality_check',
    python_callable=data_quality_check,
    dag=dag
)

end_task = DummyOperator(
    task_id='end',
    dag=dag
)

# Task dependencies
start_task >> [extract_vietcap_task, extract_hose_task, extract_hnx_task]
[extract_vietcap_task, extract_hose_task, extract_hnx_task] >> transform_task
transform_task >> load_task
load_task >> quality_check_task
quality_check_task >> end_task

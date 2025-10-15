# Vietnamese Stock Market Data Pipeline - Deployment Guide

## Overview

This guide provides step-by-step instructions for deploying the Vietnamese Stock Market Data Pipeline and Analytics Dashboard.

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Data Sources  │    │   ETL Pipeline  │    │   Dashboard     │
│                 │    │                 │    │                 │
│ • VietCap API   │───▶│ • Airflow/Prefect│───▶│ • Streamlit     │
│ • HOSE Web      │    │ • Data Processing│    │ • Plotly Charts │
│ • HNX Web       │    │ • Feature Eng.  │    │ • Forecasting   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Data Storage  │
                       │                 │
                       │ • PostgreSQL    │
                       │ • MongoDB       │
                       │ • S3 (AWS)      │
                       └─────────────────┘
```

## Prerequisites

### System Requirements
- Python 3.9+
- Docker & Docker Compose
- PostgreSQL 15+
- Node.js 16+ (for AWS deployment)
- AWS CLI (for cloud deployment)

### API Keys Required
- VietCap API Key
- HOSE API Key (if available)
- HNX API Key (if available)
- AWS Access Keys (for cloud deployment)

## Local Development Setup

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd vietnamese-stock-pipeline

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Setup

```bash
# Start PostgreSQL with Docker
docker-compose up -d postgres

# Wait for database to be ready
sleep 10

# Setup database schema and sample data
python scripts/setup_database.py --verify
```

### 3. Configuration

```bash
# Copy environment template
cp config/database.env.example config/database.env

# Edit configuration
nano config/database.env
```

Update the following variables:
```env
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/vietnam_stocks
VIETCAP_API_KEY=your_vietcap_api_key_here
HOSE_API_KEY=your_hose_api_key_here
HNX_API_KEY=your_hnx_api_key_here
```

### 4. Run ETL Pipeline

```bash
# Run with sample data (for testing)
python scripts/run_etl.py --sample

# Run with real data
python scripts/run_etl.py --start-date 2024-01-01 --end-date 2024-01-31
```

### 5. Start Dashboard

```bash
# Start Streamlit dashboard
streamlit run dashboard/app.py
```

Access the dashboard at: http://localhost:8501

## Production Deployment

### Option 1: Docker Compose (Recommended for VPS)

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

Services will be available at:
- Dashboard: http://localhost:8501
- Airflow: http://localhost:8080
- PostgreSQL: localhost:5432

### Option 2: AWS Cloud Deployment

#### Prerequisites
```bash
# Install Serverless Framework
npm install -g serverless

# Install plugins
npm install serverless-python-requirements serverless-offline

# Configure AWS CLI
aws configure
```

#### Deploy API Gateway + Lambda

```bash
cd infrastructure/aws

# Deploy the API
serverless deploy

# Test locally
serverless offline
```

#### Deploy with Custom Domain

```bash
# Add custom domain
serverless create_domain

# Deploy with domain
serverless deploy
```

### Option 3: Kubernetes Deployment

```bash
# Create namespace
kubectl create namespace vietnam-stock

# Apply configurations
kubectl apply -f infrastructure/kubernetes/ -n vietnam-stock

# Check deployment status
kubectl get pods -n vietnam-stock
```

## Monitoring and Maintenance

### Health Checks

```bash
# Check database connection
python -c "from src.etl import DatabaseManager; print(DatabaseManager('your_db_url').test_connection())"

# Check API health
curl http://localhost:3000/health

# Check dashboard
curl http://localhost:8501
```

### Data Quality Monitoring

```bash
# Run data quality checks
python -c "
from src.etl import DatabaseManager, DataQualityChecker
db = DatabaseManager('your_db_url')
checker = DataQualityChecker(db)
results = checker.run_all_quality_checks()
print(results)
"
```

### Log Monitoring

```bash
# View application logs
docker-compose logs -f streamlit
docker-compose logs -f airflow-webserver
docker-compose logs -f airflow-scheduler

# View system logs
journalctl -u your-service-name -f
```

## Performance Optimization

### Database Optimization

```sql
-- Create additional indexes
CREATE INDEX idx_ohlcv_symbol_date_close ON ohlcv_data(symbol, date DESC, close);
CREATE INDEX idx_fundamental_symbol_date_revenue ON fundamental_data(symbol, date DESC, revenue);

-- Analyze tables
ANALYZE ohlcv_data;
ANALYZE fundamental_data;
ANALYZE technical_indicators;
```

### Caching Strategy

```python
# Redis caching for frequently accessed data
import redis
r = redis.Redis(host='localhost', port=6379, db=0)

# Cache stock list for 1 hour
r.setex('stock_list', 3600, json.dumps(stocks))
```

### Scaling Considerations

1. **Database Scaling**
   - Use read replicas for dashboard queries
   - Implement connection pooling
   - Consider partitioning large tables

2. **API Scaling**
   - Use AWS API Gateway with Lambda
   - Implement rate limiting
   - Add CloudFront CDN

3. **ETL Scaling**
   - Use Airflow with Celery executor
   - Implement parallel processing
   - Add monitoring and alerting

## Security Considerations

### API Security

```python
# Implement API key authentication
from functools import wraps
import jwt

def require_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        token = request.headers.get('Authorization')
        if not token:
            return {'error': 'No token provided'}, 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'])
        except:
            return {'error': 'Invalid token'}, 401
        return f(*args, **kwargs)
    return decorated_function
```

### Database Security

```sql
-- Create read-only user for dashboard
CREATE USER dashboard_user WITH PASSWORD 'secure_password';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO dashboard_user;

-- Enable SSL
ALTER SYSTEM SET ssl = on;
```

### Environment Security

```bash
# Use secrets management
export DATABASE_URL=$(aws secretsmanager get-secret-value --secret-id prod/database-url --query SecretString --output text)

# Enable VPC for Lambda
# Configure security groups
# Use IAM roles with minimal permissions
```

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
   ```bash
   # Check PostgreSQL status
   docker-compose ps postgres
   
   # Check connection string
   echo $DATABASE_URL
   
   # Test connection
   psql $DATABASE_URL -c "SELECT 1;"
   ```

2. **API Rate Limiting**
   ```python
   # Implement exponential backoff
   import time
   import random
   
   def retry_with_backoff(func, max_retries=3):
       for attempt in range(max_retries):
           try:
               return func()
           except RateLimitError:
               wait_time = (2 ** attempt) + random.uniform(0, 1)
               time.sleep(wait_time)
   ```

3. **Memory Issues**
   ```bash
   # Increase Lambda memory
   # In serverless.yml:
   memorySize: 2048
   
   # Optimize pandas operations
   # Use chunking for large datasets
   ```

### Performance Issues

1. **Slow Dashboard Loading**
   - Implement data caching
   - Use database views for complex queries
   - Add pagination for large datasets

2. **ETL Pipeline Timeout**
   - Increase Airflow task timeout
   - Implement parallel processing
   - Use smaller batch sizes

## Backup and Recovery

### Database Backup

```bash
# Create backup
pg_dump $DATABASE_URL > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore backup
psql $DATABASE_URL < backup_20240101_120000.sql
```

### S3 Backup

```bash
# Backup to S3
aws s3 sync ./data s3://your-backup-bucket/vietnam-stock-data/

# Restore from S3
aws s3 sync s3://your-backup-bucket/vietnam-stock-data/ ./data
```

## Cost Optimization

### AWS Cost Optimization

1. **Lambda Optimization**
   - Use appropriate memory allocation
   - Implement connection pooling
   - Use provisioned concurrency for consistent workloads

2. **S3 Cost Optimization**
   - Use S3 Intelligent Tiering
   - Implement lifecycle policies
   - Compress data before storage

3. **Database Cost Optimization**
   - Use RDS Reserved Instances
   - Implement auto-scaling
   - Use Aurora Serverless for variable workloads

## Support and Maintenance

### Regular Maintenance Tasks

1. **Daily**
   - Monitor ETL pipeline execution
   - Check data quality metrics
   - Review error logs

2. **Weekly**
   - Update stock symbols list
   - Review performance metrics
   - Clean up old logs

3. **Monthly**
   - Update dependencies
   - Review security patches
   - Optimize database performance

### Monitoring Setup

```yaml
# Prometheus monitoring
- job_name: 'vietnam-stock-api'
  static_configs:
    - targets: ['localhost:3000']
  metrics_path: '/metrics'
  scrape_interval: 30s
```

### Alerting

```python
# Set up alerts for critical issues
import smtplib
from email.mime.text import MIMEText

def send_alert(message):
    msg = MIMEText(message)
    msg['Subject'] = 'Vietnam Stock Pipeline Alert'
    msg['From'] = 'alerts@yourcompany.com'
    msg['To'] = 'admin@yourcompany.com'
    
    # Send email
    smtp_server.send_message(msg)
```

## Conclusion

This deployment guide provides comprehensive instructions for setting up and maintaining the Vietnamese Stock Market Data Pipeline. For additional support or questions, please refer to the project documentation or contact the development team.

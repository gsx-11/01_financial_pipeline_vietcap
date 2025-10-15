"""
Time series forecasting models for Vietnamese stock market data
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple, Any
import logging
from datetime import datetime, date, timedelta
import warnings
warnings.filterwarnings('ignore')

# Time series models
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.tsa.stattools import adfuller
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf

# Prophet
try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logging.warning("Prophet not available. Install with: pip install prophet")

# Machine learning
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, mean_absolute_percentage_error

logger = logging.getLogger(__name__)

class ForecastingModel:
    """Time series forecasting models for stock prices"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.models = {}
        self.forecast_results = {}
    
    def arima_forecast(self, data: pd.Series, forecast_days: int = 30, 
                      order: Tuple[int, int, int] = None) -> Dict[str, Any]:
        """ARIMA forecasting model"""
        try:
            # Prepare data
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    ts_data = data['close']
                else:
                    ts_data = data.iloc[:, 0]
            else:
                ts_data = data
            
            # Remove NaN values
            ts_data = ts_data.dropna()
            
            if len(ts_data) < 10:
                raise ValueError("Insufficient data for ARIMA forecasting")
            
            # Check stationarity
            is_stationary = self._check_stationarity(ts_data)
            
            # Make data stationary if needed
            if not is_stationary:
                ts_data = ts_data.diff().dropna()
            
            # Auto-select ARIMA order if not provided
            if order is None:
                order = self._auto_arima_order(ts_data)
            
            # Fit ARIMA model
            model = ARIMA(ts_data, order=order)
            fitted_model = model.fit()
            
            # Generate forecast
            forecast = fitted_model.forecast(steps=forecast_days)
            forecast_index = pd.date_range(
                start=ts_data.index[-1] + timedelta(days=1),
                periods=forecast_days,
                freq='D'
            )
            
            # Calculate confidence intervals
            conf_int = fitted_model.get_forecast(steps=forecast_days).conf_int()
            
            # Calculate model metrics
            fitted_values = fitted_model.fittedvalues
            mae = mean_absolute_error(ts_data[1:], fitted_values[1:])
            mse = mean_squared_error(ts_data[1:], fitted_values[1:])
            mape = mean_absolute_percentage_error(ts_data[1:], fitted_values[1:]) * 100
            
            result = {
                'forecast': pd.Series(forecast, index=forecast_index),
                'lower_bound': pd.Series(conf_int.iloc[:, 0], index=forecast_index),
                'upper_bound': pd.Series(conf_int.iloc[:, 1], index=forecast_index),
                'mae': mae,
                'mse': mse,
                'mape': mape,
                'model': fitted_model,
                'order': order,
                'is_stationary': is_stationary
            }
            
            self.forecast_results['arima'] = result
            self.logger.info(f"ARIMA forecast completed with order {order}")
            
            return result
            
        except Exception as e:
            self.logger.error(f"ARIMA forecasting failed: {e}")
            raise
    
    def prophet_forecast(self, data: pd.DataFrame, forecast_days: int = 30) -> Dict[str, Any]:
        """Prophet forecasting model"""
        if not PROPHET_AVAILABLE:
            raise ImportError("Prophet is not available. Install with: pip install prophet")
        
        try:
            # Prepare data for Prophet
            if isinstance(data, pd.Series):
                prophet_data = pd.DataFrame({
                    'ds': data.index,
                    'y': data.values
                })
            else:
                if 'close' in data.columns:
                    prophet_data = pd.DataFrame({
                        'ds': data.index,
                        'y': data['close'].values
                    })
                else:
                    prophet_data = pd.DataFrame({
                        'ds': data.index,
                        'y': data.iloc[:, 0].values
                    })
            
            # Remove NaN values
            prophet_data = prophet_data.dropna()
            
            if len(prophet_data) < 10:
                raise ValueError("Insufficient data for Prophet forecasting")
            
            # Initialize and fit Prophet model
            model = Prophet(
                yearly_seasonality=True,
                weekly_seasonality=True,
                daily_seasonality=False,
                seasonality_mode='multiplicative'
            )
            
            model.fit(prophet_data)
            
            # Create future dataframe
            future = model.make_future_dataframe(periods=forecast_days)
            
            # Generate forecast
            forecast = model.predict(future)
            
            # Extract forecast results
            forecast_result = forecast.tail(forecast_days)
            
            # Calculate model metrics
            historical_forecast = forecast.head(len(prophet_data))
            mae = mean_absolute_error(prophet_data['y'], historical_forecast['yhat'])
            mse = mean_squared_error(prophet_data['y'], historical_forecast['yhat'])
            mape = mean_absolute_percentage_error(prophet_data['y'], historical_forecast['yhat']) * 100
            
            result = {
                'forecast': pd.Series(forecast_result['yhat'].values, index=forecast_result['ds']),
                'lower_bound': pd.Series(forecast_result['yhat_lower'].values, index=forecast_result['ds']),
                'upper_bound': pd.Series(forecast_result['yhat_upper'].values, index=forecast_result['ds']),
                'mae': mae,
                'mse': mse,
                'mape': mape,
                'model': model,
                'components': forecast_result[['trend', 'seasonal', 'yhat']]
            }
            
            self.forecast_results['prophet'] = result
            self.logger.info("Prophet forecast completed")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Prophet forecasting failed: {e}")
            raise
    
    def linear_forecast(self, data: pd.Series, forecast_days: int = 30, 
                       features: List[str] = None) -> Dict[str, Any]:
        """Linear regression forecasting model"""
        try:
            # Prepare data
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    ts_data = data['close']
                else:
                    ts_data = data.iloc[:, 0]
            else:
                ts_data = data
            
            # Remove NaN values
            ts_data = ts_data.dropna()
            
            if len(ts_data) < 20:
                raise ValueError("Insufficient data for linear forecasting")
            
            # Create features
            feature_data = self._create_linear_features(ts_data, features)
            
            # Prepare training data
            X = feature_data.dropna().iloc[:-forecast_days]
            y = ts_data.iloc[len(ts_data) - len(X):]
            
            if len(X) < 10:
                raise ValueError("Insufficient training data")
            
            # Fit linear regression model
            model = LinearRegression()
            model.fit(X, y)
            
            # Generate forecast
            forecast_features = feature_data.tail(forecast_days)
            forecast = model.predict(forecast_features)
            
            # Create forecast index
            forecast_index = pd.date_range(
                start=ts_data.index[-1] + timedelta(days=1),
                periods=forecast_days,
                freq='D'
            )
            
            # Calculate confidence intervals (simplified)
            residuals = y - model.predict(X)
            std_error = np.std(residuals)
            confidence_interval = 1.96 * std_error  # 95% confidence
            
            # Calculate model metrics
            fitted_values = model.predict(X)
            mae = mean_absolute_error(y, fitted_values)
            mse = mean_squared_error(y, fitted_values)
            mape = mean_absolute_percentage_error(y, fitted_values) * 100
            
            result = {
                'forecast': pd.Series(forecast, index=forecast_index),
                'lower_bound': pd.Series(forecast - confidence_interval, index=forecast_index),
                'upper_bound': pd.Series(forecast + confidence_interval, index=forecast_index),
                'mae': mae,
                'mse': mse,
                'mape': mape,
                'model': model,
                'feature_importance': dict(zip(feature_data.columns, model.coef_))
            }
            
            self.forecast_results['linear'] = result
            self.logger.info("Linear regression forecast completed")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Linear forecasting failed: {e}")
            raise
    
    def random_forest_forecast(self, data: pd.Series, forecast_days: int = 30,
                              n_estimators: int = 100) -> Dict[str, Any]:
        """Random Forest forecasting model"""
        try:
            # Prepare data
            if isinstance(data, pd.DataFrame):
                if 'close' in data.columns:
                    ts_data = data['close']
                else:
                    ts_data = data.iloc[:, 0]
            else:
                ts_data = data
            
            # Remove NaN values
            ts_data = ts_data.dropna()
            
            if len(ts_data) < 20:
                raise ValueError("Insufficient data for Random Forest forecasting")
            
            # Create features
            feature_data = self._create_linear_features(ts_data)
            
            # Prepare training data
            X = feature_data.dropna().iloc[:-forecast_days]
            y = ts_data.iloc[len(ts_data) - len(X):]
            
            if len(X) < 10:
                raise ValueError("Insufficient training data")
            
            # Fit Random Forest model
            model = RandomForestRegressor(
                n_estimators=n_estimators,
                random_state=42,
                n_jobs=-1
            )
            model.fit(X, y)
            
            # Generate forecast
            forecast_features = feature_data.tail(forecast_days)
            forecast = model.predict(forecast_features)
            
            # Create forecast index
            forecast_index = pd.date_range(
                start=ts_data.index[-1] + timedelta(days=1),
                periods=forecast_days,
                freq='D'
            )
            
            # Calculate confidence intervals using prediction intervals
            predictions = []
            for tree in model.estimators_:
                pred = tree.predict(forecast_features)
                predictions.append(pred)
            
            predictions = np.array(predictions)
            lower_bound = np.percentile(predictions, 2.5, axis=0)
            upper_bound = np.percentile(predictions, 97.5, axis=0)
            
            # Calculate model metrics
            fitted_values = model.predict(X)
            mae = mean_absolute_error(y, fitted_values)
            mse = mean_squared_error(y, fitted_values)
            mape = mean_absolute_percentage_error(y, fitted_values) * 100
            
            result = {
                'forecast': pd.Series(forecast, index=forecast_index),
                'lower_bound': pd.Series(lower_bound, index=forecast_index),
                'upper_bound': pd.Series(upper_bound, index=forecast_index),
                'mae': mae,
                'mse': mse,
                'mape': mape,
                'model': model,
                'feature_importance': dict(zip(feature_data.columns, model.feature_importances_))
            }
            
            self.forecast_results['random_forest'] = result
            self.logger.info("Random Forest forecast completed")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Random Forest forecasting failed: {e}")
            raise
    
    def ensemble_forecast(self, data: pd.Series, forecast_days: int = 30,
                         models: List[str] = None, weights: List[float] = None) -> Dict[str, Any]:
        """Ensemble forecasting combining multiple models"""
        if models is None:
            models = ['arima', 'linear', 'random_forest']
        
        if weights is None:
            weights = [0.4, 0.3, 0.3]  # Equal weights
        
        if len(models) != len(weights):
            raise ValueError("Number of models and weights must match")
        
        try:
            forecasts = {}
            model_results = {}
            
            # Generate forecasts from each model
            for model_name in models:
                if model_name == 'arima':
                    result = self.arima_forecast(data, forecast_days)
                elif model_name == 'linear':
                    result = self.linear_forecast(data, forecast_days)
                elif model_name == 'random_forest':
                    result = self.random_forest_forecast(data, forecast_days)
                else:
                    self.logger.warning(f"Unknown model: {model_name}")
                    continue
                
                forecasts[model_name] = result['forecast']
                model_results[model_name] = result
            
            # Combine forecasts using weighted average
            combined_forecast = pd.Series(0, index=forecasts[list(forecasts.keys())[0]].index)
            combined_lower = pd.Series(0, index=combined_forecast.index)
            combined_upper = pd.Series(0, index=combined_forecast.index)
            
            for i, (model_name, forecast) in enumerate(forecasts.items()):
                weight = weights[i]
                combined_forecast += weight * forecast
                
                if 'lower_bound' in model_results[model_name]:
                    combined_lower += weight * model_results[model_name]['lower_bound']
                if 'upper_bound' in model_results[model_name]:
                    combined_upper += weight * model_results[model_name]['upper_bound']
            
            # Calculate ensemble metrics
            mae_values = [result['mae'] for result in model_results.values()]
            mse_values = [result['mse'] for result in model_results.values()]
            mape_values = [result['mape'] for result in model_results.values()]
            
            result = {
                'forecast': combined_forecast,
                'lower_bound': combined_lower,
                'upper_bound': combined_upper,
                'mae': np.mean(mae_values),
                'mse': np.mean(mse_values),
                'mape': np.mean(mape_values),
                'individual_forecasts': forecasts,
                'model_results': model_results,
                'weights': dict(zip(models, weights))
            }
            
            self.forecast_results['ensemble'] = result
            self.logger.info("Ensemble forecast completed")
            
            return result
            
        except Exception as e:
            self.logger.error(f"Ensemble forecasting failed: {e}")
            raise
    
    def _check_stationarity(self, ts_data: pd.Series) -> bool:
        """Check if time series is stationary using Augmented Dickey-Fuller test"""
        try:
            result = adfuller(ts_data.dropna())
            p_value = result[1]
            return p_value < 0.05
        except:
            return False
    
    def _auto_arima_order(self, ts_data: pd.Series) -> Tuple[int, int, int]:
        """Automatically select ARIMA order using simple heuristics"""
        # Simple auto-ARIMA implementation
        # In practice, you might want to use pmdarima library
        
        best_aic = float('inf')
        best_order = (1, 1, 1)
        
        # Test different combinations
        for p in range(0, 3):
            for d in range(0, 2):
                for q in range(0, 3):
                    try:
                        model = ARIMA(ts_data, order=(p, d, q))
                        fitted_model = model.fit()
                        aic = fitted_model.aic
                        
                        if aic < best_aic:
                            best_aic = aic
                            best_order = (p, d, q)
                    except:
                        continue
        
        return best_order
    
    def _create_linear_features(self, ts_data: pd.Series, 
                               features: List[str] = None) -> pd.DataFrame:
        """Create features for linear regression forecasting"""
        if features is None:
            features = ['lag_1', 'lag_2', 'lag_3', 'lag_5', 'lag_10', 
                       'sma_5', 'sma_10', 'sma_20', 'trend', 'day_of_week']
        
        feature_data = pd.DataFrame(index=ts_data.index)
        
        # Lag features
        if 'lag_1' in features:
            feature_data['lag_1'] = ts_data.shift(1)
        if 'lag_2' in features:
            feature_data['lag_2'] = ts_data.shift(2)
        if 'lag_3' in features:
            feature_data['lag_3'] = ts_data.shift(3)
        if 'lag_5' in features:
            feature_data['lag_5'] = ts_data.shift(5)
        if 'lag_10' in features:
            feature_data['lag_10'] = ts_data.shift(10)
        
        # Moving averages
        if 'sma_5' in features:
            feature_data['sma_5'] = ts_data.rolling(window=5).mean()
        if 'sma_10' in features:
            feature_data['sma_10'] = ts_data.rolling(window=10).mean()
        if 'sma_20' in features:
            feature_data['sma_20'] = ts_data.rolling(window=20).mean()
        
        # Trend
        if 'trend' in features:
            feature_data['trend'] = range(len(ts_data))
        
        # Time features
        if 'day_of_week' in features:
            feature_data['day_of_week'] = ts_data.index.dayofweek
        if 'month' in features:
            feature_data['month'] = ts_data.index.month
        if 'quarter' in features:
            feature_data['quarter'] = ts_data.index.quarter
        
        return feature_data
    
    def get_model_performance(self, model_name: str) -> Dict[str, float]:
        """Get performance metrics for a specific model"""
        if model_name in self.forecast_results:
            result = self.forecast_results[model_name]
            return {
                'mae': result.get('mae', 0),
                'mse': result.get('mse', 0),
                'mape': result.get('mape', 0)
            }
        return {}
    
    def compare_models(self) -> pd.DataFrame:
        """Compare performance of all trained models"""
        comparison_data = []
        
        for model_name, result in self.forecast_results.items():
            comparison_data.append({
                'Model': model_name,
                'MAE': result.get('mae', 0),
                'MSE': result.get('mse', 0),
                'MAPE': result.get('mape', 0)
            })
        
        return pd.DataFrame(comparison_data)

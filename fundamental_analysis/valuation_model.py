"""
Intrinsic Valuation Models Module

Implements multiple valuation methodologies:
- DCF (Discounted Cash Flow)
- Graham Intrinsic Value Formula
- Buffett-Style ROE Consistency Filter
- Dividend Discount Model (DDM)
- Relative Valuation (P/E, P/B comparison)
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, date
import logging
from pymongo import MongoClient

logger = logging.getLogger(__name__)


class IntrinsicValuationModel:
    """Calculate intrinsic value using multiple methodologies"""
    
    def __init__(self, mongo_uri: str, database_name: str = "vietnam_stocks_fundamentals"):
        """
        Initialize valuation model
        
        Args:
            mongo_uri: MongoDB connection string
            database_name: Database name
        """
        self.mongo_client = MongoClient(mongo_uri)
        self.db = self.mongo_client[database_name]
        
        # Collections
        self.valuations_collection = self.db['intrinsic_valuations']
        self.cash_flow_collection = self.db['cash_flows']
        self.ratios_collection = self.db['financial_ratios']
        self.market_data_collection = self.db['market_data']
    
    def dcf_valuation(self, symbol: str, growth_rate: float = 0.10, 
                     discount_rate: float = 0.12, terminal_growth: float = 0.03,
                     years: int = 10) -> Dict[str, Any]:
        """
        Discounted Cash Flow (DCF) Valuation
        
        Args:
            symbol: Stock symbol
            growth_rate: Expected annual growth rate (e.g., 0.10 for 10%)
            discount_rate: Discount rate / WACC (e.g., 0.12 for 12%)
            terminal_growth: Perpetual growth rate (e.g., 0.03 for 3%)
            years: Number of years to forecast
            
        Returns:
            Dict with DCF valuation results
        """
        try:
            logger.info(f"Calculating DCF valuation for {symbol}")
            
            # Get historical cash flows
            cash_flows = list(self.cash_flow_collection.find({
                'symbol': symbol
            }).sort('year', -1).limit(5))
            
            if not cash_flows:
                logger.warning(f"No cash flow data for {symbol}")
                return {}
            
            # Calculate base Free Cash Flow
            latest_cf = cash_flows[0]
            operating_cf = latest_cf.get('operating_cash_flow', 0)
            capex = latest_cf.get('capital_expenditures', 0)
            base_fcf = operating_cf - abs(capex)
            
            if base_fcf <= 0:
                logger.warning(f"Negative FCF for {symbol}: {base_fcf}")
                return {}
            
            # Project future cash flows
            projected_fcf = []
            for year in range(1, years + 1):
                fcf = base_fcf * ((1 + growth_rate) ** year)
                discounted_fcf = fcf / ((1 + discount_rate) ** year)
                projected_fcf.append({
                    'year': year,
                    'fcf': fcf,
                    'discounted_fcf': discounted_fcf
                })
            
            # Calculate terminal value
            terminal_fcf = projected_fcf[-1]['fcf'] * (1 + terminal_growth)
            terminal_value = terminal_fcf / (discount_rate - terminal_growth)
            discounted_terminal_value = terminal_value / ((1 + discount_rate) ** years)
            
            # Calculate enterprise value
            sum_discounted_fcf = sum(cf['discounted_fcf'] for cf in projected_fcf)
            enterprise_value = sum_discounted_fcf + discounted_terminal_value
            
            # Adjust for cash and debt to get equity value
            cash = latest_cf.get('cash_and_equivalents', 0)
            total_debt = latest_cf.get('total_debt', 0)
            equity_value = enterprise_value + cash - total_debt
            
            # Get shares outstanding
            shares_outstanding = latest_cf.get('shares_outstanding', 1000000000)
            intrinsic_value_per_share = equity_value / shares_outstanding
            
            # Get current price for comparison
            current_price = self._get_current_price(symbol)
            margin_of_safety = ((intrinsic_value_per_share - current_price) / intrinsic_value_per_share * 100) if current_price else None
            
            result = {
                'symbol': symbol,
                'model': 'DCF',
                'base_fcf': base_fcf,
                'growth_rate': growth_rate,
                'discount_rate': discount_rate,
                'terminal_growth': terminal_growth,
                'forecast_years': years,
                'projected_fcf': projected_fcf,
                'sum_discounted_fcf': sum_discounted_fcf,
                'terminal_value': terminal_value,
                'discounted_terminal_value': discounted_terminal_value,
                'enterprise_value': enterprise_value,
                'equity_value': equity_value,
                'shares_outstanding': shares_outstanding,
                'intrinsic_value_per_share': intrinsic_value_per_share,
                'current_price': current_price,
                'margin_of_safety': margin_of_safety,
                'calculated_at': datetime.now()
            }
            
            # Store valuation
            self._store_valuation(symbol, 'dcf', result)
            
            logger.info(f"DCF valuation for {symbol}: ₫{intrinsic_value_per_share:,.0f}")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating DCF for {symbol}: {e}")
            return {}
    
    def graham_intrinsic_value(self, symbol: str, eps: Optional[float] = None,
                               growth_rate: Optional[float] = None,
                               corporate_bond_yield: float = 6.0) -> Dict[str, Any]:
        """
        Benjamin Graham's Intrinsic Value Formula
        
        Formula: V = EPS × (8.5 + 2g) × 4.4 / Y
        Where:
        - EPS = Trailing 12-month earnings per share
        - g = Expected annual growth rate (next 7-10 years)
        - Y = Current corporate bond yield (%)
        - 8.5 = P/E ratio of a no-growth company
        - 4.4 = Average corporate bond yield in Graham's time
        
        Args:
            symbol: Stock symbol
            eps: EPS (if None, will fetch from database)
            growth_rate: Expected growth rate (if None, will calculate)
            corporate_bond_yield: Current bond yield (default 6%)
            
        Returns:
            Dict with Graham valuation results
        """
        try:
            logger.info(f"Calculating Graham valuation for {symbol}")
            
            # Get financial ratios
            ratios = list(self.ratios_collection.find({
                'symbol': symbol
            }).sort('year', -1).limit(5))
            
            if not ratios:
                logger.warning(f"No ratio data for {symbol}")
                return {}
            
            latest = ratios[0]
            
            # Get or calculate EPS
            if eps is None:
                eps = latest.get('eps', 0)
            
            if eps <= 0:
                logger.warning(f"Invalid EPS for {symbol}: {eps}")
                return {}
            
            # Calculate or use growth rate
            if growth_rate is None:
                # Use average EPS growth over last 5 years
                eps_values = [r.get('eps', 0) for r in ratios if r.get('eps', 0) > 0]
                if len(eps_values) >= 2:
                    growth_rate = self._calculate_cagr(eps_values[::-1])  # Reverse to get chronological order
                else:
                    growth_rate = 8.5  # Default conservative growth
            
            # Cap growth rate at 20% for conservatism
            growth_rate = min(growth_rate, 20)
            
            # Graham's formula
            intrinsic_value = eps * (8.5 + 2 * growth_rate) * 4.4 / corporate_bond_yield
            
            # Get current price
            current_price = self._get_current_price(symbol)
            margin_of_safety = ((intrinsic_value - current_price) / intrinsic_value * 100) if current_price else None
            
            result = {
                'symbol': symbol,
                'model': 'Graham',
                'eps': eps,
                'growth_rate': growth_rate,
                'corporate_bond_yield': corporate_bond_yield,
                'intrinsic_value': intrinsic_value,
                'current_price': current_price,
                'margin_of_safety': margin_of_safety,
                'calculated_at': datetime.now()
            }
            
            # Store valuation
            self._store_valuation(symbol, 'graham', result)
            
            logger.info(f"Graham valuation for {symbol}: ₫{intrinsic_value:,.0f}")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating Graham value for {symbol}: {e}")
            return {}
    
    def buffett_quality_score(self, symbol: str, roe_threshold: float = 15,
                             consistency_years: int = 5,
                             debt_to_equity_max: float = 0.5,
                             roe_volatility_max: float = 5.0) -> Dict[str, Any]:
        """
        Warren Buffett's Quality Investment Criteria
        
        Buffett looks for:
        1. High ROE (>15%) consistently
        2. Low debt (D/E < 0.5)
        3. Strong and stable earnings
        4. Competitive moat (pricing power)
        5. Quality management
        
        Args:
            symbol: Stock symbol
            roe_threshold: Minimum acceptable ROE (%)
            consistency_years: Years of consistent performance
            debt_to_equity_max: Maximum acceptable D/E ratio
            roe_volatility_max: Maximum acceptable ROE standard deviation
            
        Returns:
            Dict with quality score and pass/fail criteria
        """
        try:
            logger.info(f"Calculating Buffett quality score for {symbol}")
            
            # Get historical ratios
            ratios = list(self.ratios_collection.find({
                'symbol': symbol
            }).sort('year', -1).limit(consistency_years))
            
            if len(ratios) < consistency_years:
                logger.warning(f"Insufficient historical data for {symbol}")
                return {}
            
            # Extract metrics
            roe_values = [r.get('roe', 0) for r in ratios]
            debt_to_equity_values = [r.get('debt_to_equity', 0) for r in ratios]
            net_margin_values = [r.get('net_margin', 0) for r in ratios]
            
            # Calculate statistics
            avg_roe = np.mean(roe_values)
            roe_std = np.std(roe_values)
            min_roe = min(roe_values)
            avg_debt_to_equity = np.mean(debt_to_equity_values)
            avg_net_margin = np.mean(net_margin_values)
            
            # Criteria evaluation
            criteria = {
                'high_roe': {
                    'value': avg_roe,
                    'threshold': roe_threshold,
                    'passed': avg_roe >= roe_threshold,
                    'weight': 30
                },
                'consistent_roe': {
                    'value': min_roe,
                    'threshold': roe_threshold,
                    'passed': min_roe >= roe_threshold,
                    'weight': 20
                },
                'roe_stability': {
                    'value': roe_std,
                    'threshold': roe_volatility_max,
                    'passed': roe_std <= roe_volatility_max,
                    'weight': 15
                },
                'low_debt': {
                    'value': avg_debt_to_equity,
                    'threshold': debt_to_equity_max,
                    'passed': avg_debt_to_equity <= debt_to_equity_max,
                    'weight': 20
                },
                'high_margin': {
                    'value': avg_net_margin,
                    'threshold': 10,
                    'passed': avg_net_margin >= 10,
                    'weight': 15
                }
            }
            
            # Calculate quality score
            total_weight = sum(c['weight'] for c in criteria.values())
            weighted_score = sum(
                c['weight'] for c in criteria.values() if c['passed']
            )
            quality_score = (weighted_score / total_weight) * 100
            
            # Overall pass/fail
            critical_criteria_passed = (
                criteria['high_roe']['passed'] and
                criteria['consistent_roe']['passed'] and
                criteria['low_debt']['passed']
            )
            
            result = {
                'symbol': symbol,
                'model': 'Buffett Quality',
                'years_analyzed': consistency_years,
                'quality_score': quality_score,
                'avg_roe': avg_roe,
                'roe_std': roe_std,
                'min_roe': min_roe,
                'avg_debt_to_equity': avg_debt_to_equity,
                'avg_net_margin': avg_net_margin,
                'criteria': criteria,
                'meets_buffett_criteria': critical_criteria_passed,
                'recommendation': 'QUALITY' if critical_criteria_passed else 'AVOID',
                'calculated_at': datetime.now()
            }
            
            # Store valuation
            self._store_valuation(symbol, 'buffett', result)
            
            logger.info(f"Buffett quality score for {symbol}: {quality_score:.1f}/100")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating Buffett quality for {symbol}: {e}")
            return {}
    
    def ddm_valuation(self, symbol: str, growth_rate: Optional[float] = None,
                     required_return: float = 0.12) -> Dict[str, Any]:
        """
        Dividend Discount Model (Gordon Growth Model)
        
        Formula: V = D₁ / (r - g)
        Where:
        - D₁ = Expected dividend next year
        - r = Required rate of return
        - g = Constant growth rate
        
        Args:
            symbol: Stock symbol
            growth_rate: Dividend growth rate (if None, will calculate)
            required_return: Required rate of return
            
        Returns:
            Dict with DDM valuation results
        """
        try:
            logger.info(f"Calculating DDM valuation for {symbol}")
            
            # Get historical dividends
            ratios = list(self.ratios_collection.find({
                'symbol': symbol
            }).sort('year', -1).limit(5))
            
            if not ratios:
                logger.warning(f"No dividend data for {symbol}")
                return {}
            
            latest = ratios[0]
            dividend_per_share = latest.get('dividend_per_share', 0)
            
            if dividend_per_share <= 0:
                logger.warning(f"No dividend for {symbol}")
                return {}
            
            # Calculate dividend growth rate if not provided
            if growth_rate is None:
                dividend_values = [r.get('dividend_per_share', 0) for r in ratios if r.get('dividend_per_share', 0) > 0]
                if len(dividend_values) >= 2:
                    growth_rate = self._calculate_cagr(dividend_values[::-1])
                else:
                    growth_rate = 5.0  # Default 5% growth
            
            # Ensure growth rate is less than required return
            if growth_rate >= required_return * 100:
                growth_rate = required_return * 100 * 0.8  # Cap at 80% of required return
            
            growth_rate_decimal = growth_rate / 100
            
            # Calculate next year's dividend
            next_dividend = dividend_per_share * (1 + growth_rate_decimal)
            
            # DDM formula
            intrinsic_value = next_dividend / (required_return - growth_rate_decimal)
            
            # Get current price
            current_price = self._get_current_price(symbol)
            margin_of_safety = ((intrinsic_value - current_price) / intrinsic_value * 100) if current_price else None
            
            # Calculate dividend yield
            dividend_yield = (dividend_per_share / current_price * 100) if current_price else None
            
            result = {
                'symbol': symbol,
                'model': 'DDM',
                'current_dividend': dividend_per_share,
                'next_dividend': next_dividend,
                'growth_rate': growth_rate,
                'required_return': required_return * 100,
                'intrinsic_value': intrinsic_value,
                'current_price': current_price,
                'dividend_yield': dividend_yield,
                'margin_of_safety': margin_of_safety,
                'calculated_at': datetime.now()
            }
            
            # Store valuation
            self._store_valuation(symbol, 'ddm', result)
            
            logger.info(f"DDM valuation for {symbol}: ₫{intrinsic_value:,.0f}")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating DDM for {symbol}: {e}")
            return {}
    
    def relative_valuation(self, symbol: str, peer_symbols: List[str]) -> Dict[str, Any]:
        """
        Relative Valuation (Peer Comparison)
        
        Compares P/E, P/B, EV/EBITDA against industry peers
        
        Args:
            symbol: Stock symbol
            peer_symbols: List of peer company symbols
            
        Returns:
            Dict with relative valuation results
        """
        try:
            logger.info(f"Calculating relative valuation for {symbol}")
            
            # Get target company ratios
            target_ratios = self.ratios_collection.find_one({
                'symbol': symbol
            }, sort=[('year', -1)])
            
            if not target_ratios:
                logger.warning(f"No ratio data for {symbol}")
                return {}
            
            # Get peer ratios
            peer_ratios = []
            for peer in peer_symbols:
                peer_data = self.ratios_collection.find_one({
                    'symbol': peer
                }, sort=[('year', -1)])
                if peer_data:
                    peer_ratios.append(peer_data)
            
            if not peer_ratios:
                logger.warning(f"No peer data for comparison")
                return {}
            
            # Calculate peer averages
            metrics = ['pe_ratio', 'pb_ratio', 'roe', 'net_margin', 'debt_to_equity']
            peer_averages = {}
            
            for metric in metrics:
                values = [p.get(metric, 0) for p in peer_ratios if p.get(metric, 0) > 0]
                if values:
                    peer_averages[metric] = {
                        'mean': np.mean(values),
                        'median': np.median(values),
                        'min': min(values),
                        'max': max(values)
                    }
            
            # Compare target to peers
            comparison = {}
            for metric in metrics:
                target_value = target_ratios.get(metric, 0)
                if metric in peer_averages and target_value > 0:
                    peer_avg = peer_averages[metric]['mean']
                    difference_pct = ((target_value - peer_avg) / peer_avg * 100) if peer_avg > 0 else 0
                    
                    # Determine if undervalued/overvalued
                    if metric in ['pe_ratio', 'pb_ratio', 'debt_to_equity']:
                        # Lower is better for these metrics
                        status = 'undervalued' if difference_pct < -10 else 'overvalued' if difference_pct > 10 else 'fair'
                    else:
                        # Higher is better for ROE, net margin
                        status = 'better' if difference_pct > 10 else 'worse' if difference_pct < -10 else 'peer'
                    
                    comparison[metric] = {
                        'target_value': target_value,
                        'peer_average': peer_avg,
                        'difference_pct': difference_pct,
                        'status': status
                    }
            
            # Overall valuation assessment
            undervalued_count = sum(
                1 for m in ['pe_ratio', 'pb_ratio'] 
                if m in comparison and comparison[m]['status'] == 'undervalued'
            )
            
            overall_assessment = 'UNDERVALUED' if undervalued_count >= 1 else 'FAIRLY_VALUED'
            
            result = {
                'symbol': symbol,
                'model': 'Relative Valuation',
                'peer_count': len(peer_symbols),
                'peer_symbols': peer_symbols,
                'peer_averages': peer_averages,
                'comparison': comparison,
                'overall_assessment': overall_assessment,
                'calculated_at': datetime.now()
            }
            
            # Store valuation
            self._store_valuation(symbol, 'relative', result)
            
            logger.info(f"Relative valuation for {symbol}: {overall_assessment}")
            return result
            
        except Exception as e:
            logger.error(f"Error calculating relative valuation for {symbol}: {e}")
            return {}
    
    def calculate_all_models(self, symbol: str, peer_symbols: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Calculate intrinsic value using all available models
        
        Args:
            symbol: Stock symbol
            peer_symbols: List of peer symbols for relative valuation
            
        Returns:
            Dict with results from all models
        """
        try:
            logger.info(f"Calculating all valuation models for {symbol}")
            
            results = {}
            
            # DCF Valuation
            dcf_result = self.dcf_valuation(symbol)
            if dcf_result:
                results['dcf'] = dcf_result
            
            # Graham Valuation
            graham_result = self.graham_intrinsic_value(symbol)
            if graham_result:
                results['graham'] = graham_result
            
            # Buffett Quality Score
            buffett_result = self.buffett_quality_score(symbol)
            if buffett_result:
                results['buffett'] = buffett_result
            
            # DDM Valuation (if dividend-paying)
            ddm_result = self.ddm_valuation(symbol)
            if ddm_result:
                results['ddm'] = ddm_result
            
            # Relative Valuation (if peers provided)
            if peer_symbols:
                relative_result = self.relative_valuation(symbol, peer_symbols)
                if relative_result:
                    results['relative'] = relative_result
            
            # Calculate consensus valuation
            intrinsic_values = []
            if 'dcf' in results and results['dcf'].get('intrinsic_value_per_share'):
                intrinsic_values.append(results['dcf']['intrinsic_value_per_share'])
            if 'graham' in results and results['graham'].get('intrinsic_value'):
                intrinsic_values.append(results['graham']['intrinsic_value'])
            if 'ddm' in results and results['ddm'].get('intrinsic_value'):
                intrinsic_values.append(results['ddm']['intrinsic_value'])
            
            if intrinsic_values:
                consensus_value = np.mean(intrinsic_values)
                current_price = self._get_current_price(symbol)
                consensus_margin = ((consensus_value - current_price) / consensus_value * 100) if current_price else None
                
                results['consensus'] = {
                    'intrinsic_value': consensus_value,
                    'current_price': current_price,
                    'margin_of_safety': consensus_margin,
                    'models_used': len(intrinsic_values),
                    'recommendation': self._get_recommendation(consensus_margin, buffett_result)
                }
            
            return results
            
        except Exception as e:
            logger.error(f"Error calculating all models for {symbol}: {e}")
            return {}
    
    def _calculate_cagr(self, values: List[float]) -> float:
        """Calculate Compound Annual Growth Rate"""
        try:
            if len(values) < 2:
                return 0.0
            
            start_value = values[0]
            end_value = values[-1]
            years = len(values) - 1
            
            if start_value <= 0 or end_value <= 0:
                return 0.0
            
            cagr = ((end_value / start_value) ** (1 / years) - 1) * 100
            return cagr
            
        except:
            return 0.0
    
    def _get_current_price(self, symbol: str) -> Optional[float]:
        """Get current market price from database"""
        try:
            market_data = self.market_data_collection.find_one({
                'symbol': symbol
            }, sort=[('date', -1)])
            
            if market_data:
                return market_data.get('close', 0)
            
            return None
            
        except:
            return None
    
    def _get_recommendation(self, margin_of_safety: Optional[float], 
                          buffett_result: Dict[str, Any]) -> str:
        """Generate buy/hold/sell recommendation"""
        try:
            if margin_of_safety is None:
                return 'HOLD'
            
            # Check Buffett quality criteria
            is_quality = buffett_result.get('meets_buffett_criteria', False) if buffett_result else False
            
            # Strong buy: High margin of safety + quality company
            if margin_of_safety > 25 and is_quality:
                return 'STRONG BUY'
            
            # Buy: Good margin of safety
            if margin_of_safety > 15:
                return 'BUY'
            
            # Hold: Fair valuation
            if -10 <= margin_of_safety <= 15:
                return 'HOLD'
            
            # Sell: Overvalued
            if margin_of_safety < -10:
                return 'SELL'
            
            return 'HOLD'
            
        except:
            return 'HOLD'
    
    def _store_valuation(self, symbol: str, model: str, result: Dict[str, Any]):
        """Store valuation result in MongoDB"""
        try:
            result['symbol'] = symbol
            result['model'] = model
            result['updated_at'] = datetime.now()
            
            self.valuations_collection.update_one(
                {
                    'symbol': symbol,
                    'model': model
                },
                {'$set': result},
                upsert=True
            )
            
            logger.info(f"Stored {model} valuation for {symbol}")
            
        except Exception as e:
            logger.error(f"Error storing valuation: {e}")


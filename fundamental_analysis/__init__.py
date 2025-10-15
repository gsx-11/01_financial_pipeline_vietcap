"""
Fundamental Analysis Module for Long-Term Investing

This module provides comprehensive fundamental analysis capabilities including:
- Financial statement data ingestion
- Financial ratio calculations
- Intrinsic valuation models
- Company screening and filtering
"""

from .data_ingestion import FinancialDataIngestion
from .ratios_calculator import FinancialRatiosCalculator
from .valuation_model import IntrinsicValuationModel
from .screening import FundamentalScreener

__all__ = [
    'FinancialDataIngestion',
    'FinancialRatiosCalculator',
    'IntrinsicValuationModel',
    'FundamentalScreener'
]

__version__ = '1.0.0'


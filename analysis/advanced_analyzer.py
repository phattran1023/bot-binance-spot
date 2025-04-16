import os
import pandas as pd
import numpy as np
from datetime import datetime
from utils.logger import logger
from analysis.market_analyzer import MarketConditionAnalyzer
from analysis.timing_analyzer import TradingTimingAnalyzer
from analysis.loss_analyzer import LossAnalyzer
from analysis.parameter_optimizer import ParameterOptimizer
from analysis.performance_predictor import PerformancePredictor
from analysis.report_generator import ReportGenerator
from analysis.risk_analyzer import RiskAnalyzer
from analysis.market_regime_analyzer import MarketRegimeAnalyzer

class AdvancedAnalyzer:
    """Phân tích nâng cao thị trường và hiệu suất giao dịch"""
    
    def __init__(self):
        """Khởi tạo các công cụ phân tích"""
        self.market_analyzer = MarketConditionAnalyzer()
        self.timing_analyzer = TradingTimingAnalyzer()
        self.loss_analyzer = LossAnalyzer()
        self.parameter_optimizer = ParameterOptimizer()
        self.performance_predictor = PerformancePredictor() if 'PerformancePredictor' in globals() else None
        self.report_generator = ReportGenerator()
        self.risk_analyzer = RiskAnalyzer()
        self.regime_analyzer = MarketRegimeAnalyzer()
    
    def analyze_market_conditions(self, trades_data):
        """Phân tích điều kiện thị trường từ dữ liệu giao dịch"""
        try:
            if isinstance(trades_data, list) and not isinstance(trades_data, pd.DataFrame):
                trades_data = pd.DataFrame(trades_data)
                
            return self.market_analyzer.analyze(trades_data)
        except Exception as e:
            logger.error(f"Lỗi khi phân tích điều kiện thị trường: {e}")
            return {"success": False, "error": str(e)}
    
    def analyze_trading_timing(self, trades_data):
        """Phân tích thời gian giao dịch tối ưu"""
        try:
            if isinstance(trades_data, list) and not isinstance(trades_data, pd.DataFrame):
                trades_data = pd.DataFrame(trades_data)
                
            return self.timing_analyzer.analyze(trades_data)
        except Exception as e:
            logger.error(f"Lỗi khi phân tích thời gian giao dịch: {e}")
            return {"success": False, "error": str(e)}
    
    def analyze_risks(self, trades_data):
        """Phân tích rủi ro từ dữ liệu giao dịch"""
        try:
            if isinstance(trades_data, list) and not isinstance(trades_data, pd.DataFrame):
                trades_data = pd.DataFrame(trades_data)
                
            return self.risk_analyzer.analyze(trades_data)
        except Exception as e:
            logger.error(f"Lỗi khi phân tích rủi ro: {e}")
            return {"success": False, "error": str(e)}
    
    def analyze_market_regime(self, trades_data, market_data=None):
        """Phân tích giai đoạn thị trường"""
        try:
            if isinstance(trades_data, list) and not isinstance(trades_data, pd.DataFrame):
                trades_data = pd.DataFrame(trades_data)
                
            if market_data:
                return self.regime_analyzer.analyze(trades_data, market_data)
            else:
                return self.regime_analyzer.analyze(trades_data)
        except Exception as e:
            logger.error(f"Lỗi khi phân tích giai đoạn thị trường: {e}")
            return {"success": False, "error": str(e)}

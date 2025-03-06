from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QGroupBox, 
                           QFormLayout, QLabel, QTextBrowser)
from PyQt5.QtCore import Qt
import pandas as pd
from utils.logger import logger

class OverviewTab(QWidget):
    def __init__(self, parent=None):
        super(OverviewTab, self).__init__(parent)
        self.setupUI()
    
    def setupUI(self):
        layout = QVBoxLayout(self)
        
        # Nhóm thông tin chiến lược
        strategy_group = QGroupBox("Thông tin chiến lược")
        strategy_layout = QFormLayout(strategy_group)
        
        self.symbol_label = QLabel("--")
        self.strategy_label = QLabel("--")
        self.timeframe_label = QLabel("--")
        self.period_label = QLabel("--")
        self.trades_count_label = QLabel("--")
        
        strategy_layout.addRow("Cặp tiền:", self.symbol_label)
        strategy_layout.addRow("Chiến lược:", self.strategy_label)
        strategy_layout.addRow("Khung thời gian:", self.timeframe_label)
        strategy_layout.addRow("Khoảng thời gian:", self.period_label)
        strategy_layout.addRow("Số lượng giao dịch:", self.trades_count_label)
        
        layout.addWidget(strategy_group)
        
        # Nhóm thông số hiệu suất
        performance_group = QGroupBox("Tóm tắt hiệu suất")
        performance_layout = QFormLayout(performance_group)
        
        self.total_pnl_label = QLabel("--")
        self.win_rate_label = QLabel("--")
        self.profit_factor_label = QLabel("--")
        self.max_drawdown_label = QLabel("--")
        self.sharpe_ratio_label = QLabel("--")
        self.overall_rating_label = QLabel("--")
        
        performance_layout.addRow("Tổng lãi/lỗ:", self.total_pnl_label)
        performance_layout.addRow("Tỷ lệ thắng:", self.win_rate_label)
        performance_layout.addRow("Profit factor:", self.profit_factor_label)
        performance_layout.addRow("Drawdown tối đa:", self.max_drawdown_label)
        performance_layout.addRow("Sharpe Ratio:", self.sharpe_ratio_label)
        performance_layout.addRow("Đánh giá tổng thể:", self.overall_rating_label)
        
        layout.addWidget(performance_group)
        
        # Nhóm khuyến nghị chính
        recommendations_group = QGroupBox("Khuyến nghị cải thiện")
        recommendations_layout = QVBoxLayout(recommendations_group)
        
        self.recommendations_browser = QTextBrowser()
        self.recommendations_browser.setMinimumHeight(200)
        recommendations_layout.addWidget(self.recommendations_browser)
        
        layout.addWidget(recommendations_group)
        
        # Thêm khoảng trắng ở dưới
        layout.addStretch()
    
    def update_tab(self, analysis_results, backtest_results):
        try:
            # Mapping từ tên kỹ thuật sang tên người dùng
            strategy_name_mapping = {
                "moving_average": "Moving Average Crossover",
                "rsi": "RSI",
                "macd": "MACD",
                "bollinger": "Bollinger Bands",
                "unknown": "Không xác định"
            }
            
            # Cập nhật thông tin chiến lược
            symbol = analysis_results.get('symbol', backtest_results.get('symbol', '--'))
            
            # Lấy tên chiến lược kỹ thuật và chuyển sang tên thân thiện với người dùng
            technical_name = analysis_results.get('strategy_name', backtest_results.get('strategy_name', 'unknown'))
            strategy = strategy_name_mapping.get(technical_name, technical_name)
            
            timeframe = analysis_results.get('timeframe', backtest_results.get('timeframe', '--'))
            
            self.symbol_label.setText(symbol)
            self.strategy_label.setText(strategy)
            self.timeframe_label.setText(timeframe)
            
            # Set thông tin về khoảng thời gian
            if 'trades' in backtest_results:
                trades = backtest_results['trades']
                if isinstance(trades, list) and len(trades) > 0:
                    if 'entry_date' in trades[0]:
                        start_date = min(t['entry_date'] for t in trades)
                        end_date = max(t['exit_date'] for t in trades)
                        self.period_label.setText(f"{start_date} đến {end_date}")
                    else:
                        self.period_label.setText("Không có thông tin")
                elif isinstance(trades, pd.DataFrame) and len(trades) > 0:
                    if 'entry_date' in trades.columns:
                        start_date = pd.to_datetime(trades['entry_date']).min().strftime('%Y-%m-%d')
                        end_date = pd.to_datetime(trades['exit_date']).max().strftime('%Y-%m-%d')
                        self.period_label.setText(f"{start_date} đến {end_date}")
                    else:
                        self.period_label.setText("Không có thông tin")
                else:
                    self.period_label.setText("Không có thông tin")
                
                self.trades_count_label.setText(str(len(trades)))
            
            # Cập nhật thông số hiệu suất
            if 'risk_analysis' in analysis_results:
                risk = analysis_results['risk_analysis']
                perf_metrics = risk.get('performance_metrics', {})
                risk_metrics = risk.get('risk_metrics', {})
                overall = risk.get('overall_rating', {})
                
                # PnL và các metrics cơ bản
                metrics = backtest_results.get('metrics', {})
                self.total_pnl_label.setText(f"{metrics.get('total_pnl', 0):.2f} USDT")
                self.win_rate_label.setText(f"{metrics.get('win_rate', 0) * 100:.1f}%")
                self.profit_factor_label.setText(f"{perf_metrics.get('profit_factor', metrics.get('profit_factor', 0)):.2f}")
                self.max_drawdown_label.setText(f"{risk_metrics.get('max_drawdown', metrics.get('max_drawdown', 0)):.2f}%")
                
                # Sharpe ratio và đánh giá
                self.sharpe_ratio_label.setText(f"{perf_metrics.get('sharpe_ratio', 0):.2f}")
                
                rating_score = overall.get('score', 0)
                rating_text = overall.get('rating_text', 'Không xác định')
                self.overall_rating_label.setText(f"{rating_text} ({rating_score}/100)")
                
                # Thêm màu sắc cho xếp hạng
                if rating_score >= 75:
                    self.overall_rating_label.setStyleSheet("color: green; font-weight: bold;")
                elif rating_score >= 50:
                    self.overall_rating_label.setStyleSheet("color: orange; font-weight: bold;")
                else:
                    self.overall_rating_label.setStyleSheet("color: red; font-weight: bold;")
            
            # Cập nhật khuyến nghị
            if 'recommendations' in analysis_results:
                recs = analysis_results['recommendations']
                if recs:
                    html_content = "<ul>"
                    for rec in recs:
                        html_content += f"""<li>
                            <p><b>{rec.get('category')}</b> - {rec.get('issue')}</p>
                            <p><i>{rec.get('recommendation')}</i></p>
                        </li><br>"""
                    html_content += "</ul>"
                    self.recommendations_browser.setHtml(html_content)
                else:
                    self.recommendations_browser.setHtml("<p>Không có khuyến nghị nào. Chiến lược của bạn đã được tối ưu hóa tốt!</p>")
                    
        except Exception as e:
            logger.error(f"Error updating overview tab: {e}")

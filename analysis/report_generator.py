import json
import pandas as pd
import os
import numpy as np
from datetime import datetime
from utils.logger import logger

class ReportGenerator:
    """Tạo báo cáo phân tích nâng cao dưới dạng HTML"""
    
    def __init__(self, templates_dir="templates"):
        """Khởi tạo generator với đường dẫn đến thư mục templates"""
        self.templates_dir = templates_dir
        
    def generate_report(self, analysis_results, symbol, timeframe, strategy_name):
        """
        Tạo báo cáo HTML từ kết quả phân tích
        
        Parameters:
        -----------
        analysis_results : dict
            Kết quả phân tích nâng cao
        symbol : str
            Ký hiệu tài sản
        timeframe : str
            Khung thời gian
        strategy_name : str
            Tên chiến lược
            
        Returns:
        --------
        dict
            Kết quả báo cáo với HTML
        """
        try:
            # Đảm bảo dữ liệu hợp lệ
            if not analysis_results or not analysis_results.get('success'):
                return {
                    'success': False,
                    'message': 'Không có dữ liệu phân tích để tạo báo cáo.'
                }
            
            # Tạo cấu trúc dữ liệu cho báo cáo
            report_data = self._prepare_report_data(analysis_results, symbol, timeframe, strategy_name)
            
            # Chuyển đổi dữ liệu thành JSON an toàn (xử lý DataFrames và các kiểu dữ liệu không serialize được)
            try:
                # Chuyển đổi tất cả DataFrames và numpy arrays thành các cấu trúc có thể serialize
                sanitized_data = self._make_json_serializable(report_data)
                
                # Tạo báo cáo HTML từ mẫu và dữ liệu
                html_content = self._generate_html_report(sanitized_data)
                
                return {
                    'success': True,
                    'html': html_content,
                    'data': sanitized_data
                }
            except Exception as json_error:
                logger.error(f"Error serializing report data: {json_error}")
                return {
                    'success': False,
                    'message': f'Lỗi khi chuyển đổi dữ liệu báo cáo: {str(json_error)}'
                }
                
        except Exception as e:
            logger.error(f"Error generating advanced report: {e}")
            return {
                'success': False,
                'message': f'Lỗi khi tạo báo cáo: {str(e)}'
            }
    
    def _prepare_report_data(self, analysis_results, symbol, timeframe, strategy_name):
        """Chuẩn bị dữ liệu cho báo cáo"""
        # Mapping từ tên kỹ thuật sang tên hiển thị
        strategy_display_name = {
            'moving_average': 'Moving Average Crossover',
            'rsi': 'RSI (Relative Strength Index)',
            'macd': 'MACD',
            'bollinger': 'Bollinger Bands'
        }.get(strategy_name, strategy_name)
        
        # Tạo cấu trúc dữ liệu cơ bản
        report_data = {
            'title': f'Báo cáo phân tích chiến lược {strategy_display_name} cho {symbol}',
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'symbol': symbol,
            'timeframe': timeframe,
            'strategy': {
                'name': strategy_display_name,
                'technical_name': strategy_name
            },
            'sections': []
        }
        
        # Thêm các sections báo cáo
        
        # 1. Tổng quan hiệu suất
        if 'risk_analysis' in analysis_results:
            risk = analysis_results['risk_analysis']
            report_data['sections'].append({
                'title': 'Tổng quan hiệu suất',
                'type': 'overview',
                'content': {
                    'performance_metrics': risk.get('performance_metrics', {}),
                    'risk_metrics': risk.get('risk_metrics', {}),
                    'overall_rating': risk.get('overall_rating', {})
                }
            })
        
        # 2. Các khuyến nghị
        if 'recommendations' in analysis_results:
            report_data['sections'].append({
                'title': 'Khuyến nghị cải thiện',
                'type': 'recommendations',
                'content': {
                    'items': analysis_results['recommendations']
                }
            })
            
        # 3. Phân tích điều kiện thị trường
        if 'market_performance' in analysis_results:
            report_data['sections'].append({
                'title': 'Phân tích điều kiện thị trường',
                'type': 'market_conditions',
                'content': analysis_results['market_performance']
            })
            
        # 4. Phân tích thời gian giao dịch
        if 'timing_analysis' in analysis_results:
            report_data['sections'].append({
                'title': 'Phân tích thời gian giao dịch',
                'type': 'timing',
                'content': analysis_results['timing_analysis']
            })
            
        # 5. Phân tích thua lỗ
        if 'loss_analysis' in analysis_results:
            report_data['sections'].append({
                'title': 'Phân tích giao dịch thua lỗ',
                'type': 'losses',
                'content': analysis_results['loss_analysis']
            })
            
        # 6. Tối ưu hóa tham số
        if 'param_optimization' in analysis_results:
            report_data['sections'].append({
                'title': 'Tối ưu hóa tham số',
                'type': 'optimization',
                'content': analysis_results['param_optimization']
            })
        
        return report_data
        
    def _make_json_serializable(self, data):
        """
        Chuyển đổi tất cả các đối tượng trong dữ liệu thành các kiểu có thể serialize sang JSON
        
        Parameters:
        -----------
        data : Any
            Dữ liệu cần chuyển đổi
            
        Returns:
        --------
        Dữ liệu đã được chuyển đổi an toàn cho JSON serialization
        """
        if data is None:
            return None
            
        if isinstance(data, (str, int, float, bool)):
            return data
            
        if isinstance(data, pd.DataFrame):
            # Chuyển DataFrame thành list of dicts
            return data.to_dict(orient='records')
            
        if isinstance(data, np.ndarray):
            return data.tolist()
            
        if isinstance(data, pd.Series):
            return data.to_dict()
            
        if isinstance(data, np.int64) or isinstance(data, np.float64):
            return data.item()
        
        if isinstance(data, dict):
            # Xử lý từng item trong dict
            return {k: self._make_json_serializable(v) for k, v in data.items()}
            
        if isinstance(data, list) or isinstance(data, tuple):
            # Xử lý từng item trong list/tuple
            return [self._make_json_serializable(item) for item in data]
            
        # Các kiểu khác: chuyển thành string
        try:
            return str(data)
        except:
            return "Không thể chuyển đổi"
    
    def _generate_html_report(self, data):
        """Tạo báo cáo HTML từ dữ liệu đã chuẩn bị"""
        try:
            # Tạo template HTML cơ bản
            html = f"""
            <!DOCTYPE html>
            <html lang="vi">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>{data['title']}</title>
                <style>
                    body {{ 
                        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; 
                        margin: 0; 
                        padding: 20px;
                        background-color: #f5f5f5;
                        color: #333;
                    }}
                    .container {{ 
                        max-width: 1200px;
                        margin: 0 auto;
                        background-color: white;
                        padding: 20px;
                        border-radius: 8px;
                        box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    }}
                    header {{ 
                        text-align: center; 
                        margin-bottom: 30px;
                        padding-bottom: 20px;
                        border-bottom: 1px solid #eee;
                    }}
                    h1 {{ color: #2c3e50; }}
                    h2 {{ 
                        color: #3498db;
                        border-bottom: 1px solid #eee;
                        padding-bottom: 10px;
                        margin-top: 30px;
                    }}
                    table {{ 
                        width: 100%; 
                        border-collapse: collapse; 
                        margin: 20px 0;
                    }}
                    th, td {{ 
                        padding: 12px; 
                        text-align: left; 
                        border-bottom: 1px solid #ddd;
                    }}
                    th {{ 
                        background-color: #f2f2f2; 
                        color: #333;
                    }}
                    .metric-card {{
                        background-color: #f9f9f9;
                        padding: 15px;
                        margin-bottom: 10px;
                        border-left: 4px solid #3498db;
                        border-radius: 4px;
                    }}
                    .metric-name {{ 
                        font-weight: bold; 
                        margin-bottom: 5px;
                        color: #2c3e50;
                    }}
                    .metric-value {{ 
                        font-size: 24px; 
                        color: #3498db;
                    }}
                    .metric-desc {{ 
                        font-size: 14px; 
                        color: #7f8c8d;
                        margin-top: 5px;
                    }}
                    .recommendation {{
                        background-color: #eafaf1;
                        padding: 15px;
                        margin: 10px 0;
                        border-left: 4px solid #2ecc71;
                        border-radius: 4px;
                    }}
                    .recommendation-title {{ 
                        font-weight: bold; 
                        color: #27ae60;
                    }}
                    .generated-date {{ 
                        text-align: right; 
                        font-size: 14px;
                        color: #7f8c8d; 
                        margin-top: 30px;
                    }}
                    .rating-high {{ color: #27ae60; }}
                    .rating-medium {{ color: #f39c12; }}
                    .rating-low {{ color: #e74c3c; }}
                    .flex-container {{
                        display: flex;
                        flex-wrap: wrap;
                        gap: 20px;
                        margin-bottom: 20px;
                    }}
                    .flex-item {{
                        flex: 1 1 300px;
                    }}
                </style>
            </head>
            <body>
                <div class="container">
                    <header>
                        <h1>{data['title']}</h1>
                        <p>Khung thời gian: {data['timeframe']} | Chiến lược: {data['strategy']['name']}</p>
                    </header>
            """
            
            # Thêm các phần nội dung báo cáo
            for section in data.get('sections', []):
                html += self._render_section(section)
            
            # Kết thúc HTML
            html += f"""
                    <p class="generated-date">Báo cáo được tạo lúc: {data['generated_at']}</p>
                </div>
            </body>
            </html>
            """
            
            return html
            
        except Exception as e:
            logger.error(f"Error generating HTML template: {e}")
            return f"<html><body><h1>Lỗi khi tạo báo cáo</h1><p>{str(e)}</p></body></html>"
    
    def _render_section(self, section):
        """Render một phần báo cáo dựa trên loại của nó"""
        html = f"<h2>{section['title']}</h2>"
        
        try:
            section_type = section.get('type')
            content = section.get('content', {})
            
            if section_type == 'overview':
                html += self._render_overview_section(content)
            elif section_type == 'recommendations':
                html += self._render_recommendations_section(content)
            elif section_type == 'market_conditions':
                html += self._render_market_conditions_section(content)
            elif section_type == 'timing':
                html += self._render_timing_section(content)
            elif section_type == 'losses':
                html += self._render_losses_section(content)
            elif section_type == 'optimization':
                html += self._render_optimization_section(content)
            else:
                html += "<p>Nội dung không có sẵn cho phần này.</p>"
                
        except Exception as e:
            logger.error(f"Error rendering section {section.get('title')}: {e}")
            html += f"<p>Lỗi khi hiển thị nội dung phần này: {str(e)}</p>"
            
        return html
    
    def _render_overview_section(self, content):
        """Render phần tổng quan hiệu suất"""
        html = "<div class='flex-container'>"
        
        # Hiệu suất metrics
        html += "<div class='flex-item'>"
        html += "<h3>Metrics hiệu suất</h3>"
        
        perf_metrics = content.get('performance_metrics', {})
        if perf_metrics:
            for key, value in perf_metrics.items():
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">{self._format_metric_name(key)}</div>
                    <div class="metric-value">{self._format_metric_value(key, value)}</div>
                </div>
                """
        else:
            html += "<p>Không có dữ liệu metrics hiệu suất.</p>"
        html += "</div>"
        
        # Risk metrics
        html += "<div class='flex-item'>"
        html += "<h3>Metrics rủi ro</h3>"
        
        risk_metrics = content.get('risk_metrics', {})
        if risk_metrics:
            for key, value in risk_metrics.items():
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">{self._format_metric_name(key)}</div>
                    <div class="metric-value">{self._format_metric_value(key, value)}</div>
                </div>
                """
        else:
            html += "<p>Không có dữ liệu metrics rủi ro.</p>"
        html += "</div>"
        
        # Overall rating
        html += "<div class='flex-item'>"
        html += "<h3>Đánh giá tổng thể</h3>"
        
        rating = content.get('overall_rating', {})
        if rating:
            score = rating.get('score', 0)
            rating_text = rating.get('rating_text', 'Unknown')
            
            # Xác định màu sắc dựa trên điểm
            rating_class = 'rating-low'
            if score >= 70:
                rating_class = 'rating-high'
            elif score >= 50:
                rating_class = 'rating-medium'
                
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Điểm đánh giá</div>
                <div class="metric-value {rating_class}">{score}/100 ({rating_text})</div>
            </div>
            """
            
            # Hiển thị diễn giải
            interpretations = rating.get('interpretation', [])
            if interpretations:
                html += "<div class='metric-card'>"
                html += "<div class='metric-name'>Diễn giải</div>"
                html += "<ul>"
                for interp in interpretations:
                    html += f"<li>{interp}</li>"
                html += "</ul>"
                html += "</div>"
                
        else:
            html += "<p>Không có dữ liệu đánh giá tổng thể.</p>"
        html += "</div>"
        
        html += "</div>"  # End flex-container
        return html
    
    def _render_recommendations_section(self, content):
        """Render phần khuyến nghị"""
        html = ""
        
        items = content.get('items', [])
        if items:
            for item in items:
                category = item.get('category', 'Chung')
                issue = item.get('issue', '')
                recommendation = item.get('recommendation', '')
                
                html += f"""
                <div class="recommendation">
                    <div class="recommendation-title">{category}</div>
                    <p><strong>Vấn đề:</strong> {issue}</p>
                    <p><strong>Khuyến nghị:</strong> {recommendation}</p>
                </div>
                """
        else:
            html += "<p>Không có khuyến nghị nào.</p>"
            
        return html
    
    def _render_market_conditions_section(self, content):
        """Render phần phân tích điều kiện thị trường"""
        html = ""
        
        # Điều kiện thị trường tốt nhất
        best = content.get('best_market_condition', {})
        worst = content.get('worst_market_condition', {})
        
        if best or worst:
            html += "<div class='flex-container'>"
            
            # Best condition
            if best:
                html += "<div class='flex-item'>"
                html += "<h3>Điều kiện thị trường tốt nhất</h3>"
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">Điều kiện</div>
                    <div class="metric-value">{best.get('condition', 'N/A')}</div>
                    <div class="metric-desc">
                        <p>Số giao dịch: {best.get('trade_count', 0)}</p>
                        <p>Tỷ lệ thắng: {best.get('win_rate', 0)*100:.1f}%</p>
                        <p>Lợi nhuận trung bình: {best.get('avg_return', 0):.2f}%</p>
                    </div>
                </div>
                """
                html += "</div>"
                
            # Worst condition
            if worst:
                html += "<div class='flex-item'>"
                html += "<h3>Điều kiện thị trường kém nhất</h3>"
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">Điều kiện</div>
                    <div class="metric-value">{worst.get('condition', 'N/A')}</div>
                    <div class="metric-desc">
                        <p>Số giao dịch: {worst.get('trade_count', 0)}</p>
                        <p>Tỷ lệ thắng: {worst.get('win_rate', 0)*100:.1f}%</p>
                        <p>Lợi nhuận trung bình: {worst.get('avg_return', 0):.2f}%</p>
                    </div>
                </div>
                """
                html += "</div>"
                
            html += "</div>"  # End flex-container
        
        # Bảng phân tích theo điều kiện thị trường
        performance_by_condition = content.get('performance_by_condition', [])
        if performance_by_condition:
            html += "<h3>Hiệu suất theo điều kiện thị trường</h3>"
            html += """
            <table>
                <tr>
                    <th>Điều kiện</th>
                    <th>Số giao dịch</th>
                    <th>Tỷ lệ thắng</th>
                    <th>Lợi nhuận trung bình</th>
                </tr>
            """
            
            for condition in performance_by_condition:
                html += f"""
                <tr>
                    <td>{condition.get('condition', 'N/A')}</td>
                    <td>{condition.get('trade_count', 0)}</td>
                    <td>{condition.get('win_rate', 0)*100:.1f}%</td>
                    <td>{condition.get('avg_return', 0):.2f}%</td>
                </tr>
                """
                
            html += "</table>"
        
        return html
    
    def _render_timing_section(self, content):
        """Render phần phân tích thời gian giao dịch"""
        html = ""
        
        # Thời gian nắm giữ tối ưu
        optimal_hold = content.get('optimal_hold_time', {})
        if optimal_hold:
            html += "<div class='metric-card'>"
            html += "<div class='metric-name'>Thời gian nắm giữ tối ưu</div>"
            html += f"<div class='metric-value'>{optimal_hold.get('category', 'N/A')}</div>"
            html += f"<div class='metric-desc'>Lợi nhuận trung bình: {optimal_hold.get('avg_return', 0):.2f}%</div>"
            html += "</div>"
        
        # Bảng phân tích theo thời gian nắm giữ
        performance_by_holdtime = content.get('performance_by_holdtime', [])
        if performance_by_holdtime:
            html += "<h3>Hiệu suất theo thời gian nắm giữ</h3>"
            html += """
            <table>
                <tr>
                    <th>Thời gian nắm giữ</th>
                    <th>Số giao dịch</th>
                    <th>Tỷ lệ thắng</th>
                    <th>Lợi nhuận trung bình</th>
                </tr>
            """
            
            for holdtime in performance_by_holdtime:
                html += f"""
                <tr>
                    <td>{holdtime.get('category', 'N/A')}</td>
                    <td>{holdtime.get('trade_count', 0)}</td>
                    <td>{holdtime.get('win_rate', 0)*100:.1f}%</td>
                    <td>{holdtime.get('avg_return', 0):.2f}%</td>
                </tr>
                """
                
            html += "</table>"
            
        # Phân tích theo thời điểm trong ngày
        hourly_analysis = content.get('hourly_analysis', {})
        if hourly_analysis:
            best_hour = hourly_analysis.get('best_hour', {})
            worst_hour = hourly_analysis.get('worst_hour', {})
            
            if best_hour or worst_hour:
                html += "<div class='flex-container'>"
                
                # Best hour
                if best_hour:
                    html += "<div class='flex-item'>"
                    html += "<h3>Giờ giao dịch tốt nhất</h3>"
                    html += f"""
                    <div class="metric-card">
                        <div class="metric-name">Giờ</div>
                        <div class="metric-value">{best_hour.get('hour', 'N/A')}</div>
                        <div class="metric-desc">
                            <p>Số giao dịch: {best_hour.get('trade_count', 0)}</p>
                            <p>Tỷ lệ thắng: {best_hour.get('win_rate', 0)*100:.1f}%</p>
                            <p>Lợi nhuận trung bình: {best_hour.get('avg_return', 0):.2f}%</p>
                        </div>
                    </div>
                    """
                    html += "</div>"
                    
                # Worst hour
                if worst_hour:
                    html += "<div class='flex-item'>"
                    html += "<h3>Giờ giao dịch kém nhất</h3>"
                    html += f"""
                    <div class="metric-card">
                        <div class="metric-name">Giờ</div>
                        <div class="metric-value">{worst_hour.get('hour', 'N/A')}</div>
                        <div class="metric-desc">
                            <p>Số giao dịch: {worst_hour.get('trade_count', 0)}</p>
                            <p>Tỷ lệ thắng: {worst_hour.get('win_rate', 0)*100:.1f}%</p>
                            <p>Lợi nhuận trung bình: {worst_hour.get('avg_return', 0):.2f}%</p>
                        </div>
                    </div>
                    """
                    html += "</div>"
                    
                html += "</div>"  # End flex-container
                
        return html
    
    def _render_losses_section(self, content):
        """Render phần phân tích thua lỗ"""
        html = ""
        
        # Thống kê cơ bản
        stats = content.get('stats', {})
        if stats:
            html += "<div class='flex-container'>"
            
            # Tổng quan thua lỗ
            html += "<div class='flex-item'>"
            html += "<h3>Tổng quan thua lỗ</h3>"
            
            # Số lượng giao dịch thua
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Số giao dịch thua</div>
                <div class="metric-value">{stats.get('count', 0)}</div>
                <div class="metric-desc">Chiếm {stats.get('loss_rate', 0)*100:.1f}% tổng giao dịch</div>
            </div>
            """
            
            # Chuỗi thua dài nhất
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Chuỗi thua dài nhất</div>
                <div class="metric-value">{stats.get('consecutive_losses', 0)}</div>
                <div class="metric-desc">Số giao dịch thua lỗ liên tiếp</div>
            </div>
            """
            html += "</div>"
            
            # Số liệu thua lỗ
            html += "<div class='flex-item'>"
            html += "<h3>Số liệu thua lỗ</h3>"
            
            # Tỷ lệ thua lỗ trung bình
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Tỷ lệ thua lỗ trung bình</div>
                <div class="metric-value">{stats.get('avg_loss_percent', 0):.2f}%</div>
                <div class="metric-desc">Tỷ lệ thua lỗ trung bình trên mỗi giao dịch</div>
            </div>
            
            <div class="metric-card">
                <div class="metric-name">Thua lỗ lớn nhất</div>
                <div class="metric-value">{stats.get('max_loss_percent', 0):.2f}%</div>
                <div class="metric-desc">Giao dịch thua lỗ nghiêm trọng nhất</div>
            </div>
            """
            html += "</div>"
            html += "</div>"  # End flex-container
            
        # Thông tin về mẫu thua lỗ
        loss_patterns = content.get('loss_patterns', [])
        if loss_patterns:
            html += "<h3>Mẫu thua lỗ phát hiện được</h3>"
            
            for pattern in loss_patterns:
                html += f"""
                <div class="recommendation">
                    <div class="recommendation-title">{pattern.get('pattern', 'Mẫu thua lỗ')}</div>
                    <p>{pattern.get('description', '')}</p>
                    <p><strong>Đề xuất:</strong> {pattern.get('suggestion', '')}</p>
                </div>
                """
        
        # Phân tích thời gian nắm giữ và thua lỗ
        hold_time_analysis = content.get('hold_time_analysis', {})
        if hold_time_analysis:
            html += "<h3>Phân tích thời gian nắm giữ và thua lỗ</h3>"
            
            html += "<div class='flex-container'>"
            html += "<div class='flex-item'>"
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Thời gian nắm giữ trung bình cho giao dịch thua</div>
                <div class="metric-value">{hold_time_analysis.get('losing_hold_mean', 0):.2f} giờ</div>
            </div>
            """
            html += "</div>"
            
            html += "<div class='flex-item'>"
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Thời gian nắm giữ trung bình cho giao dịch thắng</div>
                <div class="metric-value">{hold_time_analysis.get('winning_hold_mean', 0):.2f} giờ</div>
            </div>
            """
            html += "</div>"
            html += "</div>"
            
            # Thêm thông tin về thời gian nắm giữ có tỷ lệ thua cao nhất
            if 'worst_hold_time' in hold_time_analysis:
                html += f"""
                <div class="recommendation">
                    <div class="recommendation-title">Thời gian nắm giữ có tỷ lệ thua cao</div>
                    <p>Giao dịch với thời gian nắm giữ <strong>{hold_time_analysis.get('worst_hold_time', 'N/A')}</strong> có tỷ lệ thua cao nhất ({hold_time_analysis.get('worst_hold_time_rate', 0)*100:.1f}% các giao dịch thua).</p>
                    <p>Xem xét đặc biệt các giao dịch với thời gian nắm giữ này và điều chỉnh chiến lược phù hợp.</p>
                </div>
                """
            
        return html
    
    def _render_optimization_section(self, content):
        """Render phần tối ưu hóa tham số"""
        html = ""
        
        if not content.get('success'):
            message = content.get('message', 'Không có đủ dữ liệu để tối ưu hóa tham số.')
            html += f"<p>{message}</p>"
            return html
        
        # Hiển thị tham số hiện tại và đề xuất
        current_params = content.get('current_params', {})
        recommended_params = content.get('recommended_params', {})
        
        html += "<div class='flex-container'>"
        
        # Tham số hiện tại
        html += "<div class='flex-item'>"
        html += "<h3>Tham số hiện tại</h3>"
        
        if current_params:
            for key, value in current_params.items():
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">{self._format_param_name(key)}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """
        else:
            html += "<p>Không có thông tin về tham số hiện tại.</p>"
            
        html += "</div>"
        
        # Tham số đề xuất
        html += "<div class='flex-item'>"
        html += "<h3>Tham số đề xuất</h3>"
        
        if recommended_params:
            for key, value in recommended_params.items():
                html += f"""
                <div class="metric-card">
                    <div class="metric-name">{self._format_param_name(key)}</div>
                    <div class="metric-value">{value}</div>
                </div>
                """
        else:
            html += "<p>Không có tham số được đề xuất.</p>"
            
        html += "</div>"
        html += "</div>"  # End flex-container
        
        # Phần cải thiện dự kiến
        improvement = content.get('improvement', {})
        if improvement:
            html += "<h3>Cải thiện dự kiến</h3>"
            
            html += "<div class='flex-container'>"
            
            # Current PnL
            html += "<div class='flex-item'>"
            html += f"""
            <div class="metric-card">
                <div class="metric-name">PnL hiện tại</div>
                <div class="metric-value">{improvement.get('current_pnl', 0):.2f} USDT</div>
            </div>
            """
            html += "</div>"
            
            # Estimated PnL
            html += "<div class='flex-item'>"
            html += f"""
            <div class="metric-card">
                <div class="metric-name">PnL ước tính với tham số mới</div>
                <div class="metric-value">{improvement.get('estimated_pnl', 0):.2f} USDT</div>
            </div>
            """
            html += "</div>"
            
            # Improvement percentage
            html += "<div class='flex-item'>"
            
            pnl_increase_percent = improvement.get('pnl_increase_percent', 0)
            
            # Phân loại màu sắc theo mức cải thiện
            percent_class = "rating-low"
            if pnl_increase_percent >= 15:
                percent_class = "rating-high"
            elif pnl_increase_percent >= 5:
                percent_class = "rating-medium"
                
            html += f"""
            <div class="metric-card">
                <div class="metric-name">Cải thiện dự kiến</div>
                <div class="metric-value {percent_class}">{pnl_increase_percent:.2f}%</div>
                <div class="metric-desc">Tương đương {improvement.get('pnl_increase', 0):.2f} USDT</div>
            </div>
            """
            html += "</div>"
            
            html += "</div>"  # End flex-container
        
        # Phần giải thích
        explanation = content.get('explanation', [])
        if explanation:
            html += "<h3>Giải thích</h3>"
            html += "<div class='recommendation'>"
            html += "<ul>"
            for exp in explanation:
                html += f"<li>{exp}</li>"
            html += "</ul>"
            html += "</div>"
        
        return html
    
    def _format_metric_name(self, key):
        """Format tên metric để hiển thị"""
        # Chuyển đổi snake_case thành title case
        formatted = key.replace('_', ' ').title()
        
        # Xử lý các trường hợp đặc biệt
        if key == 'profit_factor':
            return 'Profit Factor'
        elif key == 'max_drawdown':
            return 'Drawdown Tối Đa'
        elif key == 'sharpe_ratio':
            return 'Sharpe Ratio'
        elif key == 'win_rate':
            return 'Tỷ Lệ Thắng'
        elif key == 'total_pnl':
            return 'Tổng Lãi/Lỗ'
        elif key == 'total_trades':
            return 'Tổng Số Giao Dịch'
        
        return formatted
    
    def _format_metric_value(self, key, value):
        """Format giá trị metric để hiển thị"""
        if isinstance(value, (int, float, np.integer, np.floating)):
            # Định dạng theo loại metric
            if key in ['win_rate']:
                return f"{value * 100:.1f}%"
            elif key in ['max_drawdown']:
                return f"{value:.2f}%"
            elif key in ['total_pnl']:
                return f"{value:.2f} USDT"
            elif key in ['sharpe_ratio', 'profit_factor']:
                return f"{value:.2f}"
            elif key in ['total_trades']:
                return f"{int(value)}"
            else:
                return f"{value:.2f}" if isinstance(value, float) else f"{value}"
        return str(value)
    
    def _format_param_name(self, key):
        """Format tên tham số để hiển thị"""
        # Chuyển đổi snake_case thành title case
        formatted = key.replace('_', ' ').title()
        
        # Xử lý các trường hợp đặc biệt
        if key == 'short_window':
            return 'MA Ngắn'
        elif key == 'long_window':
            return 'MA Dài'
        elif key == 'period':
            return 'Chu kỳ RSI'
        elif key == 'overbought':
            return 'Ngưỡng Quá Mua'
        elif key == 'oversold':
            return 'Ngưỡng Quá Bán'
        
        return formatted
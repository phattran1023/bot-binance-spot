import os
import json
from datetime import datetime
from utils.logger import logger

class ReportGenerator:
    """Tạo báo cáo dựa trên kết quả phân tích nâng cao"""
    
    def __init__(self):
        self.reports_dir = "reports"
        os.makedirs(self.reports_dir, exist_ok=True)
    
    def generate_report(self, analysis_results, symbol, timeframe, strategy_name):
        """Tạo báo cáo nâng cao về hiệu suất chiến lược"""
        if not analysis_results or not analysis_results.get('success'):
            return {
                'success': False,
                'message': 'Không có đủ dữ liệu để tạo báo cáo nâng cao'
            }
        
        try:
            # Tạo tên file báo cáo
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            report_file = os.path.join(self.reports_dir, f"advanced_report_{symbol}_{strategy_name}_{timestamp}.html")
            
            # Tạo nội dung báo cáo HTML
            html_content = self._generate_html_report(analysis_results, symbol, timeframe, strategy_name)
            
            # Lưu báo cáo
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(html_content)
                
            # Tạo file dữ liệu JSON kèm theo
            json_file = os.path.join(self.reports_dir, f"advanced_data_{symbol}_{strategy_name}_{timestamp}.json")
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(analysis_results, f, indent=4, ensure_ascii=False)
                
            return {
                'success': True,
                'report_path': report_file,
                'json_path': json_file
            }
        
        except Exception as e:
            logger.error(f"Error generating advanced report: {e}")
            return {
                'success': False,
                'message': f'Lỗi khi tạo báo cáo: {str(e)}'
            }
    
    def _generate_html_report(self, analysis_results, symbol, timeframe, strategy_name):
        """Tạo báo cáo HTML từ kết quả phân tích"""
        # Chuẩn bị dữ liệu cần thiết cho báo cáo
        market_perf = analysis_results.get('market_performance', {})
        timing = analysis_results.get('timing_analysis', {})
        loss = analysis_results.get('loss_analysis', {})
        param_opt = analysis_results.get('param_optimization', {})
        future = analysis_results.get('future_performance', {})
        recommendations = analysis_results.get('recommendations', [])
        
        # Xây dựng HTML
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Báo cáo phân tích nâng cao: {symbol} - {strategy_name}</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 20px; }}
                .header {{ background-color: #4CAF50; color: white; padding: 20px; text-align: center; }}
                .section {{ margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }}
                .subsection {{ margin: 15px 0; }}
                table {{ border-collapse: collapse; width: 100%; }}
                th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
                th {{ background-color: #f2f2f2; }}
                tr:nth-child(even) {{ background-color: #f9f9f9; }}
                .recommendation {{ background-color: #fff3cd; padding: 10px; margin: 10px 0; border-left: 5px solid #ffc107; }}
                .positive {{ color: green; }}
                .negative {{ color: red; }}
                .neutral {{ color: #007bff; }}
            </style>
        </head>
        <body>
            <div class="header">
                <h1>Báo cáo phân tích nâng cao</h1>
                <h2>{symbol} - {strategy_name} - {timeframe}</h2>
                <p>Ngày tạo: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
            </div>
            
            <div class="section">
                <h2>Tóm tắt khuyến nghị</h2>
        """
        
        # Thêm các khuyến nghị vào báo cáo
        if recommendations:
            for rec in recommendations:
                html += f"""
                <div class="recommendation">
                    <h3>{rec['category']}: {rec['issue']}</h3>
                    <p><strong>Khuyến nghị:</strong> {rec['recommendation']}</p>
                </div>
                """
        else:
            html += "<p>Không có khuyến nghị cụ thể cho chiến lược này.</p>"
        
        # Thêm phần phân tích điều kiện thị trường
        html += f"""
            </div>
            
            <div class="section">
                <h2>Phân tích điều kiện thị trường</h2>
        """
        
        if market_perf and 'volatility_analysis' in market_perf:
            html += """
                <table>
                    <tr>
                        <th>Điều kiện biến động</th>
                        <th>Lợi nhuận trung bình</th>
                        <th>Tỷ lệ thắng</th>
                        <th>Số giao dịch</th>
                    </tr>
            """
            
            for vol in market_perf['volatility_analysis']:
                # Xác định màu sắc dựa trên lợi nhuận
                profit_class = "positive" if vol['mean'] > 0 else "negative"
                
                html += f"""
                    <tr>
                        <td>{vol['volatility_category']}</td>
                        <td class="{profit_class}">{vol['mean']:.2f}%</td>
                        <td>{vol['win_rate']:.1%}</td>
                        <td>{int(vol['count'])}</td>
                    </tr>
                """
                
            html += """
                </table>
            """
            
            # Thêm điều kiện tốt nhất và tệ nhất
            best = market_perf.get('best_market_condition', {})
            worst = market_perf.get('worst_market_condition', {})
            
            html += f"""
                <div class="subsection">
                    <h3>Điều kiện tốt nhất</h3>
                    <p>Chiến lược hoạt động tốt nhất trong điều kiện: <strong>{best.get('condition', '')}</strong></p>
                    <p>Lợi nhuận trung bình: <span class="positive">{best.get('avg_return', 0):.2f}%</span></p>
                    <p>Tỷ lệ thắng: {best.get('win_rate', 0):.1%}</p>
                </div>
                
                <div class="subsection">
                    <h3>Điều kiện tệ nhất</h3>
                    <p>Chiến lược hoạt động kém nhất trong điều kiện: <strong>{worst.get('condition', '')}</strong></p>
                    <p>Lợi nhuận trung bình: <span class="negative">{worst.get('avg_return', 0):.2f}%</span></p>
                    <p>Tỷ lệ thắng: {worst.get('win_rate', 0):.1%}</p>
                </div>
            """
        else:
            html += "<p>Không có đủ dữ liệu để phân tích điều kiện thị trường.</p>"
        
        # Thêm phân tích thời gian giao dịch
        html += f"""
            </div>
            
            <div class="section">
                <h2>Phân tích thời gian giao dịch</h2>
        """
        
        if timing and 'hour_performance' in timing:
            # Biểu đồ hiệu suất theo giờ
            best_time = timing.get('best_trading_time', {})
            worst_time = timing.get('worst_trading_time', {})
            
            html += f"""
                <div class="subsection">
                    <h3>Thời gian giao dịch tốt nhất</h3>
                    <p>Giờ tốt nhất: <strong>{best_time.get('hour', '')}:00</strong></p>
                    <p>Lợi nhuận trung bình: <span class="positive">{best_time.get('avg_return', 0):.2f}%</span></p>
                </div>
                
                <div class="subsection">
                    <h3>Thời gian giao dịch tệ nhất</h3>
                    <p>Giờ tệ nhất: <strong>{worst_time.get('hour', '')}:00</strong></p>
                    <p>Lợi nhuận trung bình: <span class="negative">{worst_time.get('avg_return', 0):.2f}%</span></p>
                </div>
            """
            
            # Thêm thông tin thời gian nắm giữ tối ưu
            optimal_hold = timing.get('optimal_hold_time', {})
            if optimal_hold:
                html += f"""
                <div class="subsection">
                    <h3>Thời gian nắm giữ tối ưu</h3>
                    <p>Khoảng thời gian tối ưu: <strong>{optimal_hold.get('category', '')}</strong></p>
                    <p>Lợi nhuận trung bình: <span class="positive">{optimal_hold.get('avg_return', 0):.2f}%</span></p>
                    <p>Số giao dịch: {optimal_hold.get('trade_count', 0)}</p>
                </div>
                """
        else:
            html += "<p>Không có đủ dữ liệu để phân tích thời gian giao dịch.</p>"
        
        # Thêm phân tích giao dịch thua lỗ
        html += f"""
            </div>
            
            <div class="section">
                <h2>Phân tích giao dịch thua lỗ</h2>
        """
        
        if loss and 'stats' in loss:
            loss_stats = loss['stats']
            html += f"""
                <p>Số giao dịch thua: <strong>{loss_stats.get('count', 0)}</strong></p>
                <p>Tỷ lệ lỗ trung bình: <span class="negative">{loss_stats.get('avg_loss_percent', 0):.2f}%</span></p>
                <p>Tỷ lệ lỗ lớn nhất: <span class="negative">{loss_stats.get('max_loss_percent', 0):.2f}%</span></p>
                <p>Chuỗi thua liên tiếp dài nhất: <strong>{loss_stats.get('consecutive_losses', 0)}</strong></p>
                
                <div class="subsection">
                    <h3>Đề xuất cải thiện</h3>
            """
            
            loss_recs = loss.get('recommendations', [])
            if loss_recs:
                for rec in loss_recs:
                    html += f"""
                    <div class="recommendation">
                        <h4>{rec['issue']}</h4>
                        <p>{rec['description']}</p>
                        <p><strong>Đề xuất:</strong> {rec['suggestion']}</p>
                    </div>
                    """
            else:
                html += "<p>Không có đề xuất cụ thể để giảm thiểu giao dịch thua lỗ.</p>"
                
            html += "</div>"
        else:
            html += "<p>Không có đủ dữ liệu để phân tích giao dịch thua lỗ.</p>"
        
        # Thêm phần tối ưu hóa tham số
        html += f"""
            </div>
            
            <div class="section">
                <h2>Tối ưu hóa tham số</h2>
        """
        
        if param_opt and param_opt.get('success'):
            current = param_opt.get('current_params', {})
            recommended = param_opt.get('recommended_params', {})
            improvement = param_opt.get('improvement', {})
            
            html += f"""
                <div class="subsection">
                    <h3>Tham số hiện tại</h3>
                    <ul>
            """
            
            for key, value in current.items():
                html += f"<li><strong>{key}:</strong> {value}</li>"
                
            html += f"""
                    </ul>
                </div>
                
                <div class="subsection">
                    <h3>Tham số đề xuất</h3>
                    <ul>
            """
            
            for key, value in recommended.items():
                html += f"<li><strong>{key}:</strong> {value}</li>"
                
            html += f"""
                    </ul>
                </div>
                
                <div class="subsection">
                    <h3>Cải thiện dự kiến</h3>
                    <p>PnL hiện tại: <span class="{('positive' if improvement.get('current_pnl', 0) > 0 else 'negative')}">{improvement.get('current_pnl', 0):.2f}</span></p>
                    <p>PnL dự kiến: <span class="{('positive' if improvement.get('estimated_pnl', 0) > 0 else 'negative')}">{improvement.get('estimated_pnl', 0):.2f}</span></p>
                    <p>Tăng: <span class="positive">{improvement.get('pnl_increase', 0):.2f} ({improvement.get('pnl_increase_percent', 0):.2f}%)</span></p>
                </div>
            """
        else:
            html += f"""
                <p>{param_opt.get('message', 'Không có đủ dữ liệu để tối ưu hóa tham số.')}</p>
            """
        
        # Thêm phần dự đoán hiệu suất tương lai
        html += f"""
            </div>
            
            <div class="section">
                <h2>Dự đoán hiệu suất tương lai</h2>
        """
        
        if future and 'next_30_days' in future:
            next_30 = future['next_30_days']
            
            html += f"""
                <div class="subsection">
                    <h3>Dự đoán 30 ngày tới</h3>
                    <p>Tỷ lệ thắng dự kiến: <strong>{next_30.get('estimated_win_rate', 0):.1%}</strong></p>
                    <p>Lợi nhuận trung bình/giao dịch: <span class="{('positive' if next_30.get('estimated_avg_return_per_trade', 0) > 0 else 'negative')}">{next_30.get('estimated_avg_return_per_trade', 0):.2f}</span></p>
                    <p>Số giao dịch dự kiến: <strong>{next_30.get('estimated_trades', 0)}</strong></p>
                    <p>Độ tin cậy: <strong>{next_30.get('confidence', 0):.0%}</strong></p>
                </div>
                
                <div class="subsection">
                    <h3>Kịch bản thị trường</h3>
                    <table>
                        <tr>
                            <th>Kịch bản</th>
                            <th>Xác suất</th>
                            <th>Tỷ lệ thắng</th>
                            <th>Lợi nhuận TB/giao dịch</th>
                        </tr>
            """
            
            for scenario in future.get('market_scenarios', []):
                profit_class = "positive" if scenario.get('avg_return', 0) > 0 else "negative"
                
                html += f"""
                        <tr>
                            <td>{scenario.get('scenario', '')}</td>
                            <td>{scenario.get('probability', 0):.0%}</td>
                            <td>{scenario.get('win_rate', 0):.1%}</td>
                            <td class="{profit_class}">{scenario.get('avg_return', 0):.2f}</td>
                        </tr>
                """
                
            html += """
                    </table>
                </div>
            """
            
            # Thêm đánh giá rủi ro nếu có
            if 'risk_assessment' in future:
                risk_class = ""
                if future['risk_assessment'] == "Thấp":
                    risk_class = "positive" 
                elif future['risk_assessment'] == "Cao":
                    risk_class = "negative"
                else:
                    risk_class = "neutral"
                    
                html += f"""
                <div class="subsection">
                    <h3>Đánh giá rủi ro</h3>
                    <p>Mức độ rủi ro: <span class="{risk_class}"><strong>{future.get('risk_assessment')}</strong></span></p>
                </div>
                """
                
        else:
            html += "<p>Không có đủ dữ liệu để dự đoán hiệu suất tương lai.</p>"
        
        # Kết thúc HTML
        html += """
            </div>
            
            <div class="footer" style="text-align: center; margin-top: 30px; padding: 10px; color: #777;">
                <p>© Bot Trading - Báo cáo phân tích nâng cao</p>
                <p>Lưu ý: Các dự đoán và đề xuất chỉ mang tính tham khảo</p>
            </div>
        </body>
        </html>
        """
        
        return html
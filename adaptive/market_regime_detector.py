import pandas as pd
import numpy as np
from scipy import stats
from sklearn.cluster import KMeans
from utils.logger import logger

class MarketRegimeDetector:
    """
    Phát hiện giai đoạn thị trường hiện tại dựa trên nhiều chỉ báo
    và phân loại thành các trạng thái riêng biệt (ví dụ: tăng, giảm, sideway, biến động...)
    """
    
    def __init__(self, n_regimes=3, window_size=30):
        """
        Khởi tạo bộ phát hiện giai đoạn thị trường
        
        Parameters:
        -----------
        n_regimes : int, default=3
            Số lượng giai đoạn thị trường muốn phân loại
            
        window_size : int, default=30
            Kích thước cửa sổ dùng để tính toán các chỉ báo
        """
        self.n_regimes = n_regimes
        self.window_size = window_size
        self.current_regime = None
        self.regime_model = None
        self.regime_names = {}
        self.regime_params = {}
        self.trained = False
    
    def fit(self, historical_data):
        """
        Xây dựng mô hình phát hiện giai đoạn thị trường dựa trên dữ liệu lịch sử
        
        Parameters:
        -----------
        historical_data : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV lịch sử với các cột:
            timestamp, open, high, low, close, volume
            
        Returns:
        --------
        bool
            True nếu huấn luyện thành công, ngược lại False
        """
        try:
            # Giảm yêu cầu số lượng mẫu tối thiểu
            min_samples = max(self.window_size * 2, 60)  # Tối thiểu 60 mẫu hoặc 2 lần window_size
            
            if not isinstance(historical_data, pd.DataFrame) or len(historical_data) < min_samples:
                logger.error(f"Không đủ dữ liệu để huấn luyện mô hình phát hiện giai đoạn thị trường. Cần ít nhất {min_samples} mẫu, có {len(historical_data) if isinstance(historical_data, pd.DataFrame) else 0}")
                return False
            
            # Đảm bảo tất cả các cột cần thiết đều tồn tại
            required_columns = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
            for col in required_columns:
                if col not in historical_data.columns:
                    logger.error(f"Thiếu cột {col} trong dữ liệu")
                    return False
            
            # Chuẩn bị dữ liệu
            data = self._prepare_data(historical_data)
            
            if data is None or len(data) < max(self.n_regimes * 2, 30):  # Giảm yêu cầu
                logger.error(f"Không đủ dữ liệu sau khi xử lý: có {len(data) if data is not None else 0} mẫu")
                return False
            
            # Huấn luyện mô hình KMeans
            features = data[['volatility', 'trend', 'momentum', 'volume_trend', 'rsi']].values
            
            # Xử lý các giá trị NaN và Inf
            features = np.nan_to_num(features, nan=0.0, posinf=100.0, neginf=-100.0)
            
            # Chuẩn hóa dữ liệu
            try:
                features_mean = np.mean(features, axis=0)
                features_std = np.std(features, axis=0)
                features_std = np.where(features_std < 1e-10, 1.0, features_std)  # Tránh chia cho 0
                features_normalized = (features - features_mean) / features_std
                
                # Xử lý lại các giá trị bất thường sau khi chuẩn hóa
                features_normalized = np.nan_to_num(features_normalized, nan=0.0, posinf=5.0, neginf=-5.0)
            except Exception as e:
                logger.error(f"Lỗi khi chuẩn hóa dữ liệu: {e}")
                # Sử dụng dữ liệu gốc nếu chuẩn hóa thất bại
                features_normalized = features
            
            # Giảm số lượng cụm nếu không đủ dữ liệu
            adjusted_n_regimes = min(self.n_regimes, len(data) // 15)
            if adjusted_n_regimes < self.n_regimes:
                logger.warning(f"Giảm số lượng giai đoạn từ {self.n_regimes} xuống {adjusted_n_regimes} do không đủ dữ liệu")
                self.n_regimes = max(2, adjusted_n_regimes)  # Tối thiểu 2 giai đoạn
            
            # Áp dụng KMeans
            try:
                self.regime_model = KMeans(n_clusters=self.n_regimes, random_state=42, n_init=10)
                labels = self.regime_model.fit_predict(features_normalized)
                data['regime'] = labels
                
                # Đặt tên cho các giai đoạn thị trường
                self._name_regimes(data)
                
                # Tạo tham số tối ưu cho mỗi giai đoạn
                self._create_regime_parameters(data)
                
                self.trained = True
                logger.info(f"Đã huấn luyện thành công mô hình phát hiện giai đoạn thị trường với {self.n_regimes} giai đoạn")
                
                return True
            except Exception as e:
                logger.error(f"Lỗi khi huấn luyện KMeans: {e}")
                return False
                
        except Exception as e:
            logger.error(f"Lỗi khi huấn luyện mô hình phát hiện giai đoạn thị trường: {e}")
            return False
    
    def predict(self, recent_data):
        """
        Dự đoán giai đoạn thị trường từ dữ liệu gần đây
        
        Parameters:
        -----------
        recent_data : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV gần đây (ít nhất window_size mẫu)
            
        Returns:
        --------
        dict
            Thông tin về giai đoạn thị trường hiện tại
        """
        try:
            if not self.trained or self.regime_model is None:
                logger.warning("Mô hình chưa được huấn luyện")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': 'Mô hình chưa được huấn luyện'}
            
            if not isinstance(recent_data, pd.DataFrame):
                logger.warning(f"Dữ liệu không phải là DataFrame: {type(recent_data)}")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': 'Dữ liệu không đúng định dạng'}
                
            if len(recent_data) < self.window_size:
                logger.warning(f"Không đủ dữ liệu: có {len(recent_data)}, cần {self.window_size}")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': f'Không đủ dữ liệu: có {len(recent_data)}, cần {self.window_size}'}
            
            # Chuẩn bị dữ liệu
            logger.info(f"Chuẩn bị dữ liệu với {len(recent_data)} mẫu")
            data = self._prepare_data(recent_data)
            
            if data is None:
                logger.warning("_prepare_data trả về None")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': 'Lỗi xử lý dữ liệu'}
                
            if len(data) == 0:
                logger.warning("Không có dữ liệu sau khi xử lý")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': 'Không có dữ liệu sau khi xử lý'}
            
            # Log columns sau khi xử lý
            logger.info(f"Columns sau khi xử lý: {data.columns.tolist()}")
            
            # Kiểm tra xem có đủ các cột cần thiết không
            required_features = ['volatility', 'trend', 'momentum', 'volume_trend', 'rsi']
            missing_features = [feat for feat in required_features if feat not in data.columns]
            if missing_features:
                logger.warning(f"Thiếu các cột cần thiết: {missing_features}")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': f'Thiếu các cột cần thiết: {missing_features}'}
            
            # Lấy dữ liệu mới nhất
            latest_features = data[required_features].iloc[-1].values.reshape(1, -1)
            logger.info(f"Đặc trưng mới nhất: {latest_features}")
            
            # Chuẩn hóa dữ liệu
            try:
                latest_features_normalized = (latest_features - np.mean(latest_features)) / np.std(latest_features)
            except Exception as e:
                logger.error(f"Lỗi khi chuẩn hóa dữ liệu: {e}")
                return {'regime': None, 'regime_name': 'Unknown', 'confidence': 0, 'error': f'Lỗi chuẩn hóa dữ liệu: {str(e)}'}
            
            # Thay thế phương pháp dự đoán đơn thuần bằng ensemble approach
            regime_predictions = self._ensemble_predict(latest_features_normalized)
            regime = regime_predictions['regime']
            confidence = regime_predictions['confidence']
            
            # Cập nhật giai đoạn hiện tại
            self.current_regime = regime
            
            return {
                'regime': regime,
                'regime_name': self.regime_names.get(regime, f"Regime {regime}"),
                'confidence': confidence,
                'parameters': self.regime_params.get(regime, {}),
                'description': self._get_regime_description(regime)
            }
            
        except Exception as e:
            logger.error(f"Lỗi khi dự đoán giai đoạn thị trường: {e}")
            return {'regime': None, 'regime_name': 'Error', 'confidence': 0, 'error': f'Lỗi dự đoán giai đoạn: {str(e)}'}
            
    def _ensemble_predict(self, features):
        """Sử dụng nhiều phương pháp để cải thiện độ tin cậy"""
        predictions = {}
        confidences = []
        
        # Phương pháp 1: KMeans clustering (phương pháp chính)
        kmeans_regime = int(self.regime_model.predict(features)[0])
        centroid_distances = self.regime_model.transform(features)
        kmeans_confidence = 1.0 / (1.0 + centroid_distances[0][kmeans_regime])
        kmeans_confidence = min(max(kmeans_confidence, 0), 1)
        predictions[kmeans_regime] = predictions.get(kmeans_regime, 0) + (kmeans_confidence * 0.6)  # Trọng số 0.6
        confidences.append(kmeans_confidence * 0.6)
        
        # Phương pháp 2: Phân tích thống kê đơn giản
        # Lấy 3 chỉ số quan trọng nhất từ features để phân loại
        volatility = features[0][0]  # volatility
        trend = features[0][1]       # trend
        rsi = features[0][4]         # rsi
        
        stats_regime = self._statistical_regime_detection(volatility, trend, rsi)
        stats_confidence = 0.4  # Độ tin cậy cố định cho phương pháp thống kê
        predictions[stats_regime] = predictions.get(stats_regime, 0) + (stats_confidence * 0.3)  # Trọng số 0.3
        confidences.append(stats_confidence * 0.3)
        
        # Phương pháp 3: Đánh giá từ lịch sử gần đây
        # Sử dụng regime đã được dự đoán trước đó nếu có
        if self.current_regime is not None:
            history_confidence = 0.2  # Độ tin cậy thấp cho lịch sử
            predictions[self.current_regime] = predictions.get(self.current_regime, 0) + (history_confidence * 0.1)  # Trọng số 0.1
            confidences.append(history_confidence * 0.1)
        
        # Chọn giai đoạn có tổng trọng số cao nhất
        final_regime = max(predictions, key=predictions.get)
        final_confidence = predictions[final_regime] / sum(confidences) if sum(confidences) > 0 else 0
        
        return {
            'regime': final_regime, 
            'confidence': min(max(final_confidence, 0), 1)  # Đảm bảo trong khoảng 0-1
        }
    
    def _statistical_regime_detection(self, volatility, trend, rsi):
        """Phân loại giai đoạn thị trường dựa trên phân tích thống kê đơn giản"""
        # Phân loại dựa trên các ngưỡng đơn giản
        if trend > 0.5:  # Xu hướng tăng
            if volatility > 0.15:  # Biến động cao
                return 1  # Tăng giá biến động cao
            else:
                return 0  # Tăng giá ổn định
        elif trend < -0.5:  # Xu hướng giảm
            if volatility > 0.15:  # Biến động cao
                return 3  # Giảm giá biến động cao
            else:
                return 2  # Giảm giá ổn định
        else:  # Sideway
            if volatility > 0.12:  # Biến động cao
                return 5  # Sideway biến động cao
            else:
                return 4  # Sideway biến động thấp
    
    def get_optimal_parameters(self, regime_id=None):
        """
        Trả về tham số tối ưu cho một giai đoạn thị trường cụ thể
        
        Parameters:
        -----------
        regime_id : int, optional
            ID của giai đoạn thị trường, sử dụng giai đoạn hiện tại nếu không được chỉ định
            
        Returns:
        --------
        dict
            Tham số tối ưu cho giai đoạn thị trường
        """
        if regime_id is None:
            regime_id = self.current_regime
            
        if regime_id is None or regime_id not in self.regime_params:
            logger.warning(f"Không tìm thấy tham số cho giai đoạn {regime_id}")
            return {}
            
        return self.regime_params[regime_id]
    
    def _prepare_data(self, data):
        """
        Chuẩn bị dữ liệu và tính toán các chỉ số kỹ thuật cần thiết
        
        Parameters:
        -----------
        data : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV
            
        Returns:
        --------
        pd.DataFrame
            DataFrame với các chỉ số kỹ thuật đã tính toán
        """
        try:
            # Tạo một bản sao để tránh thay đổi dữ liệu gốc
            data_copy = data.copy()
            
            # Đảm bảo index là timestamp
            if 'timestamp' in data_copy.columns and not pd.api.types.is_datetime64_any_dtype(data_copy.index):
                data_copy['timestamp'] = pd.to_datetime(data_copy['timestamp'])
                data_copy.set_index('timestamp', inplace=True)
            
            # Điều chỉnh window_size nếu dữ liệu quá ít
            adjusted_window = min(self.window_size, len(data_copy) // 3)
            if adjusted_window < self.window_size:
                logger.warning(f"Giảm window_size từ {self.window_size} xuống {adjusted_window} do dữ liệu ít")
            
            # Tính returns
            data_copy['returns'] = data_copy['close'].pct_change()
            
            # Tính volatility (độ biến động) với window_size điều chỉnh
            data_copy['volatility'] = data_copy['returns'].rolling(window=adjusted_window).std() * np.sqrt(252)  # Annualized
            
            # Tính trend (xu hướng)
            data_copy['sma_short'] = data_copy['close'].rolling(window=max(adjusted_window//3, 2)).mean()
            data_copy['sma_long'] = data_copy['close'].rolling(window=adjusted_window).mean()
            data_copy['trend'] = (data_copy['sma_short'] / data_copy['sma_long'] - 1) * 100  # % khác biệt
            
            # Tính momentum (động lượng)
            data_copy['momentum'] = data_copy['close'].pct_change(periods=max(adjusted_window//2, 1)) * 100
            
            # Tính volume trend (xu hướng khối lượng)
            data_copy['volume_sma'] = data_copy['volume'].rolling(window=adjusted_window).mean()
            # Tránh chia cho 0
            data_copy['volume_sma'] = data_copy['volume_sma'].replace(0, np.nan)
            data_copy['volume_trend'] = data_copy['volume'] / data_copy['volume_sma']
            
            # Tính RSI
            delta = data_copy['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=min(14, adjusted_window)).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=min(14, adjusted_window)).mean()
            # Tránh chia cho 0
            loss = loss.replace(0, 0.001)
            rs = gain / loss
            data_copy['rsi'] = 100 - (100 / (1 + rs))
            
            # Loại bỏ các giá trị NaN
            data_copy.dropna(inplace=True)
            
            # Loại bỏ các giá trị inf và -inf
            data_copy = data_copy.replace([np.inf, -np.inf], np.nan).dropna()
            
            return data_copy
            
        except Exception as e:
            logger.error(f"Lỗi khi chuẩn bị dữ liệu: {e}")
            return None
    
    def _name_regimes(self, data_with_regimes):
        """
        Đặt tên cho các giai đoạn thị trường dựa trên đặc điểm của chúng
        
        Parameters:
        -----------
        data_with_regimes : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV với cột 'regime' đã phân loại
        """
        try:
            # Tính toán các đặc điểm trung bình của mỗi giai đoạn
            regime_features = data_with_regimes.groupby('regime').agg({
                'volatility': 'mean',
                'trend': 'mean',
                'momentum': 'mean',
                'volume_trend': 'mean',
                'rsi': 'mean',
                'returns': ['mean', 'std']
            })
            
            # Đặt tên cho từng giai đoạn
            for regime_id in range(self.n_regimes):
                if regime_id not in regime_features.index:
                    self.regime_names[regime_id] = f"Regime {regime_id}"
                    continue
                
                features = regime_features.loc[regime_id]
                
                # Phân loại dựa trên xu hướng và biến động
                trend = features[('trend', 'mean')]
                volatility = features[('volatility', 'mean')]
                rsi = features[('rsi', 'mean')]
                
                # Đặt tên dựa trên đặc điểm chính
                if trend > 0.5:  # Xu hướng tăng
                    if volatility > 0.15:  # Biến động cao
                        name = "Tăng giá biến động cao"
                    elif volatility > 0.08:  # Biến động trung bình
                        name = "Tăng giá biến động vừa"
                    else:  # Biến động thấp
                        name = "Tăng giá ổn định"
                elif trend < -0.5:  # Xu hướng giảm
                    if volatility > 0.15:  # Biến động cao
                        name = "Giảm giá biến động cao"
                    elif volatility > 0.08:  # Biến động trung bình
                        name = "Giảm giá biến động vừa"
                    else:  # Biến động thấp
                        name = "Giảm giá ổn định"
                else:  # Sideway
                    if volatility > 0.12:  # Biến động cao
                        name = "Sideway biến động cao"
                    else:  # Biến động thấp
                        name = "Sideway biến động thấp"
                
                # Điều chỉnh tên dựa trên RSI
                if rsi > 70:
                    name += " (quá mua)"
                elif rsi < 30:
                    name += " (quá bán)"
                
                self.regime_names[regime_id] = name
                
        except Exception as e:
            logger.error(f"Lỗi khi đặt tên cho các giai đoạn: {e}")
            # Đặt tên mặc định nếu có lỗi
            self.regime_names = {i: f"Regime {i}" for i in range(self.n_regimes)}
    
    def _create_regime_parameters(self, data_with_regimes):
        """
        Tạo tham số tối ưu cho mỗi giai đoạn thị trường
        
        Parameters:
        -----------
        data_with_regimes : pd.DataFrame
            DataFrame chứa dữ liệu OHLCV với cột 'regime' đã phân loại
        """
        try:
            # Tính toán các đặc điểm trung bình của mỗi giai đoạn
            regime_features = data_with_regimes.groupby('regime').agg({
                'volatility': 'mean',
                'trend': 'mean',
                'momentum': 'mean',
                'volume_trend': 'mean',
                'rsi': 'mean',
                'returns': ['mean', 'std']
            })
            
            # Tạo tham số cho từng giai đoạn
            for regime_id in range(self.n_regimes):
                if regime_id not in regime_features.index:
                    # Tham số mặc định
                    self.regime_params[regime_id] = {
                        'moving_average': {'short_window': 9, 'long_window': 21},
                        'rsi': {'period': 14, 'overbought': 70, 'oversold': 30},
                        'risk': {'stop_loss_percent': 0.02, 'take_profit_percent': 0.04}
                    }
                    continue
                
                features = regime_features.loc[regime_id]
                
                # Phân loại dựa trên xu hướng và biến động
                trend = features[('trend', 'mean')]
                volatility = features[('volatility', 'mean')]
                rsi_mean = features[('rsi', 'mean')]
                
                # Tham số Moving Average
                if trend > 0.8:  # Xu hướng tăng mạnh
                    ma_short = 8  # Nhanh hơn
                    ma_long = 17  # Nhanh hơn
                elif trend > 0.3:  # Xu hướng tăng
                    ma_short = 9
                    ma_long = 21
                elif trend < -0.8:  # Xu hướng giảm mạnh
                    ma_short = 7  # Nhanh hơn
                    ma_long = 15  # Nhanh hơn
                elif trend < -0.3:  # Xu hướng giảm
                    ma_short = 9
                    ma_long = 21
                else:  # Sideway
                    ma_short = 5  # Ngắn hơn để phản ứng nhanh
                    ma_long = 15  # Ngắn hơn để tránh trễ tín hiệu
                
                # Điều chỉnh theo volatility
                if volatility > 0.15:  # Biến động cao
                    ma_short += 2  # Tăng để giảm nhiễu
                    ma_long += 4
                
                # Tham số RSI
                if volatility > 0.15:  # Biến động cao
                    rsi_period = 14
                    rsi_overbought = 75  # Nâng cao ngưỡng để tránh tín hiệu giả
                    rsi_oversold = 25    # Giảm ngưỡng để tránh tín hiệu giả
                elif volatility < 0.08:  # Biến động thấp
                    rsi_period = 9       # Nhạy hơn với biến động nhỏ
                    rsi_overbought = 65  # Giảm ngưỡng để bắt xu hướng sớm hơn
                    rsi_oversold = 35    # Tăng ngưỡng để bắt xu hướng sớm hơn
                else:  # Biến động trung bình
                    rsi_period = 14
                    rsi_overbought = 70
                    rsi_oversold = 30
                
                # Tham số quản lý rủi ro
                if volatility > 0.15:  # Biến động cao
                    stop_loss = 0.03  # Xa hơn để tránh stop loss sớm
                    take_profit = 0.06
                elif volatility < 0.08:  # Biến động thấp
                    stop_loss = 0.015  # Gần hơn vì giá ít biến động
                    take_profit = 0.025
                else:  # Biến động trung bình
                    stop_loss = 0.02
                    take_profit = 0.04
                
                # Lưu tham số
                self.regime_params[regime_id] = {
                    'moving_average': {'short_window': ma_short, 'long_window': ma_long},
                    'rsi': {'period': rsi_period, 'overbought': rsi_overbought, 'oversold': rsi_oversold},
                    'risk': {'stop_loss_percent': stop_loss, 'take_profit_percent': take_profit}
                }
                
                # Thêm tham số cho Enhanced Strategy
                self.regime_params[regime_id]['enhanced'] = {
                    'ma_short': ma_short,
                    'ma_long': ma_long,
                    'ma_trend': ma_long * 2,
                    'rsi_period': rsi_period,
                    'rsi_overbought': rsi_overbought,
                    'rsi_oversold': rsi_oversold,
                    'macd_fast': 12,
                    'macd_slow': 26,
                    'macd_signal': 9,
                    'bb_period': 20,
                    'bb_std': 2.0,
                    'min_confirmation': 3 if volatility > 0.12 else 2,  # Nhiều tín hiệu xác nhận hơn cho TT biến động cao
                    'min_volatility': 0.5 if volatility > 0.12 else 0.3  # Ngưỡng biến động thấp hơn cho TT biến động thấp
                }
                
        except Exception as e:
            logger.error(f"Lỗi khi tạo tham số cho các giai đoạn: {e}")
            # Tham số mặc định nếu có lỗi
            self.regime_params = {i: {
                'moving_average': {'short_window': 9, 'long_window': 21},
                'rsi': {'period': 14, 'overbought': 70, 'oversold': 30},
                'risk': {'stop_loss_percent': 0.02, 'take_profit_percent': 0.04}
            } for i in range(self.n_regimes)}
    
    def _get_regime_description(self, regime_id):
        """
        Tạo mô tả chi tiết cho một giai đoạn thị trường
        
        Parameters:
        -----------
        regime_id : int
            ID của giai đoạn thị trường
            
        Returns:
        --------
        str
            Mô tả chi tiết về giai đoạn thị trường
        """
        if regime_id not in self.regime_names:
            return "Không có thông tin mô tả cho giai đoạn này."
            
        name = self.regime_names[regime_id]
        params = self.regime_params[regime_id]
        
        description = f"Giai đoạn thị trường: {name}\n\n"
        
        if "tăng giá" in name.lower():
            description += "Đặc điểm: Xu hướng tăng, "
        elif "giảm giá" in name.lower():
            description += "Đặc điểm: Xu hướng giảm, "
        else:
            description += "Đặc điểm: Thị trường đi ngang, "
        
        if "biến động cao" in name.lower():
            description += "biến động mạnh.\n"
        elif "biến động vừa" in name.lower():
            description += "biến động trung bình.\n"
        else:
            description += "biến động thấp.\n"
        
        description += f"\nTham số được điều chỉnh:\n"
        description += f"- Moving Average: MA ngắn = {params['moving_average']['short_window']}, MA dài = {params['moving_average']['long_window']}\n"
        description += f"- RSI: Chu kỳ = {params['rsi']['period']}, Quá mua = {params['rsi']['overbought']}, Quá bán = {params['rsi']['oversold']}\n"
        description += f"- Quản lý rủi ro: Stop Loss = {params['risk']['stop_loss_percent']*100:.1f}%, Take Profit = {params['risk']['take_profit_percent']*100:.1f}%\n"
        
        if "quá mua" in name.lower():
            description += "\nThị trường đang ở vùng quá mua, nên thận trọng với các vị thế mua mới."
        elif "quá bán" in name.lower():
            description += "\nThị trường đang ở vùng quá bán, có thể xem xét các cơ hội mua."
        
        return description

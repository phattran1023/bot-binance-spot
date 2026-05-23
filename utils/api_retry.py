import time
import functools
import random
import logging
import json
import sys
from binance.exceptions import BinanceAPIException
from requests.exceptions import RequestException
from utils.logger import logger
from gui.utils import sync_binance_time

class APIRetrySettings:
    """Cài đặt cho cơ chế retry API"""
    MAX_RETRIES = 3  # Số lần thử lại tối đa
    BASE_DELAY = 1.0  # Thời gian delay cơ bản (giây)
    MAX_DELAY = 15.0  # Thời gian delay tối đa (giây)
    JITTER = 0.1  # Jitter để tránh thundering herd problem
    
    # Các mã lỗi cần thử lại
    RETRY_HTTP_CODES = [429, 500, 502, 503, 504]
    
    # Các lỗi Binance cần thử lại
    RETRY_BINANCE_CODES = [-1000, -1001, -1002, -1007, -1013, -1021, -1022, -1111]

def api_retry(func=None, retries=None, delay=None, backoff=2, error_codes=None):
    """
    Decorator để thử lại các cuộc gọi API bị lỗi
    
    Parameters:
    -----------
    func : callable
        Hàm cần áp dụng retry
    retries : int, optional
        Số lần thử lại tối đa, mặc định lấy từ APIRetrySettings
    delay : float, optional
        Thời gian chờ ban đầu (giây), mặc định lấy từ APIRetrySettings
    backoff : float, optional
        Hệ số tăng thời gian chờ sau mỗi lần thử lại
    error_codes : list, optional
        Danh sách mã lỗi cần thử lại, mặc định lấy từ APIRetrySettings
        
    Returns:
    --------
    callable
        Hàm đã được wrapped với logic retry
    """
    if func is None:
        return functools.partial(
            api_retry, 
            retries=retries, 
            delay=delay, 
            backoff=backoff, 
            error_codes=error_codes
        )
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        # Lấy cài đặt từ APIRetrySettings nếu không được chỉ định
        _retries = retries if retries is not None else APIRetrySettings.MAX_RETRIES
        _delay = delay if delay is not None else APIRetrySettings.BASE_DELAY
        _max_delay = APIRetrySettings.MAX_DELAY
        
        # Các mã lỗi cần thử lại
        binance_codes = error_codes or APIRetrySettings.RETRY_BINANCE_CODES
        http_codes = APIRetrySettings.RETRY_HTTP_CODES
        
        for attempt in range(_retries + 1):
            try:
                return func(*args, **kwargs)
                
            except BinanceAPIException as e:
                # Xử lý lỗi Binance API
                if e.code in binance_codes:
                    if attempt == _retries:
                        logger.error(f"Lỗi Binance API sau {_retries} lần thử: {e.code} - {e.message}")
                        raise
                    
                    wait_time = min(_delay * (backoff ** attempt) + random.uniform(0, APIRetrySettings.JITTER), _max_delay)
                    logger.warning(f"Binance API lỗi code {e.code}: {e.message}. Thử lại sau {wait_time:.2f}s (lần thử {attempt+1}/{_retries})")
                    time.sleep(wait_time)
                else:
                    # Không thử lại với các mã lỗi khác
                    logger.error(f"Lỗi Binance API không thể thử lại: {e.code} - {e.message}")
                    raise
                    
            except RequestException as e:
                # Xử lý lỗi mạng/HTTP
                if hasattr(e, 'response') and e.response is not None and e.response.status_code in http_codes:
                    if attempt == _retries:
                        logger.error(f"Lỗi HTTP sau {_retries} lần thử: {e}")
                        raise
                        
                    wait_time = min(_delay * (backoff ** attempt) + random.uniform(0, APIRetrySettings.JITTER), _max_delay)
                    logger.warning(f"Lỗi HTTP {e.response.status_code if hasattr(e, 'response') and e.response else 'N/A'}: {e}. Thử lại sau {wait_time:.2f}s (lần thử {attempt+1}/{_retries})")
                    time.sleep(wait_time)
                else:
                    # Các lỗi mạng khác
                    if attempt == _retries:
                        logger.error(f"Lỗi mạng sau {_retries} lần thử: {e}")
                        raise
                        
                    wait_time = min(_delay * (backoff ** attempt) + random.uniform(0, APIRetrySettings.JITTER), _max_delay)
                    logger.warning(f"Lỗi mạng: {e}. Thử lại sau {wait_time:.2f}s (lần thử {attempt+1}/{_retries})")
                    time.sleep(wait_time)
                    
            except Exception as e:
                # Các lỗi khác - không thử lại
                logger.error(f"Lỗi không thể thử lại: {e}")
                raise
                
    return wrapper

def _request_with_time_sync(client, method_name, *args, **kwargs):
    """
    Thực hiện request và tự động xử lý lỗi timestamp nếu gặp phải
    
    Args:
        client: Client Binance
        method_name: Tên phương thức cần gọi
        *args, **kwargs: Tham số cho phương thức
        
    Returns:
        Kết quả của phương thức
    """
    method = getattr(client, method_name)
    
    try:
        # Thêm offset timestamp nếu có và nếu method hỗ trợ
        if hasattr(client, 'timestamp_offset') and client.timestamp_offset:
            # Nếu có timestamp trong kwargs, điều chỉnh nó
            if 'timestamp' in kwargs:
                kwargs['timestamp'] = kwargs['timestamp'] - client.timestamp_offset
            # Hoặc nếu phương thức sử dụng timestamp nội bộ, client sẽ tự điều chỉnh
            
        return method(*args, **kwargs)
    except BinanceAPIException as e:
        # Xử lý lỗi timestamp
        if e.code == -1021:  # Timestamp for this request was 1000ms ahead of the server's time
            # Thử đồng bộ hóa thời gian
            if sync_binance_time(client):
                logger.info(f"Đã đồng bộ hóa thời gian với máy chủ Binance. Thử lại request {method_name}...")
                # Thử lại request với timestamp mới
                return method(*args, **kwargs)
                
        # Nếu không phải lỗi timestamp hoặc không thể đồng bộ hóa, ném lại exception
        raise

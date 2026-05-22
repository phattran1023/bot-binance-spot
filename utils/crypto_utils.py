try:
    from cryptography.fernet import Fernet
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    import base64
    import os
    CRYPTOGRAPHY_AVAILABLE = False
    print("Warning: cryptography module not found. Using basic encoding instead.")

import os

class CryptoUtils:
    @staticmethod
    def generate_key():
        """Tạo khóa mã hóa"""
        if CRYPTOGRAPHY_AVAILABLE:
            return Fernet.generate_key()
        else:
            # Tạo mã giả đơn giản nếu không có cryptography
            random_bytes = os.urandom(32)
            return base64.urlsafe_b64encode(random_bytes)
    
    @staticmethod
    def encrypt_data(data, key=None):
        """Mã hóa dữ liệu với khóa"""
        if not key:
            # Sử dụng khóa từ biến môi trường hoặc tạo mới
            key = os.getenv('ENCRYPTION_KEY')
            if not key:
                key = CryptoUtils.generate_key()
        
        if CRYPTOGRAPHY_AVAILABLE:
            if isinstance(key, str):
                key = key.encode()
            f = Fernet(key)
            return f.encrypt(data.encode()).decode()
        else:
            # Mã hóa đơn giản (không an toàn) nếu không có cryptography
            import base64
            key_str = key.decode() if isinstance(key, bytes) else key
            encrypted = base64.b64encode((data + key_str[:5]).encode()).decode()
            return f"__BASE64__{encrypted}"

    @staticmethod
    def decrypt_data(encrypted_data, key):
        """Giải mã dữ liệu với khóa"""
        if CRYPTOGRAPHY_AVAILABLE:
            if isinstance(key, str):
                key = key.encode()
            f = Fernet(key)
            return f.decrypt(encrypted_data.encode()).decode()
        else:
            # Giải mã đơn giản
            if encrypted_data.startswith("__BASE64__"):
                import base64
                decoded = base64.b64decode(encrypted_data[10:]).decode()
                # Trả về dữ liệu giải mã trừ 5 ký tự khóa cuối
                return decoded[:-5]
            return encrypted_data

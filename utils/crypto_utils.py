from cryptography.fernet import Fernet
import os

class CryptoUtils:
    @staticmethod
    def generate_key():
        """Tạo khóa mã hóa"""
        return Fernet.generate_key()
    
    @staticmethod
    def encrypt_data(data, key=None):
        """Mã hóa dữ liệu với khóa"""
        if not key:
            # Sử dụng khóa từ biến môi trường hoặc tạo mới
            key = os.getenv('ENCRYPTION_KEY')
            if not key:
                key = CryptoUtils.generate_key()
        
        f = Fernet(key)
        return f.encrypt(data.encode()).decode()
    
    @staticmethod
    def decrypt_data(encrypted_data, key):
        """Giải mã dữ liệu với khóa"""
        f = Fernet(key)
        return f.decrypt(encrypted_data.encode()).decode()

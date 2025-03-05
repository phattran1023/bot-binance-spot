import json
import os

class TextProvider:
    _instance = None
    
    def __new__(cls):
        # Singleton pattern 
        if cls._instance is None:
            cls._instance = super(TextProvider, cls).__new__(cls)
            cls._instance._load_texts()
        return cls._instance
    
    def _load_texts(self):
        """Tải dữ liệu văn bản từ file JSON"""
        try:
            help_file = os.path.join(
                os.path.dirname(os.path.dirname(__file__)), 
                'resources', 
                'help_texts.json'
            )
            
            with open(help_file, 'r', encoding='utf-8') as f:
                self.texts = json.load(f)
        except Exception as e:
            print(f"Lỗi khi tải file văn bản trợ giúp: {e}")
            self.texts = {}
    
    def get_text(self, path, default=""):
        """Lấy văn bản trợ giúp theo đường dẫn (vd: 'tabs.market.description')"""
        try:
            keys = path.split('.')
            result = self.texts
            
            for key in keys:
                result = result[key]
                
            return result
        except (KeyError, TypeError):
            return default

# Tạo một instance để sử dụng trong toàn ứng dụng
text_provider = TextProvider()

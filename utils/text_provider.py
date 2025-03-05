import json
import os
import logging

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
            
            print(f"Loading help texts from: {help_file}")
            
            if not os.path.exists(help_file):
                print(f"Warning: Help text file not found at {help_file}")
                self.texts = {}
                return
                
            with open(help_file, 'r', encoding='utf-8') as f:
                self.texts = json.load(f)
                print(f"Successfully loaded help texts with {len(self.texts)} root entries")
        except Exception as e:
            print(f"Error loading help text file: {e}")
            self.texts = {}
    
    def get_text(self, path, default=""):
        """Lấy văn bản trợ giúp theo đường dẫn (vd: 'tabs.market.description')"""
        try:
            keys = path.split('.')
            result = self.texts
            
            for key in keys:
                if key not in result:
                    print(f"Key '{key}' not found in path '{path}'")
                    return default
                result = result[key]
                
            return result
        except (KeyError, TypeError) as e:
            print(f"Error retrieving text for path '{path}': {e}")
            return default

# Tạo một instance để sử dụng trong toàn ứng dụng
text_provider = TextProvider()

import subprocess
import sys
import os

def fix_numpy_sklearn_compatibility():
    """
    Sửa lỗi tương thích giữa NumPy và scikit-learn bằng cách cài đặt lại các gói
    với phiên bản tương thích
    """
    print("===== Đang sửa lỗi tương thích NumPy/scikit-learn =====")
    
    try:
        # Gỡ cài đặt các gói hiện tại
        print("1. Gỡ cài đặt scikit-learn và NumPy hiện tại...")
        subprocess.check_call([sys.executable, "-m", "pip", "uninstall", "-y", "scikit-learn"])
        subprocess.check_call([sys.executable, "-m", "pip", "uninstall", "-y", "numpy"])
        
        # Cài đặt lại với phiên bản cụ thể
        print("2. Cài đặt NumPy phiên bản 1.23.5...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "numpy==1.23.5"])
        
        print("3. Cài đặt scikit-learn phiên bản 1.0.2...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "scikit-learn==1.0.2"])
        
        print("✅ Đã sửa xong lỗi tương thích!")
        print("Bạn có thể chạy lại ứng dụng với lệnh: python gui_app.py")
        
        return True
    
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi khi cài đặt lại các gói: {e}")
        return False
    except Exception as e:
        print(f"❌ Lỗi không xác định: {e}")
        return False

def main():
    print("=" * 60)
    print("BotTrading - Công cụ sửa lỗi tương thích gói")
    print("=" * 60)
    
    # Kiểm tra xem có đang chạy trong môi trường ảo không
    in_virtualenv = hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)
    
    if not in_virtualenv:
        print("⚠️  Cảnh báo: Bạn không đang chạy trong môi trường ảo (virtualenv).")
        print("Điều này có thể ảnh hưởng đến các gói Python hệ thống của bạn.")
        answer = input("Bạn có muốn tiếp tục không? (y/n): ")
        if answer.lower() != 'y':
            print("Hủy thao tác.")
            return
    
    fix_numpy_sklearn_compatibility()

if __name__ == "__main__":
    main()

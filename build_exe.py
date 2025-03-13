import os
import sys
import shutil
import subprocess
import platform

def ensure_pyinstaller():
    """Đảm bảo PyInstaller đã được cài đặt"""
    try:
        import PyInstaller
        print("✅ PyInstaller đã được cài đặt")
    except ImportError:
        print("⏳ Đang cài đặt PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "PyInstaller"])
        print("✅ Đã cài đặt PyInstaller")

def create_spec_file():
    """Tạo file spec cho PyInstaller nếu chưa tồn tại"""
    spec_content = """# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

# Danh sách các tệp và thư mục cần đóng gói
added_files = [
    ('config', 'config'),
    ('gui/resources', 'gui/resources'),
    ('gui/help', 'gui/help'),
    ('locales', 'locales'),
    ('data', 'data'),
    ('.env', '.'),
]

a = Analysis(['main.py'],
             pathex=[],
             binaries=[],
             datas=added_files,
             hiddenimports=['pandas._libs.tslibs.base', 
                           'pandas._libs.tslibs.np_datetime', 
                           'pandas._libs.tslibs.nattype',
                           'PyQt5.QtCore',
                           'PyQt5.QtGui',
                           'PyQt5.QtWidgets',
                           'binance.client',
                           'numpy',
                           'pyqtgraph',
                           'matplotlib',
                           'logging',
                           'logging.handlers'],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)
pyz = PYZ(a.pure, a.zipped_data,
             cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          [],
          exclude_binaries=True,
          name='BotTrading',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          console=True,
          icon='gui/resources/logo.ico')
coll = COLLECT(exe,
               a.binaries,
               a.zipfiles,
               a.datas,
               strip=False,
               upx=True,
               upx_exclude=[],
               name='BotTrading')
"""
    
    if not os.path.exists('bot_trading.spec'):
        with open('bot_trading.spec', 'w') as f:
            f.write(spec_content)
        print("✅ Đã tạo file bot_trading.spec")
    else:
        print("✅ File bot_trading.spec đã tồn tại")

def check_icon_file():
    """Kiểm tra icon file và tạo nếu không tồn tại"""
    icon_path = os.path.join('gui', 'resources', 'logo.ico')
    if not os.path.exists(icon_path):
        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(os.path.dirname(icon_path), exist_ok=True)
        print("⚠️ Không tìm thấy file icon. Đang tạo icon mặc định...")
        
        try:
            # Chạy script tạo icon
            import fix_logo_for_build
            fix_logo_for_build.create_default_icon()
        except ImportError:
            print("⚠️ Không thể import fix_logo_for_build.py. Tạo icon thủ công...")
            try:
                # Tạo file icon trống
                with open(icon_path, 'wb') as f:
                    # Tạo file ICO tối thiểu
                    f.write(bytes.fromhex('00000100010010100000010020006804000016000000'))
                print(f"✅ Đã tạo icon đơn giản tại: {os.path.abspath(icon_path)}")
            except Exception as e:
                print(f"❌ Lỗi khi tạo icon: {e}")
    else:
        print("✅ Tìm thấy file icon")
        
def check_splash_image():
    """Kiểm tra splash image và tạo nếu không tồn tại"""
    splash_path = os.path.join('gui', 'resources', 'splash.png')
    if not os.path.exists(splash_path):
        # Tạo thư mục nếu chưa tồn tại
        os.makedirs(os.path.dirname(splash_path), exist_ok=True)
        print("⚠️ Không tìm thấy file splash. Đang tạo splash mặc định...")
        
        try:
            # Thử chạy script tạo splash
            splash_script_path = os.path.join('gui', 'resources', 'create_splash.py')
            if os.path.exists(splash_script_path):
                subprocess.run([sys.executable, splash_script_path], check=True)
            else:
                # Nếu không có script, tạo một hình ảnh đơn giản
                try:
                    from PIL import Image, ImageDraw
                    
                    # Tạo hình ảnh splash màu xanh đơn giản
                    img = Image.new('RGB', (500, 300), color=(25, 118, 210))
                    d = ImageDraw.Draw(img)
                    
                    # Vẽ một vài đường trên splash
                    d.rectangle([(20, 20), (480, 280)], outline=(255, 255, 255), width=2)
                    d.text((250, 150), "Bot Trading", fill=(255, 255, 255))
                    
                    img.save(splash_path)
                    print(f"✅ Đã tạo splash đơn giản tại: {os.path.abspath(splash_path)}")
                except Exception as e:
                    print(f"❌ Lỗi khi tạo splash thủ công: {e}")
        except Exception as e:
            print(f"❌ Lỗi khi tạo splash: {e}")
            # Tạo file trống để tránh lỗi
            try:
                with open(splash_path, 'wb') as f:
                    f.write(b'')
                print(f"⚠️ Đã tạo file splash trống tại: {os.path.abspath(splash_path)}")
            except:
                pass
    else:
        print("✅ Tìm thấy file splash")

def build_exe():
    """Build file exe sử dụng PyInstaller"""
    print("\n🚀 Bắt đầu đóng gói ứng dụng...")
    
    # Xóa thư mục build và dist cũ nếu tồn tại
    for folder in ['build', 'dist']:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            print(f"🗑️  Đã xóa thư mục {folder} cũ")
    
    # Chạy lệnh build
    build_command = ["pyinstaller", "bot_trading.spec"]
    
    # Thêm màu sắc cho terminal trên Windows
    if platform.system() == 'Windows':
        print("\033[94m", end="")  # Màu xanh
    
    print("Đang thực hiện lệnh:", " ".join(build_command))
    
    result = subprocess.run(build_command, capture_output=True, text=True)
    
    if platform.system() == 'Windows':
        print("\033[0m", end="")  # Reset màu
    
    if result.returncode == 0:
        print("✅ Build thành công!")
        exe_path = os.path.join('dist', 'BotTrading', 'BotTrading.exe')
        if os.path.exists(exe_path):
            print(f"📂 File exe được tạo tại: {os.path.abspath(exe_path)}")
            return True
        else:
            print("❌ Không tìm thấy file exe sau khi build")
            return False
    else:
        print("❌ Build thất bại!")
        print("Lỗi:")
        print(result.stderr)
        return False

def create_zip():
    """Tạo file zip chứa phiên bản portable của ứng dụng"""
    import zipfile
    
    try:
        # Tạo tên file zip với version và ngày
        from datetime import datetime
        version = "1.0.0"  # Bạn có thể lấy version từ config hoặc file version riêng
        date_str = datetime.now().strftime("%Y%m%d")
        zip_filename = f"BotTrading_v{version}_{date_str}.zip"
        
        # Đường dẫn thư mục dist
        dist_dir = os.path.join('dist', 'BotTrading')
        
        # Tạo file zip
        with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, _, files in os.walk(dist_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    zipf.write(file_path, os.path.relpath(file_path, 'dist'))
        
        print(f"✅ Đã tạo file {zip_filename}")
        return True
    except Exception as e:
        print(f"❌ Lỗi khi tạo file zip: {e}")
        return False

def ensure_required_files():
    """Đảm bảo các file cần thiết tồn tại trước khi build"""
    # Kiểm tra file .env cơ bản
    if not os.path.exists('.env'):
        print("⚠️ File .env không tồn tại, đang tạo file .env mặc định...")
        with open('.env', 'w') as f:
            f.write("# API keys - Thay thế các giá trị này với khóa API thực của bạn\n")
            f.write("BINANCE_API_KEY=\n")
            f.write("BINANCE_API_SECRET=\n")
            f.write("NEWS_API_KEY=\n")
            f.write("TWITTER_API_KEY=\n")
            f.write("TWITTER_API_SECRET=\n")
    
    # Đảm bảo thư mục data tồn tại
    for folder in ['data', 'logs']:
        if not os.path.exists(folder):
            os.makedirs(folder)
            print(f"✅ Đã tạo thư mục {folder}")

def main():
    print("=" * 80)
    print("💼 Bot Trading - Build Tool")
    print("=" * 80)
    
    # Kiểm tra môi trường
    print(f"🖥️  Hệ điều hành: {platform.system()} {platform.release()}")
    print(f"🐍 Python version: {platform.python_version()}")
    
    # Đảm bảo các thư mục tồn tại
    for folder in ['config', 'data', 'gui/resources', 'gui/help', 'locales']:
        os.makedirs(folder, exist_ok=True)
    
    # Cài đặt PyInstaller nếu cần
    ensure_pyinstaller()
    
    # Đảm bảo có các file cần thiết
    ensure_required_files()
    
    # Kiểm tra và tạo icon file nếu chưa có
    check_icon_file()
    
    # Kiểm tra và tạo splash image nếu chưa có
    check_splash_image()
    
    # Tạo file spec
    create_spec_file()
    
    # Build exe
    if build_exe():
        # Tạo file zip nếu build thành công
        create_zip()
        
        print("\n✨ Hoàn thành! ✨")
        print("Bạn có thể tìm thấy file exe trong thư mục dist/BotTrading")
    else:
        print("\n❌ Build không thành công. Vui lòng kiểm tra lỗi và thử lại.")
        print("Tip: Chạy 'python fix_packages.py' nếu gặp lỗi liên quan đến gói thư viện")

if __name__ == "__main__":
    main()

# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

# Danh sách các tệp và thư mục cần đóng gói
added_files = [
    ('config', 'config'),
    ('gui/resources/logo.ico', 'gui/resources'),
    ('gui/resources/splash.png', 'gui/resources'),
    ('gui/resources/help_icon.png', 'gui/resources'),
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
                           'matplotlib'],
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

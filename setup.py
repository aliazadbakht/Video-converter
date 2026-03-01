from setuptools import setup

APP = ['video_converter_compact_v3_mac.py']
DATA_FILES = []
OPTIONS = {
    'argv_emulation': True,
    'packages': ['tkinter', 'urllib', 'zipfile', 'shutil', 'pathlib', 'threading', 'subprocess'],
    'includes': [],
    'excludes': [],
    'iconfile': None,  # Add a .icns file path here if you have a custom icon
    'plist': {
        'NSPrincipalClass': 'NSApplication',
        'CFBundleIdentifier': 'com.aliazadbakht.videoconverter',
        'CFBundleName': 'Video Converter',
        'CFBundleVersion': '3.0',
        'CFBundleShortVersionString': '3.0',
        'NSHumanReadableCopyright': 'Copyright © 2026 Ali Azadbakht',
    }
}

setup(
    name='Video Converter',
    version='3.0',
    author='Ali Azadbakht',
    author_email='ali.azadbakht@gmail.com',
    description='A compact video converter for macOS',
    app=APP,
    data_files=DATA_FILES,
    options={'py2app': OPTIONS},
    setup_requires=['py2app'],
)

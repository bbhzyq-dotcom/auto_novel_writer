# -*- mode: python ; coding: utf-8 -*-

import sys
from pathlib import Path

block_cipher = None

project_root = Path(__file__).parent

a = Analysis(
    ['gui/main.py'],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / 'agents'), 'agents'),
        (str(project_root / 'storage'), 'storage'),
        (str(project_root / 'config.yaml'), '.'),
    ],
    hiddenimports=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'agents.writer.agent',
        'agents.reviewer.agent',
        'agents.memory.agent',
        'agents.common.ai_client',
        'agents.common.config',
        'agents.common.types',
        'langchain',
        'langchain_openai',
        'openai',
        'anthropic',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='AutoNovelWriter',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / 'icon.ico') if (project_root / 'icon.ico').exists() else None,
)

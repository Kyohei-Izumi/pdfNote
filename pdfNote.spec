# -*- mode: python ; coding: utf-8 -*-

import glob
import os

from PyInstaller.utils.hooks import collect_data_files

# The folder this spec file is in (PyInstaller sets SPECPATH), so the
# published source builds from wherever it is checked out -- part of
# letting users rebuild pdfNote against a modified Qt (LGPL-3.0 s.4(d)).
ROOT = SPECPATH

# Shown in the app (File > License Information) and read by --self-test.
LEGAL_FILES = [
    'LICENSE_NOTICE.txt',
    'AGPL-3.0.txt', 'THIRD_PARTY_NOTICES.txt', 'THIRD_PARTY_LICENSES.txt',
    'EXPORT_LIBRARY_LICENSES.txt', 'LGPL-3.0.txt', 'LGPL-2.1.txt', 'GPL-3.0.txt',
    'Apache-2.0.txt', 'Python-LICENSE.txt', 'PyInstaller-COPYING.txt',
    'TERMS_OF_USE_ja.md', 'TERMS_OF_USE_en.md',
    'PRIVACY_POLICY_ja.md', 'PRIVACY_POLICY_en.md',
    'TOKUSHOHO_ja.md',
]

# The Microsoft Store purchases go through PyWinRT, imported inside the
# functions that use it; name the modules so the executable has them. The
# same list as STORE_WINRT_MODULES in app.py. PyInstaller only warns when one
# is not installed, so the self-test imports each of them.
STORE_MODULES = [
    'winrt.runtime', 'winrt.runtime.interop', 'winrt.system',
    'winrt.windows.foundation', 'winrt.windows.foundation.collections',
    'winrt.windows.services.store',
]

# Modules and Qt plugins pdfNote never loads. PyInstaller's hooks pulled them
# in anyway; leaving them out makes the executable smaller and keeps software
# under other licences -- the Qt Virtual Keyboard is GPL-3.0-only -- out of
# the distribution altogether.
# Pillow came in with File > Export (6.7): python-pptx reads the slides'
# pictures with its core module, and imports ImageFont (plain Python, which
# loads its FreeType part only when used). Its compiled modules for AVIF,
# WebP, FreeType, colour management, image maths and Tk, and the libraries
# built into them, stay out. pdf2docx's command line (fire, termcolor) is
# never run.
EXCLUDED_MODULES = [
    'tkinter',
    'PIL._avif', 'PIL.AvifImagePlugin', 'PIL._webp', 'PIL.WebPImagePlugin',
    'PIL._imagingft', 'PIL._imagingcms', 'PIL.ImageCms',
    'PIL._imagingmath', 'PIL.ImageMath', 'PIL._imagingmorph', 'PIL.ImageMorph',
    'PIL._imagingtk', 'PIL.ImageTk',
    'fire', 'termcolor',
    # Left in a development environment by the AI chat's Foundry Local
    # (8.9-8.13), and found by code that only tries them: pyHanko's
    # "requests" fetchers (pdfNote gives them its own stand-in for requests,
    # see _signing_fetcher_backend), yarl (pydantic), NumPy's f2py
    # (charset_normalizer). The exe has none of them.
    'openai', 'foundry_local_sdk', 'onnxruntime', 'onnxruntime_genai_core',
    'requests', 'urllib3', 'charset_normalizer', 'pydantic', 'pydantic_core',
    'PySide6.QtQml', 'PySide6.QtQuick', 'PySide6.QtOpenGL',
    'PySide6.QtPdf', 'PySide6.QtVirtualKeyboard',
]
EXCLUDED_BINARIES = (
    'qt6virtualkeyboard', 'platforminputcontexts', 'qt6quick', 'qt6qml',
    'qt6opengl', 'opengl32sw', 'qt6pdf', 'imageformats\\qpdf',
    # Qt Network is kept from 5.31: QLocalServer is how a second launch
    # hands its file to the pdfNote already running. On Windows that is a
    # named pipe -- no socket is opened, so the privacy policy still holds.
    # Its TLS and network-information plugins are wanted only by code that
    # talks to a network, which this does not.
    'plugins\\tls', 'plugins\\networkinformation',
    # OpenSSL (libcrypto-3.dll / libssl-3.dll) is *not* excluded: File >
    # License Information reads ssl.OPENSSL_VERSION to show its version, and
    # THIRD_PARTY_NOTICES.txt names it. Two entries here used to spell it
    # "libcrypto-3-x64", which matched nothing and contradicted that (F5-01).
    'translations\\qt_help_',
    # TUIO touch input over the network: never requested.
    'plugins\\generic',
    # OpenCV's FFmpeg (LGPL) reads video, which pdfNote never does (6.7).
    'opencv_videoio_ffmpeg',
)


def _kept(entry):
    name = entry[0].replace('/', '\\').lower()
    return not any(part in name for part in EXCLUDED_BINARIES)


a = Analysis(
    [f'{ROOT}/app.py'],
    pathex=[],
    binaries=[],
    # The start screen draws the wordmark. A copy drawn for a dark
    # background is used when one is shipped, and there need not be one.
    # The 512px PNG stands in if the wordmark is missing: a QPixmap given
    # an .ico takes one frame out of it, and the frame it takes is small.
    datas=[
        (f'{ROOT}/pdfNote.ico', '.'),
        (f'{ROOT}/pdfNote-512.png', '.'),
        (f'{ROOT}/pdfNote-logo.png', '.'),
    ]
    + [
        (f'{ROOT}/{name}', '.')
        for name in ('pdfNote-logo-dark.png',)
        if os.path.exists(f'{ROOT}/{name}')
    ]
    + [(f'{ROOT}/legal/{name}', 'legal') for name in LEGAL_FILES]
    # The interface languages kept one file a language (6.4); the
    # self-test fails an executable that left one out.
    + [(path, 'i18n') for path in sorted(glob.glob(f'{ROOT}/i18n/*.json'))]
    # Digital signatures (8.3): pyHanko checks the EU's list of trusted
    # lists against the signers' certificates it carries, read from its own
    # folder. signxml brings its XML schemas through its own hook.
    + collect_data_files('pyhanko', includes=['**/*.pem']),
    # asn1crypto reads who signed a signed PDF (7.9); imported where used.
    # pyHanko and the rest of the signing (8.3) are imported where used too,
    # and found there.
    hiddenimports=STORE_MODULES + ['asn1crypto', 'asn1crypto.cms'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=EXCLUDED_MODULES,
    noarchive=False,
    optimize=0,
)
a.binaries = [entry for entry in a.binaries if _kept(entry)]
a.datas = [entry for entry in a.datas if _kept(entry)]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='pdfNote',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    # UPX is left off on purpose: whether it is installed would otherwise
    # decide what the executable looks like, and a UPX-compressed binary is
    # a well-known source of antivirus false positives (v5.26 review F3-09).
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    version=f'{ROOT}/version_info.txt',
    icon=[f'{ROOT}/pdfNote.ico'],
)

# The stack of every thread that has no size of its own (8.51), the window's
# among them: 64 MB in place of the 2 MB in the header of PyInstaller's
# bootloader, which has no setting for it. MuPDF and Qt call themselves for
# every level of what they go through, and at the end of the stack Windows
# ends pdfNote without a word. What is known to go deep has a larger stack of
# its own (with_deep_stack in app.py, docs/DEEP_DOCUMENTS.md); this is the net
# under the rest. Only reserved: memory is used as far as a stack grows.
STACK_RESERVE = 64 * 1024 * 1024


def reserve_stack(path, size):
    """Write SizeOfStackReserve into the header of a 64-bit Windows program."""
    with open(path, 'r+b') as program:
        program.seek(0x3C)
        # After "PE\0\0" and the file header's 20 bytes.
        optional = int.from_bytes(program.read(4), 'little') + 24
        program.seek(optional)
        if program.read(2) != b'\x0b\x02':
            raise SystemExit(f'{path} is not a 64-bit Windows program')
        program.seek(optional + 72)
        program.write(size.to_bytes(8, 'little'))


if os.name == 'nt':
    from PyInstaller.utils.win32 import winutils

    # Tried again, as PyInstaller does with its own changes to the header: a
    # virus scan can hold the file just written.
    exe._retry_operation(reserve_stack, exe.name, STACK_RESERVE)
    exe._retry_operation(winutils.update_exe_pe_checksum, exe.name)

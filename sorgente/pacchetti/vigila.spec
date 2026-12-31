# PyInstaller: una cartella con il programma, uguale per Windows, macOS e Linux.
# Uso: python -m PyInstaller --noconfirm --clean pacchetti/vigila.spec
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH).parent
VERSION = re.search(r'"(.+)"', (ROOT / "vigila" / "__init__.py").read_text())[1]
NUMBERS = re.match(r"\d+\.\d+\.\d+", VERSION)[0]

version_file = None
if sys.platform == "win32":
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo)
    quad = (*map(int, NUMBERS.split(".")), 0)
    version_file = VSVersionInfo(
        ffi=FixedFileInfo(filevers=quad, prodvers=quad),
        kids=[StringFileInfo([StringTable("040904B0", [
            StringStruct("CompanyName", "wolmuti"), StringStruct("FileDescription", "Wolmuti Vigila Backup BETA"),
            StringStruct("FileVersion", VERSION), StringStruct("ProductVersion", VERSION),
            StringStruct("ProductName", "Wolmuti Vigila Backup"), StringStruct("OriginalFilename", "vigila.exe"),
            StringStruct("LegalCopyright", "© 2026 Fly System di Toto Alex – wolmuti")])]), VarFileInfo([VarStruct("Translation", [1033, 1200])])])

a = Analysis(
    [str(ROOT / "pacchetti" / "avvio.py")],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "vigila" / "web" / "templates"), "vigila/web/templates"),
        (str(ROOT / "vigila" / "web" / "static"), "vigila/web/static"),
        (str(ROOT / "vigila" / "web" / "texts"), "vigila/web/texts"),
        (str(ROOT / "vigila" / "i18n" / "*.json"), "vigila/i18n"),
        (str(ROOT / "legal"), "legal"),
        (str(ROOT / "config.example.yaml"), "."),
        (str(ROOT / "THIRD-PARTY.txt"), "."),
        *collect_data_files("tzdata"),
        *collect_data_files("certifi"),
    ],
    hiddenimports=collect_submodules("uvicorn"),
    excludes=["tkinter", "test", "pip", "setuptools"],
)
mac = sys.platform == "darwin"
exe = EXE(PYZ(a.pure), a.scripts, exclude_binaries=True, name="vigila", console=not mac, upx=False,
          target_arch="universal2" if mac else None, version=version_file, icon=str(ROOT / "pacchetti" / "icone" / ("icona.icns" if mac else "icona.ico")))
coll = COLLECT(exe, a.binaries, a.datas, name="vigila", upx=False)
if mac:
    app = BUNDLE(coll, name="Wolmuti Vigila Backup.app", icon=str(ROOT / "pacchetti" / "icone" / "icona.icns"),
                 bundle_identifier="com.wolmuti.vigilabackup", version=NUMBERS,
                 info_plist={"CFBundleName": "Vigila Backup", "CFBundleDisplayName": "Wolmuti Vigila Backup",
                             "NSHumanReadableCopyright": "© 2026 Fly System di Toto Alex – wolmuti", "LSUIElement": True,
                             "LSMinimumSystemVersion": "13.0"})

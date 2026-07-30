from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

project_dir = Path(SPECPATH)
customtkinter_data = collect_data_files("customtkinter")

a = Analysis(
    [str(project_dir / "datasis_entry.py")],
    pathex=[str(project_dir)],
    binaries=[],
    datas=customtkinter_data,
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

gui = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Datasis",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(project_dir / "assets" / "datasis.ico"),
    version=str(project_dir / "packaging" / "windows_version_info.txt"),
)

cli = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="datasis-cli",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=True,
    icon=str(project_dir / "assets" / "datasis.ico"),
    version=str(project_dir / "packaging" / "windows_version_info.txt"),
)

coll = COLLECT(
    gui,
    cli,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Datasis",
)

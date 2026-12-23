# PyInstaller spec for Isobar. Build with: pyinstaller --noconfirm --clean isobar.spec
# -*- mode: python ; coding: utf-8 -*-

import re
import sys

# The macOS bundle takes its version from isobar/__init__.py, where packaging/stamp_version.sh puts the release tag's.
VERSION = re.search(r'__version__\s*=\s*"([^"]+)"', open("isobar/__init__.py", encoding="utf-8").read()).group(1)

if sys.platform == "win32":
    ICON = "assets/icon.ico"
elif sys.platform == "darwin":
    ICON = "assets/icon.icns"
else:
    ICON = None

a = Analysis(
    ["run.py"],
    pathex=["."],
    binaries=[],
    datas=[("isobar/web", "isobar/web")],
    hiddenimports=[
        "PySide6.QtWebEngineCore",
        "PySide6.QtWebEngineWidgets",
        "PySide6.QtWebChannel",
        "PySide6.QtNetwork",
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=["tkinter", "unittest", "pydoc_data", "test"],
    noarchive=False,
)

# PyInstaller's Qt hooks pull in most of Qt. Isobar only uses Qt WebEngine
# with widgets, so the 3D, QML, multimedia and similar modules are dropped.
# This cuts a few hundred MB. If a build ever fails to start with a missing
# Qt library, remove its prefix from DROP_MODULES.

DROP_MODULES = (
    "3D", "Charts", "DataVisualization", "Graphs", "Labs", "Location", "Multimedia",
    "Quick3DAsset", "Quick3DEffects", "Quick3DHelpers", "Quick3DParticle", "Quick3DRuntime",
    "Quick3DSpatial", "Quick3DXr", "QuickControls2", "QuickDialogs2", "QuickEffects",
    "QuickLayouts", "QuickParticles", "QuickShapes", "QuickTest", "QuickTimeline",
    "QuickVectorImage", "RemoteObjects", "Scxml", "Sensors", "SpatialAudio", "Sql",
    "StateMachine", "Test", "TextToSpeech", "WebView", "WebSockets", "WaylandCompositor",
    "ShaderTools", "PdfQuick", "WebEngineQuick", "WebChannelQuick", "PositioningQuick",
    "Bluetooth", "Nfc", "HttpServer", "Designer", "UiTools", "Help",
)
QT_NAME = re.compile(r"(?:^|/)(?:lib)?Qt6?([A-Za-z0-9]+)(?:\.so|\.dll|\.framework|\.abi3|\.pyd|\.dylib)")


# Linux libraries that must come from the user's system, never the build
# runner. This is the AppImage project's excludelist:
# https://github.com/AppImageCommunity/pkg2appimage/blob/master/excludelist
# plus libva, which is listed below it.
#
# Why: the host's Mesa drivers (radeonsi, iris, llvmpipe and friends) link
# against the host's libstdc++ and LLVM. If the process already loaded the
# older libstdc++ from the Ubuntu runner, the driver fails to load, EGL and
# Vulkan both fail, and Qt WebEngine aborts with "GLOzone not found". A
# bundled libfontconfig also chokes on newer distros' /etc/fonts config.
# Rolling distros like Tumbleweed and Arch hit this first.
HOST_LIBS = {
    "ld-linux.so.2", "ld-linux-x86-64.so.2", "libanl.so.1", "libBrokenLocale.so.1",
    "libcidn.so.1", "libc.so.6", "libdl.so.2", "libm.so.6", "libmvec.so.1",
    "libnss_compat.so.2", "libnss_dns.so.2", "libnss_files.so.2", "libnss_hesiod.so.2",
    "libnss_nisplus.so.2", "libnss_nis.so.2", "libpthread.so.0", "libresolv.so.2",
    "librt.so.1", "libthread_db.so.1", "libutil.so.1", "libstdc++.so.6",
    "libGL.so.1", "libEGL.so.1", "libGLdispatch.so.0", "libGLX.so.0", "libOpenGL.so.0",
    "libdrm.so.2", "libglapi.so.0", "libgbm.so.1", "libxcb.so.1", "libX11.so.6",
    "libX11-xcb.so.1", "libwayland-client.so.0", "libasound.so.2", "libfontconfig.so.1",
    "libfreetype.so.6", "libharfbuzz.so.0", "libcom_err.so.2", "libexpat.so.1",
    "libgcc_s.so.1", "libgpg-error.so.0", "libICE.so.6", "libSM.so.6", "libusb-1.0.so.0",
    "libuuid.so.1", "libz.so.1", "libjack.so.0", "libpipewire-0.3.so.0",
    "libxcb-dri3.so.0", "libxcb-dri2.so.0", "libfribidi.so.0", "libgmp.so.10",
    # Not on the upstream list. Nothing in the bundle links it, Chromium only
    # dlopens it, and an old libva can't load a newer distro's VA-API driver.
    "libva.so.2", "libva-drm.so.2",
}


def keep(entry):
    dest = entry[0].replace("\\", "/")
    if sys.platform.startswith("linux") and dest.rsplit("/", 1)[-1] in HOST_LIBS:
        return False
    if "/qml/" in dest or dest.startswith("PySide6/qml/"):
        return False
    if "/translations/" in dest and not dest.endswith("qtwebengine_locales/en-US.pak"):
        return False
    match = QT_NAME.search(dest)
    if match and "/plugins/" not in dest and match.group(1).startswith(DROP_MODULES):
        return False
    return True


a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Isobar",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=ICON,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="Isobar",
)

if sys.platform == "darwin":
    app = BUNDLE(
        coll,
        name="Isobar.app",
        icon=ICON,
        bundle_identifier="io.github.nullangst.isobar",
        info_plist={
            "CFBundleName": "Isobar",
            "CFBundleDisplayName": "Isobar",
            "CFBundleShortVersionString": VERSION,
            "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.weather",
        },
    )

# -*- coding: utf-8 -*-
"""Femme Soule 3.0 —— 酒吧吧台上的她。

纯标准库实现（ctypes + Win32），分层窗口 + UpdateLayeredWindow 逐像素合成。
"""
import ctypes
import json
import math
import os
import random
import sys
import time
import traceback
import winsound
from ctypes import wintypes

VERSION = "3.0.0"
TITLE = "Femme Soule"


# --------------------------------------------------------------------------
# 路径
# --------------------------------------------------------------------------
def _root():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    here = os.path.dirname(os.path.abspath(__file__))
    up = os.path.dirname(here)
    for cand in (up, here):
        if os.path.isdir(os.path.join(cand, "assets")):
            return cand
    return up


ROOT = _root()
ASSETS = os.path.join(ROOT, "assets")
SETTINGS = os.path.join(ROOT, "settings.json")
CRASH_LOG = os.path.join(ROOT, "crash.log")


def log_exc(exc_type, exc, tb):
    try:
        with open(CRASH_LOG, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), VERSION))
            f.write("".join(traceback.format_exception(exc_type, exc, tb)))
            f.write("\n")
    except Exception:
        pass


sys.excepthook = log_exc

# 原生访问冲突（Win32 回调里踩坏内存等）不会走 sys.excepthook，
# 进程会静默消失。faulthandler 把原生栈写进 crash.log。
try:
    import faulthandler

    _fh = open(CRASH_LOG, "a", encoding="utf-8", buffering=1)
    faulthandler.enable(file=_fh, all_threads=True)
except Exception:
    pass


def dbg(*parts):
    """诊断日志（仅在设置了 FANPET_DEBUG 环境变量时写 debug.log）。"""
    if not os.environ.get("FANPET_DEBUG"):
        return
    try:
        with open(os.path.join(ROOT, "debug.log"), "a", encoding="utf-8") as f:
            f.write("%.3f %s\n" % (time.monotonic(), " ".join(str(p) for p in parts)))
    except Exception:
        pass


# --------------------------------------------------------------------------
# Win32
# --------------------------------------------------------------------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
shell32 = ctypes.WinDLL("shell32", use_last_error=True)

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)

WS_POPUP = 0x80000000
WS_EX_LAYERED = 0x00080000
WS_EX_TOPMOST = 0x00000008
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TRANSPARENT = 0x00000020

CS_DBLCLKS = 0x0008
GWL_EXSTYLE = -20
ULW_ALPHA = 0x00000002
AC_SRC_ALPHA = 0x01
AC_SRC_OVER = 0x00
SRCCOPY = 0x00CC0020

WM_DESTROY = 0x0002
WM_CLOSE = 0x0010
WM_QUERYENDSESSION = 0x0011
WM_ENDSESSION = 0x0016
WM_COMMAND = 0x0111
WM_TIMER = 0x0113
WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
WM_CAPTURECHANGED = 0x0215
WM_HOTKEY = 0x0312
WM_NULL = 0x0000
WM_APP = 0x8000
WM_TRAY = WM_APP + 1

# 会话（锁屏 / 解锁）与电源（睡眠 / 恢复）
WM_WTSSESSION_CHANGE = 0x02B1
WM_POWERBROADCAST = 0x0218
WTS_SESSION_LOCK = 0x7
WTS_SESSION_UNLOCK = 0x8
NOTIFY_FOR_THIS_SESSION = 0
PBT_APMSUSPEND = 0x0004
PBT_APMRESUMEAUTOMATIC = 0x0012

SW_HIDE = 0
SW_SHOWNOACTIVATE = 4
HWND_TOPMOST = wintypes.HWND(-1)
HWND_NOTOPMOST = wintypes.HWND(-2)
SWP_NOMOVE = 0x0002
SWP_NOSIZE = 0x0001
SWP_NOACTIVATE = 0x0010

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002

VK_LBUTTON = 0x01
VK_MENU = 0x12
VK_F, VK_H = 0x46, 0x48
VK_VOLUME_MUTE, VK_VOLUME_DOWN, VK_VOLUME_UP = 0xAD, 0xAE, 0xAF
KEYEVENTF_KEYUP = 0x0002
WM_KEYFIRST, WM_KEYLAST = 0x0100, 0x0109
WM_KEYUP = 0x0101
WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0104, 0x0105
PM_REMOVE = 0x0001
PM_NOREMOVE = 0x0000

SM_CXSCREEN = 0
SM_CYSCREEN = 1
SM_CXSMICON = 49
SM_CYSMICON = 50
SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
SPI_GETWORKAREA = 0x0030

MONITOR_DEFAULTTONEAREST = 2

MF_STRING = 0x00000000
MF_POPUP = 0x00000010
MF_BYPOSITION = 0x00000400
MF_SEPARATOR = 0x00000800
MF_CHECKED = 0x00000008
MF_GRAYED = 0x00000001
TPM_LEFTALIGN = 0x0000
TPM_RIGHTBUTTON = 0x0002
TPM_RETURNCMD = 0x0100

NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004

IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00004000
IDC_ARROW = 32512

ERROR_ALREADY_EXISTS = 183


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", wintypes.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", ctypes.c_long), ("biHeight", ctypes.c_long),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", ctypes.c_long), ("biYPelsPerMeter", ctypes.c_long),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class MSG(ctypes.Structure):
    _fields_ = [("hwnd", wintypes.HWND), ("message", wintypes.UINT), ("wParam", wintypes.WPARAM),
                ("lParam", wintypes.LPARAM), ("time", wintypes.DWORD), ("pt", POINT)]


class MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", RECT), ("rcWork", RECT), ("dwFlags", wintypes.DWORD)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT),
                ("uFlags", wintypes.UINT), ("uCallbackMessage", wintypes.UINT), ("hIcon", wintypes.HICON),
                ("szTip", wintypes.WCHAR * 128), ("dwState", wintypes.DWORD), ("dwStateMask", wintypes.DWORD),
                ("szInfo", wintypes.WCHAR * 256), ("uVersion", wintypes.UINT),
                ("szInfoTitle", wintypes.WCHAR * 64), ("dwInfoFlags", wintypes.DWORD)]


def _sig(fn, args, ret=None):
    fn.argtypes = args
    if ret is not None:
        fn.restype = ret
    return fn


user32.CreateWindowExW.restype = wintypes.HWND
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]
user32.DefWindowProcW.restype = LRESULT
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.RegisterClassW.restype = ctypes.c_ushort
user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
user32.GetDC.restype = wintypes.HDC
user32.GetDC.argtypes = [wintypes.HWND]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.UpdateLayeredWindow.restype = wintypes.BOOL
user32.UpdateLayeredWindow.argtypes = [wintypes.HWND, wintypes.HDC, ctypes.POINTER(POINT),
                                       ctypes.POINTER(SIZE), wintypes.HDC, ctypes.POINTER(POINT),
                                       wintypes.COLORREF, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.CreatePopupMenu.restype = wintypes.HMENU
user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
user32.GetMenuItemCount.restype = ctypes.c_int
user32.GetMenuItemCount.argtypes = [wintypes.HMENU]
user32.GetMenuStringW.restype = ctypes.c_int
user32.GetMenuStringW.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR,
                                  ctypes.c_int, wintypes.UINT]
user32.TrackPopupMenu.restype = ctypes.c_int
user32.GetCursorPos.argtypes = [ctypes.POINTER(POINT)]
user32.SetCapture.restype = wintypes.HWND
user32.SetCapture.argtypes = [wintypes.HWND]
user32.GetCapture.restype = wintypes.HWND
user32.GetCapture.argtypes = []
user32.ReleaseCapture.restype = wintypes.BOOL
user32.GetKeyState.restype = ctypes.c_short
user32.GetKeyState.argtypes = [ctypes.c_int]
user32.LoadImageW.restype = wintypes.HANDLE
user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                              ctypes.c_int, ctypes.c_int, wintypes.UINT]
user32.LoadCursorW.restype = wintypes.HANDLE
user32.LoadCursorW.argtypes = [wintypes.HINSTANCE, ctypes.c_void_p]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.IsZoomed.restype = wintypes.BOOL
user32.IsZoomed.argtypes = [wintypes.HWND]
user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.POINTER(MONITORINFO)]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
user32.DestroyWindow.argtypes = [wintypes.HWND]
user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
user32.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.IsWindowVisible.restype = wintypes.BOOL
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.GetSystemMetrics.argtypes = [ctypes.c_int]
user32.GetSystemMetrics.restype = ctypes.c_int
user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
user32.GetLastInputInfo.restype = wintypes.BOOL
kernel32.GetTickCount.restype = wintypes.DWORD
user32.SystemParametersInfoW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.UINT]
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]

# 锁屏/解锁通知。wtsapi32 在老系统上可能不存在，缺了就当没有这个功能。
try:
    wtsapi32 = ctypes.WinDLL("wtsapi32", use_last_error=True)
    _sig(wtsapi32.WTSRegisterSessionNotification, [wintypes.HWND, wintypes.DWORD], wintypes.BOOL)
    _sig(wtsapi32.WTSUnRegisterSessionNotification, [wintypes.HWND], wintypes.BOOL)
except OSError:
    wtsapi32 = None

kernel32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(SYSTEM_POWER_STATUS)]
kernel32.GetSystemPowerStatus.restype = wintypes.BOOL
# 锁屏时无法打开输入桌面；解锁后立刻能打开。用它给「已解锁」做兜底。
_sig(user32.OpenInputDesktop, [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD], wintypes.HANDLE)
_sig(user32.CloseDesktop, [wintypes.HANDLE], wintypes.BOOL)
user32.MessageBoxW.restype = ctypes.c_int
user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
user32.GetMessageW.restype = ctypes.c_int
user32.GetMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.PeekMessageW.restype = wintypes.BOOL
user32.PeekMessageW.argtypes = [ctypes.POINTER(MSG), wintypes.HWND, wintypes.UINT,
                                wintypes.UINT, wintypes.UINT]
user32.TranslateMessage.argtypes = [ctypes.POINTER(MSG)]
user32.DispatchMessageW.restype = LRESULT
user32.DispatchMessageW.argtypes = [ctypes.POINTER(MSG)]
user32.PostQuitMessage.argtypes = [ctypes.c_int]
user32.FindWindowW.restype = wintypes.HWND
user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.CheckMenuRadioItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT, wintypes.UINT, wintypes.UINT]
user32.CheckMenuItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
user32.DestroyMenu.argtypes = [wintypes.HMENU]
user32.SetMenuDefaultItem.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.UINT]
try:
    user32.GetDpiForSystem.restype = wintypes.UINT
except AttributeError:
    pass

gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.DeleteDC.argtypes = [wintypes.HDC]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.POINTER(BITMAPINFO), wintypes.UINT,
                                   ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
gdi32.SetBrushOrgEx.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
gdi32.StretchBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                             wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.DWORD]

kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.GetLastError.restype = wintypes.DWORD
# 必须声明 restype：默认 c_int 会把 64 位 HMODULE 截断成 32 位，
# 传进 RegisterClassW/CreateWindowExW 后会导致访问违规。
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(NOTIFYICONDATAW)]

try:
    ctypes.WinDLL("shcore").SetProcessDpiAwareness(2)
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass


# --------------------------------------------------------------------------
# GDI+（高质量缩放）
# --------------------------------------------------------------------------
class _GdiPlusInput(ctypes.Structure):
    _fields_ = [("GdiplusVersion", ctypes.c_uint32), ("DebugEventCallback", ctypes.c_void_p),
                ("SuppressBackgroundThread", ctypes.c_int), ("SuppressExternalCodecs", ctypes.c_int)]


class GdiPlus:
    PARGB = 0x000E200B
    HIGH_QUALITY_BICUBIC = 7
    PIXEL_OFFSET_HQ = 2
    COMPOSITING_SOURCE_COPY = 1

    def __init__(self):
        self.ok = False
        self.token = ctypes.c_void_p()
        try:
            self.dll = ctypes.WinDLL("gdiplus")
            si = _GdiPlusInput(1, None, 0, 0)
            if self.dll.GdiplusStartup(ctypes.byref(self.token), ctypes.byref(si), None) != 0:
                return
            self.dll.GdipCreateBitmapFromScan0.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                                           ctypes.c_int, ctypes.c_void_p,
                                                           ctypes.POINTER(ctypes.c_void_p)]
            self.dll.GdipGetImageGraphicsContext.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
            self.dll.GdipSetInterpolationMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
            self.dll.GdipSetPixelOffsetMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
            self.dll.GdipSetCompositingMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
            self.dll.GdipDrawImageRectI.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                                                    ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            self.dll.GdipDeleteGraphics.argtypes = [ctypes.c_void_p]
            self.dll.GdipDisposeImage.argtypes = [ctypes.c_void_p]
            self.ok = True
        except Exception:
            self.ok = False

    def rescale_into(self, data, sw, sh, sprite):
        """把 sw×sh 的预乘 BGRA 缩放进 sprite（dw×dh），返回是否成功。"""
        if not self.ok:
            return False
        src = (ctypes.c_char * len(data)).from_buffer_copy(data)
        bsrc = ctypes.c_void_p()
        bdst = ctypes.c_void_p()
        g = ctypes.c_void_p()
        try:
            if self.dll.GdipCreateBitmapFromScan0(sw, sh, sw * 4, self.PARGB,
                                                  ctypes.cast(src, ctypes.c_void_p),
                                                  ctypes.byref(bsrc)) != 0:
                return False
            if self.dll.GdipCreateBitmapFromScan0(sprite.w, sprite.h, sprite.w * 4, self.PARGB,
                                                  sprite.bits, ctypes.byref(bdst)) != 0:
                return False
            if self.dll.GdipGetImageGraphicsContext(bdst, ctypes.byref(g)) != 0:
                return False
            self.dll.GdipSetInterpolationMode(g, self.HIGH_QUALITY_BICUBIC)
            self.dll.GdipSetPixelOffsetMode(g, self.PIXEL_OFFSET_HQ)
            self.dll.GdipSetCompositingMode(g, self.COMPOSITING_SOURCE_COPY)
            self.dll.GdipDrawImageRectI(g, bsrc, 0, 0, sprite.w, sprite.h)
            return True
        except Exception:
            return False
        finally:
            if g:
                self.dll.GdipDeleteGraphics(g)
            if bsrc:
                self.dll.GdipDisposeImage(bsrc)
            if bdst:
                self.dll.GdipDisposeImage(bdst)


GP = GdiPlus()


# --------------------------------------------------------------------------
# 设置窗口基础设施
#
# 设置窗口是一块**自绘**的普通顶层窗口：没有子控件、没有 TrackPopupMenu，
# 所有交互都靠 WM_LBUTTONUP / WM_MOUSEMOVE / WM_KEYDOWN 在窗口内自己判定。
# 这样既不会被系统主题带偏，也能用 PostMessage 完全驱动（自动化测试不需要动鼠标）。
# --------------------------------------------------------------------------
WM_PAINT = 0x000F
WM_SIZE = 0x0005
WM_ACTIVATE = 0x0006
WM_ERASEBKGND = 0x0014
WM_SETCURSOR = 0x0020
WM_KEYDOWN = 0x0100
WM_CHAR = 0x0102
WM_MOUSEWHEEL = 0x020A
WM_MOUSELEAVE = 0x02A3
WM_DPICHANGED = 0x02E0

WS_CAPTION = 0x00C00000
WS_SYSMENU = 0x00080000
WS_MINIMIZEBOX = 0x00020000
SW_SHOW = 5
SW_RESTORE = 9
SW_SHOWNA = 8
SWP_NOZORDER = 0x0004

TME_LEAVE = 0x00000002
IDC_HAND = 32649
IDC_IBEAM = 32513
VK_ESCAPE = 0x1B
VK_BACK, VK_TAB = 0x08, 0x09
VK_PRIOR, VK_NEXT, VK_END, VK_HOME = 0x21, 0x22, 0x23, 0x24
VK_LEFT, VK_UP, VK_RIGHT, VK_DOWN = 0x25, 0x26, 0x27, 0x28
VK_DELETE, VK_S, VK_A, VK_C, VK_V, VK_X = 0x2E, 0x53, 0x41, 0x43, 0x56, 0x58
VK_SHIFT, VK_CONTROL = 0x10, 0x11
VK_RETURN, VK_SPACE = 0x0D, 0x20
# 数字输入框：减号 / 数值 / 加号。数值可以点选、键盘直接改（BongoCat 同款步进器）。
SPIN_W, SPIN_H = 176.0, 32.0
SPIN_BTN_W = 34.0
SPIN_GAP = 4.0

CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002

SETTINGS_W, SETTINGS_H = 880, 640

# 调色板（ARGB）。浅色、低饱和，参照 BongoCat 2.4.1 的浅色主题 token。
ARGB = ctypes.c_uint32
C_BG = 0xFFFCFCFD
C_CARD = 0xFFFFFFFF
C_SIDEBAR = 0xFFF7F7F8
C_BORDER = 0xFFE5E5EA
C_LINE = 0xFFEFEFF2
C_TEXT = 0xFF18181B
C_MUTED = 0xFF71717A
C_SUBTLE = 0xFFA1A1AA
C_ACCENT = 0xFF3B6EF5
C_ACCENT_BG = 0xFFEDF2FE
C_HOVER = 0xFFF4F4F5
C_DANGER = 0xFFDC2626
C_DANGER_BG = 0xFFFEF2F2
C_DANGER_BORDER = 0xFFF5C2C2
C_SWITCH_OFF = 0xFFD4D4D8
C_WHITE = 0xFFFFFFFF


class PAINTSTRUCT(ctypes.Structure):
    _fields_ = [("hdc", wintypes.HDC), ("fErase", wintypes.BOOL),
                ("rcPaint", RECT), ("fRestore", wintypes.BOOL),
                ("fIncUpdate", wintypes.BOOL), ("rgbReserved", ctypes.c_byte * 32)]


class TRACKMOUSEEVENT(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("dwFlags", wintypes.DWORD),
                ("hwndTrack", wintypes.HWND), ("dwHoverTime", wintypes.DWORD)]


class _GpRectF(ctypes.Structure):
    _fields_ = [("X", ctypes.c_float), ("Y", ctypes.c_float),
                ("Width", ctypes.c_float), ("Height", ctypes.c_float)]


user32.BeginPaint.restype = wintypes.HDC
user32.BeginPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.EndPaint.restype = wintypes.BOOL
user32.EndPaint.argtypes = [wintypes.HWND, ctypes.POINTER(PAINTSTRUCT)]
user32.InvalidateRect.restype = wintypes.BOOL
user32.InvalidateRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT), wintypes.BOOL]
user32.GetClientRect.restype = wintypes.BOOL
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
user32.TrackMouseEvent.restype = wintypes.BOOL
user32.TrackMouseEvent.argtypes = [ctypes.POINTER(TRACKMOUSEEVENT)]
user32.ClientToScreen.restype = wintypes.BOOL
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(POINT)]
user32.ScreenToClient.restype = wintypes.BOOL
user32.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(POINT)]
user32.IsWindow.restype = wintypes.BOOL
user32.IsWindow.argtypes = [wintypes.HWND]
user32.SetFocus.restype = wintypes.HWND
user32.SetFocus.argtypes = [wintypes.HWND]
user32.SetCursor.restype = wintypes.HANDLE
user32.SetCursor.argtypes = [wintypes.HANDLE]
user32.AdjustWindowRectEx.restype = wintypes.BOOL
user32.AdjustWindowRectEx.argtypes = [ctypes.POINTER(RECT), wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
try:
    user32.GetDpiForWindow.restype = wintypes.UINT
    user32.GetDpiForWindow.argtypes = [wintypes.HWND]
except Exception:
    pass
try:
    user32.AdjustWindowRectExForDpi.restype = wintypes.BOOL
    user32.AdjustWindowRectExForDpi.argtypes = [ctypes.POINTER(RECT), wintypes.DWORD,
                                                wintypes.BOOL, wintypes.DWORD, wintypes.UINT]
except Exception:
    pass

gdi32.BitBlt.restype = wintypes.BOOL
gdi32.BitBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                         wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
# WHITENESS 0x00FF0062：GDI+ 不可用时把 DIB 刷成白色，避免出现全黑窗口
gdi32.PatBlt.restype = wintypes.BOOL
gdi32.PatBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.DWORD]

user32.OpenClipboard.restype = wintypes.BOOL
user32.OpenClipboard.argtypes = [wintypes.HWND]
user32.EmptyClipboard.restype = wintypes.BOOL
user32.EmptyClipboard.argtypes = []
user32.CloseClipboard.restype = wintypes.BOOL
user32.CloseClipboard.argtypes = []
user32.SetClipboardData.restype = wintypes.HANDLE
user32.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalUnlock.restype = wintypes.BOOL
kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
kernel32.GlobalFree.restype = wintypes.HGLOBAL
kernel32.GlobalFree.argtypes = [wintypes.HGLOBAL]


_GFX_READY = [False]


def _gfx_prepare():
    """一次性登记设置窗口用到的 GDI+ 函数签名。"""
    if _GFX_READY[0]:
        return True
    d = getattr(GP, "dll", None)
    if not GP.ok or d is None:
        return False
    try:
        d.GdipCreateFromHDC.argtypes = [wintypes.HDC, ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeleteGraphics.argtypes = [ctypes.c_void_p]
        d.GdipSetPageUnit.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipSetPageScale.argtypes = [ctypes.c_void_p, ctypes.c_float]
        d.GdipSetSmoothingMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipSetTextRenderingHint.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipResetClip.argtypes = [ctypes.c_void_p]
        d.GdipSetClipRectI.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int]
        d.GdipCreateSolidFill.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeleteBrush.argtypes = [ctypes.c_void_p]
        d.GdipFillRectangleI.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                         ctypes.c_int, ctypes.c_int, ctypes.c_int]
        d.GdipFillEllipseI.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, ctypes.c_int]
        d.GdipCreatePen1.argtypes = [ctypes.c_uint32, ctypes.c_float, ctypes.c_int,
                                     ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeletePen.argtypes = [ctypes.c_void_p]
        d.GdipDrawLineI.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, ctypes.c_int]
        d.GdipCreatePath.argtypes = [ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeletePath.argtypes = [ctypes.c_void_p]
        d.GdipAddPathArc.argtypes = [ctypes.c_void_p] + [ctypes.c_float] * 6
        d.GdipClosePathFigure.argtypes = [ctypes.c_void_p]
        d.GdipFillPath.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        d.GdipDrawPath.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        d.GdipCreateFontFamilyFromName.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p,
                                                   ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeleteFontFamily.argtypes = [ctypes.c_void_p]
        d.GdipCreateFont.argtypes = [ctypes.c_void_p, ctypes.c_float, ctypes.c_int,
                                     ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeleteFont.argtypes = [ctypes.c_void_p]
        d.GdipCreateStringFormat.argtypes = [ctypes.c_int, ctypes.c_uint16,
                                             ctypes.POINTER(ctypes.c_void_p)]
        d.GdipDeleteStringFormat.argtypes = [ctypes.c_void_p]
        d.GdipSetStringFormatAlign.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipSetStringFormatLineAlign.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipDrawString.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int,
                                     ctypes.c_void_p, ctypes.POINTER(_GpRectF),
                                     ctypes.c_void_p, ctypes.c_void_p]
        d.GdipMeasureString.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int,
                                        ctypes.c_void_p, ctypes.POINTER(_GpRectF),
                                        ctypes.c_void_p, ctypes.POINTER(_GpRectF),
                                        ctypes.POINTER(ctypes.c_int),
                                        ctypes.POINTER(ctypes.c_int)]
        d.GdipSetPixelOffsetMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        d.GdipSetCompositingMode.argtypes = [ctypes.c_void_p, ctypes.c_int]
        _GFX_READY[0] = True
    except Exception:
        return False
    return True


class SettingsGfx:
    """把设置窗口画到 sprite 的 DIB 上。所有坐标都用**逻辑像素**，
    内部统一乘 scale 转成设备像素，字号也跟着放大，因此换 DPI 不会糊。"""

    UNIT_PIXEL = 2
    SMOOTH_AA = 4
    TEXT_AA = 4
    OFFSET_HQ = 2
    FILL_WINDING = 1
    ALIGN = {"left": 0, "center": 1, "right": 2}
    LINE_ALIGN = {"top": 0, "center": 1, "bottom": 2}

    def __init__(self, sprite, scale):
        self.ok = False
        self.g = ctypes.c_void_p()
        self.s = float(scale) if scale else 1.0
        self._fills = {}
        self._pens = {}
        self._fonts = {}
        self._fmts = {}
        self._fam = None
        if not _gfx_prepare():
            return
        d = GP.dll
        try:
            if d.GdipCreateFromHDC(sprite.hdc, ctypes.byref(self.g)) != 0:
                self.g = ctypes.c_void_p()
                return
            d.GdipSetPageUnit(self.g, self.UNIT_PIXEL)
            d.GdipSetPageScale(self.g, 1.0)
            d.GdipSetSmoothingMode(self.g, self.SMOOTH_AA)
            # 内存 DC 上 ClearType 不可用，用灰度抗锯齿，边缘更稳
            d.GdipSetTextRenderingHint(self.g, self.TEXT_AA)
            d.GdipSetPixelOffsetMode(self.g, self.OFFSET_HQ)
            d.GdipSetCompositingMode(self.g, 0)  # SourceOver
            d.GdipResetClip(self.g)
            self.ok = True
        except Exception:
            self.close()

    # -- 资源 --------------------------------------------------------------
    def _family(self):
        if self._fam is not None:
            return self._fam
        d = GP.dll
        for name in ("Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", "Tahoma"):
            fam = ctypes.c_void_p()
            try:
                if d.GdipCreateFontFamilyFromName(name, None, ctypes.byref(fam)) == 0 and fam:
                    self._fam = fam
                    return fam
            except Exception:
                pass
        return None

    def _font(self, size, bold):
        key = (round(float(size) * 2.0) / 2.0, bool(bold))
        font = self._fonts.get(key)
        if font is not None:
            return font
        fam = self._family()
        if fam is None:
            return None
        font = ctypes.c_void_p()
        px = max(6.0, key[0] * self.s)
        if GP.dll.GdipCreateFont(fam, px, 1 if bold else 0, self.UNIT_PIXEL,
                                 ctypes.byref(font)) != 0:
            return None
        self._fonts[key] = font
        return font

    def _fmt(self, align, valign, wrap):
        key = (align, valign, bool(wrap))
        fmt = self._fmts.get(key)
        if fmt is not None:
            return fmt
        fmt = ctypes.c_void_p()
        flags = 0 if wrap else 0x1000  # StringFormatFlagsNoWrap
        if GP.dll.GdipCreateStringFormat(flags, 0, ctypes.byref(fmt)) != 0:
            return None
        GP.dll.GdipSetStringFormatAlign(fmt, self.ALIGN.get(align, 0))
        GP.dll.GdipSetStringFormatLineAlign(fmt, self.LINE_ALIGN.get(valign, 1))
        self._fmts[key] = fmt
        return fmt

    def _brush(self, color):
        brush = self._fills.get(color)
        if brush is None:
            brush = ctypes.c_void_p()
            if GP.dll.GdipCreateSolidFill(ctypes.c_uint32(color).value, ctypes.byref(brush)) != 0:
                return None
            self._fills[color] = brush
        return brush

    def _pen(self, color, width):
        w = max(0.7, float(width) * self.s)
        key = (color, round(w, 2))
        pen = self._pens.get(key)
        if pen is None:
            pen = ctypes.c_void_p()
            if GP.dll.GdipCreatePen1(ctypes.c_uint32(color).value, w, self.UNIT_PIXEL,
                                     ctypes.byref(pen)) != 0:
                return None
            self._pens[key] = pen
        return pen

    def close(self):
        d = getattr(GP, "dll", None)
        try:
            if d is not None:
                for h in self._fills.values():
                    d.GdipDeleteBrush(h)
                for h in self._pens.values():
                    d.GdipDeletePen(h)
                for h in self._fonts.values():
                    d.GdipDeleteFont(h)
                for h in self._fmts.values():
                    d.GdipDeleteStringFormat(h)
                if self._fam:
                    d.GdipDeleteFontFamily(self._fam)
                if self.g:
                    d.GdipDeleteGraphics(self.g)
        except Exception:
            pass
        self._fills.clear()
        self._pens.clear()
        self._fonts.clear()
        self._fmts.clear()
        self._fam = None
        self.g = ctypes.c_void_p()
        self.ok = False

    # -- 基本图元 ----------------------------------------------------------
    def _px(self, rect):
        x, y, w, h = rect
        s = self.s
        x1 = int(round(x * s))
        y1 = int(round(y * s))
        x2 = int(round((x + w) * s))
        y2 = int(round((y + h) * s))
        return x1, y1, max(0, x2 - x1), max(0, y2 - y1)

    def fill(self, rect, color):
        if not self.ok:
            return
        x, y, w, h = self._px(rect)
        if w <= 0 or h <= 0:
            return
        b = self._brush(color)
        if b is not None:
            GP.dll.GdipFillRectangleI(self.g, b, x, y, w, h)

    def ellipse(self, rect, color):
        if not self.ok:
            return
        x, y, w, h = self._px(rect)
        if w <= 0 or h <= 0:
            return
        b = self._brush(color)
        if b is not None:
            GP.dll.GdipFillEllipseI(self.g, b, x, y, w, h)

    def line(self, pts, color, width=1.0):
        if not self.ok:
            return
        pen = self._pen(color, width)
        if pen is None:
            return
        s = self.s
        x1, y1, x2, y2 = pts
        GP.dll.GdipDrawLineI(self.g, pen, int(round(x1 * s)), int(round(y1 * s)),
                             int(round(x2 * s)), int(round(y2 * s)))

    def _rrect_path(self, rect, radius):
        x, y, w, h = rect
        if w <= 0 or h <= 0:
            return None
        r = max(0.0, min(float(radius), w / 2.0, h / 2.0))
        s = self.s
        X, Y, W, H, R = x * s, y * s, w * s, h * s, r * s
        path = ctypes.c_void_p()
        if GP.dll.GdipCreatePath(self.FILL_WINDING, ctypes.byref(path)) != 0:
            return None
        dd = 2.0 * R
        GP.dll.GdipAddPathArc(path, X, Y, dd, dd, 180.0, 90.0)
        GP.dll.GdipAddPathArc(path, X + W - dd, Y, dd, dd, 270.0, 90.0)
        GP.dll.GdipAddPathArc(path, X + W - dd, Y + H - dd, dd, dd, 0.0, 90.0)
        GP.dll.GdipAddPathArc(path, X, Y + H - dd, dd, dd, 90.0, 90.0)
        GP.dll.GdipClosePathFigure(path)
        return path

    def rrect(self, rect, radius, fill_color=None, border_color=None, border=1.0):
        if not self.ok:
            return
        path = self._rrect_path(rect, radius)
        if path is None:
            return
        try:
            if fill_color is not None:
                b = self._brush(fill_color)
                if b is not None:
                    GP.dll.GdipFillPath(self.g, b, path)
            if border_color is not None and border > 0:
                bw = float(border)
                x, y, w, h = rect
                inner = (x + bw / 2.0, y + bw / 2.0, w - bw, h - bw)
                ipath = self._rrect_path(inner, max(0.0, radius - bw / 2.0))
                pen = self._pen(border_color, border)
                if pen is not None and ipath is not None:
                    try:
                        GP.dll.GdipDrawPath(self.g, pen, ipath)
                    finally:
                        GP.dll.GdipDeletePath(ipath)
        finally:
            GP.dll.GdipDeletePath(path)

    def clip(self, rect):
        if not self.ok:
            return
        x, y, w, h = self._px(rect)
        GP.dll.GdipSetClipRectI(self.g, x, y, max(0, w), max(0, h), 0)

    def unclip(self):
        if not self.ok:
            return
        GP.dll.GdipResetClip(self.g)

    def measure(self, value, size, bold=False):
        """GDI+ 实际量出的排版宽度（逻辑像素）。

        步进器编辑态要按文字真实宽度收紧绘制框；只用 _tw 估算会偏窄，
        最后一位数字会被版面裁掉（"25" 只剩 "2"）。
        """
        if not self.ok or not value:
            return 0.0
        font = self._font(size, bold)
        fmt = self._fmt("left", "center", False)
        if font is None or fmt is None:
            return _tw(value, size, bold)
        buf = ctypes.create_unicode_buffer(value)
        layout = _GpRectF(0.0, 0.0, 4000.0 * self.s, 200.0 * self.s)
        box = _GpRectF()
        try:
            if GP.dll.GdipMeasureString(self.g, buf, len(value), font,
                                        ctypes.byref(layout), fmt,
                                        ctypes.byref(box), None, None) == 0:
                return float(box.Width) / self.s
        except Exception:
            pass
        return _tw(value, size, bold)

    def text(self, rect, value, size, color, bold=False,
             align="left", valign="center", wrap=False):
        if not self.ok or not value:
            return
        x, y, w, h = self._px(rect)
        if w <= 2 or h <= 2:
            return
        font = self._font(size, bold)
        fmt = self._fmt(align, valign, wrap)
        brush = self._brush(color)
        if font is None or fmt is None or brush is None:
            return
        buf = ctypes.create_unicode_buffer(value)
        rf = _GpRectF(float(x), float(y), float(w), float(h))
        GP.dll.GdipDrawString(self.g, buf, len(value), font, ctypes.byref(rf), fmt, brush)


# --------------------------------------------------------------------------
# 精灵
# --------------------------------------------------------------------------
class Sprite:
    def __init__(self, w, h):
        self.w, self.h = int(w), int(h)
        self.hdc = gdi32.CreateCompatibleDC(None)
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = self.w
        bmi.bmiHeader.biHeight = -self.h
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        self.bits = ctypes.c_void_p()
        self.hbmp = gdi32.CreateDIBSection(None, ctypes.byref(bmi), 0, ctypes.byref(self.bits), None, 0)
        gdi32.SelectObject(self.hdc, self.hbmp)
        self.size = self.w * self.h * 4

    def blit(self, data):
        if len(data) == self.size:
            ctypes.memmove(self.bits, data, self.size)

    def stretch_from(self, data, sw, sh):
        if not self.rescale_from(data, sw, sh):
            src = Sprite(sw, sh)
            try:
                src.blit(data)
                self.stretch_from_sprite(src)
            finally:
                src.destroy()

    def rescale_from(self, data, sw, sh):
        """GDI+ HIGH_QUALITY_BICUBIC 重采样到 self 尺寸；不可用时返回 False。"""
        return bool(GP.rescale_into(data, sw, sh, self))

    def stretch_from_sprite(self, src):
        """HALFTONE StretchBlt 从已有源 DIB 拉伸到 self 尺寸（省一次临时 DIB 拷贝）。"""
        if src is None:
            return
        gdi32.SetStretchBltMode(self.hdc, 4)
        gdi32.SetBrushOrgEx(self.hdc, 0, 0, None)
        gdi32.StretchBlt(self.hdc, 0, 0, self.w, self.h, src.hdc, 0, 0, src.w, src.h, SRCCOPY)

    def flip_from(self, src):
        """水平镜像拷贝：负宽度 StretchBlt 即左右翻转（预乘 alpha 直接拷没问题）。"""
        if (src.w, src.h) != (self.w, self.h):
            return
        gdi32.SetStretchBltMode(self.hdc, 4)
        gdi32.SetBrushOrgEx(self.hdc, 0, 0, None)
        gdi32.StretchBlt(self.hdc, self.w, 0, -self.w, self.h, src.hdc, 0, 0, src.w, src.h, SRCCOPY)

    def to_bytes(self):
        return ctypes.string_at(self.bits, self.size)

    def destroy(self):
        try:
            gdi32.DeleteObject(self.hbmp)
            gdi32.DeleteDC(self.hdc)
        except Exception:
            pass


def present(hwnd, sprite, x, y, alpha=255):
    hdc_screen = user32.GetDC(None)
    blend = BLENDFUNCTION(AC_SRC_OVER, 0, max(0, min(255, int(alpha))), AC_SRC_ALPHA)
    pt_dst = POINT(int(x), int(y))
    sz = SIZE(sprite.w, sprite.h)
    pt_src = POINT(0, 0)
    try:
        user32.UpdateLayeredWindow(hwnd, hdc_screen, ctypes.byref(pt_dst), ctypes.byref(sz),
                                   sprite.hdc, ctypes.byref(pt_src), 0, ctypes.byref(blend), ULW_ALPHA)
    finally:
        user32.ReleaseDC(None, hdc_screen)


# --------------------------------------------------------------------------
# 视图
# --------------------------------------------------------------------------
class View:
    def __init__(self, name, info):
        self.name = name
        self.fps = float(info.get("fps") or 8.0)
        self.loop = bool(info.get("loop"))
        # 循环片段至少整周期连播多少秒（欢呼 / 结算是短片段，0 表示不限）
        self.min_seconds = float(info.get("min_seconds") or 0.0)
        # 非循环短视频放完末帧后额外定格多少秒（提议 / 应答 / 胜利 B 靠定格延长动作）
        self.tail_hold = float(info.get("tail_hold") or 0.0)
        self.w = int(info["w"])
        self.h = int(info["h"])
        self.paths = [os.path.join(ASSETS, p) for p in info["frames"]]
        self._frames = None
        self.count = max(1, len(self.paths))

    @property
    def frames(self):
        """所有帧的原始字节；仅在 1:1 直接合成时使用，因此惰性加载。"""
        if self._frames is None:
            out = []
            for p in self.paths:
                with open(p, "rb") as f:
                    out.append(f.read())
            self._frames = out
        return self._frames


class ScaledFrames:
    """某一视图在某个缩放比例下的帧缓存（按需缩放）。

    待机变体多（18 套 × 30 帧），一次把整视图缩完既慢又占内存，
    所以只缓存真正画过的帧；LRU 淘汰时 drop() 回收 scratch。
    """

    def __init__(self, view, scale):
        self.view = view
        self.scale = scale
        self.src_w = view.w
        self.src_h = view.h
        self.count = view.count
        self.w = max(1, int(round(view.w * scale)))
        self.h = max(1, int(round(view.h * scale)))
        self.frames = [None] * view.count
        self._scratch = None

    def get(self, i):
        data = self.frames[i]
        if data is None:
            if self._scratch is None:
                self._scratch = Sprite(self.w, self.h)
            with open(self.view.paths[i], "rb") as f:
                src = f.read()
            self._scratch.stretch_from(src, self.src_w, self.src_h)
            data = self._scratch.to_bytes()
            self.frames[i] = data
        return data

    def missing(self, i=None):
        """还没缩放的帧下标；传 i 时只问这一帧。"""
        if i is not None:
            return self.frames[i] is None
        return [k for k, d in enumerate(self.frames) if d is None]

    def warm(self, budget=1.0):
        """在预算内预缩放几帧，超时立刻返回剩余帧数（不阻塞 UI 线程）。"""
        t0 = time.perf_counter()
        done = 0
        for k, d in enumerate(self.frames):
            if d is not None:
                continue
            self.get(k)
            done += 1
            if done >= budget or (time.perf_counter() - t0) > 0.004:
                break
        return len(self.missing())

    def drop(self):
        self.frames = []
        if self._scratch is not None:
            self._scratch.destroy()
            self._scratch = None


# --------------------------------------------------------------------------
# 设置
# --------------------------------------------------------------------------
# 待机随机表演的动作池（随机权重只在 random_behavior 里用）：
# 权重越大出现得越勤。欢呼和结算都是用户最偏爱的动作，给最高权重；喝酒次之。
# 这两个字典是默认值；实际启停与权重由 settings.json 的 random_action_weights
# 逐动作覆盖（改完需要重启桌宠才生效）。
RANDOM_EXPRESSIONS = {"hooray": 10, "cheer": 4, "victory": 3, "victory_b": 3,
                      "shy": 3, "resultB": 10, "resultB2": 10, "resultC": 10}
RANDOM_MOTIONS = {"drink_a1": 2, "drink_a2": 2,
                  "drink_b1": 2, "drink_b2": 2, "drink_c1": 2, "drink_c2": 2,
                  "fidget": 2, "sip": 1, "lean": 1,
                  "vomit_03": 1, "vomit_04": 1, "vomit_05": 1, "vomit_06": 1,
                  "propose_a": 1, "propose_b": 1, "propose_c": 1,
                  "respond_a": 1, "respond_b": 1, "respond_c": 1,
                  "bow": 1, "shuffle_b": 1}
RANDOM_ACTION_WEIGHT_MAX = 1000.0


def _default_random_action_weights():
    """每个随机表演动作的默认配置：全部启用，权重取 RANDOM_* 字典的默认值。"""
    out = {}
    for pool in (RANDOM_EXPRESSIONS, RANDOM_MOTIONS):
        for name, weight in pool.items():
            out[name] = {"enabled": True, "weight": float(weight)}
    return out


DEFAULT_SETTINGS = {
    # 位置与好感度
    "cx": None, "top": None, "affection": 0,
    # 模型窗口（对应 BongoCat 2.4.1 的 OverlayConfig）
    "scale_percent": None,
    "opacity_percent": 100,
    "always_on_top": True,
    "click_through": False,
    "hold_modifier_to_interact": None,
    "keep_inside_screen": True,
    "hide_on_pointer_hover": False,
    "hide_on_pointer_hover_delay_seconds": 0.0,
    "hide_on_idle": False,
    "hide_on_idle_delay_seconds": 10.0,
    "maximum_fps": 60,
    # 模型行为（对应 ModelConfig）
    "play_motion_audio": True,
    "mirror": False,
    # 结算 A / 结算 B（resultB / resultB2）「上下跳」时窗口跟随浮动的最大幅度（像素，0 = 不浮动）
    "jump_bob_px": 6.0,
    # 「上下跳」浮动的顺滑度（0~100）：0 = 逐帧直接跟随（原效果），越大过渡越柔和
    "jump_bob_smooth": 60,
    # 「胜利」动作伸手时窗口放大：开关 / 放大倍率(%) / 放大时长(秒) /
    # 回缩时长(秒) / 峰值保持(秒) / 缓动曲线 / 顺滑度(0~100)
    "victory_zoom_enabled": True,
    "victory_zoom_percent": 150,
    "victory_zoom_in_seconds": 0.25,
    "victory_zoom_out_seconds": 0.40,
    "victory_zoom_hold_seconds": 0.0,
    "victory_zoom_ease": "ease_out",
    "victory_zoom_smooth": 60,
    "random_behavior_mode": "motions_and_expressions",
    "random_behavior_interval_seconds": 30,
    # 待机随机表演池每个动作的配置：{"动作名": {"enabled": true/false, "weight": 非负数}}；
    # 默认全部启用、权重取 RANDOM_EXPRESSIONS / RANDOM_MOTIONS；weight 0 或
    # enabled=false 不参与随机；修改 settings.json 后需重启桌宠生效。
    "random_action_weights": _default_random_action_weights(),
    # 待机轮换（BongoCat 没有，属于本桌宠自己的行为参数）
    "idle_switch_min_seconds": 28,
    "idle_switch_max_seconds": 60,
    "idle_weight_collection": 3.0,
    "idle_weight_egg": 0.35,
    "remember_last_expression": False,
    "toggle_repeated_expression": False,
    "last_expression": "",
    # 输入与交互
    "talk_enabled": True,
    # 应用与系统
    "autostart": False,
    "auto_hide_fullscreen": True,
    "show_tray_icon": True,
    "enable_shortcuts": True,
}

SCALE_MIN, SCALE_MAX = 0.25, 4.0
SCALE_PERCENT_RANGE = (25, 400)
RANDOM_MODES = ("off", "expressions", "motions", "motions_and_expressions")
HOLD_MODIFIERS = (None, "left_control", "right_control", "left_shift", "right_shift",
                  "left_alt", "right_alt", "left_meta", "right_meta")
BOOL_KEYS = tuple(k for k, v in DEFAULT_SETTINGS.items() if isinstance(v, bool))

# --------------------------------------------------------------------------
# 动作优先级
# --------------------------------------------------------------------------
# 低优先级动作不能打断正在演出的高优先级动作：set_view 会记住「这个动作还
# 要演多久」，期间只有更高优先级（或 force）能顶掉它。BongoCat 用
# allow_motion_overlap 一个布尔量糊过去，这里按动作类型分级更细一点。
PRIO_IDLE = 0        # 待机变体切换
PRIO_BLINK = 10      # 眨眼
PRIO_AMBIENT = 20    # 待机小动作、落地
PRIO_SYSTEM = 30     # 锁屏醒来、低电量、音量键
PRIO_RANDOM = 40     # 「随机播放」
PRIO_HOVER = 60      # 摸头害羞
PRIO_USER = 100      # 用户主动（点击、双击、菜单、快捷键）

# 时段台词：按小时把 by_cat 里已有的 morning/noon/... 叠到基础台词池上。
# 台词是预先渲染好的图片，新增句子要重跑 build_bubbles.py，所以这里只做「选」。
TIME_AWARE_CATS = ("talk", "click", "notice")


def period_for_hour(hour):
    """小时 → 时段分类（meta.json 里已有 morning/noon/afternoon/evening/night）。"""
    hour = int(hour) % 24
    if hour < 7:
        return "night"       # 凌晨到清晨；素材里没有单独的清晨台词
    if hour < 11:
        return "morning"
    if hour < 14:
        return "noon"
    if hour < 18:
        return "afternoon"
    if hour < 23:
        return "evening"
    return "night"

# 旧版 settings.json 的键名 → 新版键名（对齐 BongoCat 的配置命名）。
# 只在新键缺失时迁移，所以同一份文件被新旧两个版本来回写也不会丢值。
LEGACY_KEYS = {
    "scale": ("scale_percent", lambda v: None if v is None else round(float(v) * 100)),
    "opacity": ("opacity_percent", lambda v: v),
    "muted": ("play_motion_audio", lambda v: not bool(v)),
    "locked": ("click_through", lambda v: bool(v)),
    "auto_hide": ("auto_hide_fullscreen", lambda v: bool(v)),
}


def _num(value, lo, hi, default):
    """把任意值夹到 [lo, hi]；无法转换（None/NaN/非数字）时回退默认值。"""
    try:
        value = float(value)
    except (TypeError, ValueError):
        return default
    if value != value:  # NaN
        return default
    return max(lo, min(hi, value))


def _int_setting(value, lo, hi, default):
    return int(round(_num(value, lo, hi, default)))


def _coerce_bool(value, default):
    """布尔配置收敛：真布尔直接用；字符串 "1/true/yes/on" → True，
    "0/false/no/off/空" → False；其余非布尔值退回该项默认值（不因 "false" 当真）。"""
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        s = value.strip().lower()
        if s in ("1", "true", "yes", "on"):
            return True
        if s in ("0", "false", "no", "off", ""):
            return False
        return bool(default)
    if value is None:
        return bool(default)
    return bool(value)


def _random_weight_value(value, default):
    """随机表演权重：非负有限数，夹到 [0, RANDOM_ACTION_WEIGHT_MAX]；
    布尔/非数字/NaN/Inf 回退默认值。"""
    if isinstance(value, bool):
        return default
    try:
        w = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(w):
        return default
    return max(0.0, min(RANDOM_ACTION_WEIGHT_MAX, w))


def _coerce_random_action_weights(raw):
    """收敛 random_action_weights：未知动作名忽略、缺失/坏项取默认；
    enabled 只认真布尔（字符串 "false" 不算），weight 夹到 0–1000。"""
    out = _default_random_action_weights()
    src = raw if isinstance(raw, dict) else {}
    for name, item in out.items():
        given = src.get(name)
        if not isinstance(given, dict):
            continue
        enabled = given.get("enabled", item["enabled"])
        if isinstance(enabled, bool):
            item["enabled"] = enabled
        item["weight"] = _random_weight_value(given.get("weight", item["weight"]),
                                               item["weight"])
    return out


def _coerce_settings(raw):
    """把磁盘上的任意配置收敛到当前 schema：缺键取默认值、越界截断、永不抛错。

    BongoCat 的约定是旧配置必须还能加载（新字段一律带默认值），
    所以这里先做旧键迁移，再逐项校验，任何一项坏了都只退回该项默认值。
    """
    data = dict(DEFAULT_SETTINGS)
    data["random_action_weights"] = _default_random_action_weights()
    if not isinstance(raw, dict):
        return data
    merged = dict(raw)
    for old, (new, conv) in LEGACY_KEYS.items():
        if old in merged and new not in merged:
            try:
                merged[new] = conv(merged[old])
            except Exception:
                pass
    for k in DEFAULT_SETTINGS:
        if k in merged:
            data[k] = merged[k]

    for k in BOOL_KEYS:
        data[k] = _coerce_bool(data[k], DEFAULT_SETTINGS[k])

    sp = data["scale_percent"]
    data["scale_percent"] = None if sp is None else _num(sp, *SCALE_PERCENT_RANGE, 100.0)
    data["opacity_percent"] = _int_setting(data["opacity_percent"], 10, 100, 100)
    data["maximum_fps"] = _int_setting(data["maximum_fps"], 15, 100, 60)
    data["hide_on_pointer_hover_delay_seconds"] = _num(
        data["hide_on_pointer_hover_delay_seconds"], 0.0, 60.0, 0.0)
    data["hide_on_idle_delay_seconds"] = _num(
        data["hide_on_idle_delay_seconds"], 0.0, 600.0, 10.0)
    data["random_behavior_interval_seconds"] = _int_setting(
        data["random_behavior_interval_seconds"], 1, 3600, 30)
    lo = _int_setting(data["idle_switch_min_seconds"], 3, 600, 28)
    hi = _int_setting(data["idle_switch_max_seconds"], 3, 600, 60)
    if hi < lo:  # 手改配置的人写反了也别让范围变空
        hi = lo
    data["idle_switch_min_seconds"], data["idle_switch_max_seconds"] = lo, hi
    data["idle_weight_collection"] = _num(data["idle_weight_collection"], 0.05, 20.0, 3.0)
    data["idle_weight_egg"] = _num(data["idle_weight_egg"], 0.0, 20.0, 0.35)
    data["random_action_weights"] = _coerce_random_action_weights(
        data.get("random_action_weights"))
    data["jump_bob_px"] = _num(data["jump_bob_px"], JUMP_BOB_PX_MIN, JUMP_BOB_PX_MAX,
                               JUMP_BOB_PX)
    data["jump_bob_smooth"] = _int_setting(
        data["jump_bob_smooth"], JUMP_BOB_SMOOTH_MIN, JUMP_BOB_SMOOTH_MAX,
        JUMP_BOB_SMOOTH)
    data["victory_zoom_percent"] = _int_setting(
        data["victory_zoom_percent"], VICTORY_ZOOM_PERCENT_MIN,
        VICTORY_ZOOM_PERCENT_MAX, VICTORY_ZOOM_PERCENT)
    data["victory_zoom_in_seconds"] = round(_num(
        data["victory_zoom_in_seconds"], VICTORY_ZOOM_IN_MIN,
        VICTORY_ZOOM_IN_MAX, VICTORY_ZOOM_IN_SECONDS), 2)
    data["victory_zoom_out_seconds"] = round(_num(
        data["victory_zoom_out_seconds"], VICTORY_ZOOM_OUT_MIN,
        VICTORY_ZOOM_OUT_MAX, VICTORY_ZOOM_OUT_SECONDS), 2)
    data["victory_zoom_hold_seconds"] = round(_num(
        data["victory_zoom_hold_seconds"], VICTORY_ZOOM_HOLD_MIN,
        VICTORY_ZOOM_HOLD_MAX, VICTORY_ZOOM_HOLD_SECONDS), 2)
    data["victory_zoom_smooth"] = _int_setting(
        data["victory_zoom_smooth"], VICTORY_ZOOM_SMOOTH_MIN,
        VICTORY_ZOOM_SMOOTH_MAX, VICTORY_ZOOM_SMOOTH)
    if data["victory_zoom_ease"] not in VICTORY_ZOOM_EASES:
        data["victory_zoom_ease"] = VICTORY_ZOOM_EASE
    if data["random_behavior_mode"] not in RANDOM_MODES:
        data["random_behavior_mode"] = DEFAULT_SETTINGS["random_behavior_mode"]
    if data["hold_modifier_to_interact"] not in HOLD_MODIFIERS:
        data["hold_modifier_to_interact"] = None
    if not isinstance(data["last_expression"], str):
        data["last_expression"] = ""
    data["affection"] = _int_setting(data["affection"], 0, 100, 0)
    for k in ("cx", "top"):
        if data[k] is not None:
            try:
                data[k] = int(data[k])
            except (TypeError, ValueError):
                data[k] = None
    return data


def load_settings():
    try:
        with open(SETTINGS, encoding="utf-8") as f:
            raw = json.load(f)
    except Exception:
        raw = None
    return _coerce_settings(raw)


def _set_timer_resolution(on):
    """SetTimer 的触发精度受系统时钟节拍限制（默认 15.625ms）：60 FPS 的
    17ms 定时器会被抬到 31.25ms，和旧的 40 FPS（25ms→31.25ms）一样快。启动
    时请求 1ms 分辨率、退出时配对释放，帧率设置才名副其实。"""
    try:
        winmm = ctypes.WinDLL("winmm")
        if on:
            winmm.timeBeginPeriod(1)
        else:
            winmm.timeEndPeriod(1)
    except Exception:
        pass


def save_settings(data):
    # 目标文件可能被杀软/索引器/外部读取短暂占用（WinError 5），
    # 单次 replace 失败就等于这一档设置丢失，所以这里退避重试几次。
    tmp = "%s.%d.tmp" % (SETTINGS, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception:
        log_exc(*sys.exc_info())
        return
    for i in range(6):
        try:
            os.replace(tmp, SETTINGS)
            return
        except PermissionError:
            if i == 5:
                log_exc(*sys.exc_info())
                break
            time.sleep(0.02 * (i + 1))
        except Exception:
            log_exc(*sys.exc_info())
            break
    try:
        os.remove(tmp)
    except Exception:
        pass


# --------------------------------------------------------------------------
# 主程序
# --------------------------------------------------------------------------
GRAVITY = 2600.0
THROW_SPEED = 520.0
BUBBLE_CPS = 26.0
# 气泡素材几何（与 build_bubbles.py 一致）：四周留白 + 尾巴尖在身体高度的相对位置。
# up / down 的尾巴在底边 / 顶边中点、尖端离该边 10px；left / right 的尾巴尖在
# 底图竖向 60% 处、离侧边 10px；尖端相对底图中心的水平偏移都是 +3px。
BUB_MARGIN = 22
BUB_TAIL_REL = 0.60
# 缩放帧缓存槽位；待机 + 最近两个动作，LRU 保证待机帧永远不重建
SCALED_CACHE_SIZE = 8

# 「上下跳」动作（结算 A / 结算 B：resultB / resultB2）窗口垂直浮动。
# 只沿 Y 轴做一次干净的「起跳 → 到顶 → 落地」重力抛物线：基准 self.top 始终不动，
# 显示顶边走 display_top()，X 方向从不变化，所以动作结束/切换不会有残留漂移。
# 相位直接取动画状态机的帧循环（24 帧 = 1 s，第 4 帧离地、第 21 帧触地），
# 不对照素材逐帧头部位移（素材自带的抬升抖动不会叠进窗口）。起跳/落地之间
# h(u) = 4u(1-u)：单峰、上升单调减速、下落单调加速、顶点在 12.5 帧，其余帧严格 0。
# 顺滑度 jump_bob_smooth 用零相位高斯在相位域柔化抛物线（端点仍为 0、顶点仍为 1），
# 只让起落更柔和，不引入滞后、回弹或二次波动。
JUMP_BOB_PX = 6.0                 # 默认最大向上偏移（屏幕像素），可在设置 → 外观里调
JUMP_BOB_PX_MIN, JUMP_BOB_PX_MAX = 0.0, 200.0  # 设置里可调范围；0 = 不浮动
JUMP_BOB_SMOOTH = 60              # 默认顺滑度（0~100）；0 = 连续相位直接跟随抛物线
JUMP_BOB_SMOOTH_MIN, JUMP_BOB_SMOOTH_MAX = 0, 100
JUMP_BOB_SMOOTH_MAX_FRAMES = 1.5  # 顺滑度 100 时高斯核标准差（动画帧）
JUMP_BOB_RETURN_SECONDS = 0.14    # 离开动作/动作结束时残余偏移平滑归零的时长
# 每个「上下跳」视图的循环时间轴：(周期帧数, 起跳帧, 落地帧)。
# 与 assets/meta.json 的 24 帧 / 24 fps 循环一致；起跳/落地点来自逐帧实测的
# 整体抬升时间轴（f04 起跳、f21 落地，中间 f09~f15 顶点段在抛物线中心 12.5 帧）。
JUMP_BOB_TIMELINE = {
    "resultB": (24.0, 4.0, 21.0),
    "resultB2": (24.0, 4.0, 21.0),
}


def _jump_bob_height(name, frame_pos, smooth=0):
    """「上下跳」循环内连续相位 frame_pos（可为小数）的抬升比例（0~1）。

    起跳点到落地点之间是一条重力抛物线 4u(1-u)，其余相位严格为 0：
    一次跳跃只有一个峰，上升单调减速、下落单调加速，落地即停。
    smooth > 0 时对抛物线做零相位高斯平滑（标准差 = smooth/100 ×
    JUMP_BOB_SMOOTH_MAX_FRAMES 帧），端点归零、中心顶点保持 1，仍单峰单调。"""
    tl = JUMP_BOB_TIMELINE.get(name)
    if not tl:
        return 0.0
    period, takeoff, landing = tl
    span = landing - takeoff
    x = (frame_pos % period) - takeoff
    if x <= 0.0 or x >= span:
        return 0.0
    sigma = JUMP_BOB_SMOOTH_MAX_FRAMES * max(
        JUMP_BOB_SMOOTH_MIN, min(JUMP_BOB_SMOOTH_MAX, smooth)) / 100.0
    if sigma <= 1e-6:
        return 4.0 * x * (span - x) / (span * span)
    # 高斯核与抛物线的卷积（解析闭式）：q(x) = ∫_0^span p(u)·K(x-u) du，
    # 再减去 q(0)、除以 q(span/2)-q(0)，端点严格 0、顶点严格 1。
    s2 = sigma * sigma
    sq2s = sigma * math.sqrt(2.0)

    def kernel(d):
        return math.exp(-d * d / (2.0 * s2)) / (sigma * math.sqrt(2.0 * math.pi))

    def conv(xx):
        a = xx - span
        b = xx
        half_mass = 0.5 * (math.erf(b / sq2s) - math.erf(a / sq2s))
        return (4.0 / (span * span)) * (
            (xx * (span - xx) - s2) * half_mass
            + s2 * (xx * kernel(a) + (span - xx) * kernel(b)))

    q0 = conv(0.0)
    qm = conv(span * 0.5)
    v = (conv(x) - q0) / (qm - q0)
    if v < 0.0:
        return 0.0
    if v > 1.0:
        return 1.0
    return v


def _jump_bob_sync(name, frame_i, amplitude=JUMP_BOB_PX, smooth=0):
    """「上下跳」某视图第 frame_i 帧的窗口浮动偏移（向上为负，像素）。
    amplitude 为运行时的最大幅度（设置项 jump_bob_px），缺省取默认常量；
    smooth 为顺滑度（0 = 原始抛物线，不做高斯柔化）。"""
    return -amplitude * _jump_bob_height(name, float(frame_i), smooth)


def _jump_bob_at(name, frame_pos, amplitude=JUMP_BOB_PX, smooth=0):
    """连续相位 frame_pos（frame_i + acc，可为小数）处的浮动偏移（向上为负）。
    smooth > 0 时按该顺滑度对抛物线做零相位高斯柔化；smooth = 0 为原始抛物线。"""
    return -amplitude * _jump_bob_height(name, frame_pos, smooth)


def _jump_bob_value(name, frame_i, acc, smooth, amplitude=JUMP_BOB_PX):
    """当前动画相位对应的浮动偏移：smooth > 0 用连续相位（高斯柔化），
    否则逐帧采样原始抛物线。"""
    if smooth and smooth > 0:
        return _jump_bob_at(name, frame_i + acc, amplitude, smooth)
    return _jump_bob_sync(name, frame_i, amplitude)


# --------------------------------------------------------------------------
# 「胜利」动作（victory）：伸手瞬间窗口急速放大，动画结束后缩回原始大小。
# 只改变显示尺寸与显示位置：基准 self.cx/self.top 与基础帧尺寸都不动，
# 放大/回缩全程由动画状态机的连续帧相位驱动（不另起定时器）；结束时
# 严格回到原始尺寸和位置，不累积任何偏移。
# 时间轴 (伸手起点帧, 默认峰值帧, 动画结束帧)：victory 共 9 帧、8 fps，
# f004（0.500s）伸手 → f006（0.750s）巨手扑来 → 相位 9.0（1.125s）动画结束。
# 默认放大时长 0.25s = 2 帧，正好从 f004 伸到 f006 到达峰值。
# --------------------------------------------------------------------------
VICTORY_ZOOM_TIMELINE = {
    "victory": (4.0, 6.0, 9.0),
}
VICTORY_ZOOM_ENABLED = True       # 总开关
VICTORY_ZOOM_PERCENT = 150        # 默认放大到原始尺寸的 150%（1.5 倍）
VICTORY_ZOOM_PERCENT_MIN, VICTORY_ZOOM_PERCENT_MAX = 120, 200
VICTORY_ZOOM_IN_SECONDS = 0.25    # 从伸手起点放大到峰值的时间（默认正好 2 帧）
VICTORY_ZOOM_IN_MIN, VICTORY_ZOOM_IN_MAX = 0.05, 0.60
VICTORY_ZOOM_OUT_SECONDS = 0.40   # 动画结束后从峰值缩回 100% 的时间
VICTORY_ZOOM_OUT_MIN, VICTORY_ZOOM_OUT_MAX = 0.05, 2.0
VICTORY_ZOOM_HOLD_SECONDS = 0.0   # 峰值保持时长（从动画结束算起），0 = 动画一结束就回缩
VICTORY_ZOOM_HOLD_MIN, VICTORY_ZOOM_HOLD_MAX = 0.0, 3.0
VICTORY_ZOOM_EASE = "ease_out"    # 缓动曲线：先快后慢 / 两头慢中间快 / 匀速
VICTORY_ZOOM_EASES = ("ease_out", "ease_in_out", "linear")
VICTORY_ZOOM_EASE_LABEL = {"ease_out": "先快后慢",
                           "ease_in_out": "两头慢中间快",
                           "linear": "匀速"}
VICTORY_ZOOM_SMOOTH = 60          # 顺滑度（0~100）：向 S 形 smoothstep 混合
VICTORY_ZOOM_SMOOTH_MIN, VICTORY_ZOOM_SMOOTH_MAX = 0, 100
VICTORY_ZOOM_RETURN_SECONDS = 0.14  # 中途切走/动作结束回基准、改配置时的残余归零时长
VICTORY_ZOOM_RESID_EPS = 1e-3     # 残余偏移小于此值直接归零（0.03% 缩放，肉眼不可见）
VICTORY_ZOOM_STEP = 0.005         # 放大比例量化步长（0.5%），避免像素级无谓重绘
VICTORY_ZOOM_BICUBIC_MAX_PIXELS = 200_000  # 放大后像素超过此值改用 HALFTONE 快速拉伸（质量/耗时平衡）


def _victory_zoom_ease(kind, p, smooth=0):
    """放大/回缩缓动：p∈[0,1] → 进度∈[0,1]。端点精确 0/1、全程单调无过冲。

    smooth 为 0~100 的顺滑度，把曲线朝 S 形 smoothstep 混合：只改变快慢分布，
    不改变起止时刻，也不会带来回弹或反向运动。"""
    p = max(0.0, min(1.0, float(p)))
    if kind == "linear":
        e = p
    elif kind == "ease_in_out":
        e = p * p * (3.0 - 2.0 * p)
    else:  # ease_out：起步最快、接近峰值时收住，对应「突然伸手」的急速放大
        q = 1.0 - p
        e = 1.0 - q * q * q
    k = max(VICTORY_ZOOM_SMOOTH_MIN,
            min(VICTORY_ZOOM_SMOOTH_MAX, float(smooth))) / 100.0
    if k > 0.0:
        e = (1.0 - k) * e + k * (e * e * (3.0 - 2.0 * e))
    return max(0.0, min(1.0, e))


def _victory_zoom_curve(name, s, in_seconds=VICTORY_ZOOM_IN_SECONDS,
                        out_seconds=VICTORY_ZOOM_OUT_SECONDS,
                        hold_seconds=VICTORY_ZOOM_HOLD_SECONDS,
                        ease=VICTORY_ZOOM_EASE, smooth=VICTORY_ZOOM_SMOOTH,
                        fps=8.0):
    """「胜利」放大强度（0~1），输入 s = 自视图开始计的连续帧相位。

    相位取自动画状态机 frame_i + acc（动画播完后由 update_anim 锁存的动画
    结束时刻外推），所以放大/保持/回缩和动画帧共用同一个时钟：
      s <= 伸手起点             → 0（保持原始大小）
      起点 → 起点+放大时长       → 缓动放大到 1（默认 2 帧，落在 f006 峰值帧）
      到 动画结束+保持时长       → 保持 1
      保持结束 → +回缩时长       → 缓动回缩到 0（默认 3.2 帧后精确为 0）
    单峰、单调、端点精确，不回弹也没有二次波动。"""
    tl = VICTORY_ZOOM_TIMELINE.get(name)
    if not tl:
        return 0.0
    reach, _peak, anim_end = tl
    s = float(s)
    if s <= reach:
        return 0.0
    fps = float(fps or 8.0)
    in_frames = min(max(0.05, anim_end - reach),
                    max(0.05, float(in_seconds)) * fps)
    if s < reach + in_frames:
        return _victory_zoom_ease(ease, (s - reach) / in_frames, smooth)
    out_start = anim_end + max(0.0, float(hold_seconds)) * fps
    if s <= out_start:
        return 1.0
    out_frames = max(0.05, float(out_seconds)) * fps
    q = (s - out_start) / out_frames
    if q >= 1.0 - 1e-12:
        return 0.0
    return max(0.0, 1.0 - _victory_zoom_ease(ease, q, smooth))


ID_CHEER, ID_HOORAY, ID_SHY, ID_VICTORY = 1001, 1002, 1004, 1005
ID_RESULT_A, ID_RESULT_C, ID_RESULT_B = 1007, 1008, 1009
ID_GREET, ID_TALK = 1010, 1011
ID_SCALE = {25: 1012, 30: 1013, 40: 1014, 50: 1015, 60: 1016,
            75: 1020, 100: 1021, 125: 1022, 150: 1023,
            175: 1024, 200: 1025, 250: 1026, 300: 1027, 400: 1028}
ID_OPACITY = {100: 1030, 90: 1031, 80: 1032, 70: 1033,
              60: 1034, 50: 1035, 40: 1036, 30: 1037,
              20: 1038, 10: 1039}
# 开关型设置
(ID_PLAY_AUDIO, ID_CLICK_THROUGH, ID_AUTO_HIDE_FS, ID_AUTOSTART,
 ID_ALWAYS_ON_TOP, ID_KEEP_INSIDE, ID_HOVER_HIDE, ID_IDLE_HIDE,
 ID_MIRROR, ID_REMEMBER_EXPR) = 1040, 1041, 1042, 1043, 1044, 1045, 1046, 1047, 1048, 1049
ID_ABOUT, ID_TOGGLE_REPEAT, ID_SHORTCUTS = 1050, 1051, 1052
ID_TRAY_ICON, ID_HIDE_WINDOW, ID_OPEN_FOLDER = 1053, 1054, 1055
ID_OPEN_SETTINGS, ID_TALK_ENABLED = 1056, 1057
ID_RESET_POS, ID_COPY_INFO = 1058, 1059
# 六段喝酒动作（源视频 梵_喝酒_A套_01/02、B套_01/02、C套_01/02）
DRINK_VIEWS = (("drink_a1", "喝酒 A1"), ("drink_a2", "喝酒 A2"),
               ("drink_b1", "喝酒 B1"), ("drink_b2", "喝酒 B2"),
               ("drink_c1", "喝酒 C1"), ("drink_c2", "喝酒 C2"))
# 命令号显式固定，不随列表顺序漂移（右键子菜单 / 动作页的稳定 ID）
ID_DRINK = {"drink_b1": 1120, "drink_b2": 1121, "drink_c1": 1122, "drink_c2": 1123,
            "drink_a1": 1124, "drink_a2": 1125}
# 呕吐（筛选目录 梵_呕吐_03…06）、胜利 B、提议 / 应答 A/B/C（短视频定格末帧）
VOMIT_VIEWS = (("vomit_03", "呕吐 03"), ("vomit_04", "呕吐 04"),
               ("vomit_05", "呕吐 05"), ("vomit_06", "呕吐 06"))
ID_VOMIT = dict((n, 1130 + i) for i, (n, _) in enumerate(VOMIT_VIEWS))
ID_VICTORY_B = 1134
PROPOSE_VIEWS = (("propose_a", "提议 A"), ("propose_b", "提议 B"),
                 ("propose_c", "提议 C"))
ID_PROPOSE = dict((n, 1135 + i) for i, (n, _) in enumerate(PROPOSE_VIEWS))
RESPOND_VIEWS = (("respond_a", "应答 A"), ("respond_b", "应答 B"),
                 ("respond_c", "应答 C"))
ID_RESPOND = dict((n, 1138 + i) for i, (n, _) in enumerate(RESPOND_VIEWS))
# 鞠躬（梵_鞠躬_A.mp4）：软件启动起始动作 + 动作按钮；
# 洗牌（梵_洗牌_B套.mp4，角色洗牌手势，作为动作按钮 / 随机动作）。
ID_BOW, ID_SHUFFLE = 1141, 1143
# 晃一晃（梵_待机_B套.mp4）：原本是待机变体 idle_b，已从待机轮换里摘掉，
# 改为动作页里主动播放（整周期连播到 5s），也可被「记住上次使用的表情」记住。
ID_IDLE_B = 1144
# 胜利放大（设置项：总开关 + 缓动曲线选项）
ID_VICTORY_ZOOM_ENABLED = 1160
ID_VICTORY_ZOOM_EASE = {"ease_out": 1161, "ease_in_out": 1162, "linear": 1163}
# 待机变体的轮换顺序（源视频：待机循环_新_01…15、眨眼、
# 梵_待机_C套_01/03 两套贴近吧台的近景、C套_04–07 四套插入镜头式彩蛋小演出）。
# 「梵_待机_B套」（idle_b / 晃一晃）已移出待机轮换，改为可主动播放的动作。
# 只有真的存在于 meta.json 的视图才会进轮换池；"idle" 是最初的立绘待机。
IDLE_ORDER = (("idle",) + tuple("idle_n%02d" % i for i in range(1, 16))
              + ("idle_wink", "idle_c01", "idle_c03",
                 "idle_c04", "idle_c05", "idle_c06", "idle_c07"))
# 欢呼的源片段只有 0.53s（原本就是循环片段），必须连播到至少 5s
HOORAY_MIN_SECONDS = 5.0
# 晃一晃（idle_b）源片段 1s，主动播放时整周期连播到 5s
IDLE_B_MIN_SECONDS = 5.0
ID_SHOW_WINDOW = 1098
ID_EXIT = 1099
# 单选项（radio）分组
ID_RANDOM_MODE = {"off": 1060, "expressions": 1061,
                  "motions": 1062, "motions_and_expressions": 1063}
ID_RANDOM_INTERVAL = {10: 1070, 30: 1071, 60: 1072, 120: 1073,
                      300: 1074, 600: 1075, 1800: 1076, 3600: 1077}
ID_HOVER_DELAY = {0: 1080, 0.5: 1081, 1: 1082, 2: 1083, 3: 1084, 5: 1085, 10: 1086}
ID_IDLE_DELAY = {5: 1090, 10: 1091, 30: 1092, 60: 1093, 120: 1094, 300: 1095, 600: 1096}
ID_HOLD_MODIFIER = {None: 1100, "left_control": 1101, "right_control": 1102,
                    "left_shift": 1103, "right_shift": 1104, "left_alt": 1105,
                    "right_alt": 1106, "left_meta": 1107, "right_meta": 1108}
ID_FPS = {15: 1110, 24: 1111, 30: 1112, 40: 1113, 60: 1114,
          90: 1115, 120: 1116, 144: 1117, 240: 1118}
HOLD_MODIFIER_VK = {None: 0, "left_control": 0xA2, "right_control": 0xA3,
                    "left_shift": 0xA0, "right_shift": 0xA1,
                    "left_alt": 0xA4, "right_alt": 0xA5,
                    "left_meta": 0x5B, "right_meta": 0x5C}
HOLD_MODIFIER_LABEL = {
    None: "不启用", "left_control": "左 Ctrl", "right_control": "右 Ctrl",
    "left_shift": "左 Shift", "right_shift": "右 Shift",
    "left_alt": "左 Alt", "right_alt": "右 Alt",
    "left_meta": "左 Win", "right_meta": "右 Win",
}
RANDOM_MODE_LABEL = {"off": "关闭", "expressions": "仅表情",
                      "motions": "仅动作", "motions_and_expressions": "表情和动作"}


def _reverse(mapping, cmd):
    """从命令 ID 反查设置值（ID 表都没命中时返回 None）。"""
    for value, cid in mapping.items():
        if cid == cmd:
            return value
    return None


def _check(flag):
    return MF_CHECKED if flag else 0


def _fill_radio(menu, mapping, current, label):
    """按 BongoCat 的样式填一组单选项：标签 → 命令 ID，并勾选当前值。"""
    for value, cid in mapping.items():
        user32.AppendMenuW(menu, MF_STRING, cid, label(value))
    cid = mapping.get(current)
    if cid is not None:
        ids = list(mapping.values())
        user32.CheckMenuRadioItem(menu, min(ids), max(ids), cid, 0)


# --------------------------------------------------------------------------
# 设置页定义
#
# 一页 = 若干「分组」，一个分组 = 一张卡片，卡片里是一行行设置。
# 行只描述「是什么」，不描述「画在哪」——坐标由 SettingsWindow._build_page 现算，
# 这样换 DPI、滚动、改文案都不用动这份表。
# --------------------------------------------------------------------------
def _options(mapping, fmt):
    """把 {值: 命令ID} 变成按命令ID升序的 [(显示文本, 命令ID, 值)]。"""
    items = sorted(mapping.items(), key=lambda kv: kv[1])
    labels = [(fmt(value), cid, value) for value, cid in items]
    return labels


def _sw(label, name, cmd, desc=None):
    return {"k": "switch", "t": label, "name": name, "cmd": cmd, "desc": desc}


def _sel(label, name, cmdmap, options, desc=None):
    return {"k": "select", "t": label, "name": name, "cmdmap": cmdmap,
            "options": options, "desc": desc}


def _spin(label, name, lo, hi, step, unit="", dec=0, setter=None,
          depends=None, desc=None, setter_arg=None):
    """数字步进器：左「−」、中间可选中/键盘直接改的数字、右「+」（BongoCat 同款）。

    setter 是 Pet 上的方法名；给了 setter_arg 时按 setter(arg, 值) 调用，
    用于逐动作的配置写回（例如 set_random_action_weight(name, weight)）。
    """
    return {"k": "spin", "t": label, "name": name, "lo": float(lo),
            "hi": float(hi), "step": float(step), "unit": unit,
            "dec": int(dec), "setter": setter, "setter_arg": setter_arg,
            "depends": depends, "desc": desc}


def _btn(label, name, cmd, text, danger=False, desc=None):
    return {"k": "button", "t": label, "name": name, "cmd": cmd,
            "text": text, "danger": danger, "desc": desc}


def _val(label, key=None, text=None):
    return {"k": "value", "t": label, "key": key, "text": text}


def _para(text, size=12.0):
    return {"k": "para", "t": text, "size": size}


def _actions(items):
    return {"k": "actions", "items": items}


def _weight_row(label, name):
    """待机表情的一行控件：左边名称，中间权重步进器，最右启用开关。"""
    return {"k": "weight", "t": label, "name": name}


SETTINGS_ACTIONS = [
    ("敬你一杯", ID_CHEER), ("欢呼", ID_HOORAY),
    ("害羞", ID_SHY), ("胜利", ID_VICTORY),
    ("结算 A", ID_RESULT_A), ("结算 B", ID_RESULT_B), ("结算 C", ID_RESULT_C),
] + [(label, ID_DRINK[name]) for name, label in DRINK_VIEWS] + [
    ("胜利 B", ID_VICTORY_B),
] + [(label, ID_VOMIT[name]) for name, label in VOMIT_VIEWS] + [
    (label, ID_PROPOSE[name]) for name, label in PROPOSE_VIEWS] + [
    (label, ID_RESPOND[name]) for name, label in RESPOND_VIEWS] + [
    ("鞠躬", ID_BOW), ("洗牌", ID_SHUFFLE), ("晃一晃", ID_IDLE_B)]

# 待机随机表演（random_action_weights）的 UI：动作顺序固定为表情在前、动作在后，
# 每个动作一个「权重 + 启用开关」合并行；开关命令号 1170 起，与现有命令不冲突。
RANDOM_ACTION_LABELS = {
    "hooray": "欢呼", "cheer": "敬你一杯", "victory": "胜利",
    "victory_b": "胜利 B", "shy": "害羞", "resultB": "结算 A",
    "resultB2": "结算 B", "resultC": "结算 C",
    "drink_a1": "喝酒 A1", "drink_a2": "喝酒 A2",
    "drink_b1": "喝酒 B1", "drink_b2": "喝酒 B2",
    "drink_c1": "喝酒 C1", "drink_c2": "喝酒 C2",
    "fidget": "小晃", "sip": "抿一口", "lean": "凑近吧台",
    "vomit_03": "呕吐 03", "vomit_04": "呕吐 04",
    "vomit_05": "呕吐 05", "vomit_06": "呕吐 06",
    "propose_a": "提议 A", "propose_b": "提议 B", "propose_c": "提议 C",
    "respond_a": "应答 A", "respond_b": "应答 B", "respond_c": "应答 C",
    "bow": "鞠躬", "shuffle_b": "洗牌",
}
RANDOM_ACTION_ORDER = tuple(RANDOM_EXPRESSIONS) + tuple(RANDOM_MOTIONS)
ID_RANDOM_ACTION_ENABLED = dict(
    (name, 1170 + i) for i, name in enumerate(RANDOM_ACTION_ORDER))


def _random_action_enabled_key(name):
    return "random_action_enabled:" + name


def _random_action_weight_key(name):
    return "random_action_weight:" + name

# 模型行为的随机动作池：权重越大出现得越勤。
# 欢呼和结算都是用户最偏爱的动作，给最高权重；喝酒次之。
# （权重与启停的默认值在上方 RANDOM_EXPRESSIONS / RANDOM_MOTIONS。）
ACTION_SOUND = {"hooray": "cheer", "cheer": "cheer", "victory": "win",
                "victory_b": "win", "resultB": "win", "resultB2": "win", "resultC": "win",
                "shy": "click", "bow": "greet", "shuffle_b": "click",
                "drink_a1": "click", "drink_a2": "click"}

_OPT_MODIFIER = _options(ID_HOLD_MODIFIER, lambda v: HOLD_MODIFIER_LABEL.get(v, "不启用"))
_OPT_RANDOM_MODE = _options(ID_RANDOM_MODE, lambda v: RANDOM_MODE_LABEL.get(v, v))
_OPT_VICTORY_ZOOM_EASE = _options(
    ID_VICTORY_ZOOM_EASE, lambda v: VICTORY_ZOOM_EASE_LABEL.get(v, v))


def _not_off(st):
    return st.get("random_behavior_mode", "off") != "off"


def _random_action_rows():
    """「待机表情」分组：每个随机动作一行（权重步进器 + 启用开关）。"""
    rows = [_para("权重 0 或关闭开关的动作不参与随机；全部关闭或权重全为 0 时跳过本次随机。"
                  "改动即时写入 settings.json，下一次随机选择生效，无需重启。", 11.5)]
    for name in RANDOM_ACTION_ORDER:
        rows.append(_weight_row(RANDOM_ACTION_LABELS.get(name, name), name))
    return rows


SETTINGS_PAGES = [
    {
        "key": "appearance", "title": "外观",
        "desc": "大小、透明度与显示效果。",
        "groups": [
            ("外观", [
                _spin("窗口缩放", "scale_percent", 25, 400, 5, "%",
                      setter="set_scale"),
                _spin("窗口不透明度", "opacity_percent", 10, 100, 5, "%",
                      setter="set_opacity"),
                _spin("上下跳浮动幅度", "jump_bob_px", 0, 200, 0.5, " px",
                      dec=1, setter="set_jump_bob_px",
                      desc="结算 A / 结算 B 上下跳时整个窗口跟着起跳节奏浮动的最大幅度；0 表示不浮动。"),
                _spin("上下跳浮动顺滑度", "jump_bob_smooth", 0, 100, 5, "",
                      setter="set_jump_bob_smooth",
                      desc="上下跳浮动的过渡顺滑程度：数值越大起落越柔和；0 为逐帧直接跟随（原始效果）。"),
                _sw("胜利动作放大窗口", "victory_zoom_enabled", ID_VICTORY_ZOOM_ENABLED,
                    "播放「胜利」时窗口随伸手动作急速放大，动画结束后缩回原始大小。"),
                _spin("胜利放大倍率", "victory_zoom_percent", 120, 200, 5, "%",
                      setter="set_victory_zoom_percent",
                      desc="「胜利」伸手时窗口最终放大到原始尺寸的百分比；120% 起调，默认 150%。"),
                _spin("胜利放大时长", "victory_zoom_in_seconds", 0.05, 0.60, 0.05,
                      " 秒", dec=2, setter="set_victory_zoom_in_seconds",
                      desc="从伸手起点放大到峰值所用的时间（上限 0.60 秒，须落在动画结束前）；默认 0.25 秒对应第 4→6 帧的伸手动作。"),
                _spin("胜利回缩时长", "victory_zoom_out_seconds", 0.05, 2.0, 0.05,
                      " 秒", dec=2, setter="set_victory_zoom_out_seconds",
                      desc="动画结束后从峰值缩回原始大小所用的时间。"),
                _sel("胜利放大缓动", "victory_zoom_ease", ID_VICTORY_ZOOM_EASE,
                     _OPT_VICTORY_ZOOM_EASE,
                     desc="放大与回缩的快慢分布：先快后慢（伸手瞬间提速）/ 两头慢中间快 / 匀速。"),
                _spin("胜利放大顺滑度", "victory_zoom_smooth", 0, 100, 5, "",
                      setter="set_victory_zoom_smooth",
                      desc="放大与回缩的过渡顺滑程度：越大起停越柔和，只改变快慢分布、不改变起止时刻。"),
                _spin("胜利保持时长", "victory_zoom_hold_seconds", 0.0, 3.0, 0.1,
                      " 秒", dec=2, setter="set_victory_zoom_hold_seconds",
                      desc="放大到峰值后、动画结束时保持多久再开始回缩；0 表示动画一结束就开始回缩。"),
                _sw("水平翻转模型", "mirror", ID_MIRROR),
                _sw("显示台词气泡", "talk_enabled", ID_TALK_ENABLED,
                    "关掉后不再冒出打字机台词气泡。"),
            ]),
        ],
    },
    {
        "key": "actions", "title": "动作",
        "desc": "立刻做个动作，或者聊两句。",
        "groups": [
            ("动作", [
                _actions(SETTINGS_ACTIONS + [
                    ("打个招呼", ID_GREET), ("聊两句", ID_TALK)]),
            ]),
        ],
    },
    {
        "key": "behavior", "title": "模型行为",
        "desc": "音效、表情记忆与随机表演。",
        "groups": [
            ("行为", [
                _sw("播放动作音效", "play_motion_audio", ID_PLAY_AUDIO),
                _sw("记住上次使用的表情", "remember_last_expression",
                    ID_REMEMBER_EXPR),
                _sw("重复触发同一表情时回到待机", "toggle_repeated_expression",
                    ID_TOGGLE_REPEAT),
                _sel("随机播放", "random_behavior_mode", ID_RANDOM_MODE,
                     _OPT_RANDOM_MODE),
                _spin("随机播放间隔", "random_behavior_interval_seconds",
                      1, 3600, 10, " 秒", setter="set_random_interval",
                      depends=_not_off),
            ]),
            ("待机轮换", [
                _spin("每套待机停留（最短）", "idle_switch_min_seconds",
                      3, 600, 1, " 秒", setter="set_idle_switch_min"),
                _spin("每套待机停留（最长）", "idle_switch_max_seconds",
                      3, 600, 1, " 秒", setter="set_idle_switch_max"),
                _spin("常规待机出现权重", "idle_weight_collection",
                      0.05, 20, 0.05, dec=2, setter="set_idle_weight_collection",
                      desc="调高后更常回到原版待机。"),
                _spin("彩蛋待机出现权重", "idle_weight_egg",
                      0, 20, 0.05, dec=2, setter="set_idle_weight_egg",
                      desc="调低就少出彩蛋待机（C01 / C03–C07），0 表示不再随机出现。"),
            ]),
            ("待机表情", _random_action_rows()),
        ],
    },
    {
        "key": "window", "title": "模型窗口",
        "desc": "层级、鼠标交互与自动隐藏。",
        "groups": [
            ("窗口", [
                _actions([("显示模型窗口", ID_SHOW_WINDOW),
                          ("隐藏模型窗口", ID_HIDE_WINDOW)]),
                _sw("始终置顶", "always_on_top", ID_ALWAYS_ON_TOP),
                _sw("鼠标穿透", "click_through", ID_CLICK_THROUGH,
                    "开启后点击会直接穿过桌宠。"),
                _sel("按住修饰键进行交互", "hold_modifier_to_interact",
                     ID_HOLD_MODIFIER, _OPT_MODIFIER),
                _sw("保持在屏幕内", "keep_inside_screen", ID_KEEP_INSIDE),
            ]),
            ("自动隐藏与性能", [
                _sw("鼠标悬停时隐藏", "hide_on_pointer_hover", ID_HOVER_HIDE),
                _spin("悬停隐藏延迟", "hide_on_pointer_hover_delay_seconds",
                      0, 60, 0.5, " 秒", dec=1, setter="set_hover_delay",
                      depends=lambda st: bool(st.get("hide_on_pointer_hover"))),
                _sw("无操作时隐藏", "hide_on_idle", ID_IDLE_HIDE),
                _spin("无操作隐藏延迟", "hide_on_idle_delay_seconds",
                      5, 600, 5, " 秒", setter="set_idle_delay",
                      depends=lambda st: bool(st.get("hide_on_idle"))),
                _sw("全屏时自动隐藏", "auto_hide_fullscreen", ID_AUTO_HIDE_FS),
                _spin("最大帧率", "maximum_fps", 15, 100, 5, " FPS",
                      setter="set_fps"),
            ]),
        ],
    },
    {
        "key": "shortcuts", "title": "快捷键",
        "desc": "全局快捷键无需窗口焦点。",
        "groups": [
            ("快捷键", [
                _sw("启用窗口快捷键", "enable_shortcuts", ID_SHORTCUTS,
                    "关掉后 Ctrl+Alt+F / H / S 全部失效。"),
                _val("切换鼠标穿透", text="Ctrl+Alt+F"),
                _val("隐藏 / 显示桌宠", text="Ctrl+Alt+H"),
                _val("打开 / 关闭设置", text="Ctrl+Alt+S"),
            ]),
        ],
    },
    {
        "key": "system", "title": "应用与系统",
        "desc": "启动、托盘与维护。",
        "groups": [
            ("应用与系统", [
                _sw("开机自启动", "autostart", ID_AUTOSTART),
                _sw("显示系统托盘图标", "show_tray_icon", ID_TRAY_ICON),
                _btn("重置窗口位置", "reset_pos", ID_RESET_POS, "重置"),
                _btn("打开程序文件夹", "open_folder", ID_OPEN_FOLDER, "打开"),
                _btn("退出桌宠", "exit", ID_EXIT, "退出", danger=True),
            ]),
        ],
    },
    {
        "key": "about", "title": "关于",
        "desc": "版本、好感度与素材声明。",
        "groups": [
            ("版本", [
                _val("版本", key="__version__"),
                _val("好感度", key="affection"),
            ]),
            ("声明", [
                _para("美术与语音素材来自商业游戏《PUKEY_GODDESS_SHOT_TRICK》，"
                      "版权归原作方，仅限个人本地私下使用，请勿公开传播或商用。"),
                _btn("", "copy_info", ID_COPY_INFO, "复制运行信息"),
            ]),
        ],
    },
]


def _tw(text, size, bold=False):
    """粗略估算文本宽度（逻辑像素）。排版时不打开 Graphics，纯算。"""
    w = 0.0
    for ch in text:
        o = ord(ch)
        if ch == " ":
            w += size * 0.30
        elif o < 128:
            w += size * 0.56
        else:
            w += size
    if bold:
        w *= 1.06
    return w


def _wrap_text(text, width, size, bold=False):
    """按 _tw 估算宽度断行，返回行列表（设置页的段落用它算高度并逐行绘制）。"""
    lines = []
    cur = ""
    for ch in text:
        if cur and _tw(cur + ch, size, bold) > width:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def _raw_spin(el, value):
    """步进器数字本身（编辑时显示的文本），不带单位。"""
    if value is None:
        value = el["lo"]
    try:
        v = float(value)
    except (TypeError, ValueError):
        v = float(el["lo"])
    dec = int(el.get("dec", 0))
    if dec > 0:
        s = ("%." + str(dec) + "f") % v
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s or "0"
    return "%d" % int(round(v))


def _fmt_spin(el, value):
    """步进器显示文本：数字 + 单位（例如「60 FPS」「30 秒」）。"""
    return _raw_spin(el, value) + (el.get("unit") or "")


PET = None


def _wndproc(hwnd, msg, wp, lp):
    if PET is not None:
        try:
            return PET.handle(hwnd, msg, wp, lp)
        except Exception:
            log_exc(*sys.exc_info())
    return user32.DefWindowProcW(hwnd, msg, wp, lp)


WNDPROC_REF = WNDPROC(_wndproc)


class Pet:
    def __init__(self):
        with open(os.path.join(ASSETS, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
        self.meta = meta
        self.views = {k: View(k, v) for k, v in meta["views"].items()}
        self.bubbles = meta.get("bubbles") or []
        self.by_cat = {}
        for b in self.bubbles:
            b["_panel"] = None
            b["_full"] = None
            b["_side"] = None
            b["_total"] = sum(len(l) for l in b["lines"])
            self.by_cat.setdefault(b.get("cat", "talk"), []).append(b)
        self.voices_dir = os.path.join(ASSETS, "voices")
        self.voices = meta.get("voices") or {}

        self.data = load_settings()
        self.scale = self._init_scale()
        self.opacity = int(self.data["opacity_percent"])
        self.play_motion_audio = bool(self.data["play_motion_audio"])
        self.talk_enabled = bool(self.data["talk_enabled"])
        self.click_through = bool(self.data["click_through"])
        self.always_on_top = bool(self.data["always_on_top"])
        self.keep_inside = bool(self.data["keep_inside_screen"])
        self.hide_on_hover = bool(self.data["hide_on_pointer_hover"])
        self.hover_delay = float(self.data["hide_on_pointer_hover_delay_seconds"])
        self.hide_on_idle = bool(self.data["hide_on_idle"])
        self.idle_delay = float(self.data["hide_on_idle_delay_seconds"])
        self.maximum_fps = int(self.data["maximum_fps"])
        self.mirror = bool(self.data["mirror"])
        self.random_mode = self.data["random_behavior_mode"]
        self.random_interval = int(self.data["random_behavior_interval_seconds"])
        self.random_action_weights = self.data["random_action_weights"]
        self.remember_expression = bool(self.data["remember_last_expression"])
        self.last_expression = self.data["last_expression"] or ""
        self.toggle_repeat = bool(self.data["toggle_repeated_expression"])
        self.hold_modifier = self.data["hold_modifier_to_interact"]
        self.enable_shortcuts = bool(self.data["enable_shortcuts"])
        self.show_tray_icon = bool(self.data["show_tray_icon"])
        self.autostart = bool(self.data["autostart"])
        self.auto_hide = bool(self.data["auto_hide_fullscreen"])
        self.affection = int(self.data["affection"])
        self.idle_switch_min = int(self.data["idle_switch_min_seconds"])
        self.idle_switch_max = int(self.data["idle_switch_max_seconds"])
        self.idle_weight_collection = float(self.data["idle_weight_collection"])
        self.idle_weight_egg = float(self.data["idle_weight_egg"])
        self.jump_bob_px = float(self.data["jump_bob_px"])
        self.jump_bob_smooth = int(self.data["jump_bob_smooth"])
        self.victory_zoom_enabled = bool(self.data["victory_zoom_enabled"])
        self.victory_zoom_percent = int(self.data["victory_zoom_percent"])
        self.victory_zoom_in_seconds = float(self.data["victory_zoom_in_seconds"])
        self.victory_zoom_out_seconds = float(self.data["victory_zoom_out_seconds"])
        self.victory_zoom_hold_seconds = float(self.data["victory_zoom_hold_seconds"])
        self.victory_zoom_ease = self.data["victory_zoom_ease"]
        self.victory_zoom_smooth = int(self.data["victory_zoom_smooth"])

        self.view = self.views["idle"]
        self.idle_variants = [n for n in IDLE_ORDER if n in self.views]
        self.idle_name = "idle"
        self.frame_i = 0
        self.acc = 0.0
        self.revert_at = None
        self.revert_to = "idle"
        self.next_idle_switch = time.monotonic() + self._idle_switch_delay()
        self.next_blink = time.monotonic() + random.uniform(5, 13)
        self.last_tick = 0.0
        self.last_interaction = time.monotonic()
        self.last_affect = 0.0
        self._click_awarded = False
        self.next_idle = time.monotonic() + random.uniform(14, 26)
        self.next_talk = time.monotonic() + random.uniform(70, 140)
        self.next_random = time.monotonic() + self._random_delay()
        self._last_random = None
        self.hover_start = None
        self.last_notice = 0.0
        self.hover_hide_since = None
        self.hover_hidden = False
        self.idle_hidden = False
        self.user_hidden = False
        self._cursor_at_hide = (-1, -1)
        self._mod_active = False

        # 动作抢占锁：正在演出的动作没结束前，低优先级动作一律被拒。
        self.lock_until = 0.0
        self.lock_priority = 0
        # 启动动作序列：鞠躬 → 恢复上次表情（见 run() / _sequence_start）
        self.sequence = []
        self._in_sequence = False
        # 系统事件（锁屏、睡眠、低电量、音量键）
        self.locked = False
        self.next_lock_check = 0.0
        self.battery_low = False
        self.next_power_check = 0.0
        self._last_volume_reaction = 0.0
        self._volume_down = False
        self._session_registered = False
        # 时段台词
        self.period = period_for_hour(time.localtime().tm_hour)
        self._late_night_day = None   # 凌晨三点那句，一天只许说一次
        self._last_period_say = 0.0
        # 帧缓存预热
        self.next_preload = time.monotonic() + 3.0
        self._preload_name = None
        self._preload_round = 0

        self.flying = False
        self.vx = 0.0
        self.vy = 0.0
        self.dragging = False
        self.drag_dx = 0
        self.drag_dy = 0
        self.drag_moved = 0.0
        # 「上下跳」窗口浮动的当前显示偏移（负=向上）与切换视图后的残余偏移
        self.bob_off = 0.0
        self._bob_resid = 0.0
        # 「胜利」放大的当前显示偏移（0 = 原始大小）、残余偏移与动画结束时刻锁存
        self.zoom_off = 0.0
        self._zoom_resid = 0.0
        self._zoom_resid_start = 0.0   # 残余归零起点（时间驱动，与帧率无关）
        self._zoom_resid_t0 = 0.0
        self._zoom_end_at = None
        # 本次「胜利」播放开始时的缩放参数快照；播放中改配置下次播放生效
        self._zoom_cfg = None
        self.samples = []

        self.bubble = None
        self._bubble_lru = []
        self.bubble_t0 = 0.0
        self.bubble_dur = 0.0
        self.bubble_sprite = None
        self.bubble_hwnd = None
        # 上一次真正画进 bubble_sprite 的内容（台词 / 缩放 / 打字进度）；
        # 只在这三样之一变了才重画 + 重新缩放。
        self.bubble_rendered = None
        # 上一次真正合成到气泡窗口的参数；打字完成、淡入淡出之外的静止阶段
        # 每个 tick 都调用 UpdateLayeredWindow 纯属浪费（帧率越高越费）。
        self.bubble_shown = None
        # 这一口气泡开口时定下的生效缩放：她旁边空位够不够是按当前窗口位置算的，
        # 拖着她走会让这个值每帧连续变化，字会跟着抖。所以整口气泡只在变小方向更新。
        self.bubble_eff_lock = None

        self.scaled = {}
        self.sprite = None
        self.mirror_sprite = None
        # 「胜利」放大专用合成缓冲（按放大后的尺寸惰性重建，绝不触碰基准 sprite）
        self.zoom_sprite = None
        self.zoom_mirror_sprite = None
        self._zoom_src = None   # 放大快路径的未缩放源帧缓冲（按基准尺寸复用）
        self._last_render = None
        self._last_drag_say = 0.0
        self.hwnd = None
        self.tray = None
        self.taskbar_created = 0
        self.icon = None
        self.hidden = False
        self.quitting = False
        self.last_fs_check = 0.0
        self.menu_owner = None
        self._menu_open = False
        self.settings = None

        self._place_initial()

    # ---------------------------------------------------------------- 状态
    def _init_scale(self):
        s = self.data.get("scale_percent")
        if s is not None:
            return max(SCALE_MIN, min(SCALE_MAX, float(s) / 100.0))
        dpi = 96
        try:
            dpi = int(user32.GetDpiForSystem()) or 96
        except Exception:
            pass
        auto = dpi / 96.0
        for cand in (1.0, 1.25, 1.5, 0.75):
            if auto <= cand + 0.12:
                return cand
        return 1.5

    def tick_ms(self):
        # SetTimer 的最小间隔是 USER_TIMER_MINIMUM(10ms)，再小也不会更快，
        # 所以帧率上限是 100（见「最大帧率」步进器的 hi）。进程启动时已经
        # timeBeginPeriod(1) 把系统节拍抬到 1ms，17ms 的定时器就是约 17ms 一跳。
        return max(10, int(round(1000.0 / max(1, self.maximum_fps))))

    def _random_delay(self):
        return self.random_interval * random.uniform(0.8, 1.2)

    def idle_view(self):
        """当前选中的待机变体视图。"""
        return self.views.get(self.idle_name) or self.views["idle"]

    def preload_idle(self, now):
        """待机时预缩放：先把正在播的这套补齐，再轮流焐下一套。

        每次只花 ≤4ms，散在 0.2s 的节拍上，UI 线程感觉不到；
        切待机时第一圈就能直接取缓存，不再一帧一卡。
        """
        if now < self.next_preload:
            return
        self.next_preload = now + 0.2
        if self.locked or not self.visible():
            return
        if abs(self.scale - 1.0) < 1e-6:
            self._preload_name = None      # 1:1 直接用原图，没有可预热的
            return
        if (self.lock_until and now < self.lock_until) or self.view is not self.idle_view():
            return                          # 有动作在演，别跟它抢 GDI+
        name = self._preload_name
        if name not in self.views:
            if self._scaled_for(self.idle_view()).missing():
                name = self.idle_name
            else:
                pool = [n for n in self.idle_variants if n != self.idle_name]
                if not pool:
                    self._preload_name = None
                    return
                self._preload_round = (self._preload_round + 1) % len(pool)
                name = pool[self._preload_round]
            self._preload_name = name
        v = self.views.get(name)
        if v is None:
            self._preload_name = None
            return
        if not self._scaled_for(v).warm():
            self._preload_name = None       # 这套焐完了，下次换下一套

    def _idle_switch_delay(self):
        """距离下一次换待机的秒数。两端由设置决定，顺序反了也不炸。"""
        lo = min(self.idle_switch_min, self.idle_switch_max)
        hi = max(self.idle_switch_min, self.idle_switch_max)
        return random.uniform(lo, hi)

    def _pick_idle_variant(self):
        """按权重抽下一套待机变体（不改当前状态）。没别的可选时返回 None。"""
        pool = [n for n in self.idle_variants if n != self.idle_name]
        if not pool:
            return None
        # 原始立绘待机的权重高一点（默认 3 倍），否则 20 套里它几乎不露面；
        # C 套（01/03 近景 + 04–07 插入镜头小演出）是彩蛋，权重压低，偶尔才出一次。
        w = {"idle": self.idle_weight_collection,
             "idle_c01": self.idle_weight_egg, "idle_c03": self.idle_weight_egg,
             "idle_c04": self.idle_weight_egg, "idle_c05": self.idle_weight_egg,
             "idle_c06": self.idle_weight_egg, "idle_c07": self.idle_weight_egg}
        weights = [max(0.0, w.get(n, 1.0)) for n in pool]
        if sum(weights) <= 0.0:  # 全被设成 0 时退回均匀抽
            weights = [1.0] * len(pool)
        return random.choices(pool, weights)[0]

    def _idle_cut_in(self, name, priority):
        """切到待机变体 name。"""
        self.idle_name = name
        return self.set_view(name, priority=priority)

    def switch_idle_variant(self):
        """换一套待机。只在循环接缝处调用，所以不会看到跳帧。"""
        name = self._pick_idle_variant()
        if name is None:
            return
        self._idle_cut_in(name, PRIO_IDLE)

    def action_duration(self, name):
        """动作自然放完所需的时间（秒）。

        非循环视图放完就停在末帧，所以给一点余量再回待机；meta 里带
        tail_hold 的短片段（提议 / 应答 / 胜利 B）额外定格该秒数来延长动作。
        循环视图（欢呼 0.53s、结算约 1s）必须整周期连播，凑满 meta 里的
        min_seconds（没有该字段时，欢呼按 5s 兜底）。
        """
        v = self.views.get(name)
        if v is None:
            return 1.8
        period = v.count / max(1.0, v.fps)
        if v.loop:
            min_s = v.min_seconds or (HOORAY_MIN_SECONDS if name == "hooray"
                                      else IDLE_B_MIN_SECONDS if name == "idle_b" else 0.0)
            if min_s <= 0.0:
                return period
            n = max(1, int(math.ceil(min_s / period - 1e-9)))
            return n * period
        base = max(1.6, period + v.tail_hold + 0.45)
        if name in VICTORY_ZOOM_TIMELINE:
            span = self._victory_zoom_span(name, self._victory_zoom_play_cfg())
            if span > base:
                base = span
        return base

    def _victory_zoom_span(self, name, cfg):
        """一次完整「胜利」放大（动画结束 + 保持 + 回缩 + 余量）需要的秒数；
        未启用或不在缩放时间轴上返回 0。动作生命周期与回缩时长都按它推导，
        保证 hold/out 设得再长也不会被动作时长截断。"""
        tl = VICTORY_ZOOM_TIMELINE.get(name)
        if tl is None or not cfg or not cfg.get("enabled"):
            return 0.0
        v = self.views.get(name)
        fps = float(v.fps) if v is not None and v.fps else 8.0
        return (tl[2] / fps + max(0.0, float(cfg.get("hold_seconds", 0.0)))
                + max(0.0, float(cfg.get("out_seconds", 0.0))) + 0.05)

    def win_w(self):
        return max(1, int(round(self.views["idle"].w * self.scale)))

    def win_h(self):
        return max(1, int(round(self.views["idle"].h * self.scale)))

    def vscreen(self):
        return (user32.GetSystemMetrics(SM_XVIRTUALSCREEN), user32.GetSystemMetrics(SM_YVIRTUALSCREEN),
                user32.GetSystemMetrics(SM_XVIRTUALSCREEN) + user32.GetSystemMetrics(SM_CXVIRTUALSCREEN),
                user32.GetSystemMetrics(SM_YVIRTUALSCREEN) + user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))

    def work_area(self):
        r = RECT()
        if user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(r), 0):
            return (r.left, r.top, r.right, r.bottom)
        v = self.vscreen()
        return v

    def pet_work_area(self):
        """桌宠所在显示器的可用工作区（多显示器下气泡必须跟随桌宠所在的屏）。"""
        if self.hwnd:
            mon = user32.MonitorFromWindow(self.hwnd, MONITOR_DEFAULTTONEAREST)
            if mon:
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(MONITORINFO)
                if user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
                    r = mi.rcWork
                    return (r.left, r.top, r.right, r.bottom)
        return self.work_area()

    def monitor_rect(self):
        """桌宠所在显示器的完整矩形 rcMonitor（不是工作区）；放大显示按它夹取。"""
        if self.hwnd:
            try:
                mon = user32.MonitorFromWindow(self.hwnd, MONITOR_DEFAULTTONEAREST)
                if mon:
                    mi = MONITORINFO()
                    mi.cbSize = ctypes.sizeof(MONITORINFO)
                    if user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
                        r = mi.rcMonitor
                        return (r.left, r.top, r.right, r.bottom)
            except Exception:
                pass
        return self.vscreen()

    def _zoom_geo(self, zoom_off, w, h, bx, by):
        """由基准窗口矩形 (bx, by, w, h) 与当前放大偏移推出实际显示矩形。

        返回 (x, y, zw, zh, q)：q=0 时就是基准矩形本身；放大时以基准中心为轴、
        并夹在桌宠所在显示器内（贴边/默认右下角也不越屏）。render 的放置、
        光标命中、气泡几何共用这一套算法。"""
        q = int(round(float(zoom_off) / VICTORY_ZOOM_STEP))
        if q <= 0:
            return int(bx), int(by), w, h, 0
        z = 1.0 + q * VICTORY_ZOOM_STEP
        zw = max(1, int(round(w * z)))
        zh = max(1, int(round(h * z)))
        if (zw, zh) == (w, h):
            return int(bx), int(by), w, h, 0
        zx = int(bx) - (zw - w) // 2
        zy = int(by) - (zh - h) // 2
        mx0, my0, mx1, my1 = self.monitor_rect()
        zx = max(mx0, min(zx, mx1 - zw))
        zy = max(my0, min(zy, my1 - zh))
        return int(zx), int(zy), int(zw), int(zh), q

    def _display_state(self):
        """当前实际显示的矩形 (x, y, w, h, q)（含上下跳偏移与胜利放大）。"""
        w, h = self.win_w(), self.win_h()
        bx = self.cx - w // 2
        by = self.display_top()
        return self._zoom_geo(self.zoom_off, w, h, bx, by)

    def display_top(self):
        """窗口实际呈现的顶边 y：基准 self.top + 上下跳浮动偏移（偏移 0 时与旧逻辑一致）。"""
        if not self.bob_off:
            return int(self.top)
        return int(round(self.top + self.bob_off))

    def cursor_over_pet(self):
        """光标是否还在桌宠当前显示矩形内（含上下跳偏移与胜利放大；没有
        WM_MOUSELEAVE，只能主动查）。放大后的整块显示区域都算「在桌宠上」。"""
        pt = POINT()
        if not user32.GetCursorPos(ctypes.byref(pt)):
            return False
        left, top, w, h, _q = self._display_state()
        return left <= pt.x < left + w and top <= pt.y < top + h

    def _place_initial(self):
        w, h = self.win_w(), self.win_h()
        wa = self.work_area()
        cx = self.data.get("cx")
        top = self.data.get("top")
        try:
            cx = int(cx) if cx is not None else wa[2] - w // 2 - 40
        except Exception:
            cx = wa[2] - w // 2 - 40
        try:
            top = int(top) if top is not None else wa[3] - h + max(6, int(round(24 * self.scale)))
        except Exception:
            top = wa[3] - h + max(6, int(round(24 * self.scale)))
        self.cx, self.top = self.clamp_pos(cx, top)

    def clamp_pos(self, cx, top):
        w, h = self.win_w(), self.win_h()
        v = self.vscreen()
        if self.keep_inside:
            lo_x, hi_x = v[0] + w // 2, v[2] - w // 2
            lo_y, hi_y = v[1], v[3] - h
        else:
            # 允许移出屏幕，但至少留一小块可点区域，避免彻底找不回来
            keep = max(24, int(round(40 * self.scale)))
            lo_x, hi_x = v[0] - w // 2 + keep, v[2] + w // 2 - keep
            lo_y, hi_y = v[1] - h + keep, v[3] - keep
        if lo_x > hi_x:
            lo_x = hi_x = (v[0] + v[2]) // 2
        if lo_y > hi_y:
            lo_y = hi_y = v[1]
        return int(max(lo_x, min(hi_x, cx))), int(max(lo_y, min(hi_y, top)))

    def level(self):
        return 1 + min(4, self.affection // 20)

    # ---------------------------------------------------------------- 声音
    def play_sound(self, cat):
        if not self.play_motion_audio:
            return
        lst = self.voices.get(cat) or []
        if not lst:
            return
        path = os.path.join(self.voices_dir, random.choice(lst))
        try:
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        except Exception:
            pass

    # ---------------------------------------------------------------- 视图
    def _locked_out(self, priority):
        """当前动作还没演完、且新动作优先级更低时返回 True。"""
        if not self.lock_until or time.monotonic() >= self.lock_until:
            return False
        return priority < self.lock_priority

    def set_view(self, name, revert_after=None, revert_to="idle", remember=False,
                 priority=None, force=False):
        # "idle" 指「当前选中的待机变体」；待机变体名本身也切换待机（不再回来）。
        if name == "idle":
            name = self.idle_name
        elif name in self.idle_variants:
            self.idle_name = name
        v = self.views.get(name)
        if v is None:
            return False
        if priority is None:
            priority = PRIO_IDLE if name in self.idle_variants else PRIO_AMBIENT
        # 抢占规则：用户主动 > 摸头 > 随机播放 > 系统事件 > 待机小动作 > 眨眼 > 换待机。
        # 被拒时不换帧也不放音效，否则会出现「人没动、声音在响」。
        if not force and self._locked_out(priority):
            dbg("PREEMPT-DENY", name, "prio=", priority, "lock=", self.lock_priority)
            return False
        now = time.monotonic()
        if v is not self.view:
            dbg("VIEW", name)
            old_bob = self.bob_off
            self.view = v
            self.frame_i = 0
            self.acc = 0.0
            # 换视图时把当前显示偏移与新视图第 0 帧的偏移之差记为残余量，
            # update_bob 里线性归零：中途切走 / 切到另一跳都平滑回基准，不瞬移。
            self._bob_resid = old_bob - _jump_bob_value(
                v.name, 0, 0.0, self.jump_bob_smooth, self.jump_bob_px)
            # 「胜利」放大同理：换视图时把当前放大偏移吸收为残余量，
            # update_zoom 里限时归零；动画结束时刻锁存也随之失效。
            # 同时快照本次播放的缩放配置：播放中改配置不会让轨迹叠加振荡，
            # 下次播放才生效（关闭开关则立即停用，见 set_victory_zoom_enabled）。
            self._start_zoom_resid(self.zoom_off, now)
            self._zoom_end_at = None
            self._zoom_cfg = (self._victory_zoom_play_cfg()
                              if name in VICTORY_ZOOM_TIMELINE else None)
            # 原始帧只在 1:1 合成时用到；只留当前待机 + 当前视图，
            # 否则全部视图的原始帧会一直常驻。
            keep = (v.name, self.idle_name)
            for other_name, other in self.views.items():
                if other_name not in keep and other._frames is not None:
                    other._frames = None
        elif priority >= PRIO_USER and revert_after and name in VICTORY_ZOOM_TIMELINE:
            # 同一视图被用户显式重播（连续点「胜利」）：从头重演，
            # 不换视图但重置帧/时钟/缩放相位，并吸收当前缩放偏移避免跳变。
            dbg("VIEW-RESTART", name)
            old_bob = self.bob_off
            self.frame_i = 0
            self.acc = 0.0
            self._bob_resid = old_bob - _jump_bob_value(
                v.name, 0, 0.0, self.jump_bob_smooth, self.jump_bob_px)
            self._start_zoom_resid(self.zoom_off, now)
            self._zoom_end_at = None
            self._zoom_cfg = self._victory_zoom_play_cfg()
        # BongoCat 的「记住上次使用的表情」：只有用户**主动选**的表情才记
        #（动作页 / 菜单动作带 remember=True）。打招呼、空闲随机、悬停摸头、
        # 单击时的抿一口都是自动演出，记下来会让下次启动"恢复"成一个随机动作。
        if (remember and self.remember_expression
                and (name == "idle_b" or not name.startswith("idle"))
                and name != self.last_expression):
            self.last_expression = name
            self._store("last_expression", name)
        if revert_after:
            ra = float(revert_after)
            # 播放「胜利」时动作生命周期必须覆盖完整放大（结束 + 保持 + 回缩），
            # 否则大 hold/out 会在回缩中途被切走、退化成残余归零。
            span = self._victory_zoom_span(
                name, self._zoom_cfg if self._zoom_cfg is not None
                else self._victory_zoom_play_cfg())
            if span > ra:
                ra = span
            self.revert_at = now + ra
            self.revert_to = revert_to
            # 锁到这个动作演完：期间低优先级动作直接被拒，画面不会半路被切走。
            self.lock_until = self.revert_at
            self.lock_priority = priority
        else:
            self.revert_at = None
            self.lock_until = 0.0
            self.lock_priority = 0
        return True

    def play(self, name, sound=None, revert_after=None, revert_to="idle",
             remember=False, priority=None):
        # 被别的动作打断时，启动序列剩下的步骤不再补播。
        if not self._in_sequence:
            self.sequence = []
        ok = self.set_view(name, revert_after, revert_to, remember, priority)
        if ok and sound:
            self.play_sound(sound)
        return ok

    def _sequence_start(self):
        """播启动序列的下一步；成功换了视图返回 True。缺视图的步骤直接跳过。"""
        while self.sequence:
            step = self.sequence.pop(0)
            name = step["name"]
            if name not in self.views:
                continue
            self._in_sequence = True
            try:
                ok = self.play(name, step.get("sound"), step["after"], "idle",
                               priority=step.get("priority", PRIO_USER))
            finally:
                self._in_sequence = False
            if ok:
                return True
        return False

    # ---------------------------------------------------------------- 系统事件
    def _reset_timers(self, gap=6.0):
        """时间跳了一大截之后（锁屏 / 睡眠）把计时器全部推到未来。

        不推的话恢复的第一帧会把攒下的待机小动作、眨眼、台词一次性补播出来。
        """
        now = time.monotonic()
        self.last_tick = 0.0
        self.acc = 0.0
        self.next_idle = now + random.uniform(gap, gap * 2)
        self.next_blink = now + random.uniform(1.5, 4.0)
        self.next_talk = now + random.uniform(gap * 3, gap * 6)
        self.next_idle_switch = now + self._idle_switch_delay()
        self.next_random = now + self._random_delay()
        self.lock_until = 0.0
        self.lock_priority = 0
        self.revert_at = None
        self.sequence = []

    def on_session_lock(self):
        """锁屏：停下动画，锁屏背后没必要再烧 CPU。"""
        if self.locked:
            return
        dbg("SESSION-LOCK")
        self.locked = True
        self.next_lock_check = time.monotonic() + 2.0
        self.hide_bubble()
        self.persist()

    def on_session_unlock(self):
        dbg("SESSION-UNLOCK")
        self.locked = False
        self._reset_timers(4.0)
        self.play("lean", None, 2.0, priority=PRIO_SYSTEM)
        self.say("wake")

    def on_system_resume(self):
        """睡眠恢复：同样要清计时器，但不吵，只轻轻动一下。"""
        dbg("RESUME")
        self.locked = False
        self._reset_timers(5.0)
        self.play("lean", None, 1.8, priority=PRIO_SYSTEM)

    def check_lock_state(self, now):
        """兜底：个别环境下收不到 WTS 通知，靠能不能打开输入桌面判断有没有解锁。

        锁屏期间每 2 秒试一次，解锁后立刻恢复，不会永远卡在 locked。
        """
        if now < self.next_lock_check:
            return
        self.next_lock_check = now + 2.0
        h = user32.OpenInputDesktop(0, False, 0x0001)  # DESKTOP_READOBJECTS
        if not h:
            return
        user32.CloseDesktop(h)
        dbg("LOCK-STATE-POLL unlock")
        self.on_session_unlock()

    def check_power(self, now):
        """低电量提醒：掉到 20% 且没插电时提醒一次，充上电再重置。"""
        if now < self.next_power_check:
            return
        self.next_power_check = now + 30.0
        st = SYSTEM_POWER_STATUS()
        if not kernel32.GetSystemPowerStatus(ctypes.byref(st)):
            return
        if st.BatteryLifePercent == 255:          # 未知 / 没有电池（台式机）
            self.battery_low = False
            return
        on_battery = st.ACLineStatus == 0 and not (st.BatteryFlag & 0x08)
        low = bool(on_battery and st.BatteryLifePercent <= 20)
        if low and not self.battery_low:
            self.battery_low = True
            self.play("fidget", None, 1.6, priority=PRIO_SYSTEM)
            self.say("notice")
        elif not low:
            self.battery_low = False

    def check_volume_keys(self, now):
        """音量键没有任何系统通知，只能每帧看一眼键盘状态做边沿检测。"""
        down = bool(user32.GetAsyncKeyState(VK_VOLUME_UP) & 0x8000
                    or user32.GetAsyncKeyState(VK_VOLUME_DOWN) & 0x8000
                    or user32.GetAsyncKeyState(VK_VOLUME_MUTE) & 0x8000)
        was, self._volume_down = self._volume_down, down
        if not down or was:
            return
        if now - self._last_volume_reaction < 2.0:
            return
        self._last_volume_reaction = now
        # 有更高优先级的动作正在演就闭嘴，别把用户的点击/摸头挤掉
        if self.lock_until and now < self.lock_until and self.lock_priority > PRIO_SYSTEM:
            dbg("VOLUME-KEY skipped, locked by prio", self.lock_priority)
            return
        dbg("VOLUME-KEY")
        self.play("fidget", None, 1.2, priority=PRIO_SYSTEM)

    def update_period(self, now):
        """时段台词：跨时段时说一句；凌晨三点有专属彩蛋，一天一次。"""
        cur = period_for_hour(time.localtime().tm_hour)
        if cur != self.period:
            self.period = cur
            if now - self._last_period_say > 120.0 and random.random() < 0.55:
                self._last_period_say = now
                self.say(cur)
            return
        lt = time.localtime()
        if lt.tm_hour != 3:
            self._late_night_day = None
            return
        day = (lt.tm_year, lt.tm_mon, lt.tm_mday)
        if self._late_night_day == day or lt.tm_min >= 20:
            return
        self._late_night_day = day
        if now - self._last_period_say > 120.0:
            self._last_period_say = now
            self.say("night")

    def note_interaction(self):
        # 任何交互都重新计时，避免刚被戳过就立刻插入小动作/台词
        self.next_idle = time.monotonic() + random.uniform(13, 27)
        self.next_talk = time.monotonic() + random.uniform(95, 200)
        self.last_interaction = time.monotonic()

    # ---------------------------------------------------------------- 气泡
    def _bubble_free(self, wa):
        """她窗口四周在工作区里还剩多少空位：(左右那一侧能给的宽度, 上下能给的高度)。

        上 / 下摆放时气泡与窗口在 y 上完全错开、x 只要夹进工作区就行，
        所以只需要 max(她上方, 她下方) 的高度；左右摆放同理只看宽度。
        """
        wl, wt, wr, wb = self._pet_rect()
        return (max(0, max(wl - wa[0], wa[2] - wr)),
                max(0, max(wt - wa[1], wa[3] - wb)))

    @staticmethod
    def _bubble_fits(b, eff, fw, fh):
        """按 eff 缩放后，气泡能否整个落在她旁边而不压到她。

        两个分支与 _bubble_xy 的可行性判定逐字对应（侧放还要留 gap 的缝）。
        """
        gap = max(2, int(round(3 * eff)))
        return (int(round(b["h"] * eff)) <= fh
                or int(round(b["w"] * eff)) + gap <= fw)

    def _bubble_eff(self, b, cap=None):
        """气泡的生效缩放与像素尺寸 (eff, wa, bw, bh)。

        正常就是窗口缩放（与 ScaledFrames 同算法）；但整张底图必须完整放进工作区，
        否则大缩放 / 竖屏上气泡会顶出屏幕、台词被裁掉。这里顺势把生效缩放压到
        刚好放得下的最大值（-1 是给取整和贴边留的余量），于是
        bw <= 工作区宽、bh <= 工作区高 恒成立，_bubble_xy 的任何路径都不会越界。

        第二道限制：她开到很大时窗口几乎占满屏幕，按窗口缩放的气泡已经挤不进
        她旁边，硬摆就会压到她身上。这时只把气泡压到「旁边刚好放得下」的最大值
        （上 / 下看剩余高度、左 / 右看剩余宽度，取能放下的较大者），但不会压到
        0.25 以下——那已经是窗口缩放到最小档时的气泡大小。连这个下限都挤不
        进去（她几乎铺满工作区 / 比屏幕还大）就收到下限，交给 _bubble_xy 的
        最小重叠退化路径兜底，这时只压住气泡一角，不至于糊住整句台词。
        cap 是这一口气泡开口时锁定的缩放上限（只缩不放）。
        """
        wa = self.pet_work_area()
        aw = max(1, wa[2] - wa[0])
        ah = max(1, wa[3] - wa[1])
        eff = min(self.scale, (aw - 1) / float(b["w"]), (ah - 1) / float(b["h"]))
        fw, fh = self._bubble_free(wa)
        if fw or fh:
            if not self._bubble_fits(b, eff, fw, fh):
                # 侧放还要在底图和窗口之间留 gap 的缝，所以宽度上限先把它扣掉；
                # 宽度 / 高度各留 1 px 给 round，免得取整之后刚好超出一像素。
                gap = max(2, int(round(3 * eff)))
                e_w = max(0.0, (fw - gap - 1) / float(b["w"]))
                e_h = max(0.0, (fh - 1) / float(b["h"]))
                # 只压到还看得清的程度：0.25 就是窗口缩放到最小档时气泡的大小，
                # 已经比日常看的字号小了，再给更小的窄条也没有可读性。
                floor = min(eff, 0.25)
                fitted = False
                for e in sorted((min(eff, e_h), min(eff, e_w), floor), reverse=True):
                    if e >= floor and self._bubble_fits(b, e, fw, fh):
                        eff = e
                        fitted = True
                        break
                if not fitted and floor < eff:
                    # 旁边连 0.25 都塞不下（她几乎铺满屏幕）：也收到这个下限再走
                    # _bubble_xy 的最小重叠路径，让她只压住气泡一小角，而不是让
                    # 一个按窗口缩放的大气泡整块糊在她身上。
                    eff = floor
        if cap is not None:
            # 更小的 eff 一定还放得下（宽高同时线性收缩），锁低不会破坏上面那条结论
            eff = min(eff, cap)
        bw = max(1, min(aw, int(round(b["w"] * eff))))
        bh = max(1, min(ah, int(round(b["h"] * eff))))
        return eff, wa, bw, bh

    def _bubble_dims(self, b):
        """气泡随窗口缩放的像素尺寸 (eff, bw, bh)。"""
        eff, _, bw, bh = self._bubble_eff(b)
        return eff, bw, bh

    def _pet_rect(self):
        """桌宠当前实际显示的屏幕矩形（含上下跳与「胜利」放大，与 render()/
        cursor_over_pet 同一套 _display_state，放大期间气泡避让/悬停判定按显示尺寸走）。"""
        left, top, w, h, _q = self._display_state()
        return left, top, left + w, top + h

    @staticmethod
    def _rect_overlap(a, b):
        w = min(a[2], b[2]) - max(a[0], b[0])
        h = min(a[3], b[3]) - max(a[1], b[1])
        return w * h if w > 0 and h > 0 else 0

    def _bubble_xy(self, b, eff=None, wa=None, bw=None, bh=None):
        """把气泡放到桌宠窗口矩形之外，返回 (x, y, side)。

        候选顺序 正上方 → 正下方 → 右侧 → 左侧。上 / 下摆放时只夹 x、左右摆放时
        只夹 y——被夹的那根轴和窗口不重叠，夹多少都不会压到她。另一根轴也贴着
        工作区边时只往「离开她」的方向收：往下收不会越过窗口顶边，往上收不会
        越过窗口底边，左右同理，所以夹完依旧不相交；她整只滑出屏幕时尤其需要
        这一步，否则「旁边明明很宽却判成放不下」。四个候选都放不下（缩放很大、
        窗口本身比屏幕还大）才退化成完全留在屏幕内、重叠面积最小的那个——底图
        尺寸已被 _bubble_eff 限制在工作区以内，所以退化路径也一定整张在屏幕内。
        两套贴图按 side 选用对应方向的尾巴，尾巴尖正好指向她的头肩。
        两个窗口矩形不相交，所以气泡不可能挡住她，她也不可能挡住气泡。
        """
        if bw is None:
            eff, wa, bw, bh = self._bubble_eff(b)
        wl, wt, wr, wb = self._pet_rect()
        s = self.scale
        apex_dx = int(round(3 * eff))          # 尾巴尖相对底图中心的横向偏移
        # 侧放时尾巴尖在底图的竖向位置（原生像素，见 build_bubbles.py 的 tail_poly）
        body_h = b["h"] - 2 * BUB_MARGIN
        apex_n = BUB_MARGIN + int(round(body_h * BUB_TAIL_REL)) - 3
        gap = max(2, int(round(3 * eff)))      # 侧放时底图与窗口之间留一点缝
        pcx = (wl + wr) // 2
        # 侧放时让尾巴尖对着她的头肩（窗口竖向 110 设计像素处），而不是贴着窗口顶边
        side_y = wt + int(round(110 * s)) - int(round(apex_n * eff))
        up_x = int(round(pcx - bw / 2.0 - apex_dx))
        cands = (
            ("up", up_x, wt - bh),      # 气泡底边正好压在窗口顶边上，尾巴朝下
            ("down", up_x, wb),         # 气泡顶边正好压在窗口底边上，尾巴朝上
            ("right", wr + gap, side_y),
            ("left", wl - gap - bw, side_y),
        )
        pet = (wl, wt, wr, wb)
        span_x = wa[2] - wa[0]
        span_y = wa[3] - wa[1]
        fallback = None
        for side, x, y in cands:
            # 只往「离开她」的方向夹：上 / 下往远离窗口的那一侧收，右 / 左同理，
            # 夹完仍然满足 y+bh<=wt、y>=wb、x>=wr、x+bw<=wl，所以怎么夹都不会压到她。
            if side == "up":
                y = min(wt - bh, wa[3] - bh)
                if bw <= span_x and y >= wa[1]:
                    return max(wa[0], min(x, wa[2] - bw)), y, side
            elif side == "down":
                y = max(wb, wa[1])
                if bw <= span_x and y + bh <= wa[3]:
                    return max(wa[0], min(x, wa[2] - bw)), y, side
            elif side == "right":
                lo, hi = max(wa[0], wr), wa[2] - bw
                if bh <= span_y and lo <= hi:
                    return max(lo, min(x, hi)), max(wa[1], min(y, wa[3] - bh)), side
            else:
                lo, hi = wa[0], min(wl - bw, wa[2] - bw)
                if bh <= span_y and lo <= hi:
                    return max(lo, min(x, hi)), max(wa[1], min(y, wa[3] - bh)), side
            fx = max(wa[0], min(x, wa[2] - bw))
            fy = max(wa[1], min(y, wa[3] - bh))
            area = self._rect_overlap((fx, fy, fx + bw, fy + bh), pet)
            if fallback is None or area < fallback[0]:
                fallback = (area, fx, fy, side)
        return fallback[1], fallback[2], fallback[3]

    def _bubble_bytes(self, b, side):
        """气泡底图惰性读取；只保留最近 4 个，避免 14 MB 常驻。

        底板有 up / down / left / right 四张（尾巴朝向不同），带字版只有 up 那张：
        文字矩形完全落在实心身体内部，把带字版里那几行像素拷到任意方向的底板上，
        与「该方向单独画一张带字版」逐像素相同。
        """
        if b["_panel"] is None or b["_side"] != side:
            rel = b["panels"][side]
            with open(os.path.join(ASSETS, rel), "rb") as f:
                b["_panel"] = f.read()
            b["_side"] = side
        if b["_full"] is None:
            with open(os.path.join(ASSETS, b["file"]), "rb") as f:
                b["_full"] = f.read()
        if not any(o is b for o in self._bubble_lru):
            self._bubble_lru.append(b)
            while len(self._bubble_lru) > 4:
                old = self._bubble_lru.pop(0)
                if old is not b:
                    old["_panel"] = None
                    old["_full"] = None
                    old["_side"] = None
        return b["_panel"], b["_full"]

    def _bubble_frame(self, b, chars, side):
        w, stride = b["w"], b["w"] * 4
        panel, full = self._bubble_bytes(b, side)
        out = bytearray(panel)
        if chars <= 0:
            return bytes(out)
        left = chars
        lh, tx, ty = b["lineH"], b["textX"], b["textY"]
        for li, line in enumerate(b["lines"]):
            n = min(left, len(line))
            left -= n
            if n <= 0:
                break
            x0 = max(0, tx - 4)
            x1 = min(w, tx + b["charX"][li][n] + 5)
            y0 = max(0, ty + li * lh - 6)
            y1 = min(b["h"], y0 + lh + 12)
            for y in range(y0, y1):
                o = y * stride
                out[o + x0 * 4:o + x1 * 4] = full[o + x0 * 4:o + x1 * 4]
        return bytes(out)

    def say(self, cat, force=False):
        if self.hidden or self.user_hidden or self.idle_hidden or self.hover_hidden:
            return
        if not self.talk_enabled:
            return
        pool = self.by_cat.get(cat)
        if not pool:
            return
        b = random.choice(pool)
        if self.bubble is b and not force:
            # BongoCat 的「重复触发同一表情时关闭它」
            if self.toggle_repeat:
                self.hide_bubble()
            return
        self.bubble = b
        self.bubble_t0 = time.monotonic()
        self.bubble_dur = max(2.2, min(7.0, 1.5 + 0.17 * len(b["text"])))
        self.bubble_shown = None
        # 尺寸在这句话开口的一刻定下来；之后她再被拖动也只往小里调，不会每帧抖
        eff, bw, bh = self._bubble_dims(b)
        self.bubble_eff_lock = eff
        if self.bubble_sprite is None or (self.bubble_sprite.w, self.bubble_sprite.h) != (bw, bh):
            if self.bubble_sprite is not None:
                self.bubble_sprite.destroy()
            self.bubble_sprite = Sprite(bw, bh)
        # 换台词 / 换缩放后必须重画一次，否则会沿用上一条气泡的像素
        self.bubble_rendered = None
        self.update_bubble(self.bubble_t0)
        # 气泡窗创建时是隐藏的，hide_bubble 也会把它 SW_HIDE；
        # 不在这里 ShowWindow 的话，第一句之后气泡永远不再出现。
        user32.ShowWindow(self.bubble_hwnd, SW_SHOWNOACTIVATE)

    def hide_bubble(self):
        self.bubble = None
        self.bubble_shown = None
        self.bubble_rendered = None
        self.bubble_eff_lock = None
        if self.bubble_hwnd:
            user32.ShowWindow(self.bubble_hwnd, SW_HIDE)

    def update_bubble(self, now):
        if not self.bubble:
            return
        b = self.bubble
        el = now - self.bubble_t0
        if el < 0.0:
            el = 0.0
        if el >= self.bubble_dur:
            self.hide_bubble()
            return
        # 打完字就停在这个值：否则 chars 每帧都变，脏键永远不等 → 每帧都重排版+重缩放
        chars = min(b["_total"], int(el * BUBBLE_CPS))
        eff, wa, bw, bh = self._bubble_eff(b, self.bubble_eff_lock)
        # 先定摆放方向和尺寸：贴图要按 side 选对应方向的尾巴，脏键也得带上它
        x, y, side = self._bubble_xy(b, eff, wa, bw, bh)
        if self.bubble_sprite is None or (self.bubble_sprite.w, self.bubble_sprite.h) != (bw, bh):
            # 窗口缩放改了 → 气泡跟着换尺寸重建（缩放档 25%–400% 都对齐）
            if self.bubble_sprite is not None:
                self.bubble_sprite.destroy()
            self.bubble_sprite = Sprite(bw, bh)
            self.bubble_rendered = None
        # 台词、方向、缩放、打字进度四样都没变就不重画、不重新缩放。
        rkey = (b["file"], side, bw, bh, chars)
        if rkey != self.bubble_rendered:
            self.bubble_rendered = rkey
            data = self._bubble_frame(b, chars, side)
            if (bw, bh) == (b["w"], b["h"]):
                self.bubble_sprite.blit(data)
            else:
                # 按原生字号排版（字体、行高、圆角都在原生尺寸上对齐），
                # 再把整张贴图高质量缩放到窗口比例，字不会糊也不会变形。
                self.bubble_sprite.stretch_from(data, b["w"], b["h"])
        alpha = 255.0
        if el < 0.18:
            alpha = 255.0 * el / 0.18
        elif self.bubble_dur - el < 0.28:
            alpha = 255.0 * max(0.0, (self.bubble_dur - el)) / 0.28
        # 气泡窗是独立的分层窗口，不乘不透明度的话：桌宠调得很淡时，
        # 一开口就是全亮的大气泡，反而最显眼。
        alpha *= self.opacity / 100.0
        # 入场位移朝「远离桌宠」的方向，淡入的瞬间不会先压到她身上；
        # 已经贴着工作区边时把位移夹回去，只缩短滑动、不会滑出屏幕。
        off = int(round(10 * eff * (1.0 - min(1.0, el / 0.18))))
        if off:
            if side == "up":
                y -= off
            elif side == "down":
                y += off
            elif side == "right":
                x += off
            else:
                x -= off
            x = max(wa[0], min(x, wa[2] - bw))
            y = max(wa[1], min(y, wa[3] - bh))
        # 与桌宠窗口同样的脏键：字符数、透明度、位置、方向、尺寸都没变就不合成。
        key = (chars, side, int(alpha + 0.5), x, y, bw, bh)
        if key == self.bubble_shown:
            return
        self.bubble_shown = key
        present(self.bubble_hwnd, self.bubble_sprite, x, y, alpha)

    # ---------------------------------------------------------------- 亲密度
    def add_affection(self, n, force=False):
        """加好感度；3 秒冷却防连点刷分。force=True 供「组合手势」结算用。"""
        now = time.monotonic()
        if not force and now - self.last_affect < 3.0:
            return False
        self.last_affect = now
        old = self.level()
        self.affection = max(0, min(100, self.affection + n))
        if self.level() > old:
            self.play("cheer", "cheer", 2.8, priority=PRIO_USER)
            self.say("affect2" if self.level() >= 4 else "affect1")
        self.data["affection"] = self.affection
        self.update_tray_tip()
        save_settings(self.data)
        self.invalidate_settings()
        return True

    # ---------------------------------------------------------------- 渲染
    def frame_bytes(self):
        v = self.view
        i = self.frame_i % v.count
        if abs(self.scale - 1.0) < 1e-6 and v.w == self.win_w() and v.h == self.win_h():
            return v.frames[i], v.w, v.h
        cached = self._scaled_for(v)
        return cached.get(i % cached.count), cached.w, cached.h

    def _scaled_for(self, v):
        """取（必要时建立）某张图在当前缩放下的帧缓存，并把它标成最新。"""
        key = (v.name, self.scale)
        cached = self.scaled.get(key)
        if cached is None:
            while len(self.scaled) >= SCALED_CACHE_SIZE:
                old = self.scaled.pop(next(iter(self.scaled)))
                old.drop()
            cached = ScaledFrames(v, self.scale)
            self.scaled[key] = cached
        else:
            # 命中后挪到队尾（LRU）。FIFO 下待机帧和随机动作交替出现，
            # 待机帧每两次就被挤掉重建一次（GDI+ 在 UI 线程上要卡 80–110ms）。
            self.scaled.pop(key)
            self.scaled[key] = cached
        return cached

    def _destroy_zoom_sprites(self):
        """释放放大专用缓冲（不碰基准 sprite）；q 回 0、改缩放、退出时调用。"""
        for attr in ("zoom_sprite", "zoom_mirror_sprite", "_zoom_src"):
            spr = getattr(self, attr, None)
            if spr is not None:
                try:
                    spr.destroy()
                except Exception:
                    log_exc(*sys.exc_info())
                setattr(self, attr, None)

    def _zoom_source(self, data, sw, sh):
        """缩放源 DIB（按尺寸复用）：HALFTONE StretchBlt 路径的源 HDC。"""
        src = self._zoom_src
        if src is None or (src.w, src.h) != (sw, sh):
            if src is not None:
                try:
                    src.destroy()
                except Exception:
                    log_exc(*sys.exc_info())
            src = Sprite(sw, sh)
            self._zoom_src = src
        src.blit(data)
        return src

    def _stretch_zoom_frame(self, data, w, h, zw, zh):
        """把当前帧合成到 zoom_sprite（zw×zh）。

        frame_bytes() 在小缩放档给的是「原始帧→窗口尺寸」的缓存帧，直接再放大
        会二次重采样发虚；能拿到原始视图帧时优先从原始帧单次缩放：输出像素在
        VICTORY_ZOOM_BICUBIC_MAX_PIXELS 以内用 GDI+ HIGH_QUALITY_BICUBIC（40%
        缩放档 280×224 → 420×336 仅 ~9ms），更大的输出用 HALFTONE StretchBlt
        （比 bicubic 快 2.5~3 倍）；没有原始帧（测试替身/异常）退回缓存帧拉伸。"""
        v = self.view
        raw = None
        raw_w = raw_h = 0
        try:
            if v.frames is not None:
                raw_w, raw_h = int(v.w), int(v.h)
                raw = v.frames[self.frame_i % v.count]
                if raw is None or len(raw) != raw_w * raw_h * 4:
                    raw = None
        except Exception:
            raw = None
        src_data, src_w, src_h = (raw, raw_w, raw_h) if raw is not None else (data, w, h)
        if src_data is None or len(src_data) != src_w * src_h * 4:
            return
        if zw * zh <= VICTORY_ZOOM_BICUBIC_MAX_PIXELS:
            if self.zoom_sprite.rescale_from(src_data, src_w, src_h):
                return
        self.zoom_sprite.stretch_from_sprite(
            self._zoom_source(src_data, src_w, src_h))

    def render(self):
        data, w, h = self.frame_bytes()
        # 定时器按「最大帧率」跑，但画面只在换帧/移动/改透明度/缩放变化时才变，
        # 不变就跳过 UpdateLayeredWindow，省掉大量无用合成。
        top = self.display_top()
        # 「胜利」放大：只把当前帧放大显示，基准尺寸 w/h 与位置都不变。
        # 显示矩形由 _zoom_geo 统一推出（按 VICTORY_ZOOM_STEP 量化成整数 q，
        # 围绕基准中心扩张并夹在桌宠所在显示器内）；q=0 时与旧逻辑完全一致。
        dx, dy, zw, zh, q = self._zoom_geo(
            self.zoom_off, w, h, self.cx - w // 2, top)
        key = (self.view.name, self.frame_i, self.scale, self.cx, top,
               self.opacity, self.mirror, self.hover_hidden, q, dx, dy)
        if key == self._last_render:
            return
        self._last_render = key
        if q <= 0:
            self._destroy_zoom_sprites()
            if self.sprite is None or self.sprite.w != w or self.sprite.h != h:
                if self.sprite is not None:
                    self.sprite.destroy()
                self.sprite = Sprite(w, h)
            self.sprite.blit(data)
            alpha = 0 if self.hover_hidden else int(255 * self.opacity / 100.0)
            out = self.sprite
            if self.mirror:
                if self.mirror_sprite is None or (self.mirror_sprite.w, self.mirror_sprite.h) != (w, h):
                    if self.mirror_sprite is not None:
                        self.mirror_sprite.destroy()
                    self.mirror_sprite = Sprite(w, h)
                self.mirror_sprite.flip_from(self.sprite)
                out = self.mirror_sprite
            present(self.hwnd, out, dx, dy, alpha)
            return
        # 放大路径：zoom_sprite 只在尺寸变化时重建，不重建窗口、不读盘、
        # 不触碰原始帧缓存与基准 sprite。
        if self.zoom_sprite is None or (self.zoom_sprite.w, self.zoom_sprite.h) != (zw, zh):
            if self.zoom_sprite is not None:
                self.zoom_sprite.destroy()
            self.zoom_sprite = Sprite(zw, zh)
        self._stretch_zoom_frame(data, w, h, zw, zh)
        alpha = 0 if self.hover_hidden else int(255 * self.opacity / 100.0)
        out = self.zoom_sprite
        if self.mirror:
            if (self.zoom_mirror_sprite is None
                    or (self.zoom_mirror_sprite.w, self.zoom_mirror_sprite.h) != (zw, zh)):
                if self.zoom_mirror_sprite is not None:
                    self.zoom_mirror_sprite.destroy()
                self.zoom_mirror_sprite = Sprite(zw, zh)
            self.zoom_mirror_sprite.flip_from(self.zoom_sprite)
            out = self.zoom_mirror_sprite
        # 基准不再放大时位置严格复原、无累积偏移（dx/dy 与光标/气泡同一套几何）。
        present(self.hwnd, out, dx, dy, alpha)

    # ---------------------------------------------------------------- 物理
    def release_throw(self):
        now = time.monotonic()
        pts = [p for p in self.samples if now - p[0] <= 0.18]
        self.samples = []
        if len(pts) >= 2:
            t0, x0, y0 = pts[0]
            t1, x1, y1 = pts[-1]
            dt = max(0.016, t1 - t0)
            vx = (x1 - x0) / dt
            vy = (y1 - y0) / dt
            speed = math.hypot(vx, vy)
            dbg("THROW", "n=", len(pts), "speed=", int(speed), "vx=", int(vx), "vy=", int(vy))
            if speed >= THROW_SPEED:
                self.vx = max(-4200.0, min(4200.0, vx * 0.92))
                self.vy = max(-4200.0, min(4200.0, vy * 0.92))
                self.flying = True
                self.play("hooray", "cheer", priority=PRIO_USER)
                self.say("throw")
                self.add_affection(1)
                return
        self.add_affection(1)

    def on_land(self):
        dbg("LAND cx=", int(self.cx), "top=", int(self.top))
        self.play("fidget", "click", 1.4, priority=PRIO_AMBIENT)
        self.say("land")
        # 抛出后会飞一段，落地的位置才是新家；否则下次启动会回到扔出去的那一点
        self.persist()

    def update_physics(self, dt):
        if not self.flying:
            return
        self.vy += GRAVITY * dt
        self.cx += self.vx * dt
        self.top += self.vy * dt
        w, h = self.win_w(), self.win_h()
        v = self.vscreen()
        lo_x, hi_x = v[0] + w // 2, v[2] - w // 2
        lo_y, hi_y = v[1], v[3] - h
        if self.cx < lo_x:
            self.cx = lo_x
            self.vx = -self.vx * 0.58
        elif self.cx > hi_x:
            self.cx = hi_x
            self.vx = -self.vx * 0.58
        if self.top < lo_y:
            self.top = lo_y
            self.vy = abs(self.vy) * 0.45
        if self.top > hi_y:
            self.top = hi_y
            if abs(self.vy) > 420:
                self.vy = -abs(self.vy) * 0.44
                self.vx *= 0.84
            else:
                self.flying = False
                self.vx = self.vy = 0.0
                self.on_land()
        # 休止判定必须贴着地面才算数：竖直抛出时 vy 在最高点会经过 0，
        # 光看速度会把「顶点」误判成「落地」，人停在半空、也不再触发落地。
        if self.flying and self.top >= hi_y - 1 and (abs(self.vx) + abs(self.vy)) < 40:
            self.flying = False
            self.vx = self.vy = 0.0
            self.on_land()

    # ---------------------------------------------------------------- 主循环
    def tick(self):
        now = time.monotonic()
        dt = self.tick_ms() / 1000.0
        if self.last_tick:
            # 只夹断真正离谱的间隔（休眠 / 卡死），15 FPS 档的 67ms 要原样使用，
            # 否则动画与物理按 60/67 的速率走，看起来整体变慢。
            dt = max(0.001, min(0.1, now - self.last_tick))
        self.last_tick = now
        try:
            self.update_modifier()
            if self.locked:
                self.check_lock_state(now)
                return
            self.update_anim(dt, now)
            self.update_bob(dt)
            self.update_zoom(now, dt)
            self.update_physics(dt)
            self.update_hover_hide(now)
            self.update_idle_hide(now)
            self.update_idle(now)
            # 被全屏程序/用户藏起来的时候没必要合成（窗口不可见，画了也白画）
            if self.visible():
                self.render()
                self.update_bubble(now)
            self.update_period(now)
            self.check_power(now)
            self.check_volume_keys(now)
            self.preload_idle(now)
            self.check_fullscreen(now)
        except Exception:
            log_exc(*sys.exc_info())

    def visible(self):
        return not (self.hidden or self.user_hidden or self.idle_hidden)

    def update_anim(self, dt, now):
        v = self.view
        self.acc += dt * v.fps
        steps = int(self.acc)
        wrapped = False
        if steps:
            self.acc -= steps
            self.frame_i += steps
            if self.frame_i >= v.count:
                if v.loop:
                    self.frame_i = self.frame_i % v.count
                    wrapped = True
                else:
                    over = (self.frame_i + self.acc) - v.count
                    self.frame_i = v.count - 1
                    # 「胜利」放大：锁存动画真正结束的时刻（sub-frame），
                    # 让放大曲线把回缩起点对齐到动画结束。
                    if (v.name in VICTORY_ZOOM_TIMELINE
                            and self._zoom_end_at is None):
                        self._zoom_end_at = now - max(0.0, over) / float(
                            v.fps or 8.0)
        # 待机变体只在循环接缝处换，换的时候看不出跳帧
        if wrapped and v is self.idle_view() and now >= self.next_idle_switch:
            self.next_idle_switch = now + self._idle_switch_delay()
            self.switch_idle_variant()
        if self.revert_at and now >= self.revert_at:
            self.revert_at = None
            # 启动序列还有下一步（鞠躬演完接着恢复上次表情）
            if self.sequence and self._sequence_start():
                return
            # 回退是无条件的：锁刚刚到期，不能自己把自己拒掉。
            self.set_view(self.revert_to or "idle", priority=PRIO_IDLE, force=True)

    def update_bob(self, dt):
        """「上下跳」窗口浮动。基准 self.top 永不改动，无残留漂移。

        显示偏移 = 当前动画相位对应的重力抛物线偏移（顺滑度 > 0 时用
        frame_i + acc 的连续相位高斯柔化曲线，否则逐帧采样）+ 离开动作时的
        线性残余。直接赋值、不做滞后滤波：起跳/到顶/落地与动画同一时间轴，
        落地后严格为 0.0。"""
        if self._bob_resid:
            # 归零速度随幅度缩放（至少按默认幅度与当前残余量），0.14 s 内精确归零
            scale_px = max(self.jump_bob_px, JUMP_BOB_PX, abs(self._bob_resid))
            step = scale_px / JUMP_BOB_RETURN_SECONDS * dt
            if abs(self._bob_resid) <= step:
                self._bob_resid = 0.0
            else:
                self._bob_resid -= math.copysign(step, self._bob_resid)
        smooth = max(JUMP_BOB_SMOOTH_MIN,
                     min(JUMP_BOB_SMOOTH_MAX, self.jump_bob_smooth))
        synced = _jump_bob_value(self.view.name, self.frame_i, self.acc,
                                 smooth, self.jump_bob_px)
        self.bob_off = synced + self._bob_resid

    def _victory_zoom_s(self, now):
        """「胜利」动作自视图开始计的连续帧相位；不在放大时间轴上的视图返回 None。

        动画播到末帧被夹住后，用 update_anim 锁存的动画结束时刻外推相位，
        让放大/保持/回缩都跟着同一个动画时钟走，不另起定时器。"""
        tl = VICTORY_ZOOM_TIMELINE.get(self.view.name)
        if tl is None:
            return None
        if self._zoom_end_at is not None:
            fps = float(self.view.fps or 8.0)
            return tl[2] + max(0.0, now - self._zoom_end_at) * fps
        return self.frame_i + self.acc

    def _victory_zoom_play_cfg(self):
        """当前配置的缩放参数快照（播放开始时取一份，播放期间以快照为准）。"""
        return {
            "enabled": bool(self.victory_zoom_enabled),
            "percent": int(self.victory_zoom_percent),
            "in_seconds": float(self.victory_zoom_in_seconds),
            "out_seconds": float(self.victory_zoom_out_seconds),
            "hold_seconds": float(self.victory_zoom_hold_seconds),
            "ease": self.victory_zoom_ease,
            "smooth": int(self.victory_zoom_smooth),
        }

    def _start_zoom_resid(self, value, now):
        """记录残余归零起点：从当前显示值出发，按固定时长平滑归零。"""
        self._zoom_resid = float(value)
        self._zoom_resid_start = float(value)
        self._zoom_resid_t0 = float(now)

    def _zoom_resid_at(self, now):
        """残余偏移在 now 时刻的值：VICTORY_ZOOM_RETURN_SECONDS 内单调衰减到精确 0。

        时间驱动（不按 tick 折半），所以 15/60/100 fps 下总时长与首帧位移比例一致。"""
        start = self._zoom_resid_start
        if abs(start) < 1e-9:
            return 0.0
        el = (now - self._zoom_resid_t0) / max(1e-3, VICTORY_ZOOM_RETURN_SECONDS)
        if el >= 1.0:
            return 0.0
        if el <= 0.0:
            return start
        return start * (1.0 - _victory_zoom_ease("ease_out", el))

    def _resync_zoom_offset(self, now):
        """配置/状态突变后：以当前显示值为起点，限时平滑过渡到新的 live 目标。"""
        target = self._victory_zoom_target_off(now)
        self._start_zoom_resid(self.zoom_off - target, now)

    def _victory_zoom_target_off(self, now, enabled=None, percent=None,
                                 in_seconds=None, out_seconds=None,
                                 hold_seconds=None, ease=None, smooth=None):
        """当前时刻「胜利」放大应达到的显示偏移（0 = 原始大小；0.5 = 150%）。
        未启用或当前视图不在时间轴上返回 0。参数传 None 时取本次播放的
        配置快照（没有快照则取当前配置）。"""
        cfg = getattr(self, "_zoom_cfg", None)
        if cfg is None:
            cfg = self._victory_zoom_play_cfg()
        if enabled is None:
            enabled = cfg["enabled"]
        if not enabled:
            return 0.0
        tl = VICTORY_ZOOM_TIMELINE.get(self.view.name)
        if tl is None:
            return 0.0
        if percent is None:
            percent = cfg["percent"]
        if in_seconds is None:
            in_seconds = cfg["in_seconds"]
        if out_seconds is None:
            out_seconds = cfg["out_seconds"]
        if hold_seconds is None:
            hold_seconds = cfg["hold_seconds"]
        if ease is None:
            ease = cfg["ease"]
        if smooth is None:
            smooth = cfg["smooth"]
        s = self._victory_zoom_s(now)
        if s is None:
            return 0.0
        h = _victory_zoom_curve(self.view.name, s, in_seconds, out_seconds,
                                hold_seconds, ease, smooth, self.view.fps)
        return (max(1.0, float(percent) / 100.0) - 1.0) * h

    def update_zoom(self, now, dt):
        """「胜利」窗口放大：只更新显示偏移 self.zoom_off，基准尺寸/位置不动。

        同步值由动画连续相位算出（与帧事件共用同一条时间轴）；离开动作或
        动作被切走时 set_view 把当时的偏移吸收进残余量，这里按时间驱动的
        缓动在固定时长内精确归零（与帧率无关）。拖拽期间冻结缩放，避免
        以基准矩形为锚点的被拖物从光标下滑走；松手后由 on_drag_end 平滑追上。"""
        if self.dragging:
            return
        self._zoom_resid = self._zoom_resid_at(now)
        target = self._victory_zoom_target_off(now)
        off = max(0.0, target + self._zoom_resid)
        self.zoom_off = off if off > 1e-9 else 0.0

    def update_idle(self, now):
        if self.flying or self.dragging or not self.visible() or self.hover_hidden:
            return
        if self.hover_start is not None:
            # 鼠标可能早已离开桌宠：不要以为还在摸头。
            # 点击穿透时收不到 WM_MOUSEMOVE，同样视为离开。
            if self.click_through or not self.cursor_over_pet():
                self.hover_start = None
            else:
                hov = now - self.hover_start
                if hov > 1.6 and now - self.last_affect > 20:
                    self.hover_start = None
                    self.last_interaction = now
                    self.play("shy", "click", 2.4, priority=PRIO_HOVER)
                    self.say("pet")
                    self.add_affection(2)
                elif hov > 9 and now - self.last_notice > 90:
                    self.last_notice = now
                    self.say("notice")
        # 只给「待机循环_新_」（idle_n01–15）插眨眼；其它待机（立绘待机、
        # 眨眼待机、C 套近景）没有对应素材，就不插。
        if (now >= self.next_blink and self.revert_at is None
                and self.view is self.idle_view() and "blink" in self.views
                and self.idle_name.startswith("idle_n")):
            self.next_blink = now + random.uniform(5, 13)
            self.set_view("blink", 0.14, self.idle_name, priority=PRIO_BLINK)
        if now >= self.next_idle and self.revert_at is None and self.view is self.idle_view():
            self.next_idle = now + random.uniform(13, 27)
            name = random.choice(("fidget", "sip", "fidget", "lean"))
            self.play(name, None, 1.8, priority=PRIO_AMBIENT)
            if self.talk_enabled and random.random() < 0.30:
                self.say("click")
        if now >= self.next_talk:
            self.next_talk = now + random.uniform(95, 200)
            if self.talk_enabled and self.bubble is None:
                self.say("talk")
                self.play_sound("talk")
        # BongoCat 的「随机播放动作或表情」
        # 只有真的演出了才推进计时；被跳过（正忙 / 不在待机）时马上重试，
        # 否则间隔一到就被吞掉一次，看起来像"随机播放从来不动"。
        if now >= self.next_random:
            if self.random_behavior():
                self.next_random = now + self._random_delay()
            else:
                self.next_random = now + 0.8

    def _weighted_pick(self, pool):
        """按权重抽一个动作；尽量不连抽同一个。"""
        items = [(n, w) for n, w in pool.items()
                 if n in self.views and n != self._last_random]
        if not items:
            items = [(n, w) for n, w in pool.items() if n in self.views]
        if not items:
            return None
        r = random.uniform(0.0, float(sum(w for _, w in items)))
        for n, w in items:
            r -= w
            if r <= 0.0:
                return n
        return items[-1][0]

    def _random_pool(self):
        """按当前随机模式筛出参与抽取的动作 → {动作名: 权重}。

        只收录 random_action_weights 里 enabled=true 且 weight>0 的动作；
        全部禁用或权重全 0 时返回空字典（random_behavior 会跳过本次随机）。
        """
        mode = self.random_mode
        group = ()
        if mode in ("expressions", "motions_and_expressions"):
            group += tuple(RANDOM_EXPRESSIONS)
        if mode in ("motions", "motions_and_expressions"):
            group += tuple(RANDOM_MOTIONS)
        pool = {}
        for n in group:
            item = self.random_action_weights.get(n)
            if not isinstance(item, dict) or not item.get("enabled"):
                continue
            w = float(item.get("weight", 0.0))
            if w > 0.0:
                pool[n] = pool.get(n, 0.0) + w
        return pool

    def random_behavior(self):
        """随机表演一次；真的开始演出了返回 True。"""
        mode = self.random_mode
        if (mode == "off" or self.bubble is not None or self.revert_at is not None
                or self.flying or self.dragging
                or self.view is not self.idle_view()):
            return False
        pool = self._random_pool()
        if not pool:
            dbg("RANDOM", "skip: no enabled action with weight>0", "mode=", mode)
            return False
        name = self._weighted_pick(pool)
        if name is None:
            dbg("RANDOM", "skip: no playable view", "mode=", mode)
            return False
        self._last_random = name
        dbg("RANDOM", "pick=", name, "weight=", pool[name],
            "total=", sum(pool.values()))
        self.play(name, ACTION_SOUND.get(name), self.action_duration(name),
                  priority=PRIO_RANDOM)
        if random.random() < 0.35:
            self.say("cheer" if ACTION_SOUND.get(name) == "cheer" else "click")
        return True

    # ---------------------------------------------------------------- 可见性
    def show_window(self):
        dbg("SHOWWIN", "user_hidden=", self.user_hidden, "hidden=", self.hidden)
        self.user_hidden = False
        self.idle_hidden = False
        self._last_render = None
        if self.hwnd:
            user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
        self.last_interaction = time.monotonic()
        self.invalidate_settings()

    def hide_window(self):
        dbg("HIDEWIN", "user_hidden=", self.user_hidden)
        self.user_hidden = True
        self.hide_bubble()
        if self.hwnd:
            user32.ShowWindow(self.hwnd, SW_HIDE)
        self.invalidate_settings()

    def update_hover_hide(self, now):
        if not self.hide_on_hover or self.dragging or self._modifier_held():
            # 关掉功能 / 正在拖动 / 按住交互修饰键：立即恢复
            self.hover_hide_since = None
            if self.hover_hidden:
                self.hover_hidden = False
            return
        if self.cursor_over_pet():
            if self.hover_hide_since is None:
                self.hover_hide_since = now
            elif not self.hover_hidden and now - self.hover_hide_since >= self.hover_delay:
                self.hover_hidden = True
                self.hide_bubble()
        else:
            self.hover_hide_since = None
            if self.hover_hidden:
                self.hover_hidden = False

    def system_idle_seconds(self):
        info = LASTINPUTINFO()
        info.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if not user32.GetLastInputInfo(ctypes.byref(info)):
            return 0.0
        return max(0.0, (int(kernel32.GetTickCount()) - int(info.dwTime)) / 1000.0)

    def update_idle_hide(self, now):
        if not self.hide_on_idle or self.dragging:
            return
        idle = self.system_idle_seconds()
        if self.idle_hidden:
            # 任何输入（鼠标/键盘）都会让系统空闲时间归零，据此恢复
            if idle < 0.4:
                self.show_window()
            return
        if not self.visible() or self.hover_hidden:
            return
        if idle >= self.idle_delay:
            self.idle_hidden = True
            self.hide_bubble()
            user32.ShowWindow(self.hwnd, SW_HIDE)

    def _modifier_held(self):
        vk = HOLD_MODIFIER_VK.get(self.hold_modifier, 0)
        return bool(vk) and bool(user32.GetAsyncKeyState(vk) & 0x8000)

    def update_modifier(self):
        active = self._modifier_held()
        if active != self._mod_active:
            self._mod_active = active
            self.apply_click_through()

    def apply_click_through(self):
        # 点击穿透 = WS_EX_TRANSPARENT；按住交互修饰键时临时解除。
        # 气泡窗是纯展示窗口（没有消息处理），永远保持穿透——否则气泡一出现，
        # 它那块矩形就成了吞点击的死区，底下的桌面/应用都收不到鼠标。
        transparent = self.click_through and not self._mod_active
        if self.hwnd:
            ex = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE)
            new = (ex | WS_EX_TRANSPARENT) if transparent else (ex & ~WS_EX_TRANSPARENT)
            if new != ex:
                user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE, new)
        if self.bubble_hwnd:
            ex = user32.GetWindowLongPtrW(self.bubble_hwnd, GWL_EXSTYLE)
            new = ex | WS_EX_TRANSPARENT
            if new != ex:
                user32.SetWindowLongPtrW(self.bubble_hwnd, GWL_EXSTYLE, new)

    def apply_always_on_top(self):
        after = HWND_TOPMOST if self.always_on_top else HWND_NOTOPMOST
        for hwnd in (self.hwnd, self.bubble_hwnd):
            if hwnd:
                user32.SetWindowPos(hwnd, after, 0, 0, 0, 0,
                                    SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

    def check_fullscreen(self, now):
        if not self.auto_hide or now - self.last_fs_check < 1.0:
            return
        self.last_fs_check = now
        fs = self.is_foreground_fullscreen()
        if fs and not self.hidden:
            dbg("FS-HIDE", "fs=", fs, "user_hidden=", self.user_hidden)
            self.hidden = True
            self.hide_bubble()
            user32.ShowWindow(self.hwnd, SW_HIDE)
        elif not fs and self.hidden:
            dbg("FS-SHOW", "fs=", fs, "user_hidden=", self.user_hidden)
            self.hidden = False
            self._last_render = None
            if self.visible():
                user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)

    def is_foreground_fullscreen(self):
        h = user32.GetForegroundWindow()
        if not h or h == self.hwnd or h == self.bubble_hwnd:
            return False
        buf = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(h, buf, 256)
        if buf.value in ("Progman", "WorkerW", "Shell_TrayWnd", "Shell_SecondaryTrayWnd",
                         "Windows.UI.Core.CoreWindow", "MultitaskingViewFrame"):
            return False
        # 最大化（带标题栏/边框）不是全屏——否则普通最大化窗口会误把桌宠藏起来
        if user32.IsZoomed(h):
            return False
        r = RECT()
        if not user32.GetWindowRect(h, ctypes.byref(r)):
            return False
        mon = user32.MonitorFromWindow(h, MONITOR_DEFAULTTONEAREST)
        mi = MONITORINFO()
        mi.cbSize = ctypes.sizeof(MONITORINFO)
        if not user32.GetMonitorInfoW(mon, ctypes.byref(mi)):
            return False
        m = mi.rcMonitor
        # 真全屏：窗口矩形与显示器矩形几乎完全重合（±3px 兼容边框差异）
        return (abs(r.left - m.left) <= 3 and abs(r.top - m.top) <= 3
                and abs(r.right - m.right) <= 3 and abs(r.bottom - m.bottom) <= 3)

    # ---------------------------------------------------------------- 交互
    def on_click(self):
        self.note_interaction()
        self.play("sip", "click", 1.6, priority=PRIO_USER)
        self.say("click")
        self._click_awarded = self.add_affection(1)

    def on_double(self):
        self.note_interaction()
        self.play("cheer", "cheer", 2.4, priority=PRIO_USER)
        self.say("double")
        # 系统派发双击前必然先有一次单击：把那一次已经结算过的 +1 算进来，
        # 整体正好 +3，而不是被 3 秒冷却吞成只有 +1。
        extra = 3 - (1 if self._click_awarded else 0)
        self._click_awarded = False
        self.add_affection(extra, force=True)

    def on_drag_start(self):
        self.note_interaction()
        self.dragging = True
        self.flying = False
        self.vx = self.vy = 0.0
        self.drag_moved = 0.0
        self.samples = []
        self.hover_start = None
        self.play_sound("click")

    def on_drag_move(self, gx, gy):
        w, h = self.win_w(), self.win_h()
        cx = gx - self.drag_dx + w // 2
        top = gy - self.drag_dy
        nx, ny = self.clamp_pos(cx, top)
        self.drag_moved += abs(nx - self.cx) + abs(ny - self.top)
        self.cx, self.top = nx, ny
        now = time.monotonic()
        self.samples.append((now, self.cx, self.top))
        while len(self.samples) > 16:
            self.samples.pop(0)
        if self.drag_moved > 26 and now - self._last_drag_say > 2.5 and random.random() < 0.4:
            # 鼠标移动事件一秒上百个，不加冷却会每帧都重开气泡、疯狂闪烁
            self._last_drag_say = now
            self.say("drag")

    def on_drag_end(self):
        self.dragging = False
        now = time.monotonic()
        # 拖拽期间 update_zoom 冻结；松手后从冻结的显示值平滑追到恢复播放的缩放目标
        self._resync_zoom_offset(now)
        self.last_interaction = now
        if self.drag_moved < 6:
            self.on_click()
        else:
            self.release_throw()
        self.data["cx"], self.data["top"] = self.cx, self.top
        save_settings(self.data)

    # ---------------------------------------------------------------- 设置
    # 所有 setter 都遵循 BongoCat 的做法：先改内存、再落盘，任何一项失败都不影响运行。
    def scale_percent(self):
        return int(round(self.scale * 100))

    def _store(self, key, value):
        self.data[key] = value
        save_settings(self.data)
        self.invalidate_settings()

    def set_scale(self, pct):
        pct = int(max(SCALE_PERCENT_RANGE[0], min(SCALE_PERCENT_RANGE[1], int(round(pct)))))
        scale = pct / 100.0
        if abs(scale - self.scale) < 1e-6:
            return
        self.scale = scale
        for old in self.scaled.values():
            old.drop()
        self.scaled.clear()
        self._preload_name = None
        self._preload_round = 0
        self.next_preload = time.monotonic()
        # Sprite 持有 HDC + DIB，直接置 None 会漏 GDI 句柄；render() 里会按新尺寸重建。
        if self.mirror_sprite is not None:
            try:
                self.mirror_sprite.destroy()
            except Exception:
                log_exc(*sys.exc_info())
            self.mirror_sprite = None
        self.cx, self.top = self.clamp_pos(self.cx, self.top)
        # 缩放条变化后基准帧尺寸变了，放大专用缓冲按旧尺寸合成已不匹配；
        # 直接销毁置空，render() 会按新尺寸重建并立刻按新基准重算放大显示。
        for attr in ("zoom_sprite", "zoom_mirror_sprite", "_zoom_src"):
            spr = getattr(self, attr, None)
            if spr is not None:
                try:
                    spr.destroy()
                except Exception:
                    log_exc(*sys.exc_info())
                setattr(self, attr, None)
        self._store("scale_percent", pct)
        self._last_render = None
        self.render()

    def set_opacity(self, pct):
        self.opacity = int(max(10, min(100, int(round(pct)))))
        self._store("opacity_percent", self.opacity)
        self.render()

    def toggle_play_audio(self):
        self.play_motion_audio = not self.play_motion_audio
        self._store("play_motion_audio", self.play_motion_audio)

    def toggle_click_through(self):
        self.click_through = not self.click_through
        self._store("click_through", self.click_through)
        self.apply_click_through()
        self.update_tray_tip()

    def toggle_always_on_top(self):
        self.always_on_top = not self.always_on_top
        self._store("always_on_top", self.always_on_top)
        self.apply_always_on_top()

    def toggle_keep_inside(self):
        self.keep_inside = not self.keep_inside
        self._store("keep_inside_screen", self.keep_inside)
        self.cx, self.top = self.clamp_pos(self.cx, self.top)
        self.persist()

    def toggle_hover_hide(self):
        self.hide_on_hover = not self.hide_on_hover
        self._store("hide_on_pointer_hover", self.hide_on_hover)
        if not self.hide_on_hover:
            self.hover_hide_since = None
            self.hover_hidden = False
            self._last_render = None

    def toggle_idle_hide(self):
        self.hide_on_idle = not self.hide_on_idle
        self._store("hide_on_idle", self.hide_on_idle)
        if not self.hide_on_idle and self.idle_hidden:
            # 关掉功能时必须立刻叫出来，否则 update_idle_hide 会一直 return
            self.show_window()

    def toggle_mirror(self):
        self.mirror = not self.mirror
        self._store("mirror", self.mirror)
        if not self.mirror:
            spr = getattr(self, "zoom_mirror_sprite", None)
            if spr is not None:
                try:
                    spr.destroy()
                except Exception:
                    log_exc(*sys.exc_info())
                self.zoom_mirror_sprite = None
        self.render()

    def toggle_remember_expression(self):
        self.remember_expression = not self.remember_expression
        self._store("remember_last_expression", self.remember_expression)

    def toggle_toggle_repeat(self):
        self.toggle_repeat = not self.toggle_repeat
        self._store("toggle_repeated_expression", self.toggle_repeat)

    def toggle_shortcuts(self):
        self.enable_shortcuts = not self.enable_shortcuts
        self._store("enable_shortcuts", self.enable_shortcuts)
        self.apply_shortcuts()

    def toggle_tray_icon(self):
        self.show_tray_icon = not self.show_tray_icon
        self._store("show_tray_icon", self.show_tray_icon)
        if self.show_tray_icon:
            self.add_tray()
        else:
            self.remove_tray()

    def toggle_auto_hide_fs(self):
        self.auto_hide = not self.auto_hide
        self._store("auto_hide_fullscreen", self.auto_hide)
        if not self.auto_hide and self.hidden:
            # 关掉自动隐藏时如果正被全屏程序藏着，必须立刻叫出来，
            # 否则 check_fullscreen 直接 return，桌宠永远不再出现。
            self.hidden = False
            self._last_render = None
            if self.visible():
                user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)

    def set_random_mode(self, mode):
        if mode not in RANDOM_MODES:
            return
        self.random_mode = mode
        self._store("random_behavior_mode", mode)

    def set_random_interval(self, seconds):
        self.random_interval = int(max(1, min(3600, int(round(seconds)))))
        self._store("random_behavior_interval_seconds", self.random_interval)
        self.next_random = time.monotonic() + self._random_delay()

    def set_idle_switch_min(self, seconds):
        lo = int(max(3, min(600, int(round(seconds)))))
        self.idle_switch_min = lo
        # 下限越过上限时把上限顶上去，别留出一个空区间
        if self.idle_switch_max < lo:
            self.idle_switch_max = lo
            self._store("idle_switch_max_seconds", lo)
        self._store("idle_switch_min_seconds", lo)
        self.next_idle_switch = time.monotonic() + self._idle_switch_delay()

    def set_idle_switch_max(self, seconds):
        hi = int(max(3, min(600, int(round(seconds)))))
        self.idle_switch_max = hi
        if self.idle_switch_min > hi:
            self.idle_switch_min = hi
            self._store("idle_switch_min_seconds", hi)
        self._store("idle_switch_max_seconds", hi)
        self.next_idle_switch = time.monotonic() + self._idle_switch_delay()

    def set_idle_weight_collection(self, value):
        self.idle_weight_collection = float(max(0.05, min(20.0, float(value))))
        self._store("idle_weight_collection", self.idle_weight_collection)

    def set_idle_weight_egg(self, value):
        self.idle_weight_egg = float(max(0.0, min(20.0, float(value))))
        self._store("idle_weight_egg", self.idle_weight_egg)

    def set_random_action_enabled(self, name, enabled):
        """启用/禁用某个待机随机表演动作（写回 settings.json）。"""
        item = self.random_action_weights.get(name)
        if item is None:
            return
        item["enabled"] = bool(enabled)
        self._store("random_action_weights", self.random_action_weights)

    def set_random_action_weight(self, name, weight):
        """设置某个待机随机表演动作的权重（0–1000，写回 settings.json）。"""
        item = self.random_action_weights.get(name)
        if item is None:
            return
        item["weight"] = _random_weight_value(weight, item.get("weight", 0.0))
        self._store("random_action_weights", self.random_action_weights)

    def set_hover_delay(self, seconds):
        self.hover_delay = float(max(0.0, min(60.0, float(seconds))))
        self._store("hide_on_pointer_hover_delay_seconds", self.hover_delay)

    def set_idle_delay(self, seconds):
        self.idle_delay = float(max(0.0, min(600.0, float(seconds))))
        self._store("hide_on_idle_delay_seconds", self.idle_delay)

    def set_hold_modifier(self, key):
        if key not in HOLD_MODIFIERS:
            return
        self.hold_modifier = key
        self._store("hold_modifier_to_interact", key)
        self._mod_active = False
        self.apply_click_through()

    def set_fps(self, fps):
        self.maximum_fps = int(max(15, min(100, int(round(fps)))))
        self._store("maximum_fps", self.maximum_fps)
        if self.hwnd:
            user32.SetTimer(self.hwnd, 1, self.tick_ms(), None)

    def set_jump_bob_px(self, value):
        """调整「上下跳」窗口浮动幅度（0~200 px）。动作播到一半时改也平滑：
        把当前显示偏移与新幅度下的同步值之差并入残余量，由 update_bob 线性归零。"""
        amp = float(max(JUMP_BOB_PX_MIN, min(JUMP_BOB_PX_MAX, float(value))))
        if abs(amp - self.jump_bob_px) < 1e-6:
            return
        self._bob_resid = self.bob_off - _jump_bob_value(
            self.view.name, self.frame_i, self.acc, self.jump_bob_smooth, amp)
        self.jump_bob_px = amp
        self._store("jump_bob_px", amp)

    def set_jump_bob_smooth(self, value):
        """调整「上下跳」浮动顺滑度（0~100 整数）。只改高斯柔化程度；
        动作播到一半改时把当前显示偏移与新曲线之差并入残余量，
        由 update_bob 线性归零，不跳变。"""
        smooth = int(max(JUMP_BOB_SMOOTH_MIN,
                         min(JUMP_BOB_SMOOTH_MAX, int(round(float(value))))))
        if smooth == self.jump_bob_smooth:
            return
        self._bob_resid = self.bob_off - _jump_bob_value(
            self.view.name, self.frame_i, self.acc, smooth, self.jump_bob_px)
        self.jump_bob_smooth = smooth
        self._store("jump_bob_smooth", smooth)

    # ---- 胜利放大（外观/行为）--------------------------------------------
    # 播放期间修改参数只在下次播放生效（本次播放用开始时的快照 _zoom_cfg，
    # 方向/时长不突变，也不会出现回弹或二次波动）；只有「关闭放大」立刻生效：
    # 当前显示值平滑收回原始大小（时间驱动残余归零），不会硬跳。
    def set_victory_zoom_enabled(self, on):
        on = bool(on)
        if on == self.victory_zoom_enabled:
            return
        self.victory_zoom_enabled = on
        self._store("victory_zoom_enabled", on)
        if not on:
            # 快照一份「已关闭」的本次播放配置：即使播放中途又打开开关，
            # 本次播放也保持关闭（不会从 0 突然弹回相位对应值），下次播放才生效。
            cfg = self._zoom_cfg
            if not isinstance(cfg, dict):
                cfg = self._victory_zoom_play_cfg()
            cfg = dict(cfg)
            cfg["enabled"] = False
            self._zoom_cfg = cfg
            self._resync_zoom_offset(time.monotonic())

    def set_victory_zoom_percent(self, pct):
        pct = int(max(VICTORY_ZOOM_PERCENT_MIN,
                      min(VICTORY_ZOOM_PERCENT_MAX, int(round(pct)))))
        if pct == self.victory_zoom_percent:
            return
        self.victory_zoom_percent = pct
        self._store("victory_zoom_percent", pct)

    def set_victory_zoom_in_seconds(self, value):
        v = round(float(max(VICTORY_ZOOM_IN_MIN,
                            min(VICTORY_ZOOM_IN_MAX, float(value)))), 2)
        if abs(v - self.victory_zoom_in_seconds) < 1e-6:
            return
        self.victory_zoom_in_seconds = v
        self._store("victory_zoom_in_seconds", v)

    def set_victory_zoom_out_seconds(self, value):
        v = round(float(max(VICTORY_ZOOM_OUT_MIN,
                            min(VICTORY_ZOOM_OUT_MAX, float(value)))), 2)
        if abs(v - self.victory_zoom_out_seconds) < 1e-6:
            return
        self.victory_zoom_out_seconds = v
        self._store("victory_zoom_out_seconds", v)

    def set_victory_zoom_hold_seconds(self, value):
        v = round(float(max(VICTORY_ZOOM_HOLD_MIN,
                            min(VICTORY_ZOOM_HOLD_MAX, float(value)))), 2)
        if abs(v - self.victory_zoom_hold_seconds) < 1e-6:
            return
        self.victory_zoom_hold_seconds = v
        self._store("victory_zoom_hold_seconds", v)

    def set_victory_zoom_ease(self, value):
        if value not in VICTORY_ZOOM_EASES:
            value = VICTORY_ZOOM_EASE
        if value == self.victory_zoom_ease:
            return
        self.victory_zoom_ease = value
        self._store("victory_zoom_ease", value)

    def set_victory_zoom_smooth(self, value):
        smooth = int(max(VICTORY_ZOOM_SMOOTH_MIN,
                         min(VICTORY_ZOOM_SMOOTH_MAX, int(round(float(value))))))
        if smooth == self.victory_zoom_smooth:
            return
        self.victory_zoom_smooth = smooth
        self._store("victory_zoom_smooth", smooth)

    # ------------------------------------------------------------ 设置窗口
    # 设置从右键菜单里独立出来：菜单只留高频几项，其余全在设置窗口里点。
    def open_settings(self, page=None):
        if self.settings is None:
            try:
                self.settings = SettingsWindow(self)
            except Exception:
                log_exc(*sys.exc_info())
                self.settings = None
                user32.MessageBoxW(self.hwnd, "打开设置窗口失败，详情见 crash.log。",
                                   TITLE, 0x00000010)
                return
        self.settings.show()
        if page:
            self.settings.goto(page)

    def toggle_settings(self):
        s = self.settings
        if s is not None and s.hwnd and user32.IsWindowVisible(s.hwnd):
            s.hide()
        else:
            self.open_settings()

    def invalidate_settings(self):
        """设置项变了就重画设置窗口（窗口没开时是空操作）。"""
        s = self.settings
        if s is not None and s.hwnd:
            s.invalidate()

    def toggle_talk_enabled(self):
        self.talk_enabled = not self.talk_enabled
        self._store("talk_enabled", self.talk_enabled)
        if not self.talk_enabled:
            self.hide_bubble()

    def reset_position(self):
        """回到「右下角默认位」：和首次启动的落点一致。"""
        self.data["cx"] = None
        self.data["top"] = None
        self.flying = False
        self.dragging = False
        self._place_initial()
        self._last_render = None
        self.persist()
        self.render()

    def software_info(self):
        import platform
        info = [
            "%s %s" % (TITLE, VERSION),
            "系统  %s %s" % (platform.system(), platform.version()),
            "Python  %s (%d bit)" % (platform.python_version(),
                                     64 if ctypes.sizeof(ctypes.c_void_p) == 8 else 32),
            "缩放 %d%%   不透明度 %d%%   最大帧率 %d FPS"
            % (self.scale_percent(), self.opacity, self.maximum_fps),
            "好感度 Lv.%d（%d/100）" % (self.level(), self.affection),
            "设置文件  %s" % os.path.join(ROOT, "settings.json"),
        ]
        return "\n".join(info)

    def copy_software_info(self):
        text = self.software_info()
        ok = False
        try:
            if user32.OpenClipboard(self.hwnd if self.hwnd else None):
                try:
                    user32.EmptyClipboard()
                    raw = ctypes.create_unicode_buffer(text)
                    size = ctypes.sizeof(raw)
                    handle = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
                    if handle:
                        ptr = kernel32.GlobalLock(handle)
                        if ptr:
                            ctypes.memmove(ptr, raw, size)
                            kernel32.GlobalUnlock(handle)
                            ok = bool(user32.SetClipboardData(CF_UNICODETEXT, handle))
                        if not ok:
                            kernel32.GlobalFree(handle)
                finally:
                    user32.CloseClipboard()
        except Exception:
            log_exc(*sys.exc_info())
        if not ok:
            user32.MessageBoxW(self.hwnd, "复制到剪贴板失败。\n\n" + text, TITLE, 0x00000040)

    def apply_shortcuts(self):
        if not self.hwnd:
            return
        for hid in (1, 2, 3):
            user32.UnregisterHotKey(self.hwnd, hid)
        if not self.enable_shortcuts:
            return
        if not user32.RegisterHotKey(self.hwnd, 1, MOD_CONTROL | MOD_ALT, VK_F):
            dbg("HOTKEY-FAIL Ctrl+Alt+F err=", ctypes.get_last_error())
        if not user32.RegisterHotKey(self.hwnd, 2, MOD_CONTROL | MOD_ALT, VK_H):
            dbg("HOTKEY-FAIL Ctrl+Alt+H err=", ctypes.get_last_error())
        if not user32.RegisterHotKey(self.hwnd, 3, MOD_CONTROL | MOD_ALT, VK_S):
            dbg("HOTKEY-FAIL Ctrl+Alt+S err=", ctypes.get_last_error())

    def toggle_autostart(self):
        target = self.launcher_path()
        ok = False
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                 r"Software\Microsoft\Windows\CurrentVersion\Run",
                                 0, winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE)
            try:
                if self.data.get("autostart"):
                    try:
                        winreg.DeleteValue(key, "FanPet")
                    except FileNotFoundError:
                        pass
                    self.data["autostart"] = False
                    self.autostart = False
                    ok = True
                else:
                    winreg.SetValueEx(key, "FanPet", 0, winreg.REG_SZ, '"%s"' % target)
                    self.data["autostart"] = True
                    self.autostart = True
                    ok = True
            finally:
                winreg.CloseKey(key)
        except Exception:
            log_exc(*sys.exc_info())
        if ok:
            save_settings(self.data)
            self.invalidate_settings()
        return ok

    def launcher_path(self):
        exe = os.path.join(ROOT, "梵桌宠.exe")
        if os.path.exists(exe):
            return exe
        return os.path.join(ROOT, "启动梵桌宠.vbs")

    # ---------------------------------------------------------------- 菜单
    # 右键菜单只留最常用的几项；大小 / 透明度 / 行为 / 快捷键等全部搬进独立设置窗口
    #（BongoCat 2.4.1 的架构：窗口左侧分类、右侧分组卡片）。
    def build_menu(self):
        root = user32.CreatePopupMenu()
        user32.AppendMenuW(root, MF_STRING, ID_OPEN_SETTINGS, "设置…")
        user32.AppendMenuW(root, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(root, MF_STRING, ID_CHEER, "敬你一杯")
        # 六段喝酒（A 套 01/02、B 套 01/02、C 套 01/02）收进子菜单，右键菜单本身仍然只有几行
        sub = user32.CreatePopupMenu()
        for name, label in DRINK_VIEWS:
            user32.AppendMenuW(sub, MF_STRING, ID_DRINK[name], label)
        user32.AppendMenuW(root, MF_POPUP, sub, "喝一杯")
        user32.AppendMenuW(root, MF_STRING, ID_GREET, "打个招呼")
        user32.AppendMenuW(root, MF_STRING, ID_TALK, "聊两句")
        user32.AppendMenuW(root, MF_SEPARATOR, 0, None)
        # show_menu() 弹菜单前一定先把隐藏的桌宠叫回来，所以这里生成时它必然
        # 是可见的 —— 条目固定为「隐藏模型窗口」。（ID_SHOW_WINDOW 仍由设置窗口
        # 的「显示模型窗口」按钮和 command() 使用。）
        user32.AppendMenuW(root, MF_STRING, ID_HIDE_WINDOW, "隐藏模型窗口")
        user32.AppendMenuW(root, MF_STRING | _check(self.click_through),
                           ID_CLICK_THROUGH, "鼠标穿透")
        user32.AppendMenuW(root, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(root, MF_STRING, ID_ABOUT, "关于…")
        user32.AppendMenuW(root, MF_STRING, ID_EXIT, "退出")
        return root

    def drain_injected_keys(self, budget=0.25):
        # keybd_event 注入的 ALT 按下 / 抬起是**异步**进入本线程输入队列的：
        # keybd_event 返回时消息可能还在系统输入队列里。TrackPopupMenu 的模态
        # 循环会把「ALT 抬起」当成菜单模式结束（DefWindowProc 的 SC_KEYMENU），
        # 于是菜单弹出约 0.18s 就自己关掉（实测 alt 模式 4/6 次，cond 模式下
        # 只要前台不是桌宠也会中招）。
        #
        # 正确做法不是「把 WM_KEYFIRST..WM_KEYLAST 全清空」：
        #   1) 本线程还挂着设置窗口，那里排队的 Esc / 方向键 / 回车是真输入，
        #      清掉就等于吞键 —— 所以只取 wParam == VK_MENU 的消息，别的原样留下；
        #   2) 注入的键可能晚到几十毫秒，所以「队列暂时为空」不能立刻收手，
        #      必须等到**看见 ALT 抬起**（WM_KEYUP / WM_SYSKEYUP）之后再收；
        #   3) 万一 ALT 抬起被送去了别的线程（SetForegroundWindow 失败），
        #      最多等 budget 秒兜底，不无限卡住 UI。
        msg = MSG()
        deadline = time.monotonic() + budget
        drained = 0
        saw_up = False
        quiet_until = None
        alt_msgs = (WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP)
        while True:
            got = user32.PeekMessageW(ctypes.byref(msg), None, WM_KEYFIRST, WM_KEYLAST,
                                      PM_NOREMOVE)
            if got:
                if msg.wParam == VK_MENU and msg.message in alt_msgs:
                    if user32.PeekMessageW(ctypes.byref(msg), None, WM_KEYFIRST,
                                           WM_KEYLAST, PM_REMOVE):
                        drained += 1
                        if msg.message in (WM_KEYUP, WM_SYSKEYUP):
                            saw_up = True
                        quiet_until = time.monotonic() + 0.02
                        continue
                else:
                    # 队首是别的键：不能为了够到后面的 ALT 而吞掉用户的按键。
                    # 见到 ALT 抬起就收手；还没见到也只能放弃（到时靠兜底预算）。
                    break
            now = time.monotonic()
            if saw_up and (quiet_until is None or now >= quiet_until):
                break
            if now >= deadline:
                break
            time.sleep(0.002)
        dbg("MENU-drain", "keys=", drained, "alt_up=", saw_up)
        return drained

    def show_menu(self):
        # TrackPopupMenu 是模态的，但模态循环仍会把线程消息（包括排队的第二次
        # WM_RBUTTONUP）派发给本窗口的 wndproc；双击右键 / 右键同时点托盘就会
        # 在第一个菜单还开着的时候再弹一个。用标志挡住重入（Excel 式的「菜单
        # 已经开着就忽略」），并保证异常时也能复位。
        if self._menu_open:
            return
        self._menu_open = True
        try:
            self._show_menu()
        finally:
            self._menu_open = False

    def _show_menu(self):
        # 窗口处于 SW_HIDE 时 TrackPopupMenu 的模态循环没有可依附的前台窗口，
        # 菜单会刚弹出就自关（实测 47ms、cmd=0）。托盘右键要弹菜单，先把桌宠
        # 叫回来；菜单随后按「可见」状态生成（此时列的是「隐藏模型窗口」）。
        if self.user_hidden:
            self.show_window()
            self.invalidate_settings()
        hmenu = self.build_menu()
        if os.environ.get("FANPET_MENU_DUMP"):
            # 回归测试用：把本次真正弹出（即将 TrackPopupMenu）的菜单条目写出来。
            # 弹窗里的 HMENU 无法可靠地跨进程读取（GetMenu 拿不到、MN_GETHMENU
            # 在对端模态循环里也不稳），所以在自己的进程内记录，居中调和。
            try:
                n = user32.GetMenuItemCount(hmenu)
                items = []
                for i in range(max(0, n)):
                    b = ctypes.create_unicode_buffer(128)
                    user32.GetMenuStringW(hmenu, i, b, 128, MF_BYPOSITION)
                    items.append(b.value)
                tmp = os.path.join(ROOT, "menu_layout.json.tmp")
                with open(tmp, "w", encoding="utf-8") as f:
                    json.dump({"user_hidden": bool(self.user_hidden),
                               "visible": self.visible(),
                               "items": items}, f, ensure_ascii=False)
                os.replace(tmp, os.path.join(ROOT, "menu_layout.json"))
            except Exception:
                log_exc(*sys.exc_info())
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        # WS_EX_NOACTIVATE 的窗口直接 SetForegroundWindow 会被系统拒绝，
        # 菜单点外面不会关。先伪造一次 ALT 按下/抬起再抢前台，这是 Win32 的
        # 标准做法（见 fs_test2.py 的验证）。
        fg0w = user32.GetForegroundWindow() or 0
        cb0 = ctypes.create_unicode_buffer(128)
        if fg0w:
            user32.GetClassNameW(fg0w, cb0, 128)
        dbg("MENU-enter", "hwnd=", hex(self.hwnd), "pt=", pt.x, pt.y,
            "fg0=", hex(fg0w), "cls=", cb0.value, "visible=", self.visible(),
            "user_hidden=", self.user_hidden, "hidden=", self.hidden)
        mode = os.environ.get("FANPET_MENU_MODE", "cond")
        fg0 = user32.GetForegroundWindow() or 0
        if mode == "alt" or (mode == "cond" and fg0 != self.hwnd):
            # 只有当前台不是自己时才需要伪造 ALT：ALT 按下把一个"用户输入"塞进
            # 输入队列，随后 SetForegroundWindow 才会被放行。ALT 抬起必须放在
            # SetForegroundWindow 之后 —— 先按下、抢前台、再抬起。
            # 反例（先抬起再抢前台，或前台本来就是自己还按 ALT）会让
            # TrackPopupMenu 的模态循环刚启动就收到 WM_CAPTURECHANGED 自己退出。
            user32.keybd_event(VK_MENU, 0, 0, 0)
            ok = user32.SetForegroundWindow(self.hwnd)
            user32.keybd_event(VK_MENU, 0, KEYEVENTF_KEYUP, 0)
            dbg("MENU-fg", "alt ok=", ok, "fg1=", hex(user32.GetForegroundWindow() or 0))
            # 必须把注入的 ALT 键消息排空再进 TrackPopupMenu，否则模态循环会把
            # 迟到的 ALT 抬起当退出信号（见 drain_injected_keys 注释）。
            self.drain_injected_keys()
        elif mode == "plain":
            ok = user32.SetForegroundWindow(self.hwnd)
            dbg("MENU-fg", "plain ok=", ok, "fg1=", hex(user32.GetForegroundWindow() or 0))
        else:
            dbg("MENU-fg", "skipped", hex(user32.GetForegroundWindow() or 0))
        cmd = user32.TrackPopupMenu(hmenu, TPM_LEFTALIGN | TPM_RIGHTBUTTON | TPM_RETURNCMD,
                                    pt.x, pt.y, 0, self.hwnd, None)
        dbg("MENU-return", "cmd=", cmd, "err=", ctypes.get_last_error())
        user32.PostMessageW(self.hwnd, WM_NULL, 0, 0)
        user32.DestroyMenu(hmenu)
        if cmd:
            self.command(cmd)

    def command(self, cmd):
        self.last_interaction = time.monotonic()
        # 隐藏窗口必须最先处理：窗口已经 SW_HIDE 时其余命令都无从谈起
        if cmd == ID_SHOW_WINDOW:
            self.show_window()
            return
        if cmd == ID_HIDE_WINDOW:
            self.hide_window()
            return
        if cmd == ID_EXIT:
            self.quit()
            return
        if cmd == ID_ABOUT:
            self.about()
            return
        if cmd == ID_OPEN_FOLDER:
            try:
                os.startfile(ROOT)
            except Exception:
                log_exc(*sys.exc_info())
            return
        if cmd == ID_OPEN_SETTINGS:
            self.open_settings()
            return
        if cmd == ID_TALK_ENABLED:
            self.toggle_talk_enabled()
            return
        if cmd == ID_RESET_POS:
            self.reset_position()
            return
        if cmd == ID_COPY_INFO:
            self.copy_software_info()
            return

        if cmd == ID_CHEER:
            self.note_interaction()
            self.play("cheer", "cheer", 2.6, remember=True, priority=PRIO_USER)
            self.say("cheer")
        elif cmd == ID_HOORAY:
            self.note_interaction()
            # 源视频只有 0.53s，是循环片段 —— 连播到 5s 才自然
            self.play("hooray", "cheer", self.action_duration("hooray"),
                      remember=True, priority=PRIO_USER)
        elif cmd == ID_SHY:
            self.note_interaction()
            self.play("shy", "click", 2.4, remember=True, priority=PRIO_USER)
            self.say("pet")
        elif cmd == ID_VICTORY:
            self.note_interaction()
            # 动作生命周期覆盖「动画结束 + 保持 + 回缩 + 余量」，长配置不被截断
            self.play("victory", "win", max(3.4, self.action_duration("victory")),
                      remember=True, priority=PRIO_USER)
            self.say("victory")
        elif cmd in (ID_RESULT_A, ID_RESULT_B, ID_RESULT_C):
            name = {ID_RESULT_A: "resultB", ID_RESULT_B: "resultB2",
                    ID_RESULT_C: "resultC"}[cmd]
            if name in self.views:
                self.note_interaction()
                self.play(name, "win", self.action_duration(name),
                          remember=True, priority=PRIO_USER)
        elif cmd in ID_DRINK.values():
            name = _reverse(ID_DRINK, cmd)
            if name in self.views:
                self.note_interaction()
                self.play(name, "click", self.action_duration(name),
                          remember=True, priority=PRIO_USER)
        elif cmd == ID_VICTORY_B:
            if "victory_b" in self.views:
                self.note_interaction()
                self.play("victory_b", "win", self.action_duration("victory_b"),
                          remember=True, priority=PRIO_USER)
                self.say("victory")
        elif cmd in ID_VOMIT.values():
            name = _reverse(ID_VOMIT, cmd)
            if name in self.views:
                self.note_interaction()
                self.play(name, None, self.action_duration(name),
                          remember=True, priority=PRIO_USER)
        elif cmd in ID_PROPOSE.values():
            name = _reverse(ID_PROPOSE, cmd)
            if name in self.views:
                self.note_interaction()
                self.play(name, "click", self.action_duration(name),
                          remember=True, priority=PRIO_USER)
        elif cmd in ID_RESPOND.values():
            name = _reverse(ID_RESPOND, cmd)
            if name in self.views:
                self.note_interaction()
                self.play(name, "click", self.action_duration(name),
                          remember=True, priority=PRIO_USER)
        elif cmd == ID_BOW:
            if "bow" in self.views:
                self.note_interaction()
                self.play("bow", "greet", self.action_duration("bow"),
                          remember=True, priority=PRIO_USER)
                self.say("greet")
        elif cmd == ID_SHUFFLE:
            if "shuffle_b" in self.views:
                self.note_interaction()
                self.play("shuffle_b", "click", self.action_duration("shuffle_b"),
                          remember=True, priority=PRIO_USER)
        elif cmd == ID_IDLE_B:
            if "idle_b" in self.views:
                self.note_interaction()
                self.play("idle_b", "click", self.action_duration("idle_b"),
                          remember=True, priority=PRIO_USER)
        elif cmd == ID_GREET:
            self.note_interaction()
            if "bow" in self.views:
                self.play("bow", "greet", self.action_duration("bow"),
                          priority=PRIO_USER)
            else:
                self.play("lean", "greet", 2.2, priority=PRIO_USER)
            self.say("greet")
        elif cmd == ID_TALK:
            self.note_interaction()
            self.play("lean", "talk", 2.2, priority=PRIO_USER)
            self.say("talk")
        # ---- 模型行为
        elif cmd == ID_PLAY_AUDIO:
            self.toggle_play_audio()
        elif cmd == ID_MIRROR:
            self.toggle_mirror()
        elif cmd == ID_REMEMBER_EXPR:
            self.toggle_remember_expression()
        elif cmd == ID_TOGGLE_REPEAT:
            self.toggle_toggle_repeat()
        elif cmd in ID_RANDOM_MODE.values():
            self.set_random_mode(_reverse(ID_RANDOM_MODE, cmd))
        elif cmd in ID_RANDOM_INTERVAL.values():
            self.set_random_interval(_reverse(ID_RANDOM_INTERVAL, cmd))
        elif cmd in ID_RANDOM_ACTION_ENABLED.values():
            name = _reverse(ID_RANDOM_ACTION_ENABLED, cmd)
            item = self.random_action_weights.get(name)
            if item is not None:
                self.set_random_action_enabled(name, not bool(item.get("enabled")))
        # ---- 模型窗口
        elif cmd in ID_SCALE.values():
            self.set_scale(_reverse(ID_SCALE, cmd))
        elif cmd in ID_OPACITY.values():
            self.set_opacity(_reverse(ID_OPACITY, cmd))
        elif cmd == ID_ALWAYS_ON_TOP:
            self.toggle_always_on_top()
        elif cmd == ID_CLICK_THROUGH:
            self.toggle_click_through()
        elif cmd in ID_HOLD_MODIFIER.values():
            self.set_hold_modifier(_reverse(ID_HOLD_MODIFIER, cmd))
        elif cmd == ID_KEEP_INSIDE:
            self.toggle_keep_inside()
        elif cmd == ID_HOVER_HIDE:
            self.toggle_hover_hide()
        elif cmd in ID_HOVER_DELAY.values():
            self.set_hover_delay(_reverse(ID_HOVER_DELAY, cmd))
        elif cmd == ID_IDLE_HIDE:
            self.toggle_idle_hide()
        elif cmd in ID_IDLE_DELAY.values():
            self.set_idle_delay(_reverse(ID_IDLE_DELAY, cmd))
        elif cmd in ID_FPS.values():
            self.set_fps(_reverse(ID_FPS, cmd))
        elif cmd == ID_AUTO_HIDE_FS:
            self.toggle_auto_hide_fs()
        elif cmd == ID_VICTORY_ZOOM_ENABLED:
            self.set_victory_zoom_enabled(not self.victory_zoom_enabled)
        elif cmd in ID_VICTORY_ZOOM_EASE.values():
            self.set_victory_zoom_ease(_reverse(ID_VICTORY_ZOOM_EASE, cmd))
        # ---- 快捷键
        elif cmd == ID_SHORTCUTS:
            self.toggle_shortcuts()
        # ---- 应用与系统
        elif cmd == ID_AUTOSTART:
            if not self.toggle_autostart():
                user32.MessageBoxW(self.hwnd, "写入开机启动项失败。", TITLE, 0x00000010)
        elif cmd == ID_TRAY_ICON:
            self.toggle_tray_icon()

    def about(self):
        # 关于不再是单独的 MessageBox：直接打开设置窗口的「关于」页。
        self.open_settings("about")

    # ---------------------------------------------------------------- 托盘
    def update_tray_tip(self):
        if not self.tray:
            return
        flags = ""
        if self.click_through:
            flags += "  [穿透]"
        if self.user_hidden:
            flags += "  [隐藏]"
        self.tray.szTip = "%s  Lv.%d%s" % (TITLE, self.level(), flags)
        shell32.Shell_NotifyIconW(NIM_MODIFY, ctypes.byref(self.tray))

    def add_tray(self):
        self.tray = NOTIFYICONDATAW()
        self.tray.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        self.tray.hWnd = self.hwnd
        self.tray.uID = 1
        self.tray.uFlags = NIF_ICON | NIF_TIP | NIF_MESSAGE
        self.tray.uCallbackMessage = WM_TRAY
        icon_path = os.path.join(ROOT, "icon.ico")
        cx = user32.GetSystemMetrics(SM_CXSMICON) or 16
        cy = user32.GetSystemMetrics(SM_CYSMICON) or 16
        self.icon = user32.LoadImageW(None, icon_path, IMAGE_ICON, cx, cy, LR_LOADFROMFILE)
        if not self.icon:
            self.icon = user32.LoadImageW(None, icon_path, IMAGE_ICON, 0, 0,
                                          LR_LOADFROMFILE | LR_DEFAULTSIZE)
        self.tray.hIcon = self.icon or 0
        if not shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(self.tray)):
            dbg("TRAY-ADD-FAIL err=", ctypes.get_last_error())
        self.update_tray_tip()

    def remove_tray(self):
        if self.tray:
            shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(self.tray))
            self.tray = None

    # ---------------------------------------------------------------- 消息
    def handle(self, hwnd, msg, wp, lp):
        s = self.settings
        if s is not None and s.hwnd and hwnd == s.hwnd:
            return s.handle(msg, wp, lp)
        if hwnd != self.hwnd:
            return user32.DefWindowProcW(hwnd, msg, wp, lp)

        if getattr(self, "_menu_open", False):
            dbg("MENUMSG", hex(msg), "wp=", wp, "lp=", lp,
                "cap=", hex(user32.GetCapture() or 0))

        if self.taskbar_created and msg == self.taskbar_created:
            # Explorer 重启后旧托盘图标会被清掉，收到广播就重新加回来
            if self.show_tray_icon:
                self.tray = None
                self.add_tray()
            return 0

        if msg == WM_TIMER:
            self.tick()
            return 0

        if msg == WM_LBUTTONDOWN:
            pt = POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            self.drag_dx = pt.x - (self.cx - self.win_w() // 2)
            self.drag_dy = pt.y - self.top
            # 捕获鼠标：快速拖动时光标会离开窗口，不捕获就收不到 WM_MOUSEMOVE /
            # WM_LBUTTONUP，桌宠会"卡住拖拽状态"并在之后随手漂移。
            user32.SetCapture(hwnd)
            dbg("DOWN", pt.x, pt.y, "cx=", self.cx, "top=", self.top,
                "cap=", user32.GetCapture())
            self.on_drag_start()
            return 0

        if msg == WM_MOUSEMOVE:
            if self.dragging:
                if not (user32.GetKeyState(VK_LBUTTON) & 0x8000):
                    # 兜底：左键已松开却没收到 WM_LBUTTONUP（被抢焦点、屏保等）
                    dbg("MM-lost-up")
                    user32.ReleaseCapture()
                    # ReleaseCapture 会同步派发 WM_CAPTURECHANGED，由它收尾；
                    # 这里再判一次 dragging，避免 on_drag_end 被调用两次。
                    if self.dragging:
                        self.on_drag_end()
                    return 0
                pt = POINT()
                user32.GetCursorPos(ctypes.byref(pt))
                self.on_drag_move(pt.x, pt.y)
            elif self.hover_start is None:
                self.hover_start = time.monotonic()
                self.last_interaction = time.monotonic()
            return 0

        if msg == WM_LBUTTONUP:
            dbg("UP", "dragging=", self.dragging)
            user32.ReleaseCapture()  # 同步派发 WM_CAPTURECHANGED，由它收尾
            if self.dragging:
                self.on_drag_end()
            return 0

        if msg == WM_CAPTURECHANGED:
            dbg("CAPCHG", "dragging=", self.dragging, "lp=", lp)
            if self.dragging:
                self.on_drag_end()
            return 0

        if msg == WM_LBUTTONDBLCLK:
            dbg("DBLCLK")
            self.dragging = False
            user32.ReleaseCapture()
            self.on_double()
            return 0

        if msg == WM_RBUTTONUP:
            self.show_menu()
            return 0

        if msg == WM_HOTKEY:
            if wp == 1:
                self.toggle_click_through()
            elif wp == 2:
                # Ctrl+Alt+H：隐藏和显示共用同一个热键
                if self.user_hidden:
                    self.show_window()
                else:
                    self.hide_window()
            elif wp == 3:
                self.toggle_settings()
            return 0

        if msg == WM_TRAY:
            if lp == 0x0202:  # WM_LBUTTONUP
                if self.user_hidden:
                    # 隐藏时点托盘＝叫回来；否则敬酒（隐藏状态下敬酒也看不见）
                    self.show_window()
                else:
                    self.command(ID_CHEER)
            elif lp == 0x0205:  # WM_RBUTTONUP
                self.show_menu()
            elif lp == 0x0203:  # WM_LBUTTONDBLCLK
                self.command(ID_VICTORY)
            return 0

        if msg == WM_COMMAND:
            # 菜单走 TPM_RETURNCMD 直接返回命令号，不会发 WM_COMMAND；
            # 这条分支服务托盘/自动化（PostMessage 驱动），也让语义完整。
            cmd = wp & 0xFFFF
            if cmd:
                self.command(cmd)
            return 0

        if msg == WM_WTSSESSION_CHANGE:
            if wp == WTS_SESSION_LOCK:
                self.on_session_lock()
            elif wp == WTS_SESSION_UNLOCK:
                self.on_session_unlock()
            return 0

        if msg == WM_POWERBROADCAST:
            # PBT_APMRESUMEAUTOMATIC 才是真正的「醒来」；PBT_APMSUSPEND 先记一笔。
            if wp == PBT_APMSUSPEND:
                self.locked = True
            elif wp == PBT_APMRESUMEAUTOMATIC:
                self.on_system_resume()
            return 1

        if msg == WM_QUERYENDSESSION:
            self.persist()
            return 1

        if msg in (WM_CLOSE, WM_DESTROY):
            self.quit()
            return 0

        return user32.DefWindowProcW(hwnd, msg, wp, lp)

    def persist(self):
        self.data["cx"], self.data["top"] = self.cx, self.top
        self.data["affection"] = self.affection
        save_settings(self.data)

    def quit(self):
        # DestroyWindow 会同步派发 WM_DESTROY → 再次进入本函数，必须防重入
        if getattr(self, "quitting", False):
            return
        self.quitting = True
        dbg("QUIT cx=", int(self.cx), "top=", int(self.top), "aff=", self.affection,
            "fly=", self.flying, "drag=", self.dragging)
        self.persist()
        self.remove_tray()
        if self._session_registered and self.hwnd and wtsapi32 is not None:
            try:
                wtsapi32.WTSUnRegisterSessionNotification(self.hwnd)
            except Exception:
                pass
            self._session_registered = False
        try:
            user32.KillTimer(self.hwnd, 1)
        except Exception:
            pass
        for hid in (1, 2, 3):
            try:
                user32.UnregisterHotKey(self.hwnd, hid)
            except Exception:
                pass
        try:
            if self.bubble_hwnd:
                user32.DestroyWindow(self.bubble_hwnd)
                self.bubble_hwnd = None
        except Exception:
            pass
        s = self.settings
        if s is not None and s.hwnd:
            # 先把 hwnd 置空：让销毁过程中的消息走默认处理，而不是又回到 s.handle
            hw = s.hwnd
            s.hwnd = None
            try:
                user32.DestroyWindow(hw)
            except Exception:
                pass
        try:
            user32.DestroyWindow(self.hwnd)
        except Exception:
            pass
        for attr in ("sprite", "mirror_sprite", "zoom_sprite",
                     "zoom_mirror_sprite", "_zoom_src"):
            spr = getattr(self, attr, None)
            if spr is not None:
                try:
                    spr.destroy()
                except Exception:
                    pass
                setattr(self, attr, None)
        user32.PostQuitMessage(0)

    # ---------------------------------------------------------------- 启动
    def create_windows(self):
        hinst = kernel32.GetModuleHandleW(None)
        wc = WNDCLASSW()
        wc.style = CS_DBLCLKS
        wc.lpfnWndProc = WNDPROC_REF
        wc.hInstance = hinst
        wc.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(IDC_ARROW))
        wc.lpszClassName = "FanPetWnd"
        if not user32.RegisterClassW(ctypes.byref(wc)):
            err = ctypes.get_last_error()
            if err != 1410:  # 类已注册
                raise OSError(err, "RegisterClassW failed")

        # Explorer 重启会广播 TaskbarCreated；不监听的话托盘图标就永久消失了
        self.taskbar_created = user32.RegisterWindowMessageW("TaskbarCreated")

        ex = WS_EX_LAYERED | WS_EX_TOPMOST | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE
        if self.click_through:
            ex |= WS_EX_TRANSPARENT
        self.hwnd = user32.CreateWindowExW(ex, "FanPetWnd", TITLE, WS_POPUP,
                                           0, 0, self.win_w(), self.win_h(), None, None, hinst, None)
        if not self.hwnd:
            raise OSError(ctypes.get_last_error(), "CreateWindowExW failed")

        self.bubble_hwnd = user32.CreateWindowExW(
            ex | WS_EX_TRANSPARENT | WS_EX_LAYERED, "FanPetWnd", "", WS_POPUP,
            0, 0, 8, 8, None, None, hinst, None)

        user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)
        user32.SetWindowPos(self.bubble_hwnd, HWND_TOPMOST, 0, 0, 0, 0,
                            SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)

        self.render()
        user32.ShowWindow(self.hwnd, SW_SHOWNOACTIVATE)
        if not user32.SetTimer(self.hwnd, 1, self.tick_ms(), None):
            dbg("TIMER-FAIL err=", ctypes.get_last_error())
        self.apply_shortcuts()
        # 锁屏 / 解锁通知：只对当前会话有效，失败不影响其它功能。
        if wtsapi32 is not None and self.hwnd:
            ok = wtsapi32.WTSRegisterSessionNotification(self.hwnd, NOTIFY_FOR_THIS_SESSION)
            self._session_registered = bool(ok)
            if not ok:
                dbg("WTS-REGISTER-FAIL", ctypes.get_last_error())
        if self.show_tray_icon:
            self.add_tray()

    def greet(self):
        # 时段分类统一走 period_for_hour，跟 update_period 用同一张嘴。
        if "bow" in self.views:
            self.play("bow", "greet", self.action_duration("bow"),
                      priority=PRIO_AMBIENT)
        else:
            self.play("lean", "greet", 2.4, priority=PRIO_AMBIENT)
        self.say(self.period if self.period in self.by_cat else "greet")

    def run(self):
        self.create_windows()
        dbg("RUN hwnd=", self.hwnd)
        # 记住上次使用的表情：启动时先鞠躬（起始动作），再切回上次的表情。
        # 必须先快照：后面的 play 会改动视图状态。
        saved = self.last_expression
        if "bow" in self.views:
            steps = [{"name": "bow", "sound": "greet",
                      "after": self.action_duration("bow")}]
            if (self.remember_expression and saved and saved in self.views
                    and saved != "bow"):
                steps.append({"name": saved, "after": self.action_duration(saved)})
            self.sequence = steps
            self._sequence_start()
            self.say(self.period if self.period in self.by_cat else "greet")
        else:
            self.greet()
            if self.remember_expression and saved and saved in self.views:
                self.set_view(saved, self.action_duration(saved), priority=PRIO_USER)
        msg = MSG()
        while True:
            r = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if r <= 0:
                dbg("GETMSG r=", r, "err=", ctypes.get_last_error(), "msg=", msg.message)
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
        dbg("LOOP-EXIT")


# --------------------------------------------------------------------------
# 设置窗口
#
# 仿 BongoCat 2.4.1 的设置页：左侧分类导航，右侧当前页的分组卡片。
# 整窗自绘（见上方「设置窗口基础设施」），没有任何子控件，也不弹
# TrackPopupMenu —— 下拉框是窗口内自绘的浮层。因此整个窗口可以只用
# PostMessage 驱动（回归测试），绝不会抢用户的鼠标或键盘。
#
# 所有坐标都是 880×640 的**逻辑像素**，按窗口 DPI 整体缩放；
# 控件状态在**绘制时**从 Pet 读，布局只缓存几何。
# --------------------------------------------------------------------------
class SettingsWindow:
    SIDEBAR_W = 208.0
    NAV_X, NAV_Y, NAV_W, NAV_H, NAV_STEP = 12.0, 58.0, 184.0, 36.0, 40.0
    PAGE_X, PAGE_W = 236.0, 616.0
    PADX = 16.0
    CONTENT_TOP = 84.0
    GAP_GROUP = 18.0
    CARD_PAD = 8.0

    def __init__(self, pet):
        self.pet = pet
        self.hwnd = None
        self.scale = 1.0
        self.lw = float(SETTINGS_W)
        self.lh = float(SETTINGS_H)
        self.cw = 0
        self.ch = 0
        self.page = 0
        self.scroll = {}
        self.cache = {}
        self.hover = None
        self.popup = None
        self.edit = None
        self.sprite = None
        self._tracking = False
        self._dump_sig = None
        self._create()

    # -- 窗口 --------------------------------------------------------------
    def _dpi_system(self):
        try:
            d = int(user32.GetDpiForSystem())
        except Exception:
            d = 96
        return d or 96

    def _frame_rect(self, dpi, style, ex):
        s = dpi / 96.0
        r = RECT(0, 0, int(round(SETTINGS_W * s)), int(round(SETTINGS_H * s)))
        fn = getattr(user32, "AdjustWindowRectExForDpi", None)
        ok = False
        if fn is not None:
            try:
                ok = bool(fn(ctypes.byref(r), style, False, ex, dpi))
            except Exception:
                ok = False
        if not ok:
            user32.AdjustWindowRectEx(ctypes.byref(r), style, False, ex)
        return r

    def _create(self):
        style = WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX
        ex = WS_EX_TOOLWINDOW
        dpi = self._dpi_system()
        r = self._frame_rect(dpi, style, ex)
        ww, wh = r.right - r.left, r.bottom - r.top
        wa = self.pet.pet_work_area()
        aw, ah = wa[2] - wa[0], wa[3] - wa[1]
        # 小屏 / 高 DPI 下 880×640 逻辑尺寸可能比工作区还大。先夹到工作区，
        # 这样 GetClientRect 报出的才是真实可用高度，view_h / 可滚动范围才不会算错。
        ww, wh = min(ww, aw), min(wh, ah)
        x = wa[0] + max(0, (aw - ww) // 2)
        y = wa[1] + max(0, (ah - wh) // 2)
        self.hwnd = user32.CreateWindowExW(ex, "FanPetWnd", "Femme Soule · 设置", style,
                                           x, y, ww, wh, None, None,
                                           kernel32.GetModuleHandleW(None), None)
        if not self.hwnd:
            raise OSError("CreateWindowExW(settings) failed")
        try:
            dpi = int(user32.GetDpiForWindow(self.hwnd)) or dpi
        except Exception:
            pass
        self.scale = max(0.5, min(4.0, dpi / 96.0))
        r2 = self._frame_rect(dpi, style, ex)
        ww2, wh2 = r2.right - r2.left, r2.bottom - r2.top
        # 按窗口实际 DPI 重算后再夹一次（跨屏拖动时 DPI 可能和 _dpi_system 不同）
        ww2, wh2 = min(ww2, aw), min(wh2, ah)
        if (ww2, wh2) != (ww, wh):
            x = wa[0] + max(0, (aw - ww2) // 2)
            y = wa[1] + max(0, (ah - wh2) // 2)
            user32.SetWindowPos(self.hwnd, None, x, y, ww2, wh2,
                                SWP_NOZORDER | SWP_NOACTIVATE)
        self._on_size()

    def _on_size(self):
        if not self.hwnd:
            return
        r = RECT()
        if not user32.GetClientRect(self.hwnd, ctypes.byref(r)):
            return
        cw, ch = r.right - r.left, r.bottom - r.top
        if cw < 64 or ch < 64:
            return
        if (cw, ch) != (self.cw, self.ch):
            self.cw, self.ch = cw, ch
            self.lw = cw / self.scale
            self.lh = ch / self.scale
            self.cache.clear()
            if self.sprite is not None:
                self.sprite.destroy()
                self.sprite = None
        self.invalidate()

    def show(self):
        if not self.hwnd or not user32.IsWindow(self.hwnd):
            try:
                self._create()
            except Exception:
                log_exc(*sys.exc_info())
                return
        self.popup = None
        self.hover = None
        self.edit = None
        # SW_SHOW 不会把最小化（iconic）的窗口还原，IsWindowVisible 却仍为 1，
        # 于是 Ctrl+Alt+S 会误判为"已显示"而把它藏起来。SW_RESTORE 才会清掉 WS_MINIMIZE。
        user32.ShowWindow(self.hwnd, SW_RESTORE)
        user32.SetForegroundWindow(self.hwnd)
        user32.SetFocus(self.hwnd)
        self.invalidate()

    def hide(self):
        self._commit_edit(redraw=False)
        self.popup = None
        self.hover = None
        if self.hwnd:
            user32.ShowWindow(self.hwnd, 0)

    def goto(self, key):
        """切到指定分类页（右键菜单「关于…」等直接落到对应页）。"""
        self._commit_edit(redraw=False)
        for i, p in enumerate(SETTINGS_PAGES):
            if p["key"] == key:
                if self.page != i:
                    self.page = i
                self.popup = None
                self.hover = None
                self.invalidate()
                return

    def invalidate(self):
        if self.hwnd:
            try:
                user32.InvalidateRect(self.hwnd, None, False)
            except Exception:
                pass

    @property
    def view_h(self):
        return max(80.0, self.lh - self.CONTENT_TOP - 16.0)

    # -- 状态 --------------------------------------------------------------
    def _states(self):
        p = self.pet
        st = {
            "scale_percent": p.scale_percent(),
            "opacity_percent": p.opacity,
            "jump_bob_px": p.jump_bob_px,
            "jump_bob_smooth": p.jump_bob_smooth,
            "victory_zoom_enabled": p.victory_zoom_enabled,
            "victory_zoom_percent": p.victory_zoom_percent,
            "victory_zoom_in_seconds": p.victory_zoom_in_seconds,
            "victory_zoom_out_seconds": p.victory_zoom_out_seconds,
            "victory_zoom_hold_seconds": p.victory_zoom_hold_seconds,
            "victory_zoom_ease": p.victory_zoom_ease,
            "victory_zoom_smooth": p.victory_zoom_smooth,
            "mirror": p.mirror,
            "talk_enabled": p.talk_enabled,
            "play_motion_audio": p.play_motion_audio,
            "remember_last_expression": p.remember_expression,
            "toggle_repeated_expression": p.toggle_repeat,
            "random_behavior_mode": p.random_mode,
            "random_behavior_interval_seconds": p.random_interval,
            "random_action_weights": {n: dict(v) for n, v in
                                      p.random_action_weights.items()},
            "idle_switch_min_seconds": p.idle_switch_min,
            "idle_switch_max_seconds": p.idle_switch_max,
            "idle_weight_collection": p.idle_weight_collection,
            "idle_weight_egg": p.idle_weight_egg,
            "always_on_top": p.always_on_top,
            "click_through": p.click_through,
            "hold_modifier_to_interact": p.hold_modifier,
            "keep_inside_screen": p.keep_inside,
            "hide_on_pointer_hover": p.hide_on_hover,
            "hide_on_pointer_hover_delay_seconds": p.hover_delay,
            "hide_on_idle": p.hide_on_idle,
            "hide_on_idle_delay_seconds": p.idle_delay,
            "auto_hide_fullscreen": p.auto_hide,
            "maximum_fps": p.maximum_fps,
            "enable_shortcuts": p.enable_shortcuts,
            "autostart": p.autostart,
            "show_tray_icon": p.show_tray_icon,
            "affection": p.affection,
            "__version__": VERSION,
        }
        # 待机表情按动作拆成扁平键，供「待机表情」分组的合并行直接取值/写回
        for name, item in p.random_action_weights.items():
            st[_random_action_enabled_key(name)] = bool(item.get("enabled"))
            st[_random_action_weight_key(name)] = item.get("weight", 0.0)
        return st

    def _match_option(self, opts, value):
        """把当前状态对回选项表的命令 id：先精确，再浮点容差，最后取最近数值。"""
        if value is None:
            for _label, cid, v in opts:
                if v is None:
                    return cid
            return None
        numeric = isinstance(value, (int, float)) and not isinstance(value, bool)
        for _label, cid, v in opts:
            if v is None or isinstance(v, bool):
                continue
            if isinstance(v, (int, float)) and numeric:
                if abs(float(v) - float(value)) < 1e-6:
                    return cid
            elif v == value:
                return cid
        if numeric:
            best, dist = None, None
            for _label, cid, v in opts:
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    d = abs(float(v) - float(value))
                    if dist is None or d < dist:
                        best, dist = cid, d
            return best
        return None

    def _opt_label(self, opts, value):
        cid = self._match_option(opts, value)
        for label, c, _v in opts:
            if c == cid:
                return label
        return "—"

    # -- 布局 --------------------------------------------------------------
    def _row_height(self, el):
        k = el["k"]
        if k in ("switch", "select", "spin", "weight"):
            return 64.0 if el.get("desc") else 50.0
        if k == "button":
            return 50.0
        if k == "value":
            return 40.0
        if k == "para":
            size = float(el.get("size", 12.0))
            return 14.0 + len(el.get("lines") or ()) * size * 1.55
        if k == "actions":
            rows = (len(el["items"]) + 3) // 4
            return 8.0 + rows * 44.0 + 4.0
        return 40.0

    def _emit_row(self, el, rx, rw, y, els, hits):
        """把一行控件展开成绘制元素 + 命中区；返回这一行底部的 y。"""
        k = el["k"]
        if k == "switch":
            desc = el.get("desc")
            name = el["name"]
            eid = "switch:" + name
            if desc:
                els.append({"k": "text", "r": (rx, y + 11.0, 420.0, 22.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                els.append({"k": "text", "r": (rx, y + 33.0, 420.0, 18.0),
                            "t": desc, "size": 11.5, "color": C_SUBTLE})
                sr = (rx + rw - 44.0, y + 20.0, 44.0, 24.0)
            else:
                els.append({"k": "text", "r": (rx, y, 420.0, 50.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                sr = (rx + rw - 44.0, y + 13.0, 44.0, 24.0)
            els.append({"k": "switch", "r": sr, "name": name, "id": eid})
            hits.append({"id": eid, "kind": "switch", "name": name,
                         "cmd": el["cmd"], "rect": sr})
            return y + (64.0 if desc else 50.0)
        if k == "select":
            desc = el.get("desc")
            name = el["name"]
            opts = el["options"]
            eid = "select:" + name
            if desc:
                els.append({"k": "text", "r": (rx, y + 11.0, 300.0, 22.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                els.append({"k": "text", "r": (rx, y + 33.0, 360.0, 18.0),
                            "t": desc, "size": 11.5, "color": C_SUBTLE})
                sr = (rx + rw - 190.0, y + 17.0, 190.0, 30.0)
            else:
                els.append({"k": "text", "r": (rx, y, 300.0, 50.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                sr = (rx + rw - 190.0, y + 10.0, 190.0, 30.0)
            els.append({"k": "select", "r": sr, "name": name, "id": eid,
                        "options": opts})
            hits.append({"id": eid, "kind": "select", "name": name,
                         "options": opts, "cmd": None, "rect": sr})
            return y + (64.0 if desc else 50.0)
        if k == "weight":
            # 待机表情合并行：名称 + 权重步进器 + 启用开关，共用一行。
            name = el["name"]
            en_key = _random_action_enabled_key(name)
            wt_key = _random_action_weight_key(name)
            sw_w, sw_h, gap = 44.0, 24.0, 14.0
            els.append({"k": "text",
                        "r": (rx, y, max(80.0, rw - SPIN_W - sw_w - gap - 10.0), 50.0),
                        "t": el["t"], "size": 13.0, "color": C_TEXT})
            sr = (rx + rw - SPIN_W - gap - sw_w, y + 9.0, SPIN_W, SPIN_H)
            sw_r = (rx + rw - sw_w, y + 13.0, sw_w, sw_h)
            wt_el = _spin("", wt_key, 0, RANDOM_ACTION_WEIGHT_MAX, 1, "", dec=2,
                          setter="set_random_action_weight", setter_arg=name)
            els.append({"k": "spin", "r": sr, "name": wt_key,
                        "id": "spin:" + wt_key, "el": wt_el})
            dx, dy, dw, dh = sr
            fw = dw - 2.0 * (SPIN_BTN_W + SPIN_GAP)
            for sub, rr in (("dec", (dx, dy, SPIN_BTN_W, dh)),
                            ("field", (dx + SPIN_BTN_W + SPIN_GAP, dy, fw, dh)),
                            ("inc", (dx + dw - SPIN_BTN_W, dy, SPIN_BTN_W, dh))):
                hits.append({"id": "spin_%s:%s" % (sub, wt_key),
                             "kind": "spin_" + sub, "name": wt_key,
                             "cmd": None, "rect": rr, "el": wt_el})
            els.append({"k": "switch", "r": sw_r, "name": en_key,
                        "id": "switch:" + en_key})
            hits.append({"id": "switch:" + en_key, "kind": "switch",
                         "name": en_key, "cmd": ID_RANDOM_ACTION_ENABLED[name],
                         "rect": sw_r})
            return y + 50.0
        if k == "spin":
            # BongoCat 同款步进器：左「−」、中间可选中/可直接键入的数字、右「+」。
            desc = el.get("desc")
            name = el["name"]
            if desc:
                els.append({"k": "text", "r": (rx, y + 11.0, 420.0, 22.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                els.append({"k": "text", "r": (rx, y + 33.0, 420.0, 18.0),
                            "t": desc, "size": 11.5, "color": C_SUBTLE})
                sr = (rx + rw - SPIN_W, y + 16.0, SPIN_W, SPIN_H)
                rh = 64.0
            else:
                sr = (rx + rw - SPIN_W, y + 9.0, SPIN_W, SPIN_H)
                # 有说明文字时标题已经在上面画过了，这里再画一遍会和说明重叠。
                els.append({"k": "text",
                            "r": (rx, y, max(80.0, rw - SPIN_W - 16.0), 50.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
                rh = 50.0
            els.append({"k": "spin", "r": sr, "name": name,
                        "id": "spin:" + name, "el": el})
            dx, dy, dw, dh = sr
            fw = dw - 2 * (SPIN_BTN_W + SPIN_GAP)
            for sub, rr in (("dec", (dx, dy, SPIN_BTN_W, dh)),
                            ("field", (dx + SPIN_BTN_W + SPIN_GAP, dy, fw, dh)),
                            ("inc", (dx + dw - SPIN_BTN_W, dy, SPIN_BTN_W, dh))):
                hits.append({"id": "spin_%s:%s" % (sub, name),
                             "kind": "spin_" + sub, "name": name,
                             "cmd": None, "rect": rr, "el": el})
            return y + rh
        if k == "button":
            name = el["name"]
            eid = "button:" + name
            r = (rx + rw - 84.0, y + 9.0, 84.0, 32.0)
            if el["t"]:
                els.append({"k": "text", "r": (rx, y, 400.0, 50.0),
                            "t": el["t"], "size": 13.0, "color": C_TEXT})
            els.append({"k": "button", "r": r, "t": el["text"],
                        "danger": bool(el.get("danger")), "id": eid})
            hits.append({"id": eid, "kind": "button", "name": name,
                         "cmd": el["cmd"], "rect": r})
            return y + 50.0
        if k == "value":
            r = (rx + rw - 260.0, y, 260.0, 40.0)
            els.append({"k": "text", "r": (rx, y, 320.0, 40.0),
                        "t": el["t"], "size": 13.0, "color": C_TEXT})
            els.append({"k": "value", "r": r, "key": el.get("key"),
                        "text": el.get("text")})
            return y + 40.0
        if k == "para":
            size = float(el.get("size", 12.0))
            line_h = size * 1.55
            lines = el.get("lines") or ()
            for i, line in enumerate(lines):
                els.append({"k": "text", "r": (rx, y + 7.0 + i * line_h, rw, line_h),
                            "t": line, "size": size, "color": C_MUTED})
            return y + 14.0 + len(lines) * line_h
        if k == "actions":
            items = el["items"]
            rows = (len(items) + 3) // 4
            bw = (rw - 30.0) / 4.0
            for i, (label, cmd) in enumerate(items):
                col, row = i % 4, i // 4
                r = (rx + col * (bw + 10.0), y + 8.0 + row * 44.0, bw, 34.0)
                eid = "action:%d" % cmd
                els.append({"k": "action", "r": r, "t": label, "id": eid})
                hits.append({"id": eid, "kind": "action", "cmd": cmd, "rect": r})
            return y + 8.0 + rows * 44.0 + 4.0
        return y

    def _build_page(self, idx):
        cached = self.cache.get(idx)
        if cached is not None:
            return cached
        page = SETTINGS_PAGES[idx]
        els, hits = [], []
        y = self.CONTENT_TOP
        # 只有一组时，组标题一定和页头重复（如「行为」/「模型行为」），直接省掉
        only_group = len(page["groups"]) == 1
        for gtitle, rows in page["groups"]:
            if not only_group:
                els.append({"k": "gtitle", "r": (self.PAGE_X, y, self.PAGE_W, 18.0),
                            "t": gtitle})
                y += 26.0
            prepared = []
            for el in rows:
                if el["k"] == "para":
                    size = float(el.get("size", 12.0))
                    el = dict(el)
                    el["lines"] = _wrap_text(el["t"], self.PAGE_W - 2 * self.PADX, size)
                prepared.append(el)
            card_h = 2 * self.CARD_PAD + sum(self._row_height(el) for el in prepared)
            els.append({"k": "card", "r": (self.PAGE_X, y, self.PAGE_W, card_h)})
            ry = y + self.CARD_PAD
            for i, el in enumerate(prepared):
                ry = self._emit_row(el, self.PAGE_X + self.PADX,
                                    self.PAGE_W - 2 * self.PADX, ry, els, hits)
                if i < len(prepared) - 1:
                    els.append({"k": "sep", "r": (self.PAGE_X + self.PADX, ry - 0.5,
                                                  self.PAGE_W - 2 * self.PADX, 1.0)})
            y += card_h + self.GAP_GROUP
        content_h = max(0.0, y - self.GAP_GROUP - self.CONTENT_TOP + 8.0)
        cached = {"els": els, "hits": hits, "content_h": content_h}
        self.cache[idx] = cached
        return cached

    def _max_scroll(self, data):
        return max(0.0, data["content_h"] - self.view_h)

    def _scroll_now(self):
        data = self._build_page(self.page)
        key = SETTINGS_PAGES[self.page]["key"]
        return max(0.0, min(self._max_scroll(data), float(self.scroll.get(key, 0.0))))

    def _scroll_to(self, value):
        data = self._build_page(self.page)
        key = SETTINGS_PAGES[self.page]["key"]
        cur = max(0.0, min(self._max_scroll(data), float(value)))
        if abs(cur - float(self.scroll.get(key, 0.0))) > 0.01:
            self.scroll[key] = cur
            self._refresh_hover()
            self.invalidate()

    def _refresh_hover(self):
        """滚动后行的屏幕位置变了，光标底下的控件可能已经换了一个（或没有）。
        从 GetCursorPos 重算 hover，避免旧行一直亮着。"""
        try:
            pt = POINT()
            if not user32.GetCursorPos(ctypes.byref(pt)):
                return
            if not user32.ScreenToClient(self.hwnd, ctypes.byref(pt)):
                return
        except Exception:
            return
        x, y = pt.x / self.scale, pt.y / self.scale
        p = self.popup
        if p is not None:
            p["hover"] = next(
                (i for i, item in enumerate(p["items"]) if self._in(item[3], x, y)), None)
        else:
            hit = self._hit(x, y)
            self.hover = hit["id"] if hit else None

    def _scroll_by(self, delta):
        self._scroll_to(self._scroll_now() + delta)

    # -- 命中 --------------------------------------------------------------
    @staticmethod
    def _in(rect, x, y):
        return (rect[0] <= x < rect[0] + rect[2]
                and rect[1] <= y < rect[1] + rect[3])

    def _hit(self, x, y):
        p = self.popup
        if p is not None:
            for i, item in enumerate(p["items"]):
                if self._in(item[3], x, y):
                    return {"id": "opt:%s:%d" % (p["name"], i), "kind": "opt",
                            "index": i, "rect": item[3]}
            if self._in((p["x"], p["y"], p["w"], p["h"]), x, y):
                return {"id": "popup", "kind": "popup",
                        "rect": (p["x"], p["y"], p["w"], p["h"])}
            return {"id": "outside", "kind": "outside", "rect": (0.0, 0.0, 0.0, 0.0)}
        for i, page in enumerate(SETTINGS_PAGES):
            r = (self.NAV_X, self.NAV_Y + i * self.NAV_STEP, self.NAV_W, self.NAV_H)
            if self._in(r, x, y):
                return {"id": "nav:" + page["key"], "kind": "nav",
                        "index": i, "rect": r}
        if y < self.CONTENT_TOP or y > self.CONTENT_TOP + self.view_h:
            return None
        data = self._build_page(self.page)
        scroll = self._scroll_now()
        for h in data["hits"]:
            r = h["rect"]
            sr = (r[0], r[1] - scroll, r[2], r[3])
            if self._in(sr, x, y):
                out = dict(h)
                out["rect"] = sr
                return out
        return None

    def _activate(self, hit):
        kind = hit["kind"]
        if kind == "nav":
            if hit["index"] != self.page:
                self.page = hit["index"]
                self.popup = None
                self.hover = None
                self.invalidate()
            return
        if kind == "select":
            self._open_popup(hit["name"], hit["options"], hit["rect"])
            return
        if kind == "spin_field":
            self._begin_edit(hit["el"])
            return
        if kind in ("spin_dec", "spin_inc"):
            self._step_spin(hit["el"], -1 if kind == "spin_dec" else 1)
            return
        if kind in ("switch", "button", "action"):
            self._run(hit["cmd"])

    def _run(self, cmd):
        if cmd is None:
            return
        try:
            self.pet.command(cmd)
        except Exception:
            log_exc(*sys.exc_info())
        self.invalidate()

    # -- 下拉浮层 ----------------------------------------------------------
    def _open_popup(self, name, opts, anchor):
        labels = [o[0] for o in opts]
        wid = max(190.0, max(_tw(t, 12.5) for t in labels) + 44.0)
        wid = min(360.0, wid)
        pitch, ih = 32.0, 30.0
        h = len(opts) * pitch + 4.0
        x = anchor[0] + anchor[2] - wid
        x = max(8.0, min(self.lw - 8.0 - wid, x))
        y = anchor[1] + anchor[3] + 4.0
        if y + h > self.lh - 8.0:
            y = anchor[1] - 4.0 - h
        y = max(8.0, min(self.lh - 8.0 - h, y))
        items = []
        for i, (label, cid, value) in enumerate(opts):
            items.append((label, cid, value,
                          (x + 4.0, y + 2.0 + i * pitch, wid - 8.0, ih)))
        cid = self._match_option(opts, self._states().get(name))
        index = 0
        for i, item in enumerate(opts):
            if item[1] == cid:
                index = i
                break
        self.popup = {"name": name, "x": x, "y": y, "w": wid, "h": h,
                      "items": items, "index": index, "hover": None}
        self.hover = None
        self.invalidate()

    def _popup_move(self, delta):
        p = self.popup
        if p is None or not p["items"]:
            return
        p["index"] = (p["index"] + delta) % len(p["items"])
        p["hover"] = p["index"]
        self.invalidate()

    # -- 绘制 --------------------------------------------------------------
    def _paint(self, hdc):
        if self.cw < 2 or self.ch < 2:
            return
        if self.sprite is None or self.sprite.w != self.cw or self.sprite.h != self.ch:
            if self.sprite is not None:
                self.sprite.destroy()
            self.sprite = Sprite(self.cw, self.ch)
        g = SettingsGfx(self.sprite, self.scale)
        try:
            if g.ok:
                self._draw(g)
            else:
                gdi32.PatBlt(self.sprite.hdc, 0, 0, self.cw, self.ch, 0x00FF0062)
        finally:
            g.close()
        gdi32.BitBlt(hdc, 0, 0, self.cw, self.ch, self.sprite.hdc, 0, 0, SRCCOPY)
        self._maybe_dump()

    def _draw(self, g):
        lw, lh = self.lw, self.lh
        g.fill((0.0, 0.0, lw, lh), C_BG)
        g.fill((0.0, 0.0, self.SIDEBAR_W, lh), C_SIDEBAR)
        g.fill((self.SIDEBAR_W, 0.0, 1.0, lh), C_BORDER)
        g.text((20.0, 14.0, 180.0, 24.0), TITLE, 15.0, C_TEXT, bold=True)
        for i, page in enumerate(SETTINGS_PAGES):
            ny = self.NAV_Y + i * self.NAV_STEP
            sel = (i == self.page)
            eid = "nav:" + page["key"]
            if sel:
                g.rrect((self.NAV_X, ny, self.NAV_W, self.NAV_H), 8.0, C_ACCENT_BG)
            elif self.hover == eid:
                g.rrect((self.NAV_X, ny, self.NAV_W, self.NAV_H), 8.0, C_HOVER)
            g.text((26.0, ny, 166.0, self.NAV_H), page["title"], 13.0,
                   C_ACCENT if sel else C_TEXT, bold=sel)
        g.text((20.0, lh - 32.0, 160.0, 20.0), "v" + VERSION, 11.0, C_SUBTLE)

        page = SETTINGS_PAGES[self.page]
        g.text((self.PAGE_X, 16.0, self.PAGE_W, 32.0), page["title"], 19.0,
               C_TEXT, bold=True)
        g.text((self.PAGE_X, 50.0, self.PAGE_W, 20.0), page["desc"], 12.5, C_MUTED)

        data = self._build_page(self.page)
        scroll = self._scroll_now()
        vh = self.view_h
        st = self._states()
        g.clip((224.0, self.CONTENT_TOP, lw - 240.0, vh))
        for el in data["els"]:
            r = el["r"]
            sy = r[1] - scroll
            if sy + r[3] < self.CONTENT_TOP - 4.0 or sy > self.CONTENT_TOP + vh + 4.0:
                continue
            rr = (r[0], sy, r[2], r[3])
            k = el["k"]
            if k == "gtitle":
                g.text(rr, el["t"], 12.0, C_MUTED, bold=True)
            elif k == "card":
                g.rrect(rr, 10.0, C_CARD, C_BORDER, 1.0)
            elif k == "sep":
                g.fill(rr, C_LINE)
            elif k == "text":
                g.text(rr, el["t"], el["size"], el["color"],
                       bold=el.get("bold", False))
            elif k == "switch":
                self._draw_switch(g, rr, bool(st.get(el["name"])),
                                  self.hover == el.get("id"))
            elif k == "select":
                self._draw_select(g, rr,
                                  self._opt_label(el["options"], st.get(el["name"])),
                                  self.hover == el.get("id"))
            elif k == "spin":
                # 布局元素只带 name/id，unit 与 depends 在源定义里
                self._draw_spin(g, rr, el.get("el", el), st)
            elif k == "button":
                self._draw_button(g, rr, el["t"], self.hover == el.get("id"),
                                  el.get("danger"))
            elif k == "action":
                self._draw_button(g, rr, el["t"], self.hover == el.get("id"), False)
            elif k == "value":
                self._draw_value(g, rr, el, st)
        g.unclip()

        # 滚动条
        max_scroll = self._max_scroll(data)
        if max_scroll > 0.5:
            tx = lw - 14.0
            g.rrect((tx, self.CONTENT_TOP, 4.0, vh), 2.0, C_LINE)
            th = max(36.0, vh * vh / max(vh, data["content_h"]))
            ty = self.CONTENT_TOP + (vh - th) * min(1.0, scroll / max_scroll)
            g.rrect((tx, ty, 4.0, th), 2.0, 0xFFC7C7CC)

        # 下拉浮层
        p = self.popup
        if p is not None:
            g.rrect((p["x"], p["y"], p["w"], p["h"]), 8.0, C_CARD, C_BORDER, 1.0)
            for i, (label, _cid, _v, ir) in enumerate(p["items"]):
                if i == p["hover"]:
                    g.rrect(ir, 6.0, C_HOVER)
                elif i == p["index"]:
                    g.rrect(ir, 6.0, C_ACCENT_BG)
                g.text((ir[0] + 10.0, ir[1], ir[2] - 16.0, ir[3]), label, 12.5,
                       C_ACCENT if i == p["index"] else C_TEXT,
                       bold=(i == p["index"]))

    def _draw_switch(self, g, r, on, hover):
        x, y, w, h = r
        g.rrect(r, h / 2.0, C_ACCENT if on else C_SWITCH_OFF)
        kx = x + (w - 21.0) if on else x + 3.0
        g.ellipse((kx, y + 3.0, 18.0, 18.0), C_WHITE)

    def _draw_select(self, g, r, label, hover):
        x, y, w, h = r
        g.rrect(r, 7.0, C_HOVER if hover else C_WHITE, C_BORDER, 1.0)
        g.text((x + 12.0, y, w - 36.0, h), label, 12.5, C_TEXT)
        cx = x + w - 16.0
        cy = y + h / 2.0 - 2.0
        g.line((cx - 4.0, cy - 2.0, cx, cy + 2.0), C_MUTED, 1.5)
        g.line((cx, cy + 2.0, cx + 4.0, cy - 2.0), C_MUTED, 1.5)

    def _draw_button(self, g, r, label, hover, danger):
        x, y, w, h = r
        if hover and danger:
            g.rrect(r, 8.0, C_DANGER)
            color, bold = C_WHITE, True
        elif hover:
            g.rrect(r, 8.0, C_ACCENT_BG, C_ACCENT, 1.0)
            color, bold = C_ACCENT, True
        elif danger:
            g.rrect(r, 8.0, C_DANGER_BG, C_DANGER_BORDER, 1.0)
            color, bold = C_DANGER, False
        else:
            g.rrect(r, 8.0, C_HOVER, C_BORDER, 1.0)
            color, bold = C_TEXT, False
        g.text((x, y, w, h), label, 12.0, color, bold=bold, align="center")

    def _draw_value(self, g, r, el, st):
        value = el.get("text")
        if value is None:
            key = el.get("key")
            if key == "affection":
                value = "%d / 100（Lv.%d）" % (int(st.get("affection") or 0),
                                               self.pet.level())
            else:
                v = st.get(key)
                value = "—" if v is None else str(v)
        g.text(r, value, 12.5, C_MUTED, align="right")

    # -- 数字步进器 ---------------------------------------------------------
    def _spin_enabled(self, el, st=None):
        """`depends` 不满足时（例如悬停隐藏关着）步进器变灰、不可操作。"""
        dep = el.get("depends")
        if dep is None:
            return True
        try:
            return bool(dep(self._states() if st is None else st))
        except Exception:
            return True

    def _spin_value(self, el):
        return self._states().get(el["name"])

    def _apply_spin(self, el, value):
        """夹到 [lo, hi] → 按 dec 取整 → 没变化就不写盘 → 走 Pet 的 setter。"""
        try:
            v = float(value)
        except (TypeError, ValueError):
            return
        if v != v:
            return
        dec = int(el.get("dec", 0))
        v = max(el["lo"], min(el["hi"], v))
        if dec > 0:
            v = round(v, dec)
        else:
            v = float(int(round(v)))
        cur = self._spin_value(el)
        if cur is not None:
            try:
                if abs(float(cur) - v) < (10.0 ** -dec) / 2.0:
                    return
            except (TypeError, ValueError):
                pass
        setter = getattr(self.pet, el.get("setter") or "", None)
        if setter is None:
            return
        arg = el.get("setter_arg")
        try:
            if arg is None:
                setter(v)
            else:
                setter(arg, v)
        except Exception:
            log_exc(*sys.exc_info())
            return
        self.invalidate()

    def _step_spin(self, el, direction):
        if not self._spin_enabled(el):
            return
        cur = self._spin_value(el)
        try:
            cur = float(el["lo"] if cur is None else cur)
        except (TypeError, ValueError):
            cur = el["lo"]
        self._apply_spin(el, cur + direction * el["step"])

    def _begin_edit(self, el):
        """点中间的数字：选中全部内容（直接键入即替换，同 BongoCat）。"""
        if not self._spin_enabled(el):
            return
        name = el["name"]
        if self.edit is not None and self.edit["name"] == name:
            self.edit["all"] = True
            self.edit["caret"] = len(self.edit["text"])
        else:
            self._commit_edit(redraw=False)
            text = _raw_spin(el, self._spin_value(el))
            self.edit = {"name": name, "el": el, "text": text,
                         "caret": len(text), "all": True}
        self.hover = "spin_field:" + name
        self.invalidate()

    def _commit_edit(self, redraw=True):
        """结束编辑。这里**无条件**重绘：退出编辑态本身就要把强调边框 / 全选
        高亮刷回普通外观，而随后的动作（_step_spin 到上下限、_apply_spin 值
        没变、点当前页导航）都可能是空操作、不会重绘，屏幕就会一直停在编辑
        外观，键盘输入也被 WM_CHAR 当成非编辑态吞掉。InvalidateRect 会被
        WM_PAINT 合并，多调一次代价为零。"""
        ed = self.edit
        if ed is None:
            return
        self.edit = None
        text = (ed.get("text") or "").strip()
        if text and text not in (".", "-", "+"):
            try:
                self._apply_spin(ed["el"], float(text))
            except (TypeError, ValueError):
                pass
        self.invalidate()

    def _cancel_edit(self):
        if self.edit is None:
            return
        self.edit = None
        self.invalidate()

    def _edit_insert(self, ch):
        ed = self.edit
        if ed is None or not ch:
            return
        if ed.get("all"):
            # 全选后键入＝整段替换：必须先清空再判长度，否则框里已有 9 个
            # 字符时，全选状态下的键入会被长度检查直接吞掉。
            ed["text"] = ""
            ed["caret"] = 0
            ed["all"] = False
        if len(ed["text"]) >= 9:
            return
        t = ed["text"]
        c = max(0, min(len(t), ed["caret"]))
        ed["text"] = t[:c] + ch + t[c:]
        ed["caret"] = c + len(ch)
        self.invalidate()

    def _edit_backspace(self):
        ed = self.edit
        if ed is None:
            return
        t = ed["text"]
        if ed.get("all"):
            ed["text"] = ""
            ed["caret"] = 0
            ed["all"] = False
        else:
            c = max(0, min(len(t), ed["caret"]))
            if c > 0:
                ed["text"] = t[:c - 1] + t[c:]
                ed["caret"] = c - 1
        self.invalidate()

    def _edit_delete(self):
        ed = self.edit
        if ed is None:
            return
        t = ed["text"]
        if ed.get("all"):
            ed["text"] = ""
            ed["caret"] = 0
            ed["all"] = False
        else:
            c = max(0, min(len(t), ed["caret"]))
            if c < len(t):
                ed["text"] = t[:c] + t[c + 1:]
        self.invalidate()

    def _edit_move(self, delta):
        ed = self.edit
        if ed is None:
            return
        t = ed["text"]
        if ed.get("all"):
            ed["all"] = False
            ed["caret"] = 0 if delta < 0 else len(t)
        else:
            c = max(0, min(len(t), ed["caret"])) + int(delta)
            ed["caret"] = max(0, min(len(t), c))
        self.invalidate()

    def _edit_select_all(self):
        ed = self.edit
        if ed is None:
            return
        ed["all"] = True
        ed["caret"] = len(ed["text"])
        self.invalidate()

    def _draw_spin(self, g, r, el, st):
        x, y, w, h = r
        name = el["name"]
        enabled = self._spin_enabled(el, st)
        hover = self.hover or ""
        bw, gap = SPIN_BTN_W, SPIN_GAP
        dw = w - 2.0 * (bw + gap)
        dec_r = (x, y, bw, h)
        fld_r = (x + bw + gap, y, dw, h)
        inc_r = (x + w - bw, y, bw, h)
        for sign, br, hid in (("−", dec_r, "spin_dec:" + name),
                              ("+", inc_r, "spin_inc:" + name)):
            if not enabled:
                g.rrect(br, 7.0, C_SIDEBAR, C_BORDER, 1.0)
                color = C_SUBTLE
            elif hover == hid:
                g.rrect(br, 7.0, C_BORDER)
                color = C_TEXT
            else:
                g.rrect(br, 7.0, C_HOVER)
                color = C_TEXT
            g.text(br, sign, 15.0, color, align="center")

        ed = self.edit if (self.edit is not None
                           and self.edit["name"] == name) else None
        if ed is not None:
            g.rrect(fld_r, 7.0, C_WHITE, C_ACCENT, 1.5)
        else:
            g.rrect(fld_r, 7.0, C_WHITE, C_BORDER, 1.0)
        if not enabled and ed is None:
            g.rrect(fld_r, 7.0, C_SIDEBAR)
        color = C_TEXT if enabled else C_SUBTLE
        size = 12.5
        if ed is not None:
            raw = ed["text"]
            bold = bool(ed.get("all"))
            if bold:
                g.rrect((fld_r[0] + 1.0, fld_r[1] + 2.0,
                         fld_r[2] - 2.0, fld_r[3] - 4.0),
                        6.0, C_ACCENT_BG)
                color = C_ACCENT
            tw = g.measure(raw, size, bold) or _tw(raw, size, bold)
            tx = fld_r[0] + (fld_r[2] - tw) / 2.0
            # 绘制框留 4px 余量：量出来的紧包围盒可能不含字形左右边距
            g.text((tx - 2.0, fld_r[1], tw + 4.0, fld_r[3]), raw, size, color,
                   bold=bold)
            if not bold:
                head = raw[:max(0, min(len(raw), ed["caret"]))]
                cx = tx + (g.measure(head, size) or _tw(head, size))
                g.fill((cx, fld_r[1] + 7.0, 1.0, fld_r[3] - 14.0), C_ACCENT)
        else:
            g.text(fld_r, _fmt_spin(el, st.get(name)), size, color,
                   align="center")

    # -- 布局导出（自动化测试） --------------------------------------------
    def _maybe_dump(self):
        if not os.environ.get("FANPET_SETTINGS_DUMP"):
            return
        try:
            data = self._build_page(self.page)
            scroll = self._scroll_now()
            st = self._states()
            hits = []

            def add(hid, kind, rect, extra=None):
                item = {"id": hid, "kind": kind,
                        "rect": [int(round(v * self.scale)) for v in rect]}
                if extra:
                    item.update(extra)
                hits.append(item)

            for i, page in enumerate(SETTINGS_PAGES):
                add("nav:" + page["key"], "nav",
                    (self.NAV_X, self.NAV_Y + i * self.NAV_STEP,
                     self.NAV_W, self.NAV_H))
            for h in data["hits"]:
                r = h["rect"]
                extra = {"cmd": h.get("cmd")}
                if "name" in h:
                    extra["value"] = repr(st.get(h["name"]))
                if h["kind"].startswith("spin_") and h.get("el") is not None:
                    extra["enabled"] = self._spin_enabled(h["el"], st)
                add(h["id"], h["kind"], (r[0], r[1] - scroll, r[2], r[3]), extra)
            if self.popup is not None:
                for i, item in enumerate(self.popup["items"]):
                    add("opt:%s:%d" % (self.popup["name"], i), "opt", item[3],
                        {"cmd": item[1]})
            edit = self.edit
            edit_info = None if edit is None else {
                "name": edit["name"], "text": edit["text"],
                "caret": edit["caret"], "all": bool(edit.get("all"))}
            sig = json.dumps({
                "page": self.page,
                "edit": edit_info,
                "scale": round(self.scale, 4),
                "client": [self.cw, self.ch],
                "scroll": round(scroll, 2),
                "popup": self.popup["name"] if self.popup else None,
                "popup_index": self.popup["index"] if self.popup else None,
                "hits": len(hits),
                "state": sorted("%s=%r" % kv for kv in st.items()),
            }, ensure_ascii=True, sort_keys=True)
            if sig == self._dump_sig:
                return
            self._dump_sig = sig
            out = {
                "scale": self.scale,
                "client": [self.cw, self.ch],
                "page": SETTINGS_PAGES[self.page]["key"],
                "page_index": self.page,
                "scroll": scroll,
                "content_h": data["content_h"],
                "view_h": self.view_h,
                "edit": edit_info,
                "hits": hits,
                "page_keys": [p["key"] for p in SETTINGS_PAGES],
            }
            path = os.path.join(ROOT, "settings_layout.json")
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(out, ensure_ascii=True, indent=1))
            os.replace(tmp, path)
        except Exception:
            log_exc(*sys.exc_info())

    # -- 消息 --------------------------------------------------------------
    def handle(self, msg, wp, lp):
        if msg == WM_PAINT:
            ps = PAINTSTRUCT()
            hdc = user32.BeginPaint(self.hwnd, ctypes.byref(ps))
            try:
                if hdc:
                    self._paint(hdc)
            finally:
                user32.EndPaint(self.hwnd, ctypes.byref(ps))
            return 0
        if msg == WM_ERASEBKGND:
            return 1
        if msg == WM_SIZE:
            if wp != 1:
                self._on_size()
            return 0
        if msg == WM_LBUTTONUP:
            x = ctypes.c_short(lp & 0xFFFF).value / self.scale
            y = ctypes.c_short((lp >> 16) & 0xFFFF).value / self.scale
            hit = self._hit(x, y)
            popup = self.popup
            if popup is not None:
                self.popup = None
                self.hover = None
                self.invalidate()
                if hit is not None and hit["kind"] == "opt":
                    self._run(popup["items"][hit["index"]][1])
                return 0
            if hit is not None and self.edit is not None:
                same = (hit["kind"] == "spin_field"
                        and hit.get("el") is not None
                        and hit["el"]["name"] == self.edit["name"])
                if same:
                    # 再点同一个数字格＝重新全选，方便直接键入
                    self._begin_edit(hit["el"])
                    return 0
                self._commit_edit(redraw=False)
            if hit is not None:
                self._activate(hit)
            else:
                self._commit_edit()
            return 0
        if msg == WM_MOUSEMOVE:
            x = ctypes.c_short(lp & 0xFFFF).value / self.scale
            y = ctypes.c_short((lp >> 16) & 0xFFFF).value / self.scale
            if self.popup is not None:
                idx = None
                for i, item in enumerate(self.popup["items"]):
                    if self._in(item[3], x, y):
                        idx = i
                        break
                if idx != self.popup["hover"]:
                    self.popup["hover"] = idx
                    self.invalidate()
            else:
                hit = self._hit(x, y)
                hid = hit["id"] if hit is not None else None
                if hid != self.hover:
                    self.hover = hid
                    self.invalidate()
            if not self._tracking:
                self._tracking = True
                tme = TRACKMOUSEEVENT()
                tme.cbSize = ctypes.sizeof(TRACKMOUSEEVENT)
                tme.dwFlags = TME_LEAVE
                tme.hwndTrack = self.hwnd
                tme.dwHoverTime = 0
                user32.TrackMouseEvent(ctypes.byref(tme))
            return 0
        if msg == WM_MOUSELEAVE:
            self._tracking = False
            if self.popup is not None:
                self.popup["hover"] = None
            if self.hover is not None or self.popup is not None:
                self.hover = None
                self.invalidate()
            return 0
        if msg == WM_MOUSEWHEEL:
            delta = ctypes.c_short((wp >> 16) & 0xFFFF).value
            if self.popup is None and self.edit is None and delta:
                # Win32 约定：滚轮向自己（+120）＝内容上移、看到更早的行；
                # 和 VK_UP 的 -40 方向一致。
                self._scroll_by(-delta / 120.0 * 64.0)
            return 0
        if msg == WM_KEYDOWN:
            vk = wp & 0xFFFF
            p = self.popup
            if p is not None:
                if vk == VK_ESCAPE:
                    self.popup = None
                    self.invalidate()
                elif vk == VK_UP:
                    self._popup_move(-1)
                elif vk == VK_DOWN:
                    self._popup_move(1)
                elif vk in (VK_RETURN, VK_SPACE):
                    label, cid, _v, _r = p["items"][p["index"]]
                    self.popup = None
                    self.invalidate()
                    self._run(cid)
                return 0
            if self.edit is not None:
                ed = self.edit
                ctrl = bool(user32.GetKeyState(VK_CONTROL) & 0x8000)
                if vk == VK_ESCAPE:
                    self._cancel_edit()
                elif vk in (VK_RETURN, VK_TAB):
                    self._commit_edit()
                elif vk == VK_UP:
                    self._commit_edit(redraw=False)
                    self._step_spin(ed["el"], 1)
                elif vk == VK_DOWN:
                    self._commit_edit(redraw=False)
                    self._step_spin(ed["el"], -1)
                elif vk == VK_LEFT:
                    self._edit_move(-1)
                elif vk == VK_RIGHT:
                    self._edit_move(1)
                elif vk == VK_HOME:
                    self._edit_move(-1000000)
                elif vk == VK_END:
                    self._edit_move(1000000)
                elif vk == VK_BACK:
                    self._edit_backspace()
                elif vk == VK_DELETE:
                    self._edit_delete()
                elif ctrl and vk == VK_A:
                    self._edit_select_all()
                return 0
            if vk == VK_ESCAPE:
                self.hide()
            elif vk == VK_UP:
                self._scroll_by(-40.0)
            elif vk == VK_DOWN:
                self._scroll_by(40.0)
            elif vk == VK_HOME:
                self._scroll_to(0.0)
            elif vk == VK_END:
                self._scroll_to(1e9)
            elif vk == VK_PRIOR:
                self._scroll_by(-(self.view_h - 40.0))
            elif vk == VK_NEXT:
                self._scroll_by(self.view_h - 40.0)
            return 0
        if msg == WM_CHAR:
            if self.edit is not None:
                ch = wp & 0xFFFF
                # 退格只由 WM_KEYDOWN/VK_BACK 处理。消息循环里的
                # TranslateMessage 会把同一个按键再合成一条 WM_CHAR 0x08，
                # 这里若跟着删，一次退格会连吃两个字符。
                if ch in (0x30, 0x31, 0x32, 0x33, 0x34,
                          0x35, 0x36, 0x37, 0x38, 0x39,
                          0x2E, 0x2D):
                    self._edit_insert(chr(ch))
                return 0
            return user32.DefWindowProcW(self.hwnd, msg, wp, lp)
        if msg == WM_CLOSE:
            self.hide()
            return 0
        if msg == WM_ACTIVATE:
            if (wp & 0xFFFF) == 0:
                if self.popup is not None:
                    self.popup = None
                    self.invalidate()
                if self.edit is not None:
                    self._commit_edit()
            return 0
        if msg == WM_DPICHANGED:
            try:
                dpi = int(user32.GetDpiForWindow(self.hwnd)) or self._dpi_system()
            except Exception:
                dpi = self._dpi_system()
            self.scale = max(0.5, min(4.0, dpi / 96.0))
            self.cache.clear()
            rr = RECT.from_address(int(lp))
            user32.SetWindowPos(self.hwnd, None, rr.left, rr.top,
                                rr.right - rr.left, rr.bottom - rr.top,
                                SWP_NOZORDER | SWP_NOACTIVATE)
            self._on_size()
            return 0
        if msg == WM_SETCURSOR:
            if (lp & 0xFFFF) == 1:
                pt = POINT()
                if user32.GetCursorPos(ctypes.byref(pt)) and \
                        user32.ScreenToClient(self.hwnd, ctypes.byref(pt)):
                    hit = self._hit(pt.x / self.scale, pt.y / self.scale)
                    cid = 0
                    if hit is not None:
                        kind = hit["kind"]
                        if kind in ("nav", "switch", "button", "action",
                                    "select", "opt"):
                            cid = IDC_HAND
                        elif kind in ("spin_dec", "spin_inc") \
                                and self._spin_enabled(hit["el"]):
                            cid = IDC_HAND
                        elif kind == "spin_field" \
                                and self._spin_enabled(hit["el"]):
                            cid = IDC_IBEAM
                    if cid:
                        user32.SetCursor(
                            user32.LoadCursorW(None, ctypes.c_void_p(cid)))
                        return 1
            return user32.DefWindowProcW(self.hwnd, msg, wp, lp)
        if msg == WM_DESTROY:
            self.hwnd = None
            self.popup = None
            self.edit = None
            self.hover = None
            self.cache.clear()
            self.sprite = None
            return 0
        return user32.DefWindowProcW(self.hwnd, msg, wp, lp)


def main():
    global PET
    mutex = kernel32.CreateMutexW(None, False, "Local\\FanPetBar2")
    # use_last_error=True 下必须用 ctypes.get_last_error() 读取本线程错误码，
    # 直调 GetLastError 可能读到过期值
    if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        # 必须按「类名 + 非空标题」找：气泡窗口和桌宠是同一个窗口类，
        # 只按类名找会命中那块 8×8 的透明气泡，把看不见的窗口提到前台。
        hw = user32.FindWindowW("FanPetWnd", TITLE)
        if hw:
            user32.ShowWindow(hw, SW_SHOWNOACTIVATE)
            user32.SetForegroundWindow(hw)
        return
    _set_timer_resolution(True)
    try:
        PET = Pet()
        PET.run()
    except Exception:
        log_exc(*sys.exc_info())
        try:
            user32.MessageBoxW(None, "桌宠启动失败，详情见 crash.log。", TITLE, 0x00000010)
        except Exception:
            pass
    finally:
        _set_timer_resolution(False)
        if mutex:
            try:
                ctypes.windll.kernel32.CloseHandle(mutex)
            except Exception:
                pass


if __name__ == "__main__":
    main()

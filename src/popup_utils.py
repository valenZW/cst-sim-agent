#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Windows API popup detection for CST modal dialogs.

When CST shows an un-suppressible modal popup (e.g. during project
loading), the COM call blocks and there is no programmatic way to
read the popup content through CST's own APIs.  This module uses
ctypes + user32.dll to enumerate CST's child windows, detect dialog
boxes, read their text, and optionally dismiss them.

All interaction is read-only by default — the caller must explicitly
request dismissal after reviewing the popup content.

【文件思路】
- 背景：CST 2026 是 Qt 应用，模态弹窗（如 "History Error"）会阻塞 COM 调用，
  而 `cst_get_messages` 只能读消息窗口、读不到弹窗。本模块用 Windows API
  （ctypes + user32.dll，零外部依赖）直接枚举 CST 窗口句柄。
- 能力：detect_popups() 枚举「CST 主窗口的子窗口」，识别对话框类并读取标题/正文；
  dismiss_popup(hwnd) 先用 BM_CLICK 点默认按钮，自绘（Qt）弹窗回退到
  SetForegroundWindow + Enter 发送；从不发 WM_CLOSE（= 取消，对确认框是错的）。
- ⚠️ 已知缺陷：窗口类过滤只覆盖 MFC 类（#32770 / Afx: / CST），
  漏检 Qt 窗口类（Qt683QWindow）；且 Qt 弹窗无法通过任何 Win32 API 程序化关闭
  （WM_CLOSE / BM_CLICK / keybd_event / Alt+F4 全部无效）。Qt 6 自绘控件不可被
  Win32 枚举（0 个 children），键盘事件被 Qt 事件循环拦截。根本解决方案需要
  Qt 自动化框架或 CST 提供更彻底的 quiet_mode。
- 使用流程：操作阻塞 → detect_popups 看弹窗 → 分析原因 → dismiss_popup 关闭 → COM 恢复。
"""

import ctypes
import logging
import re
import time
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Windows API constants
# ---------------------------------------------------------------------------
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WM_GETTEXT = 0x000D
WM_GETTEXTLENGTH = 0x000E
WM_CLOSE = 0x0010
BM_CLICK = 0x00F5
VK_RETURN = 0x0D
KEYEVENTF_KEYUP = 0x0002

# Dialog class names used by CST / Windows modal popups
DIALOG_CLASSES = {"#32770", "CSTModalDialog", "Afx:0000000140000000:0"}

# 非弹窗窗口的标题关键词：命中即跳过/拒绝处理。
# Modeler 标题 = 3D 视图窗口（非弹窗）。dismiss 会关掉视图并断掉 Modeler COM。
NON_DIALOG_TITLE_KEYWORDS = ("Modeler",)

# CST window title patterns
CST_TITLE_PATTERNS = [
    re.compile(r"CST Studio Suite", re.IGNORECASE),
    re.compile(r"CST DESIGN ENVIRONMENT", re.IGNORECASE),
    re.compile(r"CST Microwave Studio", re.IGNORECASE),
]

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_window_text(hwnd: int, max_chars: int = 2048) -> str:
    """Read window text via WM_GETTEXT."""
    buf = ctypes.create_unicode_buffer(max_chars)
    user32.SendMessageW(hwnd, WM_GETTEXT, max_chars, ctypes.cast(buf, ctypes.c_void_p))
    return buf.value or ""


def _get_class_name(hwnd: int) -> str:
    buf = ctypes.create_unicode_buffer(256)
    user32.GetClassNameW(hwnd, buf, 256)
    return buf.value or ""


def _find_cst_main_windows() -> List[int]:
    """Return HWNDs of top-level windows whose title matches CST."""
    results = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_long)

    def enum_proc(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True
        title = _get_window_text(hwnd)
        for pat in CST_TITLE_PATTERNS:
            if pat.search(title):
                results.append(hwnd)
                break
        return True

    user32.EnumWindows(WNDENUMPROC(enum_proc), 0)
    return results


def _find_dialog_children(parent_hwnd: int) -> List[Dict]:
    """Enumerate child windows that look like modal dialogs."""
    dialogs = []

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_long)

    def enum_proc(hwnd: int, _lparam: int) -> bool:
        cls = _get_class_name(hwnd)

        # 标题含 Modeler 的是 3D 视图窗口不是弹窗，必须先读标题过滤。
        title = _get_window_text(hwnd)
        for kw in NON_DIALOG_TITLE_KEYWORDS:
            if kw.lower() in title.lower():
                return True

        if cls not in DIALOG_CLASSES and not cls.startswith("#"):
            # Also accept any dialog-like class (MFC/Windows numbering)
            if not cls.startswith("Afx:") and not cls.startswith("CST"):
                return True

        text = _get_window_text(hwnd, 4096)

        # Collect static child texts (labels, error messages inside the dialog)
        children_texts = []
        _collect_static_texts(hwnd, children_texts)

        dialogs.append({
            "hwnd": hwnd,
            "class": cls,
            "title": title,
            "text": text or " ".join(children_texts) if children_texts else "",
        })
        return True

    user32.EnumChildWindows(parent_hwnd, WNDENUMPROC(enum_proc), 0)
    return dialogs


def _collect_static_texts(parent_hwnd: int, out: List[str]):
    """Collect text from Static / Button child controls inside a dialog."""
    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_long)

    def enum_proc(hwnd: int, _lparam: int) -> bool:
        cls = _get_class_name(hwnd)
        if cls in ("Static", "Button", "Edit", "SysLink"):
            txt = _get_window_text(hwnd, 2048)
            if txt and len(txt) > 1:
                out.append(txt)
        return True

    user32.EnumChildWindows(parent_hwnd, WNDENUMPROC(enum_proc), 0)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def detect_popups() -> List[Dict]:
    """Find all CST modal popup dialogs currently visible.

    Returns a list of dicts, each containing:
        hwnd    — window handle (int)
        class   — window class name (str)
        title   — dialog title bar text (str)
        text    — main message text (str)

    Returns an empty list if no popups are detected.
    """
    results = []
    try:
        mains = _find_cst_main_windows()
        for mhwnd in mains:
            dialogs = _find_dialog_children(mhwnd)
            results.extend(dialogs)
    except Exception as exc:
        logger.debug("Popup detection failed (non-fatal): %s", exc)
    return results


def dismiss_popup(hwnd: int) -> bool:
    """Close a modal popup by clicking its default button.

    Returns True if the window was closed successfully.
    """
    try:
        # 防御：标题含 Modeler 的是 3D 视图，不是弹窗——dismiss 会关掉视图
        # 并断 Modeler COM，直接拒绝。
        title = _get_window_text(hwnd)
        for kw in NON_DIALOG_TITLE_KEYWORDS:
            if kw.lower() in title.lower():
                logger.warning("Refusing to dismiss non-dialog window hwnd=%s title=%r", hwnd, title)
                return False

        # 1) MFC 弹窗：先点默认按钮（通常第一个 Button）
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_long)
        button_hwnd = ctypes.c_int(0)

        def find_button(hwnd, _):
            cls = _get_class_name(hwnd)
            if cls == "Button":
                nonlocal button_hwnd
                button_hwnd.value = hwnd
                return False
            return True

        user32.EnumChildWindows(hwnd, WNDENUMPROC(find_button), 0)

        if button_hwnd.value:
            user32.SendMessageW(button_hwnd.value, BM_CLICK, 0, 0)
            time.sleep(0.5)

        # 2) Qt 自绘弹窗（Win32 枚举不到 Button）：
        #    SetForegroundWindow + 发 Enter = 确认默认按钮
        #    （WM_CLOSE = 取消，对确认框是错的，不用）。
        if user32.IsWindow(hwnd):
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.2)
            user32.keybd_event(VK_RETURN, 0, 0, 0)  # key down
            time.sleep(0.05)
            user32.keybd_event(VK_RETURN, 0, KEYEVENTF_KEYUP, 0)  # key up

        time.sleep(0.3)
        still_there = user32.IsWindow(hwnd)
        return not still_there
    except Exception as exc:
        logger.warning("Failed to dismiss popup hwnd=%s: %s", hwnd, exc)
        return False

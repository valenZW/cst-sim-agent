#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""弹窗自动确认 watchdog：目标函数在后台线程执行，主循环监视并自动 Enter CST 弹窗。

【文件思路】
- 背景：CST 模态弹窗（"Results May Get Incompatible" 等）
  会阻塞 COM 调用，被包裹的 execute_vba / 求解器等调用会卡死等待人工点击。
- 能力：run_with_popup_watchdog(fn, *args) 起一个 daemon 线程跑 fn，当前线程循环
  EnumWindows 枚举**全局顶层可见窗口**，标题命中已知弹窗关键词 → SetForegroundWindow
  + keybd_event(VK_RETURN) 发 Enter（= 用户点确认按钮）。返回 (fn 结果, 自动处理次数)。
- ⚠️ 安全边界：
  · 只匹配窗口**标题**关键词（不读内容）；关键词不宜过泛（避免误伤非 CST 窗口）。
    默认关键词刻意不含 "Error"——错误框可能承载唯一诊断信息，不应被盲按确认；
  · 调用方传入 target_pid（CST DE 主进程 pid）时只处理该进程的窗口，
    避免误伤其它程序标题恰好含关键词的窗口；
  · 发 Enter 前校验 GetForegroundWindow() == hwnd：SetForegroundWindow 被系统
    拒绝时前台仍是别的窗口，此时发键会打进别的程序，宁可不发；
  · 目标函数一返回立即 stop，daemon 线程随进程退出。
"""
import ctypes
import threading
import time
from typing import Any, Callable, Optional, Sequence, Tuple

_VK_RETURN = 0x0D
_KEYEVENTF_KEYUP = 0x0002

# 需要自动确认（按 Enter=点默认按钮）的弹窗标题关键词。按需增删。
DEFAULT_CONFIRM_KEYWORDS = (
    "Results May Get Incompatible",
    "Incompatible",
    "Warning",
)


def _send_enter(hwnd: int) -> bool:
    """把窗口带到前台并发 Enter（确认默认按钮）；仅在前台切换成功时发键。"""
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.2)
    if int(user32.GetForegroundWindow() or 0) != int(hwnd):
        return False
    user32.keybd_event(_VK_RETURN, 0, 0, 0)  # key down
    time.sleep(0.05)
    user32.keybd_event(_VK_RETURN, 0, _KEYEVENTF_KEYUP, 0)  # key up
    return True


def run_with_popup_watchdog(
    fn: Callable[..., Any],
    *args: Any,
    keywords: Sequence[str] = DEFAULT_CONFIRM_KEYWORDS,
    poll_interval: float = 0.4,
    target_pid: Optional[int] = None,
    **kwargs: Any,
) -> Tuple[Any, int]:
    """后台线程执行 fn，当前线程监视并自动 Enter 弹窗。

    Args:
        fn: 要执行的阻塞型 CST 操作（execute_vba / start_solver 链路等）。
        keywords: 弹窗标题命中即发 Enter 的关键词（默认 DEFAULT_CONFIRM_KEYWORDS）。
        poll_interval: 弹窗轮询间隔（秒）。
        target_pid: 只处理属于该 PID 的窗口（CST DE 主进程）；None 或 <=0 表示不限定。

    Returns:
        (fn 的返回值, 自动 Enter 处理弹窗次数)。
    """
    if target_pid is not None and target_pid <= 0:
        target_pid = None
    stop = threading.Event()
    handled = [0]

    def _watch_loop():
        user32 = ctypes.windll.user32
        WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_long)

        def _enum_proc(hwnd: int, _lparam: int) -> bool:
            if stop.is_set():
                return False
            if not user32.IsWindowVisible(hwnd):
                return True
            if target_pid is not None:
                pid = ctypes.c_ulong(0)
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value != target_pid:
                    return True
            buf = ctypes.create_unicode_buffer(512)
            user32.GetWindowTextW(hwnd, buf, 512)
            title = buf.value
            for kw in keywords:
                if kw.lower() in title.lower():
                    try:
                        if _send_enter(hwnd):
                            handled[0] += 1
                    except Exception:
                        pass
                    return True
            return True

        cb = WNDENUMPROC(_enum_proc)
        while not stop.is_set():
            user32.EnumWindows(cb, 0)
            time.sleep(poll_interval)

    watcher = threading.Thread(target=_watch_loop, daemon=True)
    watcher.start()
    try:
        result = fn(*args, **kwargs)
    finally:
        stop.set()
    return result, handled[0]

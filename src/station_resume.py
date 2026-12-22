"""Station startup. Credentials stay in the current Windows user's profile."""
import ctypes
import hashlib
import json
import os
from pathlib import Path
import threading
from urllib.parse import urlencode
from urllib.request import urlopen


def _protect(data, decrypt=False):
    class Blob(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.c_void_p)]

    buffer = ctypes.create_string_buffer(data)
    source = Blob(len(data), ctypes.addressof(buffer))
    result = Blob()
    api = ctypes.windll.crypt32
    transform = api.CryptUnprotectData if decrypt else api.CryptProtectData
    if not transform(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(result)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        ctypes.windll.kernel32.LocalFree(ctypes.c_void_p(result.data))


def _profile(dispatcher):
    key = hashlib.sha256(str(Path(dispatcher.db_path).resolve()).casefold().encode()).hexdigest()
    return Path(os.environ["LOCALAPPDATA"]) / "FireWatch" / (key + ".dpapi")


def remember(dispatcher, enabled):
    if os.name != "nt":
        return
    path = _profile(dispatcher)
    path.unlink(missing_ok=True)
    if enabled and dispatcher.configured and dispatcher.service_credentials_tested:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps([dispatcher.token, dispatcher.chat_id]).encode()
        temp = path.with_suffix(".tmp")
        temp.write_bytes(_protect(raw))
        temp.replace(path)


def _probe(token, chat, timeout):
    # Verify without sending a test message on every restart.
    for method, data in (("getMe", None), ("getChat", urlencode({"chat_id": chat}).encode())):
        with urlopen(f"https://api.telegram.org/bot{token}/{method}", data=data, timeout=timeout) as res:
            if json.loads(res.read()).get("ok") is not True:
                raise ValueError("Telegram unavailable")


def resume_telegram(dispatcher):
    if not dispatcher.enabled or dispatcher.service_credentials_tested:
        return
    try:
        if os.name == "nt" and _profile(dispatcher).exists():
            token, chat = json.loads(_protect(_profile(dispatcher).read_bytes(), decrypt=True))
            dispatcher.token, dispatcher.chat_id = token, chat
    except (ValueError, OSError, KeyError):
        dispatcher.resume_error = "Không đọc được cấu hình Telegram. Hãy kết nối lại."
        return
    if not dispatcher.configured:
        dispatcher.resume_error = "Chưa lưu bot Telegram. Hãy kết nối lại trong mục Kết nối Telegram."
        return

    def reconnect():
        pair = dispatcher.token, dispatcher.chat_id
        delay = 5
        while dispatcher.accepting and dispatcher.enabled and not dispatcher.service_credentials_tested:
            try:
                _probe(*pair, dispatcher.timeout)
                if (not dispatcher.accepting or not dispatcher.enabled or
                        pair != (dispatcher.token, dispatcher.chat_id) or dispatcher.service_credentials_tested):
                    return
                dispatcher.service_credentials_tested = True
                dispatcher._start_worker()
                dispatcher.resume_error = ""
                return
            except (OSError, ValueError, AttributeError, RuntimeError):
                dispatcher.resume_error = "Telegram chưa kết nối. Trạm sẽ tự thử lại."
                if dispatcher.stop_event.wait(delay):
                    return
                delay = min(delay * 2, 60)

    threading.Thread(target=reconnect, daemon=True, name="telegram-reconnect").start()

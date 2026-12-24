from urllib.parse import urlsplit

import ctypes as ct
from ctypes import wintypes as w
import http.client
import json
import math
import os
import re
import threading
import socket
import time
from fastapi import HTTPException

TARGET = "MLTrainer/LLM/v1"
TIMEOUT = 150
TIMEOUT_NOTE = (
    "Ответ не получен вовремя. Возможно списание. Автоматического повтора не будет."
)


class Credential(ct.Structure):
    _fields_ = [
        ("Flags", w.DWORD),
        ("Type", w.DWORD),
        ("TargetName", w.LPWSTR),
        ("Comment", w.LPWSTR),
        ("LastWritten", w.FILETIME),
        ("CredentialBlobSize", w.DWORD),
        ("CredentialBlob", ct.POINTER(ct.c_ubyte)),
        ("Persist", w.DWORD),
        ("AttributeCount", w.DWORD),
        ("Attributes", ct.c_void_p),
        ("TargetAlias", w.LPWSTR),
        ("UserName", w.LPWSTR),
    ]


def vault(action, value=""):
    if os.name != "nt":
        raise HTTPException(503, "Хранилище ключей доступно только в Windows.")
    dll = ct.WinDLL("Advapi32.dll", use_last_error=True)
    pointer = ct.POINTER(Credential)
    dll.CredReadW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD, ct.POINTER(pointer)]
    dll.CredWriteW.argtypes = [pointer, w.DWORD]
    dll.CredDeleteW.argtypes = [w.LPCWSTR, w.DWORD, w.DWORD]
    dll.CredFree.argtypes = [ct.c_void_p]
    dll.CredFree.restype = None
    if action == "write":
        if not isinstance(value,str) or not value.strip() or "\n" in value or "\r" in value:
            raise HTTPException(422, "Проверьте формат ключа помощника.")
        buf = ct.create_string_buffer(value.encode("utf8"))
        cred = Credential(
            Type=1,
            TargetName=TARGET,
            UserName="MLTrainer",
            Persist=2,
            CredentialBlobSize=len(value.encode("utf8")),
            CredentialBlob=ct.cast(buf, ct.POINTER(ct.c_ubyte)),
        )
        try:
            if dll.CredWriteW(ct.byref(cred), 0):
                return True
        finally:
            ct.memset(buf, 0, len(buf))
    elif action == "delete":
        if dll.CredDeleteW(TARGET, 1, 0) or ct.get_last_error() == 1168:
            return True
    elif action == "read":
        p = pointer()
        if dll.CredReadW(TARGET, 1, 0, ct.byref(p)):
            try:
                raw = ct.string_at(
                    p.contents.CredentialBlob, p.contents.CredentialBlobSize
                ).decode("utf8")
                return raw
            finally:
                dll.CredFree(p)
        if ct.get_last_error() == 1168:
            return ""
    raise HTTPException(
        503, "Windows не удалось выполнить операцию с учётными данными."
    )


def request(endpoint, body):
    try:
        url = urlsplit(endpoint)
        port = url.port
        if url.scheme not in ("https", "http") or not url.hostname:
            raise ValueError("invalid URL")
    except ValueError:
        raise HTTPException(422, "Укажите URL chat completions") from None
    key = os.getenv("MLTRAINER_API_KEY") or (vault("read") if os.name=="nt" else "")
    path = url.path + ("?"+url.query if url.query else "")
    client = http.client.HTTPSConnection if url.scheme=="https" else http.client.HTTPConnection
    conn = client(url.hostname,port,timeout=TIMEOUT)
    result = []

    def run():
        try:
            conn.request(
                "GET" if body is None else "POST",
                path,
                body,
                {
                    **({"Authorization":"Bearer "+key} if key else {}),
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
            )
            response = conn.getresponse()
            if response.status != 200:
                msg = {
                    401: "Проверьте ключ.",
                    402: "Недостаточно средств.",
                    429: "Превышен лимит запросов.",
                }.get(response.status, "Запрос отклонён.")
                raise HTTPException(502, f"Ошибка API помощника (HTTP {response.status}). {msg}")
            data = response.read(1024 * 1024 + 1)
            if len(data) > 1024 * 1024:
                raise ValueError()
            decoded = json.loads(data)
            if not isinstance(decoded, dict):
                raise ValueError()
            result.append(decoded)
        except HTTPException as e:
            result.append(e)
        except TimeoutError:
            result.append(HTTPException(504, TIMEOUT_NOTE))
        except Exception:
            result.append(
                HTTPException(
                    502,
                    "Нет корректного ответа помощника. Возможно списание. Повтор только вручную.",
                )
            )
        finally:
            conn.close()

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(TIMEOUT)
    if thread.is_alive() or not result:
        try:
            if conn.sock:
                conn.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        raise HTTPException(504, TIMEOUT_NOTE)
    if isinstance(result[0], Exception):
        raise result[0]
    return result[0]


def chat(payload, enabled):
    if not enabled:
        raise HTTPException(
            503, "Сетевой режим выключен. Предпросмотр остаётся на компьютере."
        )
    endpoint = payload.pop("_endpoint", "")
    if not str(endpoint).strip() or not str(payload.get("model", "")).strip():
        raise HTTPException(422, "Укажите URL и модель в настройках помощника.")
    data = request(endpoint, json.dumps(payload,ensure_ascii=False).encode())
    usage = data.get("usage")
    if not isinstance(usage, dict):
        usage = {}
    try:
        choice = data["choices"][0]
        text = choice["message"]["content"]
        if (
            str(choice.get("finish_reason") or "stop").lower() not in ("stop", "end_turn")
            or not isinstance(text, str)
            or not text.strip()
        ):
            text = ""
    except (IndexError, KeyError, TypeError):
        text = ""
    return text, usage


_balance_lock = threading.Lock()
_balance_cache = {}
BALANCE_TTL = 30.0
BALANCE_TIMEOUT = 8


def _openrouter_host(endpoint):
    try:
        host = urlsplit(str(endpoint)).hostname or ""
    except Exception:
        return False
    host = host.lower()
    return host == "openrouter.ai" or host.endswith(".openrouter.ai")


def _balance_key():
    key = os.getenv("MLTRAINER_API_KEY") or ""
    if not key and os.name == "nt":
        try:
            key = vault("read") or ""
        except Exception:
            key = ""
    return str(key).strip()


def _number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _fetch_json(host, path, key, timeout):
    conn = http.client.HTTPSConnection(host, timeout=timeout)
    try:
        conn.request(
            "GET",
            path,
            headers={
                "Authorization": "Bearer " + key,
                "Accept": "application/json",
            },
        )
        response = conn.getresponse()
        if response.status != 200:
            return None
        raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            return None
        decoded = json.loads(raw)
        return decoded if isinstance(decoded, dict) else None
    finally:
        try:
            conn.close()
        except Exception:
            pass


def _fetch_balance(key, timeout):
    credits = _fetch_json("openrouter.ai", "/api/v1/credits", key, timeout)
    if isinstance(credits, dict):
        data = credits.get("data")
        if isinstance(data, dict):
            tc = data.get("total_credits")
            tu = data.get("total_usage")
            if _number(tc) and _number(tu):
                return float(tc) - float(tu)
    keydata = _fetch_json("openrouter.ai", "/api/v1/key", key, timeout)
    if isinstance(keydata, dict):
        data = keydata.get("data")
        if isinstance(data, dict):
            lr = data.get("limit_remaining")
            if lr is None:
                return None
            if _number(lr):
                return float(lr)
    return None


def balance(endpoint, fresh=False, timeout=BALANCE_TIMEOUT):
    try:
        if not _openrouter_host(endpoint):
            return None
        key = _balance_key()
        if not key:
            return None
        now = time.monotonic()
        if not fresh:
            with _balance_lock:
                cached = _balance_cache.get(endpoint)
                if cached and now - cached[0] < BALANCE_TTL:
                    return cached[1]
        value = _fetch_balance(key, timeout)
        if value is not None:
            value = round(value, 4)
        else:
            value = None
        with _balance_lock:
            _balance_cache[endpoint] = (time.monotonic(), value)
        return value
    except Exception:
        return None

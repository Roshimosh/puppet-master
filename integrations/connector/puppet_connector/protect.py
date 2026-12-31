"""Keeps the credentials readable for this user on this computer only (docs/assessment/10)."""

import ctypes
import os


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_ulong), ("data", ctypes.POINTER(ctypes.c_char))]


def _windows(function: str, data: bytes) -> bytes:
    given, made = _Blob(len(data), ctypes.create_string_buffer(data, len(data))), _Blob()
    # 1: never show a window
    if not getattr(ctypes.WinDLL("crypt32", use_last_error=True), function)(ctypes.byref(given), None, None, None, None, 1, ctypes.byref(made)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(made.data, made.size)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(made.data)


# ponytail: elsewhere the file's own permissions protect it. Use the keychain when macOS is supported.
def protect(data: bytes) -> bytes:
    return _windows("CryptProtectData", data) if os.name == "nt" else data


def unprotect(data: bytes) -> bytes:
    return _windows("CryptUnprotectData", data) if os.name == "nt" else data

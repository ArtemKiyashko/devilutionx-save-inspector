from __future__ import annotations

import ctypes
import ctypes.util
from pathlib import Path


class MPQError(Exception):
    """Raised when an MPQ archive or entry cannot be read."""


_HANDLE = ctypes.c_void_p
_DWORD = ctypes.c_uint32
_BOOL = ctypes.c_bool
_MPQ_OPEN_READ_ONLY = 0x00000100
_SFILE_OPEN_FROM_MPQ = 0
_MAX_ENTRY_SIZE = 64 * 1024 * 1024


def _load_stormlib() -> ctypes.CDLL:
    candidates = [
        ctypes.util.find_library("storm"),
        "/opt/homebrew/opt/stormlib/lib/libstorm.dylib",
        "/usr/local/opt/stormlib/lib/libstorm.dylib",
    ]
    for candidate in candidates:
        if not candidate:
            continue
        try:
            library = ctypes.CDLL(candidate)
        except OSError:
            continue
        _set_signatures(library)
        return library
    raise MPQError(
        "StormLib was not found. On macOS, install it with: brew install stormlib"
    )


def _set_signatures(library: ctypes.CDLL) -> None:
    library.SFileOpenArchive.argtypes = [
        ctypes.c_char_p,
        _DWORD,
        _DWORD,
        ctypes.POINTER(_HANDLE),
    ]
    library.SFileOpenArchive.restype = _BOOL
    library.SFileCloseArchive.argtypes = [_HANDLE]
    library.SFileCloseArchive.restype = _BOOL
    library.SFileHasFile.argtypes = [_HANDLE, ctypes.c_char_p]
    library.SFileHasFile.restype = _BOOL
    library.SFileOpenFileEx.argtypes = [
        _HANDLE,
        ctypes.c_char_p,
        _DWORD,
        ctypes.POINTER(_HANDLE),
    ]
    library.SFileOpenFileEx.restype = _BOOL
    library.SFileGetFileSize.argtypes = [_HANDLE, ctypes.POINTER(_DWORD)]
    library.SFileGetFileSize.restype = _DWORD
    library.SFileReadFile.argtypes = [
        _HANDLE,
        ctypes.c_void_p,
        _DWORD,
        ctypes.POINTER(_DWORD),
        ctypes.c_void_p,
    ]
    library.SFileReadFile.restype = _BOOL
    library.SFileCloseFile.argtypes = [_HANDLE]
    library.SFileCloseFile.restype = _BOOL


class MPQArchive:
    def __init__(self, path: Path):
        self.path = path
        self._library = _load_stormlib()
        self._handle = _HANDLE()
        if not self._library.SFileOpenArchive(
            str(path).encode(), 0, _MPQ_OPEN_READ_ONLY, ctypes.byref(self._handle)
        ):
            raise MPQError(f"Unable to open MPQ archive: {path}")

    def close(self) -> None:
        if self._handle:
            self._library.SFileCloseArchive(self._handle)
            self._handle = _HANDLE()

    def __enter__(self) -> MPQArchive:
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.close()

    def has_file(self, name: str) -> bool:
        return bool(self._library.SFileHasFile(self._handle, name.encode("ascii")))

    def read(self, name: str) -> bytes:
        file_handle = _HANDLE()
        if not self._library.SFileOpenFileEx(
            self._handle, name.encode("ascii"), _SFILE_OPEN_FROM_MPQ, ctypes.byref(file_handle)
        ):
            raise MPQError(f"Entry {name!r} is missing from {self.path}")
        try:
            high = _DWORD()
            size = self._library.SFileGetFileSize(file_handle, ctypes.byref(high))
            if high.value != 0 or size > _MAX_ENTRY_SIZE:
                raise MPQError(f"Entry {name!r} is too large to inspect safely")
            buffer = ctypes.create_string_buffer(size)
            bytes_read = _DWORD()
            if not self._library.SFileReadFile(
                file_handle,
                buffer,
                size,
                ctypes.byref(bytes_read),
                None,
            ):
                raise MPQError(f"Unable to read entry {name!r} from {self.path}")
            if bytes_read.value != size:
                raise MPQError(
                    f"Short read for {name!r}: expected {size} bytes, got {bytes_read.value}"
                )
            return buffer.raw[:size]
        finally:
            self._library.SFileCloseFile(file_handle)

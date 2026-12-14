"""Run fspackagetool.exe inside a Windows ConPTY pseudo-console and capture all output."""

from __future__ import annotations

import argparse
import ctypes
import re
import subprocess
import sys
import threading
from ctypes import wintypes
from pathlib import Path

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

_ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[@-_]")

EXTENDED_STARTUPINFO_PRESENT = 0x00080000
PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE = 0x00020016
INFINITE = 0xFFFFFFFF


class COORD(ctypes.Structure):
    _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]


class STARTUPINFOW(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("lpReserved", wintypes.LPWSTR),
        ("lpDesktop", wintypes.LPWSTR),
        ("lpTitle", wintypes.LPWSTR),
        ("dwX", wintypes.DWORD),
        ("dwY", wintypes.DWORD),
        ("dwXSize", wintypes.DWORD),
        ("dwYSize", wintypes.DWORD),
        ("dwXCountChars", wintypes.DWORD),
        ("dwYCountChars", wintypes.DWORD),
        ("dwFillAttribute", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("wShowWindow", wintypes.WORD),
        ("cbReserved2", wintypes.WORD),
        ("lpReserved2", ctypes.POINTER(ctypes.c_byte)),
        ("hStdInput", wintypes.HANDLE),
        ("hStdOutput", wintypes.HANDLE),
        ("hStdError", wintypes.HANDLE),
    ]


class STARTUPINFOEXW(ctypes.Structure):
    _fields_ = [
        ("StartupInfo", STARTUPINFOW),
        ("lpAttributeList", ctypes.c_void_p),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess", wintypes.HANDLE),
        ("hThread", wintypes.HANDLE),
        ("dwProcessId", wintypes.DWORD),
        ("dwThreadId", wintypes.DWORD),
    ]


def _clean_ansi(text: str) -> str:
    text = _ANSI_RE.sub("", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return text


def run_with_conpty(cmd_line: str, log_path: Path | None = None, timeout_ms: int = 300000) -> int:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)

    k32.CreatePipe.argtypes = [
        ctypes.POINTER(wintypes.HANDLE),
        ctypes.POINTER(wintypes.HANDLE),
        ctypes.c_void_p,
        wintypes.DWORD,
    ]
    k32.CreatePipe.restype = wintypes.BOOL

    k32.CreatePseudoConsole.argtypes = [
        COORD,
        wintypes.HANDLE,
        wintypes.HANDLE,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_void_p),
    ]
    k32.CreatePseudoConsole.restype = ctypes.c_long

    k32.ClosePseudoConsole.argtypes = [ctypes.c_void_p]
    k32.ClosePseudoConsole.restype = None

    k32.InitializeProcThreadAttributeList.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        wintypes.DWORD,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    k32.InitializeProcThreadAttributeList.restype = wintypes.BOOL

    k32.UpdateProcThreadAttribute.argtypes = [
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.c_size_t,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.c_void_p,
        ctypes.c_void_p,
    ]
    k32.UpdateProcThreadAttribute.restype = wintypes.BOOL

    k32.DeleteProcThreadAttributeList.argtypes = [ctypes.c_void_p]
    k32.DeleteProcThreadAttributeList.restype = None

    k32.CreateProcessW.argtypes = [
        wintypes.LPCWSTR,
        wintypes.LPWSTR,
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.BOOL,
        wintypes.DWORD,
        ctypes.c_void_p,
        wintypes.LPCWSTR,
        ctypes.POINTER(STARTUPINFOEXW),
        ctypes.POINTER(PROCESS_INFORMATION),
    ]
    k32.CreateProcessW.restype = wintypes.BOOL

    k32.ReadFile.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD),
        ctypes.c_void_p,
    ]
    k32.ReadFile.restype = wintypes.BOOL

    in_read = wintypes.HANDLE()
    in_write = wintypes.HANDLE()
    out_read = wintypes.HANDLE()
    out_write = wintypes.HANDLE()

    if not k32.CreatePipe(ctypes.byref(in_read), ctypes.byref(in_write), None, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    if not k32.CreatePipe(ctypes.byref(out_read), ctypes.byref(out_write), None, 0):
        raise ctypes.WinError(ctypes.get_last_error())

    hpcon = ctypes.c_void_p()
    hr = k32.CreatePseudoConsole(COORD(160, 40), in_read, out_write, 0, ctypes.byref(hpcon))
    k32.CloseHandle(in_read)
    k32.CloseHandle(out_write)
    if hr != 0:
        k32.CloseHandle(in_write)
        k32.CloseHandle(out_read)
        raise OSError(f"CreatePseudoConsole failed with HRESULT 0x{hr & 0xFFFFFFFF:08X}")

    attr_size = ctypes.c_size_t(0)
    k32.InitializeProcThreadAttributeList(None, 1, 0, ctypes.byref(attr_size))
    attr_buf = (ctypes.c_byte * attr_size.value)()
    if not k32.InitializeProcThreadAttributeList(attr_buf, 1, 0, ctypes.byref(attr_size)):
        raise ctypes.WinError(ctypes.get_last_error())

    if not k32.UpdateProcThreadAttribute(
        attr_buf,
        0,
        PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE,
        hpcon,
        ctypes.sizeof(ctypes.c_void_p),
        None,
        None,
    ):
        raise ctypes.WinError(ctypes.get_last_error())

    si = STARTUPINFOEXW()
    si.StartupInfo.cb = ctypes.sizeof(STARTUPINFOEXW)
    si.lpAttributeList = ctypes.cast(attr_buf, ctypes.c_void_p)
    pi = PROCESS_INFORMATION()

    chunks: list[bytes] = []

    def _reader() -> None:
        buf = ctypes.create_string_buffer(8192)
        read_bytes = wintypes.DWORD(0)
        while k32.ReadFile(out_read, buf, 8192, ctypes.byref(read_bytes), None):
            if read_bytes.value == 0:
                break
            chunks.append(buf.raw[: read_bytes.value])

    reader_thread = threading.Thread(target=_reader, daemon=True)
    reader_thread.start()

    exit_code = 1
    try:
        cmd_buf = ctypes.create_unicode_buffer(cmd_line)
        ok = k32.CreateProcessW(
            None,
            cmd_buf,
            None,
            None,
            False,
            EXTENDED_STARTUPINFO_PRESENT,
            None,
            None,
            ctypes.byref(si),
            ctypes.byref(pi),
        )
        if not ok:
            raise ctypes.WinError(ctypes.get_last_error())

        k32.CloseHandle(pi.hThread)
        k32.WaitForSingleObject(pi.hProcess, timeout_ms)
        code = wintypes.DWORD(0)
        if k32.GetExitCodeProcess(pi.hProcess, ctypes.byref(code)):
            exit_code = int(code.value)
        k32.CloseHandle(pi.hProcess)
    finally:
        k32.ClosePseudoConsole(hpcon)
        k32.CloseHandle(in_write)
        reader_thread.join(timeout=5.0)
        k32.CloseHandle(out_read)
        k32.DeleteProcThreadAttributeList(attr_buf)

    raw_text = b"".join(chunks).decode("utf-8", errors="replace")
    clean_text = _clean_ansi(raw_text)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(clean_text, encoding="utf-8")
    if clean_text.strip():
        print(clean_text)
    return exit_code


def main() -> int:
    parser = argparse.ArgumentParser(description="Run fspackagetool.exe with ConPTY log capture.")
    parser.add_argument("fspackagetool", type=Path)
    parser.add_argument("project_xml", type=Path)
    parser.add_argument("--outputdir", type=Path, required=True)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--log", type=Path, default=None)
    args = parser.parse_args()

    cmd_parts = [
        str(args.fspackagetool),
        str(args.project_xml),
        "-outputdir",
        str(args.outputdir),
        "-nopause",
    ]
    if args.rebuild:
        cmd_parts.append("-rebuild")
    cmd_line = subprocess.list2cmdline(cmd_parts)
    return run_with_conpty(cmd_line, log_path=args.log)


if __name__ == "__main__":
    raise SystemExit(main())

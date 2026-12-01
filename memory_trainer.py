import ctypes
from ctypes import wintypes
import struct
from typing import List, Optional, Tuple

# Windows API constants
PROCESS_VM_READ = 0x0010
PROCESS_VM_WRITE = 0x0020
PROCESS_VM_OPERATION = 0x0008
PROCESS_QUERY_INFORMATION = 0x0400

MEM_COMMIT = 0x1000
PAGE_READWRITE = 0x04
PAGE_EXECUTE_READWRITE = 0x40
PAGE_WRITECOPY = 0x08
PAGE_EXECUTE_WRITECOPY = 0x80
PAGE_GUARD = 0x100
PAGE_NOACCESS = 0x01

TH32CS_SNAPPROCESS = 0x00000002

WRITABLE_PROTECTS = {
    PAGE_READWRITE,
    PAGE_EXECUTE_READWRITE,
    PAGE_WRITECOPY,
    PAGE_EXECUTE_WRITECOPY,
}


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", wintypes.LONG),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", wintypes.WCHAR * 260),
    ]


class MEMORY_BASIC_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("BaseAddress", ctypes.c_void_p),
        ("AllocationBase", ctypes.c_void_p),
        ("AllocationProtect", wintypes.DWORD),
        ("PartitionId", wintypes.WORD),
        ("RegionSize", ctypes.c_size_t),
        ("State", wintypes.DWORD),
        ("Protect", wintypes.DWORD),
        ("Type", wintypes.DWORD),
    ]


class SYSTEM_INFO(ctypes.Structure):
    _fields_ = [
        ("wProcessorArchitecture", wintypes.WORD),
        ("wReserved", wintypes.WORD),
        ("dwPageSize", wintypes.DWORD),
        ("lpMinimumApplicationAddress", ctypes.c_void_p),
        ("lpMaximumApplicationAddress", ctypes.c_void_p),
        ("dwActiveProcessorMask", ctypes.c_size_t),
        ("dwNumberOfProcessors", wintypes.DWORD),
        ("dwProcessorType", wintypes.DWORD),
        ("dwAllocationGranularity", wintypes.DWORD),
        ("wProcessorLevel", wintypes.WORD),
        ("wProcessorRevision", wintypes.WORD),
    ]


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE

kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32FirstW.restype = wintypes.BOOL

kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
kernel32.Process32NextW.restype = wintypes.BOOL

kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.OpenProcess.restype = wintypes.HANDLE

kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CloseHandle.restype = wintypes.BOOL

kernel32.GetSystemInfo.argtypes = [ctypes.POINTER(SYSTEM_INFO)]
kernel32.GetSystemInfo.restype = None

kernel32.VirtualQueryEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.POINTER(MEMORY_BASIC_INFORMATION),
    ctypes.c_size_t,
]
kernel32.VirtualQueryEx.restype = ctypes.c_size_t

kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.ReadProcessMemory.restype = wintypes.BOOL

kernel32.WriteProcessMemory.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
kernel32.WriteProcessMemory.restype = wintypes.BOOL


def find_process_pid(exe_name: str = "NTR_Lesson.exe") -> Optional[int]:
    """Find the PID of the target process by executable name (case-insensitive)."""
    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if snap == wintypes.HANDLE(-1).value:
        return None
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        if not kernel32.Process32FirstW(snap, ctypes.byref(entry)):
            return None
        target = exe_name.lower()
        while True:
            if entry.szExeFile.lower() == target:
                return int(entry.th32ProcessID)
            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)


class ProcessMemory:
    """Lightweight Windows process memory scanner & writer for 32-bit integers."""

    def __init__(self, pid: int):
        self.pid = pid
        access = (
            PROCESS_VM_READ
            | PROCESS_VM_WRITE
            | PROCESS_VM_OPERATION
            | PROCESS_QUERY_INFORMATION
        )
        self.handle = kernel32.OpenProcess(access, False, pid)
        if not self.handle:
            err = ctypes.get_last_error()
            raise OSError(f"无法打开进程 PID={pid} (错误码 {err})，请尝试以管理员身份运行。")

    def close(self) -> None:
        if self.handle:
            kernel32.CloseHandle(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def _get_readable_writable_regions(self) -> List[Tuple[int, int]]:
        sys_info = SYSTEM_INFO()
        kernel32.GetSystemInfo(ctypes.byref(sys_info))
        min_addr = sys_info.lpMinimumApplicationAddress or 0x10000
        max_addr = sys_info.lpMaximumApplicationAddress or 0x7FFFFFFF0000

        regions: List[Tuple[int, int]] = []
        addr = min_addr
        mbi = MEMORY_BASIC_INFORMATION()
        mbi_size = ctypes.sizeof(mbi)

        while addr < max_addr:
            res = kernel32.VirtualQueryEx(
                self.handle, ctypes.c_void_p(addr), ctypes.byref(mbi), mbi_size
            )
            if res == 0:
                break
            region_base = mbi.BaseAddress or 0
            region_size = mbi.RegionSize
            if region_size == 0:
                break

            protect = mbi.Protect & 0xFF
            is_guard = bool(mbi.Protect & (PAGE_GUARD | PAGE_NOACCESS))
            if (
                mbi.State == MEM_COMMIT
                and not is_guard
                and protect in WRITABLE_PROTECTS
                and region_size <= 128 * 1024 * 1024  # skip huge anomalous regions
            ):
                regions.append((region_base, region_size))

            next_addr = region_base + region_size
            if next_addr <= addr:
                break
            addr = next_addr

        return regions

    def read_bytes(self, address: int, size: int) -> Optional[bytes]:
        buf = (ctypes.c_char * size)()
        bytes_read = ctypes.c_size_t(0)
        ok = kernel32.ReadProcessMemory(
            self.handle,
            ctypes.c_void_p(address),
            buf,
            size,
            ctypes.byref(bytes_read),
        )
        if not ok or bytes_read.value == 0:
            return None
        return bytes(buf[: bytes_read.value])

    def read_int32(self, address: int) -> Optional[int]:
        data = self.read_bytes(address, 4)
        if data is None or len(data) < 4:
            return None
        return struct.unpack("<i", data)[0]

    def write_int32(self, address: int, value: int) -> bool:
        raw = struct.pack("<i", value)
        buf = ctypes.create_string_buffer(raw, 4)
        bytes_written = ctypes.c_size_t(0)
        ok = kernel32.WriteProcessMemory(
            self.handle,
            ctypes.c_void_p(address),
            buf,
            4,
            ctypes.byref(bytes_written),
        )
        return bool(ok and bytes_written.value == 4)

    def scan_first_int32(self, value: int) -> List[int]:
        """Scan all writable committed regions for 4-byte aligned int32 == value."""
        target = struct.pack("<i", value)
        matches: List[int] = []
        chunk_size = 4 * 1024 * 1024  # 4 MB chunks

        for base, size in self._get_readable_writable_regions():
            offset = 0
            while offset < size:
                to_read = min(chunk_size, size - offset)
                data = self.read_bytes(base + offset, to_read)
                if data:
                    idx = 0
                    while True:
                        pos = data.find(target, idx)
                        if pos == -1:
                            break
                        if pos % 4 == 0:
                            matches.append(base + offset + pos)
                        idx = pos + 4
                offset += to_read

        return matches

    def scan_next_int32(self, addresses: List[int], value: int) -> List[int]:
        """Filter existing candidate addresses where current int32 == value."""
        results: List[int] = []
        for addr in addresses:
            cur = self.read_int32(addr)
            if cur == value:
                results.append(addr)
        return results

import ctypes
from ctypes import wintypes
from pathlib import Path
import struct
from typing import Dict, Optional, Tuple

from memory_trainer import (
    PROCESS_QUERY_INFORMATION,
    PROCESS_VM_OPERATION,
    PROCESS_VM_READ,
    PROCESS_VM_WRITE,
    kernel32,
)

TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
PROCESS_CREATE_THREAD = 0x0002
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_EXECUTE_READWRITE = 0x40
WAIT_OBJECT_0 = 0x00000000
WAIT_TIMEOUT_MS = 10000


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.POINTER(ctypes.c_byte)),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", wintypes.WCHAR * 256),
        ("szExePath", wintypes.WCHAR * 260),
    ]


kernel32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32FirstW.restype = wintypes.BOOL

kernel32.Module32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
kernel32.Module32NextW.restype = wintypes.BOOL

kernel32.VirtualAllocEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    wintypes.DWORD,
    wintypes.DWORD,
]
kernel32.VirtualAllocEx.restype = ctypes.c_void_p

kernel32.VirtualFreeEx.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    wintypes.DWORD,
]
kernel32.VirtualFreeEx.restype = wintypes.BOOL

kernel32.CreateRemoteThread.argtypes = [
    wintypes.HANDLE,
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_void_p,
    ctypes.c_void_p,
    wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.CreateRemoteThread.restype = wintypes.HANDLE

kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.WaitForSingleObject.restype = wintypes.DWORD

kernel32.GetExitCodeThread.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
kernel32.GetExitCodeThread.restype = wintypes.BOOL


def find_module_info(pid: int, module_name: str) -> Optional[Tuple[int, str]]:
    """Return (base_address, exe_path) for module_name in pid."""
    snap = kernel32.CreateToolhelp32Snapshot(
        TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid
    )
    if snap == wintypes.HANDLE(-1).value:
        return None
    try:
        me = MODULEENTRY32W()
        me.dwSize = ctypes.sizeof(MODULEENTRY32W)
        if not kernel32.Module32FirstW(snap, ctypes.byref(me)):
            return None
        target = module_name.lower()
        while True:
            if me.szModule.lower() == target:
                base = ctypes.cast(me.modBaseAddr, ctypes.c_void_p).value
                return int(base), str(me.szExePath)
            if not kernel32.Module32NextW(snap, ctypes.byref(me)):
                break
        return None
    finally:
        kernel32.CloseHandle(snap)


def _rva_to_offset(pe_data: bytes, rva: int) -> int:
    e_lfanew = struct.unpack_from("<I", pe_data, 0x3C)[0]
    num_sections = struct.unpack_from("<H", pe_data, e_lfanew + 6)[0]
    opt_hdr_size = struct.unpack_from("<H", pe_data, e_lfanew + 20)[0]
    sec_offset = e_lfanew + 24 + opt_hdr_size
    for i in range(num_sections):
        off = sec_offset + i * 40
        virt_size, virt_addr, raw_size, raw_ptr = struct.unpack_from(
            "<IIII", pe_data, off + 8
        )
        span = max(virt_size, raw_size)
        if virt_addr <= rva < virt_addr + span:
            return raw_ptr + (rva - virt_addr)
    raise ValueError(f"RVA 0x{rva:X} not found in PE sections")


def parse_pe_exports(dll_path: str, wanted: Tuple[str, ...]) -> Dict[str, int]:
    """Parse 64-bit PE export table on disk and return {name: rva}."""
    with open(dll_path, "rb") as f:
        data = f.read()

    e_lfanew = struct.unpack_from("<I", data, 0x3C)[0]
    magic = struct.unpack_from("<H", data, e_lfanew + 24)[0]
    if magic != 0x20B:  # PE32+ (64-bit)
        raise RuntimeError("目标 Mono DLL 不是 64 位 PE32+ 格式")

    export_rva = struct.unpack_from("<I", data, e_lfanew + 24 + 112)[0]
    export_off = _rva_to_offset(data, export_rva)

    num_names, addr_funcs_rva, addr_names_rva, addr_ords_rva = struct.unpack_from(
        "<IIII", data, export_off + 24
    )
    funcs_off = _rva_to_offset(data, addr_funcs_rva)
    names_off = _rva_to_offset(data, addr_names_rva)
    ords_off = _rva_to_offset(data, addr_ords_rva)

    wanted_set = set(wanted)
    result: Dict[str, int] = {}

    for i in range(num_names):
        name_rva = struct.unpack_from("<I", data, names_off + i * 4)[0]
        name_off = _rva_to_offset(data, name_rva)
        end = data.find(b"\x00", name_off)
        name = data[name_off:end].decode("ascii", errors="ignore")
        if name in wanted_set:
            ordinal = struct.unpack_from("<H", data, ords_off + i * 2)[0]
            func_rva = struct.unpack_from("<I", data, funcs_off + ordinal * 4)[0]
            result[name] = func_rva
            if len(result) == len(wanted_set):
                break

    missing = wanted_set - set(result.keys())
    if missing:
        raise RuntimeError(f"Mono DLL 缺少导出函数: {', '.join(sorted(missing))}")
    return result


def _mov_rax_imm64(addr: int) -> bytes:
    return b"\x48\xB8" + struct.pack("<Q", addr)


def _mov_rcx_imm64(addr: int) -> bytes:
    return b"\x48\xB9" + struct.pack("<Q", addr)


def _mov_rdx_imm64(addr: int) -> bytes:
    return b"\x48\xBA" + struct.pack("<Q", addr)


def _mov_r8_imm64(addr: int) -> bytes:
    return b"\x49\xB8" + struct.pack("<Q", addr)


def _mov_r9_imm64(addr: int) -> bytes:
    return b"\x49\xB9" + struct.pack("<Q", addr)


def _build_x64_invoke_stub(
    fn: Dict[str, int], p_dll: int, p_ns: int, p_cls: int, p_mtd: int
) -> bytes:
    """Build x64 machine code stub to attach Mono thread and invoke target method."""
    code = bytearray()
    # Prologue: push rbx, r12, r13, r14, r15 (5 pushes => rsp aligned to 16)
    code += b"\x53\x41\x54\x41\x55\x41\x56\x41\x57"
    code += b"\x48\x83\xEC\x20"  # sub rsp, 0x20 (shadow space)

    # 1. r12 = mono_get_root_domain()
    code += _mov_rax_imm64(fn["mono_get_root_domain"])
    code += b"\xFF\xD0"  # call rax
    code += b"\x49\x89\xC4"  # mov r12, rax
    code += b"\x4D\x85\xE4"  # test r12, r12
    fail_jumps = []
    code += b"\x0F\x84\x00\x00\x00\x00"  # jz fail
    fail_jumps.append(len(code) - 4)

    # 2. mono_thread_attach(r12)
    code += b"\x4C\x89\xE1"  # mov rcx, r12
    code += _mov_rax_imm64(fn["mono_thread_attach"])
    code += b"\xFF\xD0"  # call rax

    # 3. r13 = mono_domain_assembly_open(r12, p_dll)
    code += b"\x4C\x89\xE1"  # mov rcx, r12
    code += _mov_rdx_imm64(p_dll)
    code += _mov_rax_imm64(fn["mono_domain_assembly_open"])
    code += b"\xFF\xD0"
    code += b"\x49\x89\xC5"  # mov r13, rax
    code += b"\x4D\x85\xED"  # test r13, r13
    code += b"\x0F\x84\x00\x00\x00\x00"
    fail_jumps.append(len(code) - 4)

    # 4. r14 = mono_assembly_get_image(r13)
    code += b"\x4C\x89\xE9"  # mov rcx, r13
    code += _mov_rax_imm64(fn["mono_assembly_get_image"])
    code += b"\xFF\xD0"
    code += b"\x49\x89\xC6"  # mov r14, rax
    code += b"\x4D\x85\xF6"  # test r14, r14
    code += b"\x0F\x84\x00\x00\x00\x00"
    fail_jumps.append(len(code) - 4)

    # 5. r15 = mono_class_from_name(r14, p_ns, p_cls)
    code += b"\x4C\x89\xF1"  # mov rcx, r14
    code += _mov_rdx_imm64(p_ns)
    code += _mov_r8_imm64(p_cls)
    code += _mov_rax_imm64(fn["mono_class_from_name"])
    code += b"\xFF\xD0"
    code += b"\x49\x89\xC7"  # mov r15, rax
    code += b"\x4D\x85\xFF"  # test r15, r15
    code += b"\x0F\x84\x00\x00\x00\x00"
    fail_jumps.append(len(code) - 4)

    # 6. rax = mono_class_get_method_from_name(r15, p_mtd, 0)
    code += b"\x4C\x89\xF9"  # mov rcx, r15
    code += _mov_rdx_imm64(p_mtd)
    code += b"\x45\x31\xC0"  # xor r8d, r8d
    code += _mov_rax_imm64(fn["mono_class_get_method_from_name"])
    code += b"\xFF\xD0"
    code += b"\x48\x85\xC0"  # test rax, rax
    code += b"\x0F\x84\x00\x00\x00\x00"
    fail_jumps.append(len(code) - 4)

    # 7. mono_runtime_invoke(rax, 0, 0, 0)
    code += b"\x48\x89\xC1"  # mov rcx, rax
    code += b"\x31\xD2"  # xor edx, edx
    code += b"\x45\x31\xC0"  # xor r8d, r8d
    code += b"\x45\x31\xC9"  # xor r9d, r9d
    code += _mov_rax_imm64(fn["mono_runtime_invoke"])
    code += b"\xFF\xD0"

    # return 1
    code += b"\xB8\x01\x00\x00\x00"  # mov eax, 1
    code += b"\xEB\x00"  # jmp epilogue (patched below)
    jmp_epilogue_pos = len(code) - 1

    # fail:
    fail_off = len(code)
    code += b"\x31\xC0"  # xor eax, eax

    # epilogue:
    epilogue_off = len(code)
    code[jmp_epilogue_pos] = epilogue_off - (jmp_epilogue_pos + 1)
    code += b"\x48\x83\xC4\x20"  # add rsp, 0x20
    code += b"\x41\x5F\x41\x5E\x41\x5D\x41\x5C\x5B"  # pop r15..r12, rbx
    code += b"\xC3"  # ret

    for jpos in fail_jumps:
        rel = fail_off - (jpos + 4)
        struct.pack_into("<i", code, jpos, rel)

    return bytes(code)


def invoke_managed_method(
    pid: int,
    dll_path: Path,
    namespace: str,
    class_name: str,
    method_name: str,
) -> int:
    """
    Inject dll_path into the running Unity Mono process (in memory only)
    and invoke static parameterless method `namespace.class_name.method_name()`.
    Returns 1 on success.
    """
    mod_info = find_module_info(pid, "mono-2.0-bdwgc.dll")
    if not mod_info:
        raise RuntimeError("未在游戏进程中找到 mono-2.0-bdwgc.dll")

    mono_base, mono_path = mod_info
    exports = parse_pe_exports(
        mono_path,
        (
            "mono_get_root_domain",
            "mono_thread_attach",
            "mono_domain_assembly_open",
            "mono_assembly_get_image",
            "mono_class_from_name",
            "mono_class_get_method_from_name",
            "mono_runtime_invoke",
        ),
    )

    fn = {k: mono_base + v for k, v in exports.items()}

    access = (
        PROCESS_CREATE_THREAD
        | PROCESS_QUERY_INFORMATION
        | PROCESS_VM_OPERATION
        | PROCESS_VM_WRITE
        | PROCESS_VM_READ
    )
    h_proc = kernel32.OpenProcess(access, False, pid)
    if not h_proc:
        err = ctypes.get_last_error()
        raise OSError(f"无法打开进程 PID={pid} (错误码 {err})，请以管理员身份运行。")

    remote_mem = None
    safe_to_free = True
    try:
        s_dll = str(dll_path.resolve()).encode("utf-8") + b"\x00"
        s_ns = namespace.encode("utf-8") + b"\x00"
        s_cls = class_name.encode("utf-8") + b"\x00"
        s_mtd = method_name.encode("utf-8") + b"\x00"

        str_blob = s_dll + s_ns + s_cls + s_mtd
        code_offset = max(512, ((len(str_blob) + 63) // 64) * 64)
        alloc_size = code_offset + 1024

        remote_mem = kernel32.VirtualAllocEx(
            h_proc, None, alloc_size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE
        )
        if not remote_mem:
            raise OSError("VirtualAllocEx 分配远程内存失败")

        p_dll = remote_mem
        p_ns = p_dll + len(s_dll)
        p_cls = p_ns + len(s_ns)
        p_mtd = p_cls + len(s_cls)
        p_code = remote_mem + code_offset

        code = _build_x64_invoke_stub(fn, p_dll, p_ns, p_cls, p_mtd)

        written = ctypes.c_size_t(0)
        buf_str = ctypes.create_string_buffer(str_blob, len(str_blob))
        if not kernel32.WriteProcessMemory(
            h_proc, ctypes.c_void_p(p_dll), buf_str, len(str_blob), ctypes.byref(written)
        ):
            raise OSError("写入字符串参数到游戏进程失败")

        buf_code = ctypes.create_string_buffer(code, len(code))
        if not kernel32.WriteProcessMemory(
            h_proc, ctypes.c_void_p(p_code), buf_code, len(code), ctypes.byref(written)
        ):
            raise OSError("写入注入代码到游戏进程失败")

        tid = wintypes.DWORD(0)
        h_thread = kernel32.CreateRemoteThread(
            h_proc, None, 0, ctypes.c_void_p(p_code), None, 0, ctypes.byref(tid)
        )
        if not h_thread:
            raise OSError("CreateRemoteThread 启动远程线程失败")

        try:
            wait_res = kernel32.WaitForSingleObject(h_thread, WAIT_TIMEOUT_MS)
            if wait_res != WAIT_OBJECT_0:
                safe_to_free = False
                raise TimeoutError("等待游戏进程执行注入线程超时")
            exit_code = wintypes.DWORD(0)
            kernel32.GetExitCodeThread(h_thread, ctypes.byref(exit_code))
            return int(exit_code.value)
        finally:
            kernel32.CloseHandle(h_thread)
    finally:
        if remote_mem and safe_to_free:
            kernel32.VirtualFreeEx(h_proc, ctypes.c_void_p(remote_mem), 0, MEM_RELEASE)
        kernel32.CloseHandle(h_proc)

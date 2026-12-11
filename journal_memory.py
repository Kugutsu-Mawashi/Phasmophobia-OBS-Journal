"""Read-only Windows attachment and object validation for the journal UI."""
import ctypes as C
from ctypes import wintypes as W
import hashlib
import os
from pathlib import Path
import struct

class ReadError(Exception):
    pass

class UnsupportedBuild(ReadError):
    pass

class JournalMemory:

    def __init__(self, memory, base, profile):
        self.memory, self.base, self.profile = (memory, base, profile)

    def read(self, address, size):
        if address < 65536 or address + size >= 140737488355327:
            raise ReadError('Object is not available yet.')
        return self.memory.read(address, size)

    def ptr(self, address):
        return struct.unpack('<Q', self.read(address, 8))[0]

    def integer(self, address):
        return struct.unpack('<i', self.read(address, 4))[0]

    def cstring(self, address):
        data = bytearray()
        for i in range(128):
            value = self.read(address + i, 1)
            if value == b'\x00':
                return data.decode('utf-8', errors='replace')
            data.extend(value)
        raise ReadError('Invalid class name.')

    def check_class(self, obj, expected, native=True, derived=False):
        klass = self.ptr(obj)
        name = self.cstring(self.ptr(klass + self.profile['class_name']))
        actual = name
        seen = set()
        for _ in range(24):
            if name == expected:
                break
            if not derived or klass in seen:
                raise ReadError(f'Expected {expected}, found {actual}.')
            seen.add(klass)
            klass = self.ptr(klass + self.profile['class_parent'])
            if not klass:
                raise ReadError(f'{actual} does not inherit {expected}.')
            name = self.cstring(self.ptr(klass + self.profile['class_name']))
        else:
            raise ReadError('Class hierarchy could not be validated.')
        if native and self.ptr(obj + 16) == 0:
            raise ReadError('Object has been destroyed; waiting for a contract.')
        return obj

    def singleton(self, name):
        slot = self.base + self.profile['slots'][name]
        klass = self.ptr(slot)
        if not klass:
            raise ReadError(f'{name} singleton pointer is null at RVA 0x{self.profile["slots"][name]:X}.')
        if self.cstring(self.ptr(klass + self.profile['class_name'])) != name:
            raise ReadError('Waiting for game objects to initialise.')
        statics = self.ptr(klass + self.profile['static_fields'])
        return self.check_class(self.ptr(statics), name)

if os.name == 'nt':
    k32 = C.WinDLL('kernel32', use_last_error=True)

    class PROCESSENTRY32W(C.Structure):
        _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('th32ProcessID', W.DWORD), ('th32DefaultHeapID', C.c_size_t), ('th32ModuleID', W.DWORD), ('cntThreads', W.DWORD), ('th32ParentProcessID', W.DWORD), ('pcPriClassBase', W.LONG), ('dwFlags', W.DWORD), ('szExeFile', W.WCHAR * 260)]

    class MODULEENTRY32W(C.Structure):
        _fields_ = [('dwSize', W.DWORD), ('th32ModuleID', W.DWORD), ('th32ProcessID', W.DWORD), ('GlblcntUsage', W.DWORD), ('ProccntUsage', W.DWORD), ('modBaseAddr', C.c_void_p), ('modBaseSize', W.DWORD), ('hModule', W.HMODULE), ('szModule', W.WCHAR * 256), ('szExePath', W.WCHAR * 260)]
    k32.CreateToolhelp32Snapshot.argtypes = [W.DWORD, W.DWORD]
    k32.CreateToolhelp32Snapshot.restype = W.HANDLE
    k32.CloseHandle.argtypes = [W.HANDLE]
    k32.CloseHandle.restype = W.BOOL
    for name, entry in [('Process32FirstW', PROCESSENTRY32W), ('Process32NextW', PROCESSENTRY32W), ('Module32FirstW', MODULEENTRY32W), ('Module32NextW', MODULEENTRY32W)]:
        fn = getattr(k32, name)
        fn.argtypes = [W.HANDLE, C.POINTER(entry)]
        fn.restype = W.BOOL
    k32.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
    k32.OpenProcess.restype = W.HANDLE
    k32.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
    k32.ReadProcessMemory.restype = W.BOOL
    k32.GetExitCodeProcess.argtypes = [W.HANDLE, C.POINTER(W.DWORD)]
    k32.GetExitCodeProcess.restype = W.BOOL

    def entries(flags, pid, cls, first, following):
        snap = k32.CreateToolhelp32Snapshot(flags, pid)
        if snap == C.c_void_p(-1).value:
            raise ReadError('Windows could not inspect the game process.')
        try:
            entry = cls()
            entry.dwSize = C.sizeof(cls)
            ok = getattr(k32, first)(snap, C.byref(entry))
            while ok:
                yield entry
                ok = getattr(k32, following)(snap, C.byref(entry))
        finally:
            k32.CloseHandle(snap)

    class WindowsMemory:

        def __init__(self, pid):
            self.handle = k32.OpenProcess(16 | 4096, False, pid)
            if not self.handle:
                raise ReadError('Windows denied read access. No protection bypass is attempted.')

        def read(self, address, size):
            buffer = C.create_string_buffer(size)
            actual = C.c_size_t()
            ok = k32.ReadProcessMemory(self.handle, C.c_void_p(address), buffer, size, C.byref(actual))
            if not ok or actual.value != size:
                error = C.get_last_error()
                raise ReadError(f'ReadProcessMemory failed at 0x{address:X} ({actual.value}/{size} bytes; Windows error {error}).')
            return buffer.raw

        def alive(self):
            code = W.DWORD()
            return bool(k32.GetExitCodeProcess(self.handle, C.byref(code)) and code.value == 259)

        def close(self):
            if self.handle:
                k32.CloseHandle(self.handle)
                self.handle = None

    def attach(profile):
        ids = [int(e.th32ProcessID) for e in entries(2, 0, PROCESSENTRY32W, 'Process32FirstW', 'Process32NextW') if e.szExeFile.lower() == 'phasmophobia.exe']
        if not ids:
            raise ReadError('Waiting for Phasmophobia.exe. Start the game and load a contract.')
        if len(ids) > 1:
            raise ReadError('Multiple game processes found. Close the extra instance.')
        modules = entries(8 | 16, ids[0], MODULEENTRY32W, 'Module32FirstW', 'Module32NextW')
        for entry in modules:
            if entry.szModule.lower() == 'gameassembly.dll':
                base = int(entry.modBaseAddr)
                path = Path(entry.szExePath)
                break
        else:
            raise ReadError('Waiting for GameAssembly.dll to load.')
        with path.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != profile['gameassembly_sha256']:
            raise UnsupportedBuild('Unsupported game build. The installed DLL differs from your supplied file.')
        metadata = path.parent / 'Phasmophobia_Data' / 'il2cpp_data' / 'Metadata' / 'global-metadata.dat'
        if not metadata.is_file():
            raise UnsupportedBuild('Could not locate global-metadata.dat beside the game. Build verification stopped.')
        with metadata.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        if digest != profile['metadata_sha256']:
            raise UnsupportedBuild('Unsupported metadata build. Please supply the updated pair of files.')
        return (WindowsMemory(ids[0]), base)

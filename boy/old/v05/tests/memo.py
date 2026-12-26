"""How much memory this Blender uses now and at its highest, for the test scripts."""
import ctypes
from ctypes import wintypes


class Memory(ctypes.Structure):
    _fields_ = [('cb', wintypes.DWORD), ('faults', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ('peak', 'now', 'a', 'b', 'c', 'd', 'e', 'f', 'private')]


def memory(what):
    m, k = Memory(), ctypes.windll.kernel32
    m.cb = ctypes.sizeof(m)
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    k.K32GetProcessMemoryInfo(k.GetCurrentProcess(), ctypes.byref(m), m.cb)
    print(f'MEMORY {what}: now {m.now / 2**30:.2f} GB, highest so far {m.peak / 2**30:.2f} GB')

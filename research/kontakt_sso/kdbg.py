"""kdbg.py -- lldb helper: find out which Kontakt code path sets
BEngine+0x12a28 ("delay chunk load" flag) while a state is recalled headless.

Use inside lldb:  command script import kdbg.py ; breakpoint set -n BEngine::LoadPatchMem ;
                  breakpoint command add -F kdbg.bp_cb 1 ; run
"""
import lldb

_done = set()


def bp_cb(frame, bp_loc, internal_dict):
    thread = frame.GetThread()
    target = thread.GetProcess().GetTarget()
    rdi = frame.FindRegister("rdi").GetValueAsUnsigned()
    addr = rdi + 0x12A28
    if addr in _done:
        return False
    _done.add(addr)
    err = lldb.SBError()
    wp = target.WatchAddress(addr, 1, False, True, err)
    print(f"[kdbg] LoadPatchMem this={rdi:#x}; watch {addr:#x}: {err.Success()} {err}")
    target.GetDebugger().HandleCommand(f"watchpoint command add -F kdbg.wp_cb {wp.GetID()}")
    return False  # do not stop


def read_std_string(process, addr):
    err = lldb.SBError()
    raw = process.ReadMemory(addr, 24, err)
    if not err.Success():
        return f"<unreadable {err}>"
    if raw[0] & 1 == 0:  # libc++ short string
        n = raw[0] >> 1
        return raw[1:1 + n].decode("utf-8", "replace")
    size = int.from_bytes(raw[8:16], "little")
    ptr = int.from_bytes(raw[16:24], "little")
    data = process.ReadMemory(ptr, min(size, 4000), err)
    return data.decode("utf-8", "replace")


def wp_cb(frame, wp, internal_dict):
    thread = frame.GetThread()
    process = thread.GetProcess()
    target = process.GetTarget()
    r15 = frame.FindRegister("r15").GetValueAsUnsigned() & 0xFFFFFFFF
    print(f"[kdbg] r15d (load status) = {r15}")
    for sc in target.FindSymbols("BEngine::s_strChunkLoadError"):
        a = sc.GetSymbol().GetStartAddress().GetLoadAddress(target)
        print(f"[kdbg] s_strChunkLoadError = {read_std_string(process, a)!r}")
    print("[kdbg] flag written; backtrace:")
    for i in range(min(16, thread.GetNumFrames())):
        f = thread.GetFrameAtIndex(i)
        print(f"   #{i} {f.GetFunctionName()} +{f.GetPC() - f.GetSymbol().GetStartAddress().GetLoadAddress(thread.GetProcess().GetTarget())}")
    return False

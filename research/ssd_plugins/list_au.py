#!/usr/bin/env python3
"""List registered Audio Units (type aumu by default) without instantiating
them (auval -a / -s open every component, and some third-party AUs hang on
licence dialogs or crash).  usage: list_au.py [TYPE]"""
import ctypes
import ctypes.util
import struct
import sys

at = ctypes.CDLL(ctypes.util.find_library("AudioToolbox"))
cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))


class ACD(ctypes.Structure):
    _fields_ = [("componentType", ctypes.c_uint32), ("componentSubType", ctypes.c_uint32),
                ("componentManufacturer", ctypes.c_uint32), ("componentFlags", ctypes.c_uint32),
                ("componentFlagsMask", ctypes.c_uint32)]


def fcc(s):
    return struct.unpack(">I", s.encode("mac_roman"))[0]


def tostr(v):
    return struct.pack(">I", v).decode("mac_roman")


at.AudioComponentFindNext.restype = ctypes.c_void_p
at.AudioComponentFindNext.argtypes = [ctypes.c_void_p, ctypes.POINTER(ACD)]
at.AudioComponentCopyName.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
at.AudioComponentGetDescription.argtypes = [ctypes.c_void_p, ctypes.POINTER(ACD)]
cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]

typ = sys.argv[1] if len(sys.argv) > 1 else "aumu"
desc = ACD(fcc(typ), 0, 0, 0, 0)
comp = None
while True:
    comp = at.AudioComponentFindNext(comp, ctypes.byref(desc))
    if not comp:
        break
    d = ACD()
    at.AudioComponentGetDescription(comp, ctypes.byref(d))
    name = ctypes.c_void_p()
    at.AudioComponentCopyName(comp, ctypes.byref(name))
    buf = ctypes.create_string_buffer(512)
    if name.value:
        cf.CFStringGetCString(name, buf, 512, 0x08000100)
    print(tostr(d.componentType), tostr(d.componentSubType), tostr(d.componentManufacturer),
          "-", buf.value.decode("utf-8", "replace"))

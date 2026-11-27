"""kexit.py -- skip Kontakt's C++ static destructors at interpreter exit.

Kontakt 8 crashes at normal process exit (SIGSEGV in exit() -> __cxa_finalize ->
ni::qt::Module::~Module -> QApplication::~QApplication -> qAccessibleCleanup),
after all outputs are written, and macOS then shows "Python quit unexpectedly".
install() registers an atexit handler (it runs after the script and the other
atexit handlers, but before the C++ destructors) that flushes stdout/stderr and
calls os._exit: code 1 if an uncaught exception occurred, else 0.

Usage (first lines of every script that loads Kontakt):
    import kexit
    kexit.install()
"""
import atexit
import os
import sys

_failed = False


def _hook(exc_type, exc, tb):
    global _failed
    _failed = True
    sys.__excepthook__(exc_type, exc, tb)


def _bye():
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    finally:
        os._exit(1 if _failed else 0)


def install():
    sys.excepthook = _hook
    atexit.register(_bye)

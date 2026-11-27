#!/usr/bin/env python3
"""Run probe_plugin.py for one plug-in in a child process with a watchdog.

usage: run_probe.py TAG PLUGIN_PATH [probe args ...]
Writes probes/TAG.json (+ .log, renders/TAG.wav).  While the child runs, its
main-thread stack is sampled every few seconds; if it is sitting in a modal
dialog (Maize "locate sample" folder chooser, alerts) or exceeds the time
limit, the stack is saved to probes/TAG.hang.txt and the child is killed, so
dialogs never stay on screen for more than a few seconds.
"""
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "..", "..", "_env.nosync", "venv", "bin", "python")
LIMIT = float(os.environ.get("PROBE_LIMIT", "240"))
DIALOG_MARKERS = ("runModal", "LocateSample", "browseForDirectory", "NSAlert", "showDialog")


def main():
    tag, plugin, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(os.path.join(HERE, "probes"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "renders"), exist_ok=True)
    js = os.path.join(HERE, "probes", tag + ".json")
    log = open(os.path.join(HERE, "probes", tag + ".log"), "w")
    if os.path.exists(js):
        os.remove(js)
    cmd = [PY, "-I", os.path.join(HERE, "probe_plugin.py"), plugin,
           os.path.join(HERE, "renders", tag + ".wav"), "--json", js] + extra
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    status, reason = None, None
    while True:
        try:
            p.wait(timeout=2)
            break
        except subprocess.TimeoutExpired:
            pass
        el = time.time() - t0
        stack = subprocess.run(["sample", str(p.pid), "1", "-mayDie"], capture_output=True,
                               text=True).stdout
        hit = [m for m in DIALOG_MARKERS if m in stack]
        if hit or el > LIMIT:
            reason = ("modal dialog: " + ",".join(hit)) if hit else f"timeout {LIMIT}s"
            with open(os.path.join(HERE, "probes", tag + ".hang.txt"), "w") as f:
                f.write(stack)
            p.kill()
            p.wait()
            status = "hung"
            break
    el = round(time.time() - t0, 1)
    if status is None:
        status = "ok" if p.returncode == 0 else f"exit {p.returncode}"
    res = {}
    if os.path.exists(js):
        res = json.load(open(js))
    res.update(tag=tag, status=status, reason=reason, wall_s=el, returncode=p.returncode)
    json.dump(res, open(js, "w"), indent=1, ensure_ascii=False)
    pn = res.get("per_note", [])
    pitched = sum(1 for r in pn if r.get("cents_off") is not None and abs(r["cents_off"]) < 60)
    print(f"{tag:28s} {status:6s} {reason or '':28s} wall={el:6.1f}s "
          f"peak={res.get('peak_dbfs')} rms={res.get('rms_dbfs')} silent={res.get('silent')} "
          f"pitched={pitched}/{len(pn)}")


if __name__ == "__main__":
    main()

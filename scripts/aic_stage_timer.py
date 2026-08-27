"""Run one rehearsal stage, and record how long it took and how much RAM it took.

The per-stage timing table is the deliverable of the 18/8 baseline rehearsal
(``docs/Reports/Round1/18-8-32GB.md`` V3), and the 20/8 candidate rehearsal has to be
compared against it stage by stage. Two things make that hard to do by hand on
this machine:

* wall-clock measured around a shell pipeline includes the shell, and on a box
  already carrying ~1 s/query of background noise (B5) that is not a rounding
  error;
* ``peak <= 20 GB`` is a GO/NO-GO gate, and ``Get-Process`` after the run is too
  late -- the process is gone.

The memory number has one trap worth naming, because it silently produced a
wrong answer first time round. ``.venv/Scripts/python.exe`` is the venv
**launcher**: it starts the base interpreter as a *child* and waits. Measuring
the process we spawned therefore reports ~4,7 MB for a stage that really used
500 MB, and the reading looks perfectly healthy. So this wrapper puts the stage
in a **Job object** -- children join the job automatically -- and reads
``PeakJobMemoryUsed`` for the whole tree, alongside a poll of the tree's working
set.

    py scripts/aic_stage_timer.py --stage arm1 --out-json runs/a1/stages.jsonl \
        -- .venv/Scripts/python.exe scripts/aic_search.py --queries-file q.jsonl

Everything after ``--`` is the command, passed through untouched. The child's
stdout/stderr are teed to ``<out-json>.<stage>.log``, so a stage that fails
leaves its evidence next to its own timing line. Exit code is passed through.
"""

from __future__ import annotations

import argparse
import ctypes
import json
import subprocess
import sys
import threading
import time
from ctypes import wintypes
from datetime import UTC, datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

PROCESS_QUERY_INFORMATION = 0x0400
PROCESS_VM_READ = 0x0010
PROCESS_SET_QUOTA = 0x0100
PROCESS_TERMINATE = 0x0001
TH32CS_SNAPPROCESS = 0x00000002
JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9

_WINDOWS = hasattr(ctypes, "windll")


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class _IoCounters(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_ulonglong)
        for name in (
            "ReadOperationCount",
            "WriteOperationCount",
            "OtherOperationCount",
            "ReadTransferCount",
            "WriteTransferCount",
            "OtherTransferCount",
        )
    ]


class _JobBasicLimitInformation(ctypes.Structure):
    _fields_ = [
        ("PerProcessUserTimeLimit", ctypes.c_longlong),
        ("PerJobUserTimeLimit", ctypes.c_longlong),
        ("LimitFlags", wintypes.DWORD),
        ("MinimumWorkingSetSize", ctypes.c_size_t),
        ("MaximumWorkingSetSize", ctypes.c_size_t),
        ("ActiveProcessLimit", wintypes.DWORD),
        ("Affinity", ctypes.POINTER(ctypes.c_ulong)),
        ("PriorityClass", wintypes.DWORD),
        ("SchedulingClass", wintypes.DWORD),
    ]


class _JobExtendedLimitInformation(ctypes.Structure):
    _fields_ = [
        ("BasicLimitInformation", _JobBasicLimitInformation),
        ("IoInfo", _IoCounters),
        ("ProcessMemoryLimit", ctypes.c_size_t),
        ("JobMemoryLimit", ctypes.c_size_t),
        ("PeakProcessMemoryUsed", ctypes.c_size_t),
        ("PeakJobMemoryUsed", ctypes.c_size_t),
    ]


class _ProcessEntry32(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("cntUsage", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("th32DefaultHeapID", ctypes.POINTER(ctypes.c_ulong)),
        ("th32ModuleID", wintypes.DWORD),
        ("cntThreads", wintypes.DWORD),
        ("th32ParentProcessID", wintypes.DWORD),
        ("pcPriClassBase", ctypes.c_long),
        ("dwFlags", wintypes.DWORD),
        ("szExeFile", ctypes.c_char * 260),
    ]


def _kernel32():
    k = ctypes.windll.kernel32
    k.OpenProcess.restype = wintypes.HANDLE
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    return k


def _process_parents() -> dict[int, int]:
    """``{pid: parent_pid}`` for every process alive right now."""
    k = _kernel32()
    snapshot = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snapshot:
        return {}
    entry = _ProcessEntry32()
    entry.dwSize = ctypes.sizeof(entry)
    parents: dict[int, int] = {}
    try:
        if not k.Process32First(snapshot, ctypes.byref(entry)):
            return {}
        while True:
            parents[int(entry.th32ProcessID)] = int(entry.th32ParentProcessID)
            if not k.Process32Next(snapshot, ctypes.byref(entry)):
                break
    finally:
        k.CloseHandle(snapshot)
    return parents


def _working_set(pid: int) -> int:
    k = _kernel32()
    handle = k.OpenProcess(PROCESS_QUERY_INFORMATION | PROCESS_VM_READ, False, pid)
    if not handle:
        return 0
    try:
        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
        return int(counters.WorkingSetSize) if ok else 0
    finally:
        k.CloseHandle(handle)


def _tree_working_set(root_pid: int) -> int:
    """Working set of ``root_pid`` and every descendant, summed.

    The venv launcher is the reason this walks descendants instead of reading
    one process: the interpreter that actually holds the corpus is a *child* of
    the exe we started.
    """
    parents = _process_parents()
    tree = {root_pid}
    for _ in range(4):  # launcher -> interpreter -> worker is the deepest we spawn
        grew = tree | {pid for pid, parent in parents.items() if parent in tree}
        if grew == tree:
            break
        tree = grew
    return sum(_working_set(pid) for pid in tree)


class _PeakSampler(threading.Thread):
    """Polls the process tree's working set until told to stop."""

    def __init__(self, pid: int, interval: float = 0.25) -> None:
        super().__init__(daemon=True)
        self.pid = pid
        self.interval = interval
        self.peak = 0
        self._stop = threading.Event()

    def run(self) -> None:
        while not self._stop.is_set():
            try:
                self.peak = max(self.peak, _tree_working_set(self.pid))
            except OSError:
                pass
            self._stop.wait(self.interval)

    def stop(self) -> None:
        self._stop.set()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True, help="stage name, e.g. arm1 / fusion / pack")
    parser.add_argument("--out-json", required=True, help="JSONL file to append one record to")
    parser.add_argument("--log", default="", help="child output (default: <out-json>.<stage>.log)")
    parser.add_argument("command", nargs=argparse.REMAINDER, help="-- followed by the command")
    args = parser.parse_args()

    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not command:
        parser.error("no command given -- put it after '--'")

    out_json = Path(args.out_json)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    log_path = Path(args.log) if args.log else Path(f"{out_json}.{args.stage}.log")

    job = _kernel32().CreateJobObjectW(None, None) if _WINDOWS else None

    started = datetime.now(UTC)
    clock = time.perf_counter()
    sampler: _PeakSampler | None = None
    with log_path.open("wb") as log:
        proc = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, cwd=REPO_ROOT)
        if _WINDOWS:
            k = _kernel32()
            handle = k.OpenProcess(
                PROCESS_SET_QUOTA | PROCESS_TERMINATE | PROCESS_QUERY_INFORMATION, False, proc.pid
            )
            if job and handle:
                k.AssignProcessToJobObject(job, handle)
                k.CloseHandle(handle)
            sampler = _PeakSampler(proc.pid)
            sampler.start()
        returncode = proc.wait()
        if sampler is not None:
            sampler.stop()
            sampler.join(timeout=2)
    seconds = time.perf_counter() - clock

    peak_commit = 0
    if job:
        info = _JobExtendedLimitInformation()
        ok = ctypes.windll.kernel32.QueryInformationJobObject(
            job,
            JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
            ctypes.byref(info),
            ctypes.sizeof(info),
            None,
        )
        if ok:
            peak_commit = int(info.PeakJobMemoryUsed)
        ctypes.windll.kernel32.CloseHandle(job)

    peak_ws = sampler.peak if sampler is not None else 0
    record = {
        "stage": args.stage,
        "started_at": started.isoformat(),
        "seconds": round(seconds, 3),
        "exit_code": returncode,
        # Sampled every 0,25 s, so a shorter spike can hide here; peak_commit_mb
        # comes from the kernel's own job accounting and cannot.
        "peak_tree_ws_mb": round(peak_ws / 1e6, 1) if peak_ws else None,
        "peak_commit_mb": round(peak_commit / 1e6, 1) if peak_commit else None,
        "argv": command,
        "log": str(log_path),
    }
    with out_json.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(
        f"[{args.stage}] {seconds:.1f}s exit={returncode} "
        f"peak_ws={record['peak_tree_ws_mb']} MB peak_commit={record['peak_commit_mb']} MB"
    )
    return returncode


if __name__ == "__main__":
    raise SystemExit(main())

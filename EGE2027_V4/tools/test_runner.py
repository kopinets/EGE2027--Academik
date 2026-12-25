import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import subprocess
import sys
import time
import unittest

_CHILD = """import importlib.util,io,sys,unittest
from pathlib import Path
root=Path(sys.argv[2]).resolve()
tests_root=root/"tests"
sys.path[:]=[str(tests_root),str(root)]+[
    entry for entry in sys.path
    if Path(entry or ".").resolve() not in {root,tests_root}
]
package_init=root/"ege2027"/"__init__.py"
if package_init.is_file():
    spec=importlib.util.spec_from_file_location(
        "ege2027",package_init,submodule_search_locations=[str(package_init.parent)]
    )
    if spec is None or spec.loader is None: sys.exit(4)
    package=importlib.util.module_from_spec(spec)
    sys.modules["ege2027"]=package
    spec.loader.exec_module(package)
s=unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
if s.countTestCases()!=1: sys.exit(3)
o=io.StringIO()
r=unittest.TextTestRunner(stream=o,verbosity=2).run(s)
sys.stdout.buffer.write(o.getvalue().encode("utf-8", "replace"))
sys.exit(2 if r.errors else 1 if r.failures else 0)
"""


def _notify_progress(callback, event):
    if callback is None:
        return
    try:
        callback(event)
    except Exception:
        # UI callbacks must never change the test result or runner exit code.
        return


def run_one(test_id, root, timeout, progress_callback=None):
    if progress_callback is not None:
        _notify_progress(progress_callback, {"event": "start", "name": test_id})
    start = time.monotonic()
    try:
        p = subprocess.run(
            [sys.executable, "-I", "-c", _CHILD, test_id, str(root)],
            cwd=root, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=timeout)
        status = {0: "PASS", 1: "FAIL", 2: "ERROR"}.get(p.returncode, "ERROR")
        return status, time.monotonic() - start, p.stdout + p.stderr
    except subprocess.TimeoutExpired as exc:
        out = exc.stdout or ""
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        return "TIMEOUT", time.monotonic() - start, out


def _ids(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _ids(item)
        else:
            yield item.id()


def run_all(root=None, timeout=25.0, workers=4, progress_callback=None):
    root = Path(root or Path(__file__).resolve().parents[1]).resolve()
    default_root = Path(__file__).resolve().parents[1]
    custom_root = root != default_root
    saved_project_modules = {}
    if custom_root:
        for module_name in tuple(sys.modules):
            if module_name == "ege2027" or module_name.startswith("ege2027."):
                saved_project_modules[module_name] = sys.modules.pop(module_name)
    loader = unittest.TestLoader()
    original_sys_path = list(sys.path)
    try:
        root_text = str(root)
        if root_text not in sys.path:
            sys.path.insert(0, root_text)
        suite = loader.discover(
            str(root / "tests"), pattern="test*.py",
            top_level_dir=str(root / "tests"))
    finally:
        sys.path[:] = original_sys_path
        if custom_root:
            for module_name in tuple(sys.modules):
                if module_name == "ege2027" or module_name.startswith("ege2027."):
                    sys.modules.pop(module_name, None)
            sys.modules.update(saved_project_modules)

    if loader.errors:
        print(f"Test discovery/import errors: {len(loader.errors)}")
        for error in loader.errors:
            print(error)
        return 2
    ids = list(_ids(suite))
    if not ids:
        return 2
    started = time.monotonic()
    results = [None] * len(ids)
    progress_started = time.monotonic() if progress_callback is not None else started
    progress_counts = (
        {key: 0 for key in ("FAIL", "ERROR", "TIMEOUT")}
        if progress_callback is not None else None
    )
    completed = 0
    if progress_callback is not None:
        _notify_progress(progress_callback, {
            "event": "init",
            "completed": 0,
            "total": len(ids),
            "counts": progress_counts.copy(),
        })
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {
            pool.submit(run_one, name, root, timeout, progress_callback): i
            for i, name in enumerate(ids)
        }
        for job in as_completed(jobs):
            result_index = jobs[job]
            results[result_index] = job.result()
            status, elapsed, _ = results[result_index]
            if progress_callback is not None:
                if status in progress_counts:
                    progress_counts[status] += 1
                completed += 1
                duration_records = [
                    (ids[index], result[1])
                    for index, result in enumerate(results)
                    if result is not None
                ]
                _notify_progress(progress_callback, {
                    "event": "complete",
                    "name": ids[result_index],
                    "completed": completed,
                    "total": len(ids),
                    "counts": progress_counts.copy(),
                    "elapsed": time.monotonic() - progress_started,
                    "durations": duration_records,
                })
    if progress_callback is not None:
        # Remove the live line before the runner prints its detailed per-test log.
        print("\r\x1b[2K", end="", flush=True)
        print()
    counts = {key: 0 for key in ("FAIL", "ERROR", "TIMEOUT")}
    for name, result in zip(ids, results):
        status, elapsed, output = result
        print(f"{name} ... {status.lower()} ({elapsed:.2f}s)")
        if status != "PASS":
            counts[status] += 1
            print(output[-4000:])
    wall = time.monotonic() - started
    if progress_callback is not None:
        _notify_progress(progress_callback, {
            "event": "summary",
            "completed": len(ids),
            "total": len(ids),
            "counts": counts.copy(),
            "elapsed": wall,
            "durations": [
                (name, result[1]) for name, result in zip(ids, results)
                if result is not None
            ],
        })
    print(f"Ran {len(ids)} tests; failures={counts['FAIL']}; errors={counts['ERROR']}; "
          f"timeouts={counts['TIMEOUT']}; wall={wall:.2f}s; workers={workers}")
    return int(any(counts.values()))


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--timeout", type=float, default=25.0)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args(argv)
    if args.timeout <= 0 or args.workers <= 0:
        parser.error("timeout and workers must be positive")
    return run_all(timeout=args.timeout, workers=args.workers)


if __name__ == "__main__":
    raise SystemExit(main())

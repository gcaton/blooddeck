"""Runs the end-to-end tests in parallel. Usage: run.py [--repeat N] [NAME...]"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).parent
tests = sorted(p.stem.removeprefix("test_") for p in here.glob("test_*.py"))
parser = argparse.ArgumentParser()
parser.add_argument("--repeat", type=int, default=1, help="run everything this many times, to catch rare failures")
parser.add_argument("names", nargs="*", metavar="NAME", help=f"which tests to run: {', '.join(tests)}")
args = parser.parse_args()
if unknown := set(args.names) - set(tests):
    parser.error(f"no such test: {', '.join(sorted(unknown))}")


def run(name):
    return subprocess.run([sys.executable, here / f"test_{name}.py"], stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)


# Each headless Mutter reserves two X display numbers and gives up after
# 50 attempts. The models suite can use five desktops all by itself.
failed = []
with ThreadPoolExecutor(max_workers=12) as pool:
    for _ in range(args.repeat):
        names = args.names or tests
        for name, result in zip(names, pool.map(run, names)):
            print(f"== {name}\n{result.stdout}", flush=True)
            if result.returncode:
                failed.append(name)
print(f"FAILED: {', '.join(failed)}" if failed else "all passed")
sys.exit(bool(failed))

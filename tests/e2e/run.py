"""Runs the end-to-end tests at the same time. Usage: run.py [--repeat N] [NAME...]"""
import argparse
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

failed = []
for _ in range(args.repeat):
    running = {n: subprocess.Popen([sys.executable, here / f"test_{n}.py"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n in args.names or tests}
    for name, p in running.items():
        output = p.communicate()[0]
        print(f"== {name}\n{output}", flush=True)
        if p.returncode:
            failed.append(name)
print(f"FAILED: {', '.join(failed)}" if failed else "all passed")
sys.exit(bool(failed))

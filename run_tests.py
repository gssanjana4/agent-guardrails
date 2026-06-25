"""Zero-dependency test runner. Works with or without pytest installed.

    python run_tests.py        # stdlib runner
    pytest                     # also works if you have pytest
"""
import importlib
import os
import sys
import traceback

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "tests"))

mod = importlib.import_module("test_policy")
tests = sorted(n for n in dir(mod) if n.startswith("test_"))

failures = 0
for name in tests:
    try:
        getattr(mod, name)()
        print(f"PASS  {name}")
    except Exception:
        failures += 1
        print(f"FAIL  {name}")
        traceback.print_exc()

print(f"\n{len(tests) - failures}/{len(tests)} passed")
sys.exit(1 if failures else 0)

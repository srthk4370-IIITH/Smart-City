"""leak_run.py: the paper's leakage_check.py unchanged, pointed at the rerun sets (D.PAPER -> this dir: reads sets/, writes LEAKAGE.md + leakage.json here)."""
import os, sys, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); PAPER = HERE.replace("2026-11-29_rerun", "2026-11-26_paper")
sys.path.insert(0, PAPER)
import pdata as D
D.PAPER = HERE
runpy.run_path(PAPER + "/leakage_check.py", run_name="__main__")

"""
Runs the benchmark with SATFuL (pfl_sat.py) and saves the results as .csv files.

Usage: python run_benchmark.py [-g | -s] [-product | -luk | -godel] [-opt]

Columns of the .csv files:
  file         instance file name
  result       SAT / UNSAT / UNKNOWN / TO / ERROR
  time         main metric = time_solver + time_cert (falls back to time_total)
  time_solver  solver time only (the 'Time :' line of pfl_sat.py)
  time_cert    certification time ('Certification time :' line; 0 if none)
  time_total   parse + build + solve + certify, measured inside pfl_sat.py
  time_wall    wall-clock time of the whole process (includes Python start-up
               and the import of gurobipy / pyscipopt); reported for transparency
  returncode   exit code of pfl_sat.py
The raw output of every run is saved under results/raw/ for auditing.
"""
import sys, os, subprocess, csv, re, time

TIMEOUT = 300
FIELDS = ["file", "result", "time", "time_solver", "time_cert", "time_total",
          "time_wall", "returncode"]

USAGE = """Usage: python run_benchmark.py [-g | -s | -y] [-product | -luk | -godel] [-opt]
   -h       : prints this help
   -g       : run the benchmark with gurobi
   -s       : run the benchmark with scip
   -y       : run the benchmark with yices (same front end as SATFuL)
   -luk     : Lukasiewicz logic
   -product : Product logic
   -godel   : Godel logic
   -opt     : run the solver with the optimizations
 Example: python run_benchmark.py -g -product -opt"""

args = sys.argv[1:]
if not args or "-h" in args:
    print(USAGE)
    sys.exit()

if "-s" in args:
    command, solver = "-s", "scip"
elif "-y" in args:
    command, solver = "-y", "yices"
else:
    command, solver = "-g", "gurobi"
logic = "product" if "-product" in args else ("godel" if "-godel" in args else "luk")
opt = "-opt" in args
print(f"solver: {solver}   logic: {logic}   optimised: {opt}")

datasets_dir = {"luk": "randomClauses", "product": "productRandomClauses",
                "godel": "godelRandomClauses"}[logic]
benchmarks = ["10vars", "20vars", "30vars", "40vars"]
folder = {"scip": "ScipResults/", "gurobi": "GurobiResults/", "yices": "YicesResults/"}[solver]
raw_dir = os.path.join("results", "raw")
os.makedirs(folder, exist_ok=True)
os.makedirs(raw_dir, exist_ok=True)

# Patterns for the lines printed by pfl_sat.py; adapt them if the text differs.
NUM = r"([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)"
PATTERNS = {
    "time_solver": re.compile(r"^\s*(?:Solver time|Time)\s*:\s*" + NUM, re.M | re.I),  # not 'Total time'
    "time_total":  re.compile(r"Total time\s*:\s*" + NUM, re.I),
    "time_cert":   re.compile(r"Certification time\s*:\s*" + NUM, re.I),
}
RESULT = re.compile(r"^Result\s*:\s*(\S+)", re.M)


def parse_output(out):
    row = {}
    m = RESULT.search(out)
    row["result"] = m.group(1).upper() if m else "ERROR"
    for key, pat in PATTERNS.items():
        m = pat.search(out)
        row[key] = float(m.group(1)) if m else float("nan")
    if row["time_cert"] != row["time_cert"]:          # NaN: nothing was certified
        row["time_cert"] = 0.0
    # main metric: solver time (both phases) + certification, comparable to the
    # Yices time (yices-smt2 on the already translated problem); falls back to
    # the total time if the solver time is missing
    solver = row["time_solver"]
    row["time"] = solver + row["time_cert"] if solver == solver else row["time_total"]
    return row


for b in benchmarks:
    results = []
    files = sorted(f for f in os.listdir(os.path.join(datasets_dir, b))
                   if f.startswith("problem") and f.endswith(".txt"))
    for file in files:
        print("running file:", b, file)
        cmd = [sys.executable, "pfl_sat.py", command] + (["-o"] if opt else []) + \
              ["-i", f"../benchmark/{datasets_dir}/{b}/{file}"]
        row = {"file": file}
        start = time.perf_counter()
        try:
            proc = subprocess.run(cmd, timeout=TIMEOUT, cwd="../PL/",
                                  capture_output=True, text=True)
            row["time_wall"] = time.perf_counter() - start
            row["returncode"] = proc.returncode
            out = proc.stdout + ("\n--- stderr ---\n" + proc.stderr if proc.stderr else "")
            row.update(parse_output(proc.stdout))
            if proc.returncode != 0 or row["result"] == "ERROR":
                print(f"  ERROR (exit code {proc.returncode}); see {raw_dir}")
                row["result"] = "ERROR"
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
            row.update({"result": "TO", "time": TIMEOUT, "time_solver": TIMEOUT,
                        "time_cert": 0.0, "time_total": TIMEOUT,
                        "time_wall": TIMEOUT, "returncode": "timeout"})
        with open(os.path.join(raw_dir, f"{logic}-{solver}{'-opt' if opt else ''}-{b}-{file}.out"), "w") as fh:
            fh.write(out)
        results.append(row)

    name = f"results-{'opt-' if opt else ''}{logic}-{solver}"
    with open(os.path.join(folder, f"{name}-{b}.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(results)
    print(f"written {folder}{name}-{b}.csv")

"""
Yices back end for pfl_sat.py: same parser and (optionally) same optimiser as the
MINLP back ends; the SMT-LIB encoding built by YicesVisitor is solved with
yices-smt2. Yices uses exact arithmetic, so no certification is needed.

Usage from pfl_sat.py:
    import yices_backend
    yices_backend.sat_clauses_yices(problem, verbose, opt)
"""
import subprocess, time
import cl_parser
import optimizer as op
import yices_visitor

YICES = "yices-smt2"     # full path if it is not on the PATH
TIMEOUT = 300


def sat_clauses_yices(problem, verbose=False, opt=False, timeout=TIMEOUT):
    start = time.perf_counter()
    ast = cl_parser.parse(problem)
    vis = yices_visitor.YicesVisitor()
    for clause in ast.clauses:
        form = clause.form.accept(op.Optimizer()) if opt else clause.form
        form.accept(vis)
        vis.add_bounds(form, clause.lbound, clause.ubound)
    smt = vis.smt()
    solver_start = time.perf_counter()
    try:
        proc = subprocess.run([YICES], input=smt, capture_output=True, text=True,
                              timeout=timeout)
        out = proc.stdout.strip().splitlines()
        answer = out[0].strip() if out else ""
        result = {"sat": "SAT", "unsat": "UNSAT"}.get(answer, f"UNKNOWN ({answer or proc.stderr.strip()})")
    except subprocess.TimeoutExpired:
        result = "TO"
    solver_time= time.perf_counter() - solver_start
    total_time = time.perf_counter() - start

    print(f"Result : {result}")
    print("Certification Time: 0.0")
    print(f"Solver time : {solver_time} secs")
    print(f"Total Time : {total_time} secs")
    
    if verbose:
        print(f"SMT-LIB size : {len(smt)} characters, {vis.count} subterms")
    return result, None, solver_time

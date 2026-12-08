"""
Size of the MINLP model built by SATFuL (Gurobi back end), with and without the
negation-pushing rewriting. Used for the 'binaries before/after' figure in the paper.

Usage:
    python3 count_vars.py benchmark/40vars/problem0.txt [more files ...]
Prints one line per file and the medians over all files given.
"""
import sys
import statistics
import gurobipy as gp
import cl_parser
import gurobi_visitor
import optimizer as op


def model_size(problem, opt):
    ast = cl_parser.parse(problem)
    env = gp.Env(empty=True)
    env.setParam("OutputFlag", 0)
    env.start()
    model = gp.Model("NLP", env=env)
    visitor = gurobi_visitor.GurobiVisitor(model)
    for clause in ast.clauses:
        form = clause.form.accept(op.Optimizer()) if opt else clause.form
        form.accept(visitor)
        model.addConstr(visitor.vars[str(form)] >= float(str(clause.lbound)))
        model.addConstr(visitor.vars[str(form)] <= float(str(clause.ubound)))
    model.update()
    return dict(vars=model.NumVars, bin=model.NumBinVars, lin=model.NumConstrs,
                quad=model.NumQConstrs, gen=model.NumGenConstrs)


rows = []
for path in sys.argv[1:]:
    with open(path) as fh:
        problem = fh.read()
    plain, optd = model_size(problem, False), model_size(problem, True)
    rows.append((plain, optd))
    print(f"{path}: plain {plain}  |  opt {optd}")

if len(rows) > 1:
    for key in ["vars", "bin", "lin", "quad", "gen"]:
        p = statistics.median(r[0][key] for r in rows)
        o = statistics.median(r[1][key] for r in rows)
        print(f"median {key:5s}: plain {p:8.1f}   opt {o:8.1f}")

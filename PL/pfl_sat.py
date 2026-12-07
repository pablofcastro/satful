import argparse, os
import time
import parser as parser
import cl_parser as cl_parser
import AST as ast
import scip_visitor as scip_visitor
import gurobi_visitor as gurobi_visitor
import gurobipy as gp
import optimizer as op
from gurobipy import GRB
from pyscipopt import Model
import sys
import certify as cert
from fractions import Fraction as Q
import yices_backend


rels = ["geq", "leq"]
verbose = False

def validate_file(f):
    if not os.path.exists(f):
        # error: argument input: x does not exist
        raise argparse.ArgumentTypeError(f"Couldn't find {f}.")
    return f

def sat_form_scip(formula, ineq, bound) :
    assert ineq in rels
    assert (0 <= bound) & (bound <= 1)
    ast = parser.parse(formula)
    print(str(ast))
    model = Model()
    visitor = scip_visitor.ScipVisitor(model)
    scip = visitor.model
    ast.accept(visitor)
    if (ineq == "geq") :
        model.addCons(visitor.vars[str(ast)] >= bound)
    elif (ineq == "leq") :
        model.addCons(visitor.vars[str(ast)] <= bound)
    scip.presolve()
    scip.optimize()

def sat_form_gurobi(formula, ineq, bound) :
   pass


ETA = 1e-6   # safety margin used in the second phase (strictly inside the clause bounds)


_cert_cache = {}

def certify_model(problem, valuation, verbose=False) :
    """Checks a solver model against the ORIGINAL clauses in exact arithmetic.
    The problem is parsed separately (once, then cached) so that the check never
    sees formulas modified by the optimiser."""
    start = time.perf_counter()
    clauses = _cert_cache.get(problem)
    if clauses is None :
        clauses = cl_parser.parse(problem).clauses
        _cert_cache.clear()
        _cert_cache[problem] = clauses
    ok, violations, exact_val, how = cert.certify(clauses, valuation, verbose=verbose)
    elapsed = time.perf_counter() - start
    if verbose :
        print(f"Certification : {'passed (' + how + ')' if ok else 'FAILED'} "
              f"({len(violations)} violated clauses, {elapsed:.3f} secs)")
    return ok, elapsed, exact_val


def margin_bounds(lb, ub, margin) :
    """Clause bounds tightened by `margin`, except at 0 and 1."""
    lo, up = float(str(lb)), float(str(ub))
    if margin > 0 :
        if lo > 0 : lo += margin
        if up < 1 : up -= margin
    return lo, up


def solve_scip(problem, opt, margin) :
    """One SCIP solve. Returns (raw_result, valuation, solver_time)."""
    ast = cl_parser.parse(problem)
    names = cert.prop_vars(ast.clauses)          # before the optimiser touches the formulas
    model = Model()
    model.hideOutput()
    visitor = scip_visitor.ScipVisitor(model)
    scip = visitor.model
    scip.setHeuristics(3)   # NOTE: 3 = SCIP_PARAMSETTING.OFF (heuristics disabled); report in the paper
    for clause in ast.clauses :
        form = clause.form.accept(op.Optimizer()) if opt else clause.form
        form.accept(visitor)
        lo, up = margin_bounds(clause.lbound, clause.ubound, margin)
        model.addCons(visitor.vars[str(form)] >= lo)
        model.addCons(visitor.vars[str(form)] <= up)
    scip.optimize()
    st = scip.getStatus()
    valuation = None
    if scip.getNSols() > 0 :
        raw = "SAT"
        sol = scip.getBestSol()
        valuation = {name: scip.getSolVal(sol, visitor.vars[name])
                     for name in names if name in visitor.vars}
    elif st == "infeasible" :
        raw = "UNSAT"
    else :
        raw = f"UNKNOWN ({st})"
    return raw, valuation, model.getSolvingTime()


def solve_gurobi(problem, opt, margin) :
    """One Gurobi solve. Returns (raw_result, valuation, solver_time)."""
    ast = cl_parser.parse(problem)
    names = cert.prop_vars(ast.clauses)          # before the optimiser touches the formulas
    env = gp.Env(empty=True)
    env.setParam('OutputFlag', 0)
    env.start()
    model = gp.Model("NLP", env=env)
    visitor = gurobi_visitor.GurobiVisitor(model)
    gurobi = visitor.model
    for clause in ast.clauses :
        form = clause.form.accept(op.Optimizer()) if opt else clause.form
        form.accept(visitor)
        lo, up = margin_bounds(clause.lbound, clause.ubound, margin)
        model.addConstr(visitor.vars[str(form)] >= lo)
        model.addConstr(visitor.vars[str(form)] <= up)
    gurobi.optimize()
    runtime = model.Runtime
    st = model.status
    if st == GRB.INF_OR_UNBD :                # ambiguous: re-solve to decide
        model.Params.DualReductions = 0
        model.reset()
        gurobi.optimize()
        runtime += model.Runtime
        st = model.status
    valuation = None
    if model.SolCount > 0 :
        raw = "SAT"
        valuation = {name: visitor.vars[name].X
                     for name in names if name in visitor.vars}
    elif st == GRB.INFEASIBLE :
        raw = "UNSAT"
    else :
        raw = f"UNKNOWN (status {st})"
    return raw, valuation, runtime


def sat_clauses(problem, solver, verbose=False, opt=False, do_certify=True) :
    """Two-phase procedure:
       1. solve with the original bounds; UNSAT is final; a SAT model that passes
          exact certification is final;
       2. if the model fails certification, solve again with bounds tightened by
          ETA, so that the solver returns a model strictly inside the bounds;
          answer SAT if that model passes certification, UNKNOWN otherwise.
    Reported time = sum of solver times (certification time is reported apart)."""
    init_time = time.perf_counter()
    solve = solve_gurobi if solver == "gurobi" else solve_scip
    raw, valuation, t = solve(problem, opt, 0.0)
    total, cert_time, phases = t, 0.0, 1
    result = raw
    if raw == "SAT" and do_certify :
        if verbose : print("Phase 1 (original bounds):")
        ok, ct, exact_val = certify_model(problem, valuation, verbose)
        cert_time += ct
        if ok :
            valuation = exact_val
        else :
            phases = 2
            raw2, valuation2, t2 = solve(problem, opt, ETA)
            total += t2
            if verbose : print(f"Phase 2 (bounds tightened by {ETA}): solver says {raw2}")
            if raw2 == "SAT" :
                ok2, ct2, exact_val2 = certify_model(problem, valuation2, verbose)
                cert_time += ct2
                if ok2 :
                    valuation = exact_val2
                    result = "SAT"
                else :
                    result = "UNKNOWN (model failed exact verification)"
            else :
                # with the margin the solver found nothing: only boundary models
                result = "UNKNOWN (model failed exact verification)"
    print(f"Result : {result}")
    print(f"Certification Time: {cert_time}")
    print(f"Solver Time : {total} secs")
    print(f"Total time :  {time.perf_counter() - init_time} secs")

    if verbose :
        print(f"Phases : {phases}   Certification time : {cert_time:.3f} secs")
        if valuation is not None :
            label = "Certified valuation" if result == "SAT" and do_certify else "Valuation found"
            print(f"{label}: " + str({str(k): (str(v) if isinstance(v, Q) else v)
                                      for k, v in valuation.items()}))
    return result, valuation, total


# kept for backward compatibility with existing scripts
def sat_clauses_scip(problem, verbose=False, opt=False, do_certify=True) :
    return sat_clauses(problem, "scip", verbose, opt, do_certify)


def sat_clauses_gurobi(problem, verbose=False, opt=False, do_certify=True) :
    return sat_clauses(problem, "gurobi", verbose, opt, do_certify)


def main() :
    """ This is the main function of the solver
        the options can be:
        + --help: shows the options
        + --input (-i): the file to process
        + --gurobi (-g): uses gurobi
        + --scip (-s): uses scip
        + --opt (-o): optimizes the formula (for Godel or Product logic)
        + --no-certify: do not verify SAT models in exact arithmetic
    """
    parser = argparse.ArgumentParser()
    parser.add_argument("-v", "--verbose", help="increase output verbosity", action="store_true")
    parser.add_argument("-g", "--gurobi", help="uses gurobi as a MINLP solver", action="store_true")
    parser.add_argument("-s", "--scip", help="uses scip as a MINLP solver", action="store_true")
    parser.add_argument("-y", "--yices", help="uses yices (exact) as back end", action="store_true")
    parser.add_argument("-i", "--input", dest="file", required=True, type=validate_file,
                        help="the file with the formula", metavar="FILE")
    parser.add_argument("-p", "--plain", help="to indicate that the format of the formula is the plain style (default)", action="store_true")
    parser.add_argument("-c", "--clause", help="to indicate that the format of the formula is the clause style", action="store_true")
    parser.add_argument("-o", "--opt", help="optimizer on: negations are pushed to propositions", action="store_true")
    parser.add_argument("--no-certify", help="do not verify SAT models in exact arithmetic", action="store_true")
    args = parser.parse_args()
    try :
        with open(args.file, "r") as fh :
            problem = fh.read()
    except OSError:
        print("Error: Couldn't open input file")
        sys.exit(1)

    do_certify = not args.no_certify
    if args.gurobi :
        try :
            sat_clauses_gurobi(problem, args.verbose, args.opt, do_certify)
        except Exception as e :
            raise RuntimeError("Error executing Gurobi, please check the installation") from e
    elif args.scip :
        try :
            sat_clauses_scip(problem, args.verbose, args.opt, do_certify)
        except Exception as e :
            raise RuntimeError("Error executing SCIP, please check the installation") from e
    elif args.yices:
        yices_backend.sat_clauses_yices(problem, args.verbose, args.opt)
    else :
        print("Please select a solver: -g (Gurobi), -s (SCIP), -y (Yices)")
        sys.exit(1)


# the main entry
if __name__ == "__main__" :
    main()

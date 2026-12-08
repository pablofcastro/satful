"""
Exact certification of models returned by floating-point MINLP solvers.

A model is accepted only if it satisfies every ORIGINAL clause when the formulas
are evaluated in exact rational arithmetic (fractions.Fraction). Solver values
are converted exactly: Fraction(x) for a float x is the exact binary value the
solver returned, so no rounding is introduced by the check itself.
"""
from fractions import Fraction as Q
import form_visitor as visitor


class EvalVisitor(visitor.FormVisitor):
    """Exact semantics; the traversal order is the same as in the solver visitors
    (children are visited before their parent)."""

    def __init__(self, valuation):
        self.val = {str(k): v if isinstance(v, Q) else (Q(v) if isinstance(v, float) else Q(str(v)))
                    for k, v in valuation.items()}
        # values are keyed by node identity: building str(node) for every
        # subformula would cost time quadratic in the formula size
        self.v = {}

    def g(self, n):
        return self.v[id(n)]

    def visit_var(self, n):
        self.v[id(n)] = self.val[str(n)]

    def visit_constant(self, n):
        self.v[id(n)] = Q(str(n))

    # product logic
    def visit_pand(self, n):
        self.v[id(n)] = self.g(n.left) * self.g(n.right)

    def visit_por(self, n):
        a, b = self.g(n.left), self.g(n.right)
        self.v[id(n)] = a + b - a * b

    def visit_pnot(self, n):
        self.v[id(n)] = Q(1) if self.g(n.operand) == 0 else Q(0)

    def visit_pimplies(self, n):
        a, b = self.g(n.left), self.g(n.right)
        self.v[id(n)] = Q(1) if a <= b else b / a

    # Lukasiewicz logic
    def visit_land(self, n):
        self.v[id(n)] = max(Q(0), self.g(n.left) + self.g(n.right) - 1)

    def visit_lor(self, n):
        self.v[id(n)] = min(Q(1), self.g(n.left) + self.g(n.right))

    def visit_limplies(self, n):
        a, b = self.g(n.left), self.g(n.right)
        self.v[id(n)] = Q(1) if a <= b else 1 - a + b

    def visit_lnot(self, n):
        self.v[id(n)] = 1 - self.g(n.operand)

    # Goedel logic
    def visit_max(self, n):
        self.v[id(n)] = max(self.g(n.left), self.g(n.right))

    def visit_min(self, n):
        self.v[id(n)] = min(self.g(n.left), self.g(n.right))

    # produced only by the optimiser; never present in original clauses
    def visit_auxnot(self, n):
        self.v[id(n)] = Q(0) if self.g(n.operand) == 0 else Q(1)


class VarCollector(visitor.FormVisitor):
    """Collects the names of the propositional variables of a formula."""

    def __init__(self):
        self.names = []
        self.seen = set()

    def visit_var(self, n):
        name = str(n)
        if name not in self.seen:
            self.seen.add(name)
            self.names.append(name)

    def _skip(self, n):
        pass

    visit_constant = visit_pand = visit_por = visit_pnot = visit_pimplies = _skip
    visit_land = visit_lor = visit_limplies = visit_lnot = _skip
    visit_max = visit_min = visit_auxnot = _skip


def prop_vars(clauses):
    """Names of all propositional variables occurring in the clauses."""
    vc = VarCollector()
    for c in clauses:
        c.form.accept(vc)
    return vc.names


def snap(valuation, tol=1e-7):
    """Rounds values within tol of 0 or 1 to exactly 0 or 1.
    This is unambiguous for the optimised encoding: every variable is either
    <= feasibility tolerance (meant as 0) or >= epsilon = 1e-5 (meant as positive)."""
    out = {}
    for k, v in valuation.items():
        v = float(v)
        if abs(v) < tol:
            v = 0.0
        elif abs(1.0 - v) < tol:
            v = 1.0
        out[str(k)] = v
    return out


def _check(clauses, valuation, stop_early=False):
    """Exact check of one valuation. With stop_early, returns at the first
    violated clause (enough to reject a candidate)."""
    ev = EvalVisitor(valuation)
    violations = []
    for i, c in enumerate(clauses):
        c.form.accept(ev)
        val = ev.g(c.form)
        lo, up = Q(str(c.lbound)), Q(str(c.ubound))
        if not (lo <= val <= up):
            violations.append((i, val, lo, up))
            if stop_early:
                break
    return violations


def simplest_between(lo, hi):
    """Fraction with the smallest denominator in [lo, hi] (0 <= lo <= hi),
    computed with continued fractions."""
    fl = lo.numerator // lo.denominator
    if Q(fl) == lo:
        return Q(fl)
    if fl + 1 <= hi:
        return Q(fl + 1)
    return fl + 1 / simplest_between(1 / (hi - fl), 1 / (lo - fl))


def simplest_near(v, tol):
    """Simplest rational within tol of v, inside [0, 1], never crossing 0
    (a positive value stays positive, so negations keep their meaning)."""
    v = Q(v)
    if v == 0 or v == 1:
        return v
    lo = max(v - tol, v / 2)          # stays strictly positive
    hi = min(v + tol, Q(1))
    return simplest_between(lo, hi)


def candidates(valuation, snap_tol=1e-7,
               tolerances=(1e-12, 1e-9, 1e-7, 1e-6, 1e-5),
               denominators=(12, 100, 1000, 10**4, 10**6)):
    """Candidate exact valuations derived from a floating-point model:
    1. the snapped floats themselves;
    2. for each tolerance t, every value replaced by the simplest rational within
       t of it (e.g. 0.2499925 -> 1/4 for t = 1e-5, 0.33333333689 -> 1/3);
    3. best approximations with bounded denominators.
    Rounding cannot produce a wrong SAT answer: every candidate is checked exactly."""
    base = snap(valuation, snap_tol) if snap_tol else {str(k): float(v) for k, v in valuation.items()}
    yield "floats", {k: Q(v) for k, v in base.items()}
    for t in tolerances:
        tq = Q(t)
        yield f"simplest rationals within {t:g}", {k: simplest_near(v, tq) for k, v in base.items()}
    for d in denominators:
        cand = {}
        for k, v in base.items():
            q = Q(v).limit_denominator(d)
            cand[k] = q if (q > 0 or v == 0) else Q(v)   # never turn a positive value into 0
        yield f"rational (denominator <= {d})", cand


def certify(clauses, valuation, verbose=False, max_report=5, snap_tol=1e-7):
    """Returns (ok, violations, exact_valuation, how). ok is True iff some candidate
    exact valuation derived from the solver model satisfies every original clause.
    violations are those of the plain (snapped) floats when no candidate works."""
    first_violations = None
    for how, cand in candidates(valuation, snap_tol):
        # the first candidate (plain floats) is checked fully, for the report;
        # the rational candidates stop at their first violated clause
        violations = _check(clauses, cand, stop_early=first_violations is not None)
        if not violations:
            if verbose:
                print(f"  certified with {how} values")
            return True, [], cand, how
        if first_violations is None:
            first_violations = violations
    violations = first_violations
    if verbose:
        for i, val, lo, up in violations[:max_report]:
            gap = max(lo - val, val - up)
            print(f"  clause {i}: exact value {float(val):.12g} not in "
                  f"[{float(lo)}, {float(up)}] (violation {float(gap):.3g})")
        if len(violations) > max_report:
            print(f"  ... and {len(violations) - max_report} more violated clauses")
    return False, violations, None, None

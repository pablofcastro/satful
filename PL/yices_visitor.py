"""
Builds the SMT-LIB 2 (QF_NRA) encoding used for Yices from the same AST as the
MINLP back ends. The encoding is the one of translate_to_yices.py (nested terms
and define-fun macros, no auxiliary variables), so that Yices solves exactly the
same problems as in the existing experiments; only the front end is shared.

Two fixes with respect to translate_to_yices.py (they do not affect the product
benchmark, which uses no Lukasiewicz implication or disjunction):
  * Lukasiewicz implication was written as (l_implies ...) but defined as l_impl;
  * Lukasiewicz disjunction (l_or ...) was used but never defined.
"""
import os
import random
import re
import form_visitor as visitor

# Order of the variable declarations. Yices' MCSAT engine is sensitive to it, so it
# must be fixed and reported:
#   "sorted"     : v0, v1, ..., v10, ... (natural order; deterministic, default)
#   "appearance" : order of first appearance in the clauses
#   "random"     : random order with a fixed seed (see SEED), to test sensitivity
# Both can be overridden from the shell: YICES_DECL_ORDER=random YICES_SEED=3 python3 ...
DECL_ORDER = os.environ.get("YICES_DECL_ORDER", "sorted")
SEED = int(os.environ.get("YICES_SEED", "0"))


def natural_key(name):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", name)]

PRELUDE = """(set-logic QF_NRA)
(define-fun max ((x Real) (y Real)) Real (ite (> x y) x y))
(define-fun min ((x Real) (y Real)) Real (ite (< x y) x y))
(define-fun l_neg ((x Real)) Real (- 1.0 x))
(define-fun l_and ((x Real) (y Real)) Real (max 0.0 (- (+ x y) 1.0)))
(define-fun l_or ((x Real) (y Real)) Real (min 1.0 (+ x y)))
(define-fun l_impl ((x Real) (y Real)) Real (min 1.0 (+ (- 1.0 x) y)))
(define-fun g_neg ((x Real)) Real (ite (> x 0.0) 0.0 1.0))
(define-fun p_and ((x Real) (y Real)) Real (* x y))
(define-fun p_impl ((x Real) (y Real)) Real (ite (<= x y) 1.0 (/ y x)))"""


class YicesVisitor(visitor.FormVisitor):

    def __init__(self):
        self.t = {}             # str(subformula) -> SMT term
        self.prop_vars = []     # propositional variables, in order of appearance
        self.seen = set()
        self.asserts = []

    def g(self, n):
        return self.t[str(n)]

    # atoms
    def visit_var(self, var):
        name = str(var)
        self.t[name] = name
        if name not in self.seen:
            self.seen.add(name)
            self.prop_vars.append(name)

    def visit_constant(self, cons):
        self.t[str(cons)] = str(cons)

    # product logic
    def visit_pand(self, n):
        self.t[str(n)] = f"(p_and {self.g(n.left)} {self.g(n.right)})"

    def visit_por(self, n):
        a, b = self.g(n.left), self.g(n.right)
        self.t[str(n)] = f"(- (+ {a} {b}) (* {a} {b}))"

    def visit_pimplies(self, n):
        self.t[str(n)] = f"(p_impl {self.g(n.left)} {self.g(n.right)})"

    def visit_pnot(self, n):
        self.t[str(n)] = f"(g_neg {self.g(n.operand)})"

    def visit_auxnot(self, n):                       # double negation, if ever produced
        self.t[str(n)] = f"(- 1.0 (g_neg {self.g(n.operand)}))"

    # Lukasiewicz logic
    def visit_land(self, n):
        self.t[str(n)] = f"(l_and {self.g(n.left)} {self.g(n.right)})"

    def visit_lor(self, n):
        self.t[str(n)] = f"(l_or {self.g(n.left)} {self.g(n.right)})"

    def visit_limplies(self, n):
        self.t[str(n)] = f"(l_impl {self.g(n.left)} {self.g(n.right)})"

    def visit_lnot(self, n):
        self.t[str(n)] = f"(l_neg {self.g(n.operand)})"

    # Goedel logic
    def visit_max(self, n):
        self.t[str(n)] = f"(max {self.g(n.left)} {self.g(n.right)})"

    def visit_min(self, n):
        self.t[str(n)] = f"(min {self.g(n.left)} {self.g(n.right)})"

    # clauses and output
    def add_bounds(self, form, lb, ub):
        term = self.g(form)
        self.asserts.append(f"(assert (>= {term} {float(str(lb))}))")
        self.asserts.append(f"(assert (<= {term} {float(str(ub))}))")

    @property
    def count(self):
        return len(self.t)

    def ordered_vars(self):
        if DECL_ORDER == "sorted":
            return sorted(self.prop_vars, key=natural_key)
        if DECL_ORDER == "random":
            vs = sorted(self.prop_vars, key=natural_key)
            random.Random(SEED).shuffle(vs)
            return vs
        return list(self.prop_vars)

    def smt(self, get_model=False):
        order = self.ordered_vars()
        lines = [PRELUDE]
        lines += [f"(declare-fun {v} () Real)" for v in order]
        for v in order:
            lines.append(f"(assert (<= {v} 1))")
            lines.append(f"(assert (>= {v} 0))")
        lines += self.asserts
        lines.append("(check-sat)")
        if get_model and order:
            lines.append("(get-value (" + " ".join(order) + "))")
        return "\n".join(lines) + "\n"

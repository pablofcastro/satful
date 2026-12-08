from fractions import Fraction as Q
import form_visitor as visitor
import cl_parser
import re

class EvalVisitor(visitor.FormVisitor):
    def __init__(self, valuation):
        self.val = {k: Q(str(v)) for k, v in valuation.items()}
        self.v = {}
    def g(self, n): return self.v[str(n)]
    def visit_var(self, n):      self.v[str(n)] = self.val[str(n)]
    def visit_constant(self, n): self.v[str(n)] = Q(str(n))
    def visit_pand(self, n):     self.v[str(n)] = self.g(n.left) * self.g(n.right)
    def visit_por(self, n):
        a, b = self.g(n.left), self.g(n.right); self.v[str(n)] = a + b - a * b
    def visit_pnot(self, n):     self.v[str(n)] = Q(1) if self.g(n.operand) == 0 else Q(0)
    def visit_pimplies(self, n):
        a, b = self.g(n.left), self.g(n.right); self.v[str(n)] = Q(1) if a <= b else b / a
    def visit_land(self, n):     self.v[str(n)] = max(Q(0), self.g(n.left) + self.g(n.right) - 1)
    def visit_lor(self, n):      self.v[str(n)] = min(Q(1), self.g(n.left) + self.g(n.right))
    def visit_limplies(self, n):
        a, b = self.g(n.left), self.g(n.right); self.v[str(n)] = Q(1) if a <= b else 1 - a + b
    def visit_lnot(self, n):     self.v[str(n)] = 1 - self.g(n.operand)
    def visit_max(self, n):      self.v[str(n)] = max(self.g(n.left), self.g(n.right))
    def visit_min(self, n):      self.v[str(n)] = min(self.g(n.left), self.g(n.right))

def verify(problem, valuation):
    ast = cl_parser.parse(problem)
    ev = EvalVisitor(valuation)
    bad = 0
    for i, c in enumerate(ast.clauses):
        c.form.accept(ev)                      # original clauses, NOT optimised
        val = ev.g(c.form)
        lo, up = Q(str(c.lbound)), Q(str(c.ubound))
        if not (lo <= val <= up):
            bad += 1
            print(f"clause {i}: value {val} not in [{lo},{up}]  {c.form}")
    print("VALID MODEL" if bad == 0 else f"{bad} clause(s) violated")

def parse_yices_model(text):
    """Parses Yices models like '(define-fun v5 () Real 0.0)'.
    Handles decimals, integers, negatives and rationals like (/ 1 3)."""
    val = {}
    pattern = r"\(define-fun\s+(\S+)\s+\(\)\s+Real\s+(\(/\s*-?[\d.]+\s+-?[\d.]+\s*\)|-?[\d.]+)"
    for name, body in re.findall(pattern, text):
        m = re.match(r"\(/\s*(-?[\d.]+)\s+(-?[\d.]+)\s*\)", body)
        val[name] = Q(m.group(1)) / Q(m.group(2)) if m else Q(body)
    return val

if __name__ == "__main__" :
    problem = open("../benchmark/productRandomClauses/20vars/problem4.txt").read()
    yices_val = parse_yices_model(open("../benchmark/problem4-yices-model.txt").read())  
    verify(problem, yices_val)



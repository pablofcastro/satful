"""
This is the AST class hierarchy for the SATFuL
"""

from abc import ABC, abstractmethod

#class for Clauses
class Clauses(ABC) :
    def __init__(self, *clauses) :
        self.clauses = clauses
    
    def __str__(self) :
        return "\n".join(map(str, self.clauses))
    
    def print_plain_style(self) :
        return "\n".join(map(print_plain_style, self.clauses))

    def add_clause(self, clause) :
        self.clauses.append(clause)

    def accept(self, visitor) :
        for cl in self.clauses : 
            return cl.accept(visitor)

# Class for clause
class Clause(ABC) :
    """
    A basic class for a clause, a clause is a formula and an upper bound together with a lower bound
    """
    def __init__(self, lbound, ubound, form) :
        self.lbound = lbound
        self.ubound = ubound
        self.form = form
    
    def __str__(self) :
        return f"{self.lbound} <= {self.form} <= {self.ubound}"

    def __eq__(self, other) :
        return str(self) == str(other)

    def print_plain_style(self) :
        return f"{self.lbound};{self.ubound};{self.form.print_plain_style()}"

    def accept(self, visitor) :
        return self.form.accept(visitor)

# Base class for all logical formulas
class Form(ABC):

    def __eq__(self, other) :
        return str(self) == str(other)

    @abstractmethod
    def __str__(self):
        pass

    @abstractmethod
    def accept(visitor) :
        pass


# Represents a variable, e.g., "p" or "q"
class Var(Form):
    def __init__(self, name) :
        self.name = name

    def __str__(self):
        return self.name

    def print_plain_style(self) :
        return str(self)
    
    def accept(self, visitor) :
        return visitor.visit_var(self)


# Represents a constant (a number in [0,1])
class Constant(Form):
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return self.value
    
    def print_plain_style(self) :
        return str(self)

    def accept(self, visitor) :
        return visitor.visit_constant(self)


# Base class for unary operations
class UnaryOperation(Form):
    def __init__(self, operand):
        self.operand = operand

    def accept(self, visitor) :
        return self.operand.accept(visitor)
       

# Unary operation for auxiliary negation (for optimization)
class Auxnot(UnaryOperation):
    def __str__(self):
        return f"auxnot {self.operand}"
    
    def print_plain_style(self) :
        return f"-({self.operand.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_auxnot(self)


# Unary operation for Luk. negation (lnot)
class Lnot(UnaryOperation):
    def __str__(self):
        return f"lnot {self.operand}"
    
    def print_plain_style(self) :
        return f"N({self.operand.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_lnot(self)

# Unary operation for Product negation (pnot)
class Pnot(UnaryOperation):
    def __str__(self):
        return f"pnot {self.operand}"
    
    def print_plain_style(self) :
        return f"NP({self.operand.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_pnot(self)
   

# Base class for binary operations
class BinaryOperation(Form):
    def __init__(self, left, right):
        self.left = left
        self.right = right

    def accept(self, visitor) :
        self.left.accept(visitor)
        self.right.accept(visitor)


# Binary operation for Luk. conjunction (land)
class Land(BinaryOperation):
    def __str__(self):
        return f"({self.left} land {self.right})"
    
    def print_plain_style(self) :
        return f"TW({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_land(self)

# Binary operation for Luk. disjunction (lor)
class Lor(BinaryOperation):
    def __str__(self):
        return f"({self.left} lor {self.right})"
    
    def print_plain_style(self) :
        return f"SW({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_lor(self)

# Binary operation for Prod. conjunction (pand)
class Pand(BinaryOperation):
    def __str__(self):
        return f"({self.left} pand {self.right})"
    
    def print_plain_style(self) :
        return f"TP({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_pand(self)

# Binary operation for Prod. disjunction (por)
class Por(BinaryOperation):
    def __str__(self):
        return f"({self.left} por {self.right})"
    
    def print_plain_style(self) :
        return f"SP({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_por(self)
   

# Binary operation for Luk. imp (lor)
class Limp(BinaryOperation):
    def __str__(self):
        return f"({self.left} limp {self.right})"
    
    def print_plain_style(self) :
        return f"IW({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_limplies(self)

# Binary operation for Product disjunction (lor)
class Pimp(BinaryOperation):
    def __str__(self):
        return f"({self.left} pimp {self.right})"
    
    def print_plain_style(self) :
        return f"IP({self.left.print_plain_style()}, {self.right.print_plain_style()})"
    
    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_pimplies(self)

# Binary operation for max 
class Max(BinaryOperation):
    def __str__(self):
        return f"({self.left} max {self.right})"
    
    def print_plain_style(self) :
        return f"SM({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_max(self)

# Binary operation for Min 
class Min(BinaryOperation):
    def __str__(self):
        return f"({self.left} min {self.right})"
    
    def print_plain_style(self) :
        return f"TM({self.left.print_plain_style()}, {self.right.print_plain_style()})"

    def accept(self, visitor) :
        super().accept(visitor)
        return visitor.visit_min(self)
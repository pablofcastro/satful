import AST as ast
import form_visitor as visitor
class Optimizer(visitor.FormVisitor) :
    def __init__(self) :
       self.form_translation = {} # saves the value of each subformula
 
    def visit_var(self, var) :
        self.form_translation[str(var)] = var
        return var

    def visit_constant(self, cons) :
        self.form_translation[str(cons)] = cons
        return cons
    
    def visit_max(self, max) :
        if str(max) in self.form_translation :
            return self.form_translation[str(max)]
        else :
            self.form_translation[str(max)] = ast.Max(max.left.accept(self), max.right.accept(self))
            return self.form_translation[str(max)]

    def visit_min(self, min) :
        if str(min) in self.form_translation :
            return self.form_translation[str(min)]
        else :
            self.form_translation[str(min)] = ast.Min(min.left.accept(self), min.right.accept(self))
            return self.form_translation[str(min)]

    def visit_pand(self, pand) :
        if str(pand) in self.form_translation :
            return self.form_translation[str(pand)]
        else :
            self.form_translation[str(pand)] = ast.Pand(pand.left.accept(self), pand.right.accept(self))
            return self.form_translation[str(pand)]

    def visit_por(self, por) :
        # if already transted do nothing
        if str(por) in self.form_translation :
            return self.form_translation[str(por)]
        else :
            self.form_translation[str(por)] = ast.Por(por.left.accept(self), por.right.accept(self))
            return self.form_translation[str(por)]

    def visit_pnot(self, pnot) :
        # if already translated do nothing
        if str(pnot) in self.form_translation :
            return self.form_translation[str(pnot)]
        else :
            subform = pnot.operand
            # for constants, vars and Luk operators we cannot push it inside
            if (isinstance(subform, ast.Var) or isinstance(subform, ast.Constant) or isinstance(subform, ast.Lor) or isinstance(subform, ast.Land) or isinstance(subform, ast.Limp)) : # var case
                self.form_translation[str(pnot)] = pnot
            elif (isinstance(subform, ast.Lnot)) and (isinstance(subform.operand, ast.Pnot)) :
                self.form_translation[str(pnot)] = (ast.Pnot(subform.operand.operand))  
            elif (isinstance(subform, ast.Pnot)) :
                subform1 = subform.operand
                # base case
                if (isinstance(subform1, ast.Constant) or isinstance(subform1, ast.Var)) : 
                    self.form_translation[str(pnot)] = ast.Lnot(ast.Pnot(subform1))      
                elif (isinstance(subform1, ast.Pnot)) : # case !!! p = !p
                    self.form_translation[str(pnot)] = subform1.accept(self)              
                else :
                    if str(subform.accept(self)) == str(subform) :
                        self.form_translation[str(pnot)] = (ast.Pnot(subform.accept(self)))
                    else :
                        self.form_translation[str(pnot)] = (ast.Pnot(subform.accept(self))).accept(self)
            elif (isinstance(subform, ast.Max)) :
                left  = ast.Pnot(subform.left)
                right = ast.Pnot(subform.right)
                self.form_translation[str(pnot)] = ast.Min(left.accept(self), right.accept(self))
            elif (isinstance(subform, ast.Min)) :
                left  = ast.Pnot(subform.left)
                right = ast.Pnot(subform.right)
                self.form_translation[str(pnot)] = ast.Max(left.accept(self), right.accept(self))
            elif (isinstance(subform, ast.Pand)) :
                left  = ast.Pnot(subform.left)
                right = ast.Pnot(subform.right)
                self.form_translation[str(pnot)] = ast.Por(left.accept(self), right.accept(self))
            elif (isinstance(subform, ast.Por)) :
                left  = ast.Pnot(subform.left)
                right = ast.Pnot(subform.right)
                self.form_translation[str(pnot)] = ast.Pand(left.accept(self), right.accept(self))
            elif (isinstance(subform, ast.Pimp)) :
                left  = ast.Pnot(ast.Pnot(subform.left))
                right = ast.Pnot(subform.right)
                self.form_translation[str(pnot)] = ast.Pand(left.accept(self), right.accept(self))
            return self.form_translation[str(pnot)]

    def visit_pimplies(self,  pimplies) :
        if str(pimplies) in self.form_translation :
            return self.form_translation[str(pimplies)]
        else :
            self.form_translation[str(pimplies)] = ast.Pimp(pimplies.left.accept(self), pimplies.right.accept(self))
            return self.form_translation[str(pimplies)]

    def visit_land(self, land) :
        if str(land) in self.form_translation :
            return self.form_translation[str(land)]
        else :
            self.form_translation[str(land)] = ast.Land(land.left.accept(self), land.right.accept(self))
            return self.form_translation[str(land)]


    def visit_limplies(self, limplies) :
        if str(limplies) in self.form_translation :
            return self.form_translation[str(limplies)]
        else :
            self.form_translation[str(limplies)] = ast.Limp(limplies.left.accept(self), limplies.right.accept(self))
            return self.form_translation[str(limplies)]


    def visit_lor(self, lor) : 
        if str(lor) in self.form_translation :
            return self.form_translation[str(lor)]
        else :
            self.form_translation[str(lor)] = ast.Lor(lor.left.accept(self), lor.right.accept(self))
            return self.form_translation[str(lor)] 

    def visit_lnot(self, lnot) : 
        if str(lnot) in self.form_translation :
            return self.form_translation[str(lnot)]
        else :
            self.form_translation[str(lnot)] = lnot
            return self.form_translation[str(lnot)] 
    
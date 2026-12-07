import form_visitor as visitor
import gurobipy as gp
from gurobipy import GRB


class GurobiVisitor(visitor.FormVisitor) :

    def __init__(self, model) :
        self.model = model # the scip model
        self.model.Params.NonConvex = 2
        self.model.Params.FeasibilityTol = 1e-8
        self.model.Params.IntFeasTol = 1e-8
        self.vars = {} # a dict to save the vars of the model
        self.is_boolean = {} # a dict to save which subformulas are boolean
        self.number_aux_vars = 0
        self.prop_vars = [] # a list of propositional vars
 
    def visit_var(self, var) :
        if  not (str(var) in self.vars) :
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(var))
            self.vars[str(var)] = newVar
            self.prop_vars.append(str(var))
            self.is_boolean[str(var)] = False
    
    def visit_constant(self, cons) :
        if  not (str(cons) in self.vars) :
            self.is_boolean[str(cons)] = False
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(cons))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(cons)] = newVar
            self.model.addConstr(newVar == eval(str(cons)))
    
    def visit_max(self, max) :
        assert str(max.left) in self.vars, "the left operator is not in the model"
        assert str(max.right) in self.vars, "the right operator is not in the model"
        if not (str(max) in self.vars) :
            self.is_boolean[str(max)] = self.is_boolean[str(max.left)] and self.is_boolean[str(max.right)]
            #newVar =  self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(max))   # the new var for the expression
            newVar =  self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(max)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY,name=auxVarName)
            self.model.addConstr(auxVar >= self.vars[str(max.left)] - self.vars[str(max.right)])
            self.model.addConstr(1 - auxVar >= self.vars[str(max.right)] - self.vars[str(max.left)])
            self.model.addConstr(newVar == auxVar * self.vars[str(max.left)] + (1-auxVar)* self.vars[str(max.right)])
            #self.model.addConstr(newVar == gp.max_(self.vars[str(max.left)], self.vars[str(max.right)]))

    def visit_min(self, min) :
        assert str(min.left) in self.vars, "the left operator is not in the model"
        assert str(min.right) in self.vars, "the right operator is not in the model"
        if not (str(min) in self.vars) :
            self.is_boolean[str(min)] = self.is_boolean[str(min.left)] and self.is_boolean[str(min.right)]
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(min)) # the new var for the expression
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(min)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY,name=auxVarName)
            self.model.addConstr(auxVar >= self.vars[str(min.left)] - self.vars[str(min.right)])
            self.model.addConstr(1 - auxVar >= self.vars[str(min.right)] - self.vars[str(min.left)])
            self.model.addConstr(newVar == auxVar * self.vars[str(min.right)] + (1-auxVar)* self.vars[str(min.left)])

    def new_aux_var(self) : 
        self.number_aux_vars += 1
        return "_x"+str(self.number_aux_vars) # a new auxiliary var is created for decisions and returned

    def visit_pand(self, pand) :
        # we assume that the vars for the left and right are already in the model if not an exception is raised
        assert str(pand.left) in self.vars, "the left operator is not in the model"
        assert str(pand.right) in self.vars, "the right operator is not in the model"
        if not (str(pand) in self.vars) :
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(pand))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(pand)] = newVar
            self.model.addConstr(newVar == self.vars[str(pand.left)] * self.vars[str(pand.right)])
            self.is_boolean[str(pand)] = self.is_boolean[str(pand.left)] and self.is_boolean[str(pand.right)]

    def visit_por(self, por) :
        # we assume that the vars for the left and right are already in the model if not an exception is raised
        assert str(por.left) in self.vars, "the left operator is not in the model"
        assert str(por.right) in self.vars, "the right operator is not in the model"
        if not (str(por) in self.vars) :
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(por))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(por)] = newVar
            self.model.addConstr(newVar == (self.vars[str(por.left)] + self.vars[str(por.right)]) - (self.vars[str(por.left)] * self.vars[str(por.right)]))
            self.is_boolean[str(por)] = self.is_boolean[str(por.left)] and self.is_boolean[str(por.right)]

    def visit_auxnot(self, auxnot) :
        assert str(auxnot.operand) in self.vars, "the operand is not in the model"
        newVar = self.model.addVar(vtype=GRB.BINARY) 
        self.vars[str(pnot)] = newVar
        epsilon  = 1e-5
        self.model.addConstr(self.vars[str(auxnot.operand)] >= epsilon *  newVar)
        self.model.addConstr( newVar  >= self.vars[str(auxnot.operand)])


    def visit_pnot(self, pnot) :
        # we assume that the vars for the left and right are already in the model if not an exception is raised
        assert str(pnot.operand) in self.vars, "the operand is not in the model"
        if not (str(pnot) in self.vars) :
            self.is_boolean[str(pnot)] = self.is_boolean[str(pnot.operand)]
            if  self.is_boolean[str(pnot)] :
                newVar = self.model.addVar(vtype=GRB.CONTINUOUS)
                self.vars[str(pnot)] = newVar
                self.model.addConstr(newVar == 1 - self.vars[str(pnot.operand)])
            else :
                #newVar = self.model.addVar(vtype=GRB.BINARY,name=str(pnot)) # the new var for the expression
                newVar = self.model.addVar(vtype=GRB.BINARY) 
                newVar2 = self.model.addVar(vtype=GRB.CONTINUOUS)
                newVar3 = self.model.addVar(vtype=GRB.CONTINUOUS)
                self.vars[str(pnot)] = newVar # the var for the current formula is added
                epsilon  = 1e-5 
                self.model.addConstr(self.vars[str(pnot.operand)] <= 1 - newVar)
                self.model.addConstr(self.vars[str(pnot.operand)] + newVar  >= epsilon)
            
    def visit_pimplies(self,  pimplies) :
        assert str(pimplies.left) in self.vars, "error constructing the model, the left operator is not in the model"
        assert str(pimplies.right) in self.vars, "error constructing the model, the right operator is not in the model"
        if not (str(pimplies) in self.vars) :
            self.is_boolean[str(pimplies)] = self.is_boolean[str(pimplies.left)] and self.is_boolean[str(pimplies.right)]
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(pimplies)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVarName2 = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY)
            auxVar2 = self.model.addVar(vtype=GRB.CONTINUOUS)
            #self.model.setObjective(auxVar, GRB.MINIMIZE)
            #self.model.addConstr(auxVar >= self.vars[str(pimplies.left)] - self.vars[str(pimplies.right)])
            #self.model.addConstr((1-auxVar) >= self.vars[str(pimplies.right)] - self.vars[str(pimplies.left)])}
            self.model.addGenConstrIndicator(auxVar, True, self.vars[str(pimplies.left)]  >= self.vars[str(pimplies.right)])
            self.model.addGenConstrIndicator(auxVar, False, self.vars[str(pimplies.left)] <= self.vars[str(pimplies.right)])

            self.model.addConstr(newVar >= 1 - auxVar)
            # the correct one is without the epsilon
            self.model.addConstr(auxVar2 * (self.vars[str(pimplies.left)] - self.vars[str(pimplies.right)]) >= auxVar) 
            self.model.addConstr(self.vars[str(pimplies.right)] - (1-auxVar) <= newVar * self.vars[str(pimplies.left)])
            self.model.addConstr(self.vars[str(pimplies.right)] + (1-auxVar) >= newVar * self.vars[str(pimplies.left)])
    
    def visit_land(self, land) :
        assert str(land.left) in self.vars, "error constructing the model, the left operator is not in the model"
        assert str(land.right) in self.vars, "error constructing the model, the right operator is not in the model"
        if not (str(land) in self.vars) :
            self.is_boolean[str(land)] = False
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(land))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(land)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY,name=auxVarName)
            self.model.addConstr(auxVar >= 1 - self.vars[str(land.left)] - self.vars[str(land.right)])
            self.model.addConstr((1-auxVar) >= self.vars[str(land.left)] + self.vars[str(land.right)] - 1)
            self.model.addConstr(newVar ==  (1-auxVar)*(self.vars[str(land.left)] + self.vars[str(land.right)] - 1))

    def visit_limplies(self, limplies) :
        assert str(limplies.left) in self.vars, "error constructing the model, the left operator is not in the model"
        assert str(limplies.right) in self.vars, "error constructing the model, the right operator is not in the model"
        if not (str(limplies) in self.vars) :
            self.is_boolean[str(limplies)] = False
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(limplies))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(limplies)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY,name=auxVarName)
            self.model.addConstr(auxVar     >= self.vars[str(limplies.left)] - self.vars[str(limplies.right)])
            self.model.addConstr((1-auxVar) >= self.vars[str(limplies.right)] - self.vars[str(limplies.left)])
            self.model.addConstr(newVar     == (1-auxVar) + auxVar * (1 - self.vars[str(limplies.left)] + self.vars[str(limplies.right)]))
            #self.model.addConstr(newVar     == auxVar + (1- auxVar)*(1 - self.vars[str(limplies.left)] + self.vars[str(limplies.right)]))

    def visit_lor(self, lor) : 
        assert str(lor.left) in self.vars, "error constructing the model, the left operator is not in the model"
        assert str(lor.right) in self.vars, "error constructing the model, the right operator is not in the model"
        if not (str(lor) in self.vars) :
            self.is_boolean[str(lor)] = False
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(lor))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(lor)] = newVar # the var for the current formula is added
            auxVarName = self.new_aux_var()
            auxVar = self.model.addVar(vtype=GRB.BINARY,name=auxVarName)
            self.model.addConstr(auxVar >= 1 - self.vars[str(lor.left)] - self.vars[str(lor.right)])
            self.model.addConstr((1-auxVar) >= self.vars[str(lor.right)] + self.vars[str(lor.left)] - 1)
            self.model.addConstr(newVar == (1-auxVar) + (auxVar)*(self.vars[str(lor.left)] + self.vars[str(lor.right)]))

    def visit_lnot(self, lnot) : 
        assert str(lnot.operand) in self.vars, "error constructing the model, the left operator is not in the model"
        if not (str(lnot) in self.vars) :
            self.is_boolean[str(lnot)] = False
            #newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1,name=str(lnot))
            newVar = self.model.addVar(vtype=GRB.CONTINUOUS, lb = 0, ub = 1)
            self.vars[str(lnot)] = newVar # the var for the current formula is added
            self.model.addConstr(newVar ==  1 - self.vars[str(lnot.operand)])

    
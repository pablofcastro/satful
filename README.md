# SATFuL: A Simple SAT solver for Fuzzy Logics

SATFuL is a simple solver for fuzzy logis which includes:

* Lukasiewicz logic
* Produc logic
* Godel logic

the tool is completly written in Python and uses MINLP solvers for solving SAT problems for these logics.

# Requirements

You need:

* *Python 3.x*, 
* The *Lark Library*,
* *Gurobi* or *SCIP* to run the tool. 

To install the lark library you can use pip:

```
pip install lark 
```

To install Gurobi you can follows the installation steps described in <https://support.gurobi.com/hc/en-us/articles/360044290292-How-do-I-install-Gurobi-for-Python>. Gurobi provides free academic licenses.

To install SCIP you can use PySCIPOpt: <https://github.com/scipopt/PySCIPOpt>

# Running the tool

The typical command for running the tool is

```
python PL/pfl_sat.py [-g|-s] -i <filename>
```

For instance, you can try:

```
python PL/pfl_sat.py -s -i benchmark/example.txt
```

with option `-g` the tool uses Gurobi to solve the non-linear equations, with option `-s` the tool uses the solver SCIP. T You need to have installed some of these libraries to run the tool. 


# Benchmarks

The folder *benchmarks/* contains several benchmarks for evaluating the performance of the tool. 

See the README.md file there for a detailed set of instructions.

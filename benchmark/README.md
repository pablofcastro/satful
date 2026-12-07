# Product-logic benchmark: random bounded clauses

This folder contains the benchmark used in  to evaluate
SATFuL, a satisfiability solver for product fuzzy logic based on mixed-integer
non-linear programming (MINLP).

Each instance is a set of **bounded clauses** `l <= phi <= u`, where `phi` is a
product-logic formula and `l`, `u` are truth bounds in [0, 1]. An instance is
satisfiable if some assignment of values in [0, 1] to the variables satisfies
every clause.

## Contents

```
benchmark/productRandomClauses/
├── 10vars/   problem0.txt ... problem49.txt  (+ problem0.json ... problem49.json)
├── 20vars/
├── 30vars/
└── 40vars/
```

* 4 sizes × 50 instances = **200 instances**.
* `problemK.txt`: the instance, one clause per line, in SATFuL's plain syntax.
* `problemK.json`: the generator parameters for that instance, including its
  seed, so every instance can be regenerated exactly.

## Clause format

One clause per line. Each line gives the lower bound, the upper bound and the
formula:

Connectives used in the instances:

| Connective | Meaning | Truth function |
|---|---|---|
| strong conjunction | product t-norm | `x * y` |
| strong disjunction | product t-conorm | `x + y - x*y` |
| implication | product residuum | `1` if `x <= y`, else `y / x` |
| negation | Gödel/product negation | `1` if `x = 0`, else `0` |

## How the instances were generated

The instances were produced with `gen_benchmark.py`:

| Parameter | Value |
|---|---|
| variables `n` | 10, 20, 30, 40 |
| clauses per instance `m` | 30 |
| variable occurrences per formula | `n` |
| negation probability | 0.5 (inner nodes and leaves; never at the root) |
| bound grid | multiples of 1/4 |
| genuinely fuzzy clauses | 100% (every clause has `0 < l` and `u < 1`) |
| instances per size | 50 (instance `k` uses seed `base + k`) |

Each clause is built from a random formula and one of **two** hidden random
valuations: the bounds are the nearest grid points strictly below and above the
formula's value under that valuation. The clause is therefore satisfied by one
of the two valuations, but not necessarily the whole instance by either one, so
instances can be satisfiable or unsatisfiable.

To regenerate one size (replace `<base>` by the seed stored in `problem0.json`):

```bash
python3 gen_benchmark.py product -n 40 -m 30 -k 50 --seed <base> \
        -o benchmark/productRandomClauses/40vars
```

### Why every clause is genuinely fuzzy

Without truth constants, clauses with lower bounds only (`u = 1`) reduce
product-logic satisfiability to classical SAT: mapping every positive value to 1
preserves which formulas are positive. Requiring `0 < l` and `u < 1` in every
clause rules out Boolean assignments, so the instances really test reasoning
over [0, 1].

## Satisfiability status

Determined with Yices (exact arithmetic). The one instance on which Yices times
out (`10vars/problem1.txt`) is reported unsatisfiable by every other tool.

| Variables | SAT | UNSAT |
|---|---|---|
| 10 | 12 | 38 |
| 20 | 22 | 28 |
| 30 | 32 | 18 |
| 40 | 34 | 16 |
| **Total** | **100** | **100** |

## Running the experiments

From the SATFuL source folder (`PL/`):

```bash
# one instance (Gurobi back end, negation-pushing rewriting, verbose output)
python3 pfl_sat.py -g -o -v -i ../benchmark/productRandomClauses/40vars/problem0.txt

# whole benchmark: Gurobi, SCIP and Yices, each without and with the rewriting
python3 run_benchmark.py -g -product && python3 run_benchmark.py -g -product -opt
python3 run_benchmark.py -s -product && python3 run_benchmark.py -s -product -opt
python3 run_benchmark.py -y -product && python3 run_benchmark.py -y -product -opt
```

Results are written to `GurobiResults/`, `ScipResults/` and `YicesResults/` as
`results-[opt-]product-<solver>-<n>vars.csv`; `cactus_plot.py` and
`scatter_plot_prod.py` produce the figures and summary statistics of the paper.
The timeout is 300 s per instance.

## Citation

If you use this benchmark, please cite it the repo. Or the incoming paper.

## License

CC BY 4.0

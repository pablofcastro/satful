"""
A simple script to produce the scatter plots of the benchmark for Luk logic
for FuzzyDL or FuzzySAT
"""
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import sys
import matplotlib.cm as cm
import matplotlib.colors as mcolorsimport 
import seaborn as sns

other = sys.argv[1]

dfs_satful = [] # we create a list of df one per each instance
for i in [0,1,2,3] :
    df = pd.read_csv(f"GurobiResults/results-{i+1}0vars.csv")
    df['num_vars'] = 10 + (10*i) 
    dfs_satful.append(df)

df_satful = pd.concat(dfs_satful)

if other == "fuzzysat" : 
    # results for fuzzysat
    other_folder = "FuzzySAT"
if other == "fuzzydl" :
    # results for fuzzydl
    other_folder = "FuzzyDL"
if other == "yices" : 
    other_folder = "Yices"

dfs_other = []
for i in [0,1,2,3] :
    if other == "fuzzysat":
        df = pd.read_csv(f"FuzzySAT/results-{i+1}0vars.csv")
        df['num_vars'] = 10 + (10*i) 
        dfs_other.append(df)
    elif other == "yices" :
        df = pd.read_csv(f"Yices/results-yices{i+1}0vars.csv")
        df['num_vars'] = 10 + (10*i) 
        dfs_other.append(df)
    elif other == "fuzzydl" :
        df = pd.read_csv(f"{other_folder}/results-fuzzydl+{i+1}0vars-luk.csv")
        df['num_vars'] = 10 + (10*i) 
        dfs_other.append(df)
    else :
        print(other)
        sys.exit("Error in the parameter!")

# info is standarized
for df in dfs_other :
    if other == "fuzzysat" :
        df.loc[df['result']=="TO",["time"]] = df["time"] * 1000
        df["time"] = df["time"] / 1000

df_other = pd.concat(dfs_other)

# all the results for fuzzysat are merged
#df_other = pd.concat([df_10vars_other, df_20vars_other, df_30vars_other, df_40vars_other])

dfs_scip = []
# scip results
for i in [0,1,2,3] :
    df = pd.read_csv(f"ScipResults/results-{i+1}0vars.csv")
    df['num_vars'] = 10 + (10*i) 
    dfs_scip.append(df)


df_scip = pd.concat(dfs_scip)

#for i in [0,1,2,3] :
#cmap_recortado = plt.get_cmap('viridis')(np.linspace(0, 0.8, 256))
#new_cmap = mcolors.ListedColormap(cmap_recortado)
#norm = mcolors.Normalize(vmin=10, vmax=40) # Ajusta vmin/vmax a tus variables
#mapper = cm.ScalarMappable(norm=norm, cmap=new_cmap)
merged_pds = []
merged_pds.append(pd.merge(df_other, df_satful, on='file', how='inner')) 
#print(merged_pds[0].to_string())
#print(df_satful['time'].describe())
#print(df_other['time'].describe())
#df = pd.merge(df_other, df_satful, on='file', how='inner')
#print(df[df['num_vars_y'] == df['num_vars_x']].to_string())
#print(pd.merge(df_other, df_satful, on='file', how='inner')[merged['num_vars_y'] == merged['num_vars_x']].to_string())
merged_pds.append(pd.merge(df_other, df_scip, on='file', how='inner'))
for merged,case in zip(merged_pds,["SATFuL(Gurobi)"]) :
    # 1. Verification of Coincidence
    df = merged[merged['num_vars_y'] == merged['num_vars_x']]
    print(df.to_string())
    mismatch_count = (df['result_x'] != df['result_y']).sum()
    coincidence_rate = (1 - mismatch_count / len(df)) * 100

    # 2. Performance Analysis
    df['speedup'] = df['time_x'] / df['time_y']
    avg_speedup = df['speedup'].mean()

    if other == "yices" :
        other_label = "Yices"
    elif other == "fuzzydl" :
        other_label = "fuzzyDL(Gurobi)"
    # 3. Graphics
    # Create Plot 1: Performance by Variable Size
    plt.figure(figsize=(10, 6))
    sns.scatterplot(data=df, x='time_x', y='time_y', hue='num_vars_x', palette='viridis', alpha=0.7, s=80)
    max_val = max(df['time_x'].max(), df['time_y'].max()) * 1.1
    plt.plot([0, max_val], [0, max_val], 'k--', alpha=0.5)
    plt.title('', fontsize=14)
    plt.xlabel(f'{other} Time (s)', fontsize=12)
    plt.ylabel('SATFuL(Gurobi) Time (s)', fontsize=12)
    plt.legend(title='Variables')
    plt.savefig(f'{case}-vs-{other_label}-vars.png')
    plt.close()

    # Create Plot 2: Performance by SAT/UNSAT Distinction
    plt.figure(figsize=(10, 6))
    df_sat = df[df['result_x'] == 'SAT']
    df_unsat = df[df['result_x'] == 'UNSAT']
    # Plot SAT: Green circles ('o')
    plt.scatter(df_sat['time_x'], df_sat['time_y'], color='#2ca02c', marker='o', label='SAT', alpha=0.7, s=100, edgecolors='w')

    # Plot UNSAT: Red crosses ('x')
    plt.scatter(df_unsat['time_x'], df_unsat['time_y'], color='#d62728', marker='x', label='UNSAT', alpha=0.7, s=100)
    plt.plot([0, max_val], [0, max_val], 'k--', alpha=0.5)
    plt.title('', fontsize=14)
    plt.xlabel(f'{other} Time (s)', fontsize=12)
    plt.ylabel('SATFuL(Gurobi) Time (s)', fontsize=12)
    plt.legend(title='Result')
    plt.savefig(f'{case}-vs-{other_label}-sat.png')
    plt.close()

    # Summary Table
    summary = df.groupby('num_vars_x').agg({
    'time_x': ['mean', 'max'],
    'time_y': ['mean', 'max'],
    'speedup': 'mean'
    }).round(3)

    # 2. Global numbers (sin agrupar)
    total_average_x = df['time_x'].mean()
    total_average_y = df['time_y'].mean()
    max_speedup_overall = df['speedup'].max()

    # Show results
    print("Summary:")
    print(summary)
    print(f"\nCoincidence Rate:{coincidence_rate}")
    print(f"\nAverage Speedup: {avg_speedup:.3f} x")
    print(f"\nMedian Total Solver X: {total_average_x:.3f} s")
    print(f"Median Total Solver Y: {total_average_y:.3f} s")
    print(f"Speedup Global Maximum: {max_speedup_overall:.3f}x")
    print(summary)

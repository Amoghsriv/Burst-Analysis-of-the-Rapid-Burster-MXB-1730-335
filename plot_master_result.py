import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

print("Starting final analysis of master_results.csv...")

# --- CONFIGURATION ---
input_filename = 'master_results.csv'
output_filename = 'hardness_intensity_diagram.png'

# --- 1. LOAD THE MASTER DATASET ---
try:
    df = pd.read_csv(input_filename)
    print(f"Successfully loaded {len(df)} total fits from {input_filename}.")
except FileNotFoundError:
    print(f"ERROR: '{input_filename}' not found! Please run the combine_results.py script first.")
    exit()

# --- 2. FILTER OUT ANY REMAINING PROBLEMATIC FITS ---
# This is a good practice to ensure the final plot is clean.
original_count = len(df)
filtered_df = df.copy()

# Condition 1: Photon index must be physically plausible (e.g., > 0)
filtered_df = filtered_df[filtered_df['PhoIndex'] > 0]

# Condition 2: Errors should not be enormous (unconstrained fit)
# Added a check to prevent division by zero for nH
filtered_df = filtered_df[filtered_df['nH'] != 0]
filtered_df = filtered_df[np.abs(filtered_df['nH_err'] / filtered_df['nH']) < 1.0]
filtered_df = filtered_df[np.abs(filtered_df['PhoIndex_err'] / filtered_df['PhoIndex']) < 1.0]

# Condition 3: Goodness-of-fit must be reasonable.
filtered_df['chi2_nu'] = filtered_df['Chi2'] / filtered_df['dof']
filtered_df = filtered_df[filtered_df['chi2_nu'] < 1.5]

print(f"Kept {len(filtered_df)} well-behaved fits out of {original_count} for the final plot.")

# --- 3. CREATE THE HARDNESS-INTENSITY DIAGRAM (HID) ---
plt.figure(figsize=(10, 8))

# Intensity (Flux) on the x-axis
x_data = filtered_df['norm']
x_err = filtered_df['norm_err']

# Hardness (Photon Index) on the y-axis
y_data = filtered_df['PhoIndex']
y_err = filtered_df['PhoIndex_err']

# Create the plot with error bars for a professional look
plt.errorbar(x_data, y_data, xerr=x_err, yerr=y_err,
             fmt='o', color='darkcyan', markersize=4, alpha=0.5,
             ecolor='lightgray', elinewidth=1, capsize=0)

# --- 4. FORMAT AND SAVE THE PLOT ---
plt.xscale('log') # Intensity often spans orders of magnitude, so a log scale is essential
plt.xlabel('Intensity (Powerlaw Normalization)')
plt.ylabel('Hardness (Photon Index)')
plt.title('Hardness-Intensity Diagram (All Observations)')

# Invert the y-axis, as is standard for HIDs (harder spectra are at the top)
plt.gca().invert_yaxis()
plt.grid(True, linestyle='--', alpha=0.5)

plt.savefig(output_filename, dpi=150)
print(f"\n✅ Final plot saved successfully as '{output_filename}'")
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

print("Starting correlation analysis of master_results.csv...")

# --- CONFIGURATION ---
input_filename = 'master_results.csv'
output_filename = 'parameter_correlations_enhanced.png'

# --- 1. LOAD THE MASTER DATASET ---
try:
    df = pd.read_csv(input_filename)
    print(f"Successfully loaded {len(df)} total fits from {input_filename}.")
except FileNotFoundError:
    print(f"ERROR: '{input_filename}' not found! Please run the combine_results.py script first.")
    exit()

# --- 2. FILTER OUT PROBLEMATIC FITS ---
original_count = len(df)
filtered_df = df.copy()

# Apply the same robust filtering
filtered_df = filtered_df[filtered_df['PhoIndex'] > 0]
filtered_df = filtered_df[filtered_df['nH'] != 0]
filtered_df = filtered_df[np.abs(filtered_df['nH_err'] / filtered_df['nH']) < 1.0]
filtered_df = filtered_df[np.abs(filtered_df['PhoIndex_err'] / filtered_df['PhoIndex']) < 1.0]
filtered_df['chi2_nu'] = filtered_df['Chi2'] / filtered_df['dof']
filtered_df = filtered_df[filtered_df['chi2_nu'] < 1.5]

print(f"Kept {len(filtered_df)} well-behaved fits out of {original_count} for the final plot.")


# --- 3. SEPARATE DATA INTO STATES FOR PLOTTING ---
# Create a new column 'state' based on the identifier string
filtered_df['state'] = np.where(filtered_df['Identifier'].str.contains('persistent'), 'Persistent', 'Burst')

burst_data = filtered_df[filtered_df['state'] == 'Burst']
persistent_data = filtered_df[filtered_df['state'] == 'Persistent']


# --- 4. CREATE A SINGLE MULTI-PANEL PLOT ---
# Create a figure with 2 subplots stacked vertically
fig, axes = plt.subplots(2, 1, figsize=(10, 10))

# --- PLOT 1: Hardness vs. Intensity (The HID) ---
# Plot Burst data
axes[0].errorbar(burst_data['norm'], burst_data['PhoIndex'],
                 xerr=burst_data['norm_err'], yerr=burst_data['PhoIndex_err'],
                 fmt='o', color='darkcyan', markersize=5, alpha=0.7, label='Burst',
                 ecolor='lightgray', elinewidth=1, capsize=0, zorder=10)
# Plot Persistent data
axes[0].errorbar(persistent_data['norm'], persistent_data['PhoIndex'],
                 xerr=persistent_data['norm_err'], yerr=persistent_data['PhoIndex_err'],
                 fmt='s', color='orangered', markersize=5, alpha=0.8, label='Persistent',
                 ecolor='lightgray', elinewidth=1, capsize=0, zorder=10)

axes[0].set_xscale('log')
axes[0].set_ylabel('Hardness (Photon Index)')
axes[0].set_title('Spectral Hardness vs. Flux')
axes[0].invert_yaxis() # Standard for HIDs
axes[0].grid(True, linestyle='--', alpha=0.5)
axes[0].legend()
# Set limits to focus on the main data cloud
axes[0].set_xlim(1e-2, 1e2)
axes[0].set_ylim(4.0, 0.5)


# --- PLOT 2: Absorption vs. Intensity ---
# Plot Burst data
axes[1].errorbar(burst_data['norm'], burst_data['nH'],
                 xerr=burst_data['norm_err'], yerr=burst_data['nH_err'],
                 fmt='o', color='darkcyan', markersize=5, alpha=0.7, label='Burst',
                 ecolor='lightgray', elinewidth=1, capsize=0, zorder=10)
# Plot Persistent data
axes[1].errorbar(persistent_data['norm'], persistent_data['nH'],
                 xerr=persistent_data['norm_err'], yerr=persistent_data['nH_err'],
                 fmt='s', color='orangered', markersize=5, alpha=0.8, label='Persistent',
                 ecolor='lightgray', elinewidth=1, capsize=0, zorder=10)

axes[1].set_xscale('log')
axes[1].set_xlabel('Intensity (Powerlaw Normalization)')
axes[1].set_ylabel('Absorption nH ($10^{22}$ cm$^{-2}$)')
axes[1].set_title('Absorption vs. Flux')

# Add a line for the average nH to guide the eye
avg_nh = filtered_df['nH'].mean()
axes[1].axhline(avg_nh, color='red', linestyle='--', label=f'Average nH = {avg_nh:.2f}')
axes[1].legend()
axes[1].grid(True, linestyle='--', alpha=0.5)
# Set limits to focus on the physically plausible absorption values
axes[1].set_xlim(1e-2, 1e2)
axes[1].set_ylim(0, 10)


# --- 5. FINALIZE AND SAVE THE PLOT ---
fig.suptitle('Correlation of Spectral Parameters with Flux (All Observations)', fontsize=16)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig(output_filename, dpi=150)

print(f"\n✅ Enhanced correlation plot saved successfully as '{output_filename}'")


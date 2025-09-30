import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os
import re

print("Starting time-evolution analysis of all observations...")

# --- ❗ IMPORTANT CONFIGURATION ❗ ---
# You MUST set this path to the directory containing your GTI text files.
GTI_TABLES_DIR = "/home/amoghsriv/heasoft/scripts"

# Input and Output filenames
input_filename = 'master_results.csv'
output_filename = 'spectral_time_evolution_all_obs.png'


# --- 1. LOAD AND FILTER THE MASTER DATASET ---
try:
    df = pd.read_csv(input_filename)
    print(f"Successfully loaded {len(df)} total fits from {input_filename}.")
except FileNotFoundError:
    print(f"ERROR: '{input_filename}' not found! Please run the combine_results.py script first.")
    exit()

# Apply robust filtering with additional outlier removal
filtered_df = df.copy()
print(f"Initial dataset: {len(filtered_df)} fits")

# Basic quality cuts
filtered_df = filtered_df[filtered_df['PhoIndex'] > 0]
filtered_df = filtered_df[filtered_df['nH'] != 0]
filtered_df = filtered_df[np.abs(filtered_df['nH_err'] / filtered_df['nH']) < 1.0]
filtered_df = filtered_df[np.abs(filtered_df['PhoIndex_err'] / filtered_df['PhoIndex']) < 1.0]
filtered_df['chi2_nu'] = filtered_df['Chi2'] / filtered_df['dof']
filtered_df = filtered_df[filtered_df['chi2_nu'] < 1.5]
print(f"After quality cuts: {len(filtered_df)} fits")

# Remove extreme outliers (likely bad fits)
# These thresholds are based on physical expectations for X-ray burst spectra
filtered_df = filtered_df[filtered_df['nH'] < 15.0]  # Galactic column shouldn't exceed ~15
filtered_df = filtered_df[filtered_df['PhoIndex'] < 5.0]  # Very soft spectra are suspicious
filtered_df = filtered_df[filtered_df['norm'] < 50.0]  # Extremely high normalizations are suspect
print(f"After outlier removal: {len(filtered_df)} fits")
print(f"Processing {len(filtered_df)} well-behaved fits.")


# --- 2. PARSE ALL GTI TEXT TABLES TO CREATE A TIME LOOKUP DATABASE ---
print("Parsing GTI text tables to build a time database...")
time_lookup = {}
unique_obsids_from_df = filtered_df['OBSID'].unique()

def format_identifier_from_text(segment_name):
    """Converts a segment name from the text file to a standardized identifier key."""
    # Remove leading/trailing whitespace and dashes
    name = segment_name.strip().lstrip('- ').strip()
    # Skip "(Full)" entries entirely - we only want bins and persistent periods
    if '(Full)' in name:
        return None
    # Normalize the format: lowercase and standardize spacing
    name = re.sub(r'\s+', ' ', name.lower())
    return name

for obsid in unique_obsids_from_df:
    gti_table_path = os.path.join(GTI_TABLES_DIR, f"gti_tables_{obsid}.txt")
    obs_times = {}
    try:
        with open(gti_table_path, 'r') as f:
            for line in f:
                # Match lines with two timestamps at the end
                match = re.search(r'([\d\.]+)\s+([\d\.]+)\s*$', line)
                if match:
                    start_time = float(match.group(1))
                    end_time = float(match.group(2))
                    # Everything before the timestamps is the segment name
                    segment_name = line[:match.start()].strip()
                    
                    if segment_name:
                        key = format_identifier_from_text(segment_name)
                        # Only add if key is not None (i.e., not a "(Full)" entry)
                        if key is not None:
                            obs_times[key] = (start_time, end_time)
        time_lookup[obsid] = obs_times
        print(f"  Loaded {len(obs_times)} segments for OBSID {obsid}")
    except FileNotFoundError:
        print(f"Warning: Could not find GTI table for OBSID {obsid} at '{gti_table_path}'")

print("Finished building time database.")

# --- 3. MATCH RESULTS TO TIMES FROM THE DATABASE (IMPROVED LOGIC) ---
times = []
print("Matching spectral fits to timestamps...")

def format_identifier_from_csv(identifier_string):
    """Converts a complex identifier from the CSV to a standardized key for lookup."""
    # Handle special case: burst_X_bin_persistent_before_X or burst_X_persistent_before_burst_X
    # These should map to "persistent before burst X"
    persistent_match = re.match(r'burst_(\d+)(?:_bin)?_persistent_before(?:_burst)?_(\d+)', identifier_string)
    if persistent_match and persistent_match.group(1) == persistent_match.group(2):
        return f"persistent before burst {persistent_match.group(1)}"
    
    # Convert underscores to spaces
    name = identifier_string.replace('_', ' ')
    # Normalize spacing and lowercase
    name = re.sub(r'\s+', ' ', name.lower().strip())
    return name

matched_count = 0
unmatched_examples = []

for index, row in filtered_df.iterrows():
    obsid = row['OBSID']
    identifier = row['Identifier']
    
    lookup_key = format_identifier_from_csv(identifier)
    time_tuple = time_lookup.get(obsid, {}).get(lookup_key)

    if time_tuple:
        start_time, stop_time = time_tuple
        mid_time = (start_time + stop_time) / 2.0
        times.append(mid_time)
        matched_count += 1
    else:
        times.append(np.nan)
        # Store first 5 unmatched examples for debugging
        if len(unmatched_examples) < 5:
            unmatched_examples.append((obsid, identifier, lookup_key))

print(f"Successfully matched {matched_count} out of {len(filtered_df)} fits to timestamps.")

if unmatched_examples:
    print("\nFirst few unmatched identifiers (for debugging):")
    for obsid, orig, key in unmatched_examples:
        print(f"  OBSID {obsid}: '{orig}' → lookup key: '{key}'")
        # Show available keys for this obsid
        available = list(time_lookup.get(obsid, {}).keys())[:3]
        if available:
            print(f"    Available keys sample: {available}")

# Add the extracted times as a new column
filtered_df['met_time'] = times
filtered_df = filtered_df.dropna(subset=['met_time'])

if len(filtered_df) == 0:
    print("\nERROR: Could not successfully calculate times for any fits. No plot will be generated.")
    print("This might be due to a mismatch between CSV identifiers and GTI table segment names.")
    exit()

# Convert Mission Elapsed Time (MET) to a more readable format
t0 = filtered_df['met_time'].min()
filtered_df['time_days'] = (filtered_df['met_time'] - t0) / 86400.0 # Seconds to days
print(f"Successfully calculated times for {len(filtered_df)} fits.")

# --- DIAGNOSTIC OUTPUT ---
print("\n--- Data Quality Check ---")
print(f"Normalization range: {filtered_df['norm'].min():.2e} to {filtered_df['norm'].max():.2e}")
print(f"Photon Index range: {filtered_df['PhoIndex'].min():.2f} to {filtered_df['PhoIndex'].max():.2f}")
print(f"nH range: {filtered_df['nH'].min():.2f} to {filtered_df['nH'].max():.2f}")

# Check for extreme outliers
norm_outliers = filtered_df[filtered_df['norm'] > filtered_df['norm'].median() * 100]
phoindex_outliers = filtered_df[(filtered_df['PhoIndex'] > 5) | (filtered_df['PhoIndex'] < 1)]
nh_outliers = filtered_df[filtered_df['nH'] > filtered_df['nH'].median() * 5]

if len(norm_outliers) > 0:
    print(f"\n⚠️  Found {len(norm_outliers)} extreme normalization outliers:")
    for _, row in norm_outliers.head(3).iterrows():
        print(f"   OBSID {row['OBSID']}, {row['Identifier']}: norm={row['norm']:.2e}")

if len(phoindex_outliers) > 0:
    print(f"\n⚠️  Found {len(phoindex_outliers)} unusual photon index values:")
    for _, row in phoindex_outliers.head(3).iterrows():
        print(f"   OBSID {row['OBSID']}, {row['Identifier']}: Γ={row['PhoIndex']:.2f}")

if len(nh_outliers) > 0:
    print(f"\n⚠️  Found {len(nh_outliers)} high absorption outliers:")
    for _, row in nh_outliers.head(3).iterrows():
        print(f"   OBSID {row['OBSID']}, {row['Identifier']}: nH={row['nH']:.2f}")
print("--- End Data Quality Check ---\n")

# Identify burst vs persistent observations
filtered_df['is_burst'] = ~filtered_df['Identifier'].str.contains('persistent', case=False)

# --- 4. CREATE THE TIME EVOLUTION PLOT ---
unique_obsids = sorted(filtered_df['OBSID'].unique())
colors = plt.cm.tab10(np.linspace(0, 1, len(unique_obsids)))
obsid_color_map = dict(zip(unique_obsids, colors))

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
fig, axes = plt.subplots(3, 1, figsize=(18, 14), sharex=True)
fig.patch.set_facecolor('white')

# Plot each OBSID with different markers for burst vs persistent
for obsid, group in filtered_df.groupby('OBSID'):
    color = obsid_color_map.get(obsid, 'gray')
    
    # Separate burst and persistent data
    burst_data = group[group['is_burst']]
    persistent_data = group[~group['is_burst']]
    
    # Plot bursts
    if len(burst_data) > 0:
        axes[0].errorbar(burst_data['time_days'], burst_data['norm'], 
                        yerr=burst_data['norm_err'],
                        fmt='o', color=color, markersize=6, alpha=0.7, 
                        label=f'{obsid} (burst)' if len(persistent_data) > 0 else obsid,
                        ecolor=color, elinewidth=1.5, capsize=2, capthick=1.5)
        axes[1].errorbar(burst_data['time_days'], burst_data['PhoIndex'], 
                        yerr=burst_data['PhoIndex_err'],
                        fmt='o', color=color, markersize=6, alpha=0.7,
                        ecolor=color, elinewidth=1.5, capsize=2, capthick=1.5)
        axes[2].errorbar(burst_data['time_days'], burst_data['nH'], 
                        yerr=burst_data['nH_err'],
                        fmt='o', color=color, markersize=6, alpha=0.7,
                        ecolor=color, elinewidth=1.5, capsize=2, capthick=1.5)
    
    # Plot persistent emission with different markers
    if len(persistent_data) > 0:
        axes[0].errorbar(persistent_data['time_days'], persistent_data['norm'], 
                        yerr=persistent_data['norm_err'],
                        fmt='s', color=color, markersize=5, alpha=0.5,
                        label=f'{obsid} (persistent)',
                        ecolor=color, elinewidth=1, capsize=2, capthick=1)
        axes[1].errorbar(persistent_data['time_days'], persistent_data['PhoIndex'], 
                        yerr=persistent_data['PhoIndex_err'],
                        fmt='s', color=color, markersize=5, alpha=0.5,
                        ecolor=color, elinewidth=1, capsize=2, capthick=1)
        axes[2].errorbar(persistent_data['time_days'], persistent_data['nH'], 
                        yerr=persistent_data['nH_err'],
                        fmt='s', color=color, markersize=5, alpha=0.5,
                        ecolor=color, elinewidth=1, capsize=2, capthick=1)

# --- 5. FORMAT AND SAVE THE PLOT ---
# Top panel: Flux
axes[0].set_ylabel('Normalization (Flux)', fontsize=14, fontweight='bold')
axes[0].set_yscale('log')
axes[0].set_title('Spectral Evolution of X-ray Bursts Across All Observations', 
                  fontsize=16, fontweight='bold', pad=20)
axes[0].grid(True, linestyle='--', alpha=0.3, linewidth=0.8)
axes[0].legend(title="OBSID", fontsize=9, title_fontsize=10, 
              loc='upper left', ncol=2, framealpha=0.9)
axes[0].tick_params(labelsize=11)

# Middle panel: Hardness
axes[1].set_ylabel('Photon Index Γ', fontsize=14, fontweight='bold')
axes[1].invert_yaxis()
axes[1].set_title('Spectral Hardness Evolution (↑ = Harder Spectrum)', 
                  fontsize=14, fontweight='bold', pad=15)
axes[1].grid(True, linestyle='--', alpha=0.3, linewidth=0.8)
axes[1].tick_params(labelsize=11)

# Add hardness interpretation zones
y_min, y_max = axes[1].get_ylim()
if y_max > 3:  # Only if we have soft spectra
    axes[1].axhspan(3, y_max, alpha=0.05, color='blue', zorder=0)
    axes[1].text(0.02, 0.95, 'Soft', transform=axes[1].transAxes, 
                fontsize=10, va='top', alpha=0.5)
if y_min < 2:  # Only if we have hard spectra
    axes[1].axhspan(y_min, 2, alpha=0.05, color='red', zorder=0)
    axes[1].text(0.02, 0.05, 'Hard', transform=axes[1].transAxes, 
                fontsize=10, va='bottom', alpha=0.5)

# Bottom panel: Absorption
axes[2].set_xlabel('Time Since First Observation (Days)', fontsize=14, fontweight='bold')
axes[2].set_ylabel('nH (10²² cm⁻²)', fontsize=14, fontweight='bold')
axes[2].set_title('Hydrogen Column Density Evolution', fontsize=14, fontweight='bold', pad=15)
axes[2].grid(True, linestyle='--', alpha=0.3, linewidth=0.8)
axes[2].tick_params(labelsize=11)

# Add average line and confidence band
avg_nh = filtered_df['nH'].mean()
std_nh = filtered_df['nH'].std()
axes[2].axhline(avg_nh, color='darkred', linestyle='--', linewidth=2, 
               label=f'Mean = {avg_nh:.2f} ± {std_nh:.2f}', zorder=5)
axes[2].axhspan(avg_nh - std_nh, avg_nh + std_nh, alpha=0.1, color='red', zorder=0)
axes[2].legend(fontsize=11, loc='upper right', framealpha=0.9)

# Add vertical lines to separate observation epochs if there's a large gap
time_gaps = np.diff(sorted(filtered_df['time_days'].unique()))
if len(time_gaps) > 0 and np.max(time_gaps) > 100:  # If gap > 100 days
    sorted_times = sorted(filtered_df['time_days'].unique())
    gap_idx = np.argmax(time_gaps)
    gap_center = (sorted_times[gap_idx] + sorted_times[gap_idx + 1]) / 2
    for ax in axes:
        ax.axvline(gap_center, color='gray', linestyle=':', linewidth=2, alpha=0.5)
        ax.text(gap_center, 0.98, 'Observation Gap', transform=ax.get_xaxis_transform(),
               ha='center', va='top', fontsize=9, alpha=0.6, rotation=90)

plt.tight_layout()
plt.savefig(output_filename, dpi=200, bbox_inches='tight', facecolor='white')

print(f"\n✅ Time evolution plot saved successfully as '{output_filename}'")
print(f"Plotted {len(filtered_df)} data points across {len(unique_obsids)} observations.")
print(f"  - Burst observations: {filtered_df['is_burst'].sum()}")
print(f"  - Persistent emission: {(~filtered_df['is_burst']).sum()}")
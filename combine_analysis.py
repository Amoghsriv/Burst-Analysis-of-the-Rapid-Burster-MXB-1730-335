import pandas as pd
import glob
import os

print("Starting to combine all fit summary files...")

# --- CONFIGURATION ---
output_filename = 'master_results.csv'

# --- SCRIPT LOGIC ---
# Find all files matching the pattern 'fit_summary_*.txt' in all subdirectories
summary_files = glob.glob('**/fit_summary_*.txt', recursive=True)

if not summary_files:
    print("ERROR: No 'fit_summary_*.txt' files found in any subdirectories.")
    print("Please ensure this script is run from a directory containing your OBSID folders.")
    exit()

print(f"Found {len(summary_files)} summary files to combine.")

all_data = []
for f in summary_files:
    try:
        # --- CORRECTED LOGIC ---
        # Extract the OBSID from the top-level directory path.
        # This is more robust for the user's file structure.
        # e.g., for a path like '1200100107/xti/event_cl/fit_summary_....txt',
        # this will correctly extract '1200100107'.
        obsid = f.split(os.sep)[0]

        # Check if the extracted obsid looks like a number (a simple validation)
        if not obsid.isdigit():
             print(f"Warning: Skipping file '{f}' because the top-level directory '{obsid}' does not look like an OBSID.")
             continue

        df = pd.read_csv(f, sep=r'\s+')
        df['OBSID'] = obsid
        all_data.append(df)
    except Exception as e:
        print(f"Warning: Could not process file {f}. Error: {e}")

# Combine all individual dataframes into one master dataframe
if all_data:
    master_df = pd.concat(all_data, ignore_index=True)
    # Save the final combined data to a CSV file
    master_df.to_csv(output_filename, index=False)
    print(f"\n✅ Successfully combined all results into '{output_filename}'.")
    print(f"Total number of fits in master file: {len(master_df)}")
else:
    print("\nNo valid data was found to combine. Master file not created.")


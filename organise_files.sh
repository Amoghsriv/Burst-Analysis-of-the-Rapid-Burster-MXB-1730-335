#!/bin/bash

# Set this to the path containing all your OBSID folders (e.g., 1200100105, 1200100110, etc.)
BASE_DIR="/home/amoghsriv/heasoft/clean_datafiles"

# Loop over all OBSID directories inside BASE_DIR
for OBSID_DIR in "$BASE_DIR"/*; do
    # Skip if not a directory
    [ -d "$OBSID_DIR" ] || continue

    echo "Processing: $OBSID_DIR"

    EVENT_CL_DIR="$OBSID_DIR/xti/event_cl"

    # Create xti/event_cl directory if it doesn't exist
    mkdir -p "$EVENT_CL_DIR"

    # Move all *_ufa.evt files into xti/event_cl
    mv "$OBSID_DIR"/*_ufa.evt "$EVENT_CL_DIR/" 2>/dev/null

    # Optionally also move *_cl.evt files if they're still in root dir
    mv "$OBSID_DIR"/*_cl.evt "$EVENT_CL_DIR/" 2>/dev/null

    echo "  -> UFA and CL files moved to $EVENT_CL_DIR"
done

echo "Done."


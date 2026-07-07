import pandas as pd
import numpy as np
import os
from shapely.geometry import Polygon
from shapely.ops import nearest_points


import sys

LANE_NAME = sys.argv[1]

INPUT_FILE = rf"Geometry_Data\{LANE_NAME}_Geometry.xlsx"

OUTPUT_FOLDER = "LTE_Data"
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

OUTPUT_FILE = os.path.join(
    OUTPUT_FOLDER,
    f"{LANE_NAME}_LTE.xlsx"
)
# ============================================================
# LOAD GEOMETRY
# ============================================================

def load_geometry():

    print("\\nReading Geometry File...")

    df = pd.read_excel(INPUT_FILE)

    print(f"Rows Loaded : {len(df)}")

    return df


# ============================================================
# CREATE VEHICLE POLYGON
# ============================================================

def create_vehicle_polygon(row):

    return Polygon([
        (row["FL_X"], row["FL_Y"]),
        (row["FR_X"], row["FR_Y"]),
        (row["RR_X"], row["RR_Y"]),
        (row["RL_X"], row["RL_Y"])
    ])


# ============================================================
# ANALYZE VEHICLE PAIR
# ============================================================

def analyze_vehicle_pair(observed_row, neighbor_row):

    result = {}

    result["Observed_ID"] = observed_row["Track ID"]
    result["Neighbor_ID"] = neighbor_row["Track ID"]

    observed_polygon = create_vehicle_polygon(observed_row)
    neighbor_polygon = create_vehicle_polygon(neighbor_row)

    p_obs, p_nei = nearest_points(
        observed_polygon,
        neighbor_polygon
    )

    result["Gap"] = observed_polygon.distance(neighbor_polygon)

    result["Observed_X"] = p_obs.x
    result["Observed_Y"] = p_obs.y

    result["Neighbor_X"] = p_nei.x
    result["Neighbor_Y"] = p_nei.y

    return result


# ============================================================
# GLOBAL -> LOCAL
# ============================================================

def transform_to_local(observed_row, result):

    dx = result["Neighbor_X"] - observed_row["Centroid_X"]
    dy = result["Neighbor_Y"] - observed_row["Centroid_Y"]

    hx = observed_row["Heading_X"]
    hy = observed_row["Heading_Y"]

    result["Longitudinal_Offset"] = dx*hx + dy*hy
    result["Lateral_Offset"] = dx*hy - dy*hx

    return result


# ============================================================
# RECTANGULAR SECTOR CLASSIFICATION
# ============================================================

def determine_sector(observed_row, result):

    L = observed_row["Length"]/2
    W = observed_row["Width"]/2

    x = result["Longitudinal_Offset"]
    y = result["Lateral_Offset"]

    if x > L and abs(y) <= W:
        sector = "Front"
    elif x < -L and abs(y) <= W:
        sector = "Rear"
    elif abs(x) <= L and y < -W:
        sector = "Left"
    elif abs(x) <= L and y > W:
        sector = "Right"
    elif x > L and y < -W:
        sector = "Front_Left"
    elif x > L and y > W:
        sector = "Front_Right"
    elif x < -L and y < -W:
        sector = "Rear_Left"
    elif x < -L and y > W:
        sector = "Rear_Right"
    else:
        sector = "Overlap"

    result["Sector"] = sector

    return result


# ============================================================
# INITIALIZE LTE RECORD
# ============================================================

def initialize_lte_record(observed_row):

    record = {
        "Observed_ID": observed_row["Track ID"],
        "Time": observed_row["Time [s]"]
    }

    sectors = [
        "Front","Front_Left","Front_Right",
        "Left","Right",
        "Rear_Left","Rear_Right","Rear"
    ]

    for s in sectors:

        record[s] = None

        record[f"{s}_Gap"] = np.inf

        record[f"{s}_Longitudinal"] = None
        record[f"{s}_Lateral"] = None

        record[f"{s}_Observed_X"] = None
        record[f"{s}_Observed_Y"] = None

        record[f"{s}_Neighbor_X"] = None
        record[f"{s}_Neighbor_Y"] = None

    return record

# ============================================================
# UPDATE LTE SECTOR
# ============================================================

def update_sector(record, sector, result):

    valid_sectors = [
        "Front",
        "Front_Left",
        "Front_Right",
        "Left",
        "Right",
        "Rear_Left",
        "Rear_Right",
        "Rear"
    ]

    if sector not in valid_sectors:
        return record

    if result["Gap"] >= record[f"{sector}_Gap"]:
        return record

    record[sector] = result["Neighbor_ID"]

    record[f"{sector}_Gap"] = result["Gap"]

    record[f"{sector}_Longitudinal"] = result["Longitudinal_Offset"]
    record[f"{sector}_Lateral"] = result["Lateral_Offset"]

    record[f"{sector}_Observed_X"] = result["Observed_X"]
    record[f"{sector}_Observed_Y"] = result["Observed_Y"]

    record[f"{sector}_Neighbor_X"] = result["Neighbor_X"]
    record[f"{sector}_Neighbor_Y"] = result["Neighbor_Y"]

    return record


# ============================================================
# PROCESS ONE OBSERVED VEHICLE
# ============================================================

def process_one_vehicle(observed_row, frame):

    # Create empty LTE record
    record = initialize_lte_record(observed_row)

    # Compare against every vehicle in this timestamp
    for _, neighbor in frame.iterrows():

        # Skip self
        if neighbor["Track ID"] == observed_row["Track ID"]:
            continue

        # --------------------------------------------
        # Pair Analysis
        # --------------------------------------------

        result = analyze_vehicle_pair(
            observed_row,
            neighbor
        )

        # --------------------------------------------
        # Convert to local coordinates
        # --------------------------------------------

        result = transform_to_local(
            observed_row,
            result
        )

        # --------------------------------------------
        # Determine sector
        # --------------------------------------------

        result = determine_sector(
            observed_row,
            result
        )

        # Ignore overlap cases
        if result["Sector"] == "Overlap":
            continue

        # --------------------------------------------
        # Update nearest vehicle for this sector
        # --------------------------------------------

        record = update_sector(
            record,
            result["Sector"],
            result
        )

    return record

# ============================================================
# PROCESS ONE TIMESTAMP
# ============================================================

def process_one_timestamp(frame):

    records = []

    # -------------------------------------
    # Process every observed vehicle
    # -------------------------------------

    for _, observed in frame.iterrows():

        record = process_one_vehicle(
            observed,
            frame
        )

        records.append(record)

    # -------------------------------------
    # Convert to DataFrame
    # -------------------------------------

    lte_df = pd.DataFrame(records)

    return lte_df



# ============================================================
# PROCESS ALL TIMESTAMPS
# ============================================================

def process_all_timestamps(df):

    all_records = []

    grouped = df.groupby("Time [s]")

    total_timestamps = len(grouped)

    print(f"\nTotal Timestamps : {total_timestamps}")

    for i, (current_time, frame) in enumerate(grouped, start=1):

        lte_df = process_one_timestamp(frame)

        all_records.extend(
            lte_df.to_dict("records")
        )

        if i % 500 == 0 or i == total_timestamps:

            print(
                f"Processed {i}/{total_timestamps} timestamps"
            )

    final_df = pd.DataFrame(all_records)

    return final_df


# ============================================================
# MAIN
# ============================================================

# ============================================================
# MAIN
# ============================================================

def main():

    print("\n========================================")
    print("LTE GENERATION STARTED")
    print("========================================")

    # -------------------------------------
    # Load Geometry Data
    # -------------------------------------

    df = load_geometry()

    # -------------------------------------
    # Generate LTE
    # -------------------------------------

    final_lte = process_all_timestamps(df)

    # -------------------------------------
    # Save Excel
    # -------------------------------------

    final_lte.to_excel(
        OUTPUT_FILE,
        index=False
    )

    # -------------------------------------
    # Save CSV
    # -------------------------------------

    csv_output = OUTPUT_FILE.replace(
        ".xlsx",
        ".csv"
    )

    final_lte.to_csv(
        csv_output,
        index=False
    )

    # -------------------------------------
    # Final Summary
    # -------------------------------------

    print("\n========================================")
    print("LTE GENERATION COMPLETED SUCCESSFULLY")
    print("========================================")

    print(f"Total Records      : {len(final_lte)}")
    print(f"Total Columns      : {len(final_lte.columns)}")

    print(f"\nExcel File Saved : {OUTPUT_FILE}")
    print(f"CSV File Saved   : {csv_output}")


# ============================================================
# RUN PROGRAM
# ============================================================

if __name__ == "__main__":
    main()

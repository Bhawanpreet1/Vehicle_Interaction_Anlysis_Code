import pandas as pd
import numpy as np
import os
from pathlib import Path

# ============================================================
# VEHICLE INTERACTION ANALYSIS
# CLEANING MODULE
#
# Author : Bhawanpreet Singh
# Purpose:
# Cleans the raw drone trajectory data for behaviour analysis.
# Keeps ALL trajectory rows of valid Track IDs.
# ============================================================

# ============================================================
# USER INPUT
# ============================================================

INPUT_FILE = "Raw_Data/D1_V1_1_New.xlsx"

OUTPUT_FOLDER = "Cleaned_Data"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# ============================================================
# VEHICLE DIMENSIONS
# ============================================================

vehicle_dimensions = {
    "Car": {
        "Length": 3.80,
        "Width": 1.45,
        "Area": 5.51
    },

    "Bus": {
        "Length": 10.10,
        "Width": 2.43,
        "Area": 24.54
    },

    "Motorcycle": {
        "Length": 1.87,
        "Width": 0.64,
        "Area": 1.20
    },

    "Bicycle": {
        "Length": 1.90,
        "Width": 0.45,
        "Area": 0.86
    },

    "Heavy Vehicle": {
        "Length": 10.10,
        "Width": 2.43,
        "Area": 24.54
    },

    "Medium Vehicle": {
        "Length": 5.00,
        "Width": 1.50,
        "Area": 7.50
    },

    "Tuk-Tuk": {
        "Length": 3.20,
        "Width": 1.40,
        "Area": 4.48
    }
}

# ============================================================
# READ RAW FILE
# ============================================================

print("="*60)
print("Reading Raw Trajectory File")
print("="*60)

df = pd.read_excel(INPUT_FILE)

print(f"\nTotal rows in raw file : {len(df)}")

# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [

    "Track ID",

    "Assigned_Lane",

    "Time [s]",

    "Type",

    "New_X",

    "New_Y",

    "Traveled Dist. [m]",

    "Avg. Speed [km/h]",

    "Tan. Acc. [ms-2]",

    "Lat. Acc. [ms-2]"
]

missing = []

for col in required_columns:

    if col not in df.columns:

        missing.append(col)

if len(missing) > 0:

    raise Exception(
        "\nMissing Columns :\n"
        + "\n".join(missing)
    )

print("\nAll required columns found.")

# ============================================================
# REMOVE BICYCLE & PEDESTRIAN
# ============================================================

before = len(df)

df = df[
    ~df["Type"].isin(
        [
            "Bicycle",
            "Pedestrian"
        ]
    )
].copy()

after = len(df)

print(
    f"\nRemoved Bicycle/Pedestrian rows : {before-after}"
)

# ============================================================
# CONVERT TO NUMERIC
# ============================================================

numeric_columns = [

    "Time [s]",

    "New_X",

    "New_Y",

    "Avg. Speed [km/h]",

    "Traveled Dist. [m]",

    "Tan. Acc. [ms-2]",

    "Lat. Acc. [ms-2]"
]

for col in numeric_columns:

    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

df = df.dropna()

print("\nNumeric conversion completed.")

# ============================================================
# ADD VEHICLE DIMENSIONS
# ============================================================

df["Length"] = df["Type"].map(
    lambda x: vehicle_dimensions[x]["Length"]
)

df["Width"] = df["Type"].map(
    lambda x: vehicle_dimensions[x]["Width"]
)

df["Area"] = df["Type"].map(
    lambda x: vehicle_dimensions[x]["Area"]
)

print("\nVehicle dimensions added.")

print("="*60)
print("PART 1 COMPLETED")
print("="*60)
# ============================================================
# FUNCTION TO PROCESS EACH LANE
# ============================================================

def process_lane(df, lane_name):

    print("\n" + "="*60)
    print(f"Processing {lane_name}")
    print("="*60)

    # --------------------------------------------------------
    # Separate Lane
    # --------------------------------------------------------

    lane_df = df[df["Assigned_Lane"] == lane_name].copy()

    print(f"Trajectory Rows = {len(lane_df)}")

    original_ids = lane_df["Track ID"].nunique()

    print(f"Original Track IDs = {original_ids}")

    # --------------------------------------------------------
    # Track ID Statistics
    # --------------------------------------------------------

    id_stats = lane_df.groupby("Track ID").agg(

        Vehicle_Type=("Type", "first"),

        First_Time=("Time [s]", "min"),

        Last_Time=("Time [s]", "max"),

        Occupancy_Time=("Time [s]", lambda x: x.max()-x.min()),

        Distance=("Traveled Dist. [m]", "max"),

        Max_NEW_Y=("New_Y", "max"),

        Min_NEW_Y=("New_Y", "min")

    ).reset_index()

    # --------------------------------------------------------
    # Cleaning Flags
    # --------------------------------------------------------

    id_stats["Boundary_Filter"] = (
        np.isclose(id_stats["First_Time"],0)
    ) | (
        np.isclose(id_stats["Last_Time"],299.9)
    )

    id_stats["Occupancy_Filter"] = (
        id_stats["Occupancy_Time"] > 50
    )

    id_stats["Distance_Filter"] = (
        id_stats["Distance"] < 120
    )

    # Lane-wise NEW_Y filter

    if lane_name == "Lane_A":

        id_stats["NEWY_Filter"] = (
            id_stats["Max_NEW_Y"] > 8
        )

    else:

        id_stats["NEWY_Filter"] = (
            id_stats["Min_NEW_Y"] < -8
        )

    # --------------------------------------------------------
    # Final Remove Flag
    # --------------------------------------------------------

    id_stats["Remove"] = (

        id_stats["Boundary_Filter"]

        |

        id_stats["Occupancy_Filter"]

        |

        id_stats["Distance_Filter"]

        |

        id_stats["NEWY_Filter"]

    )

    # --------------------------------------------------------
    # Reason Column
    # --------------------------------------------------------

    reasons = []

    for _, row in id_stats.iterrows():

        r = []

        if row["Boundary_Filter"]:
            r.append("Boundary")

        if row["Occupancy_Filter"]:
            r.append("Occupancy > 50 sec")

        if row["Distance_Filter"]:
            r.append("Distance < 120 m")

        if row["NEWY_Filter"]:
            r.append("NEW_Y Filter")

        reasons.append(", ".join(r))

    id_stats["Reason"] = reasons

    # --------------------------------------------------------
    # Removed IDs
    # --------------------------------------------------------

    removed_ids = id_stats[
        id_stats["Remove"]
    ].copy()

    print(f"Removed IDs = {len(removed_ids)}")

    # --------------------------------------------------------
    # Valid IDs
    # --------------------------------------------------------

    valid_ids = id_stats.loc[
    ~id_stats["Remove"],
    "Track ID"
].tolist()

    print(f"Valid IDs = {len(valid_ids)}")

    # --------------------------------------------------------
    # Keep ALL trajectory rows
    # --------------------------------------------------------

    cleaned_df = lane_df[
        lane_df["Track ID"].isin(valid_ids)
    ].copy()

    print(f"Clean Trajectory Rows = {len(cleaned_df)}")

    # --------------------------------------------------------
    # Return
    # --------------------------------------------------------

    return cleaned_df, removed_ids
# ============================================================
# SAVE OUTPUT FILES
# ============================================================

laneA_clean, laneA_removed = process_lane(df, "Lane_A")
laneB_clean, laneB_removed = process_lane(df, "Lane_B")

# ------------------------------------------------------------
# Save Cleaned Trajectory Files
# ------------------------------------------------------------

laneA_clean_file = os.path.join(
    OUTPUT_FOLDER,
    "Lane_A_Cleaned_Trajectory.xlsx"
)

laneB_clean_file = os.path.join(
    OUTPUT_FOLDER,
    "Lane_B_Cleaned_Trajectory.xlsx"
)

laneA_clean.to_excel(
    laneA_clean_file,
    index=False
)

laneB_clean.to_excel(
    laneB_clean_file,
    index=False
)

# ------------------------------------------------------------
# Save Removed IDs
# ------------------------------------------------------------

laneA_removed_file = os.path.join(
    OUTPUT_FOLDER,
    "Lane_A_Removed_IDs.xlsx"
)

laneB_removed_file = os.path.join(
    OUTPUT_FOLDER,
    "Lane_B_Removed_IDs.xlsx"
)

laneA_removed.to_excel(
    laneA_removed_file,
    index=False
)

laneB_removed.to_excel(
    laneB_removed_file,
    index=False
)

# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n")
print("=" * 70)
print("CLEANING COMPLETED SUCCESSFULLY")
print("=" * 70)

print("\nLane A")
print("----------------------------")
print("Original IDs :", laneA_clean["Track ID"].nunique() + laneA_removed["Track ID"].nunique())
print("Removed IDs  :", laneA_removed["Track ID"].nunique())
print("Valid IDs    :", laneA_clean["Track ID"].nunique())
print("Trajectory Rows :", len(laneA_clean))

print("\nLane B")
print("----------------------------")
print("Original IDs :", laneB_clean["Track ID"].nunique() + laneB_removed["Track ID"].nunique())
print("Removed IDs  :", laneB_removed["Track ID"].nunique())
print("Valid IDs    :", laneB_clean["Track ID"].nunique())
print("Trajectory Rows :", len(laneB_clean))

print("\nOutput Folder :", OUTPUT_FOLDER)

print("\nGenerated Files")

print("----------------------------")

print("✓ Lane_A_Cleaned_Trajectory.xlsx")

print("✓ Lane_B_Cleaned_Trajectory.xlsx")

print("✓ Lane_A_Removed_IDs.xlsx")

print("✓ Lane_B_Removed_IDs.xlsx")

print("\nReady for Module 2 (VOE Generation)")
print("=" * 70)
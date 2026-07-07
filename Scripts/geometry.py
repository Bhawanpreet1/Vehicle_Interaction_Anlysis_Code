import pandas as pd
import numpy as np
import os

# ============================================================
# INPUT / OUTPUT


# ============================================================

import sys

LANE_NAME = sys.argv[1]

INPUT_FILE = rf"Cleaned_Data\{LANE_NAME}_Cleaned_Trajectory.xlsx"

OUTPUT_FOLDER = "Geometry_Data"

os.makedirs(OUTPUT_FOLDER, exist_ok=True)

OUTPUT_FILE = os.path.join(
    OUTPUT_FOLDER,
    f"{LANE_NAME}_Geometry.xlsx"
)

CSV_OUTPUT_FILE = os.path.join(
    OUTPUT_FOLDER,
    f"{LANE_NAME}_Geometry.csv"
)

# ============================================================
# VEHICLE DIMENSIONS (Length, Width)
# ============================================================

VEHICLE_DIMS = {

    "Car": (3.80, 1.45),

    "Bus": (10.10, 2.43),

    "Motorcycle": (1.87, 0.64),

    "Heavy Vehicle": (10.10, 2.43),

    "Tuk-Tuk": (3.20, 1.40),

    "Medium Vehicle": (5.00, 1.50)
}
# ============================================================
# LOAD DATA
# ============================================================

def load_data():

    print("\nReading cleaned trajectory file...")

    df = pd.read_excel(INPUT_FILE)

    print(f"Rows Loaded : {len(df)}")

    return df

# ============================================================
# RENAME CENTROID
# ============================================================

def rename_centroid(df):

    df.rename(
        columns={
            "New_X": "Centroid_X",
            "New_Y": "Centroid_Y"
        },
        inplace=True
    )

    # -----------------------------------
    # Remove unnecessary coordinates
    # -----------------------------------

    drop_cols = [
        "X [m]",
        "Y [m]"
    ]

    df.drop(
        columns=[c for c in drop_cols if c in df.columns],
        inplace=True
    )

    print("Centroid columns renamed.")

    return df

# ============================================================
# ADD VEHICLE DIMENSIONS
# ============================================================

def add_vehicle_dimensions(df):

    df["Length"] = df["Type"].map(
        lambda x: VEHICLE_DIMS[x][0]
    )

    df["Width"] = df["Type"].map(
        lambda x: VEHICLE_DIMS[x][1]
    )

    print("Vehicle dimensions added.")

    return df

# ============================================================
# CALCULATE COMPLETE VEHICLE GEOMETRY
# ============================================================

def calculate_vehicle_geometry(df):

    print("\nCalculating Vehicle Geometry...")

    # --------------------------------------------------------
    # Vehicle Heading
    # --------------------------------------------------------

    theta = df["Angle [rad]"]

    cos_theta = np.cos(theta)
    sin_theta = np.sin(theta)

    df["Heading_X"] = cos_theta
    df["Heading_Y"] = sin_theta

    # --------------------------------------------------------
    # Half Length & Half Width
    # --------------------------------------------------------

    half_length = df["Length"] / 2
    half_width = df["Width"] / 2

    # --------------------------------------------------------
    # Front Center
    # --------------------------------------------------------

    df["Front_Center_X"] = (
        df["Centroid_X"] +
        half_length * cos_theta
    )

    df["Front_Center_Y"] = (
        df["Centroid_Y"] +
        half_length * sin_theta
    )

    # --------------------------------------------------------
    # Rear Center
    # --------------------------------------------------------

    df["Rear_Center_X"] = (
        df["Centroid_X"] -
        half_length * cos_theta
    )

    df["Rear_Center_Y"] = (
        df["Centroid_Y"] -
        half_length * sin_theta
    )

    # --------------------------------------------------------
    # Front Left Corner
    # --------------------------------------------------------

    df["FL_X"] = (
        df["Centroid_X"]
        + half_length * cos_theta
        - half_width * sin_theta
    )

    df["FL_Y"] = (
        df["Centroid_Y"]
        + half_length * sin_theta
        + half_width * cos_theta
    )

    # --------------------------------------------------------
    # Front Right Corner
    # --------------------------------------------------------

    df["FR_X"] = (
        df["Centroid_X"]
        + half_length * cos_theta
        + half_width * sin_theta
    )

    df["FR_Y"] = (
        df["Centroid_Y"]
        + half_length * sin_theta
        - half_width * cos_theta
    )

    # --------------------------------------------------------
    # Rear Left Corner
    # --------------------------------------------------------

    df["RL_X"] = (
        df["Centroid_X"]
        - half_length * cos_theta
        - half_width * sin_theta
    )

    df["RL_Y"] = (
        df["Centroid_Y"]
        - half_length * sin_theta
        + half_width * cos_theta
    )

    # --------------------------------------------------------
    # Rear Right Corner
    # --------------------------------------------------------

    df["RR_X"] = (
        df["Centroid_X"]
        - half_length * cos_theta
        + half_width * sin_theta
    )

    df["RR_Y"] = (
        df["Centroid_Y"]
        - half_length * sin_theta
        - half_width * cos_theta
    )

    print("Vehicle geometry calculated successfully.")

    return df

# ============================================================
# MAIN
# ============================================================

def main():

    df = load_data()

    df = rename_centroid(df)

    df = add_vehicle_dimensions(df)

    df = calculate_vehicle_geometry(df)

    # Save Geometry File
    df.to_excel(OUTPUT_FILE, index=False)

    CSV_OUTPUT_FILE = os.path.join(
    OUTPUT_FOLDER,
    "Lane_A_Geometry.csv"
)

    df.to_csv(CSV_OUTPUT_FILE, index=False)

    print("\n========================================")
    print("GEOMETRY MODULE COMPLETED SUCCESSFULLY")
    print("========================================")
    print(f"Rows Processed : {len(df)}")
    print(f"Excel Output   : {OUTPUT_FILE}")
    print(f"CSV Output     : {CSV_OUTPUT_FILE}")
    print(f"Columns Created: {len(df.columns)}")

if __name__ == "__main__":
    main()
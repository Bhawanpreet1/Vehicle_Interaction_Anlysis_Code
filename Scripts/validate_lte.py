import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

from shapely.geometry import Polygon
from shapely.ops import nearest_points

# ============================================================
# INPUT FILES
# ============================================================

GEOMETRY_FILE = r"Geometry_Data\Lane_A_Geometry.xlsx"

LTE_FILE = r"LTE_Data\Lane_A_LTE.xlsx"

# ============================================================
# USER SETTINGS
# ============================================================

TIME_TO_PLOT = 2.266667

OBSERVED_ID = 20

SAVE_FIGURE = False

OUTPUT_IMAGE = "LTE_Validation.png"

# ============================================================
# LOAD FILES
# ============================================================

def load_files():

    print("\nReading Geometry File...")

    geometry = pd.read_excel(GEOMETRY_FILE)

    print(f"Geometry Rows : {len(geometry)}")

    print("\nReading LTE File...")

    lte = pd.read_excel(LTE_FILE)

    print(f"LTE Rows : {len(lte)}")

    return geometry, lte


# ============================================================
# GET FRAME
# ============================================================

def get_frame(geometry):

    frame = geometry[
        geometry["Time [s]"] == TIME_TO_PLOT
    ].copy()

    print(f"\nVehicles in Frame : {len(frame)}")

    return frame


# ============================================================
# GET OBSERVED VEHICLE
# ============================================================

def get_observed_vehicle(frame):

    observed = frame[
        frame["Track ID"] == OBSERVED_ID
    ]

    if observed.empty:

        raise ValueError(
            f"Observed Vehicle {OBSERVED_ID} not found."
        )

    return observed.iloc[0]


# ============================================================
# GET LTE RECORD
# ============================================================

def get_lte_record(lte):

    record = lte[

        (lte["Observed_ID"] == OBSERVED_ID)

        &

        (lte["Time"] == TIME_TO_PLOT)

    ]

    if record.empty:

        raise ValueError(
            "LTE Record Not Found."
        )

    return record.iloc[0]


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
# LOCAL COORDINATES
# ============================================================

def global_to_local(
    x,
    y,
    observed
):

    dx = x - observed["Centroid_X"]

    dy = y - observed["Centroid_Y"]

    hx = observed["Heading_X"]

    hy = observed["Heading_Y"]

    longitudinal = (

        dx * hx +

        dy * hy

    )

    lateral = (

        dx * hy -

        dy * hx

    )

    return longitudinal, lateral


# ============================================================
# GLOBAL COORDINATES
# ============================================================

def local_to_global(
    x,
    y,
    observed
):

    hx = observed["Heading_X"]

    hy = observed["Heading_Y"]

    cx = observed["Centroid_X"]

    cy = observed["Centroid_Y"]

    gx = (

        cx +

        x * hx +

        y * hy

    )

    gy = (

        cy +

        x * hy -

        y * hx

    )

    return gx, gy


# ============================================================
# DEBUG SUMMARY
# ============================================================

def print_summary(
    frame,
    lte_record
):

    print("\n==============================")

    print("VALIDATION SUMMARY")

    print("==============================")

    print(f"Time         : {TIME_TO_PLOT}")

    print(f"Observed ID  : {OBSERVED_ID}")

    print(f"Vehicles     : {len(frame)}")

    print()

    sectors = [

        "Front",

        "Front_Left",

        "Front_Right",

        "Left",

        "Right",

        "Rear_Left",

        "Rear_Right",

        "Rear"

    ]

    for sector in sectors:

        print(

            f"{sector:12} :",

            lte_record[sector]

        )

# ============================================================
# CREATE OBSERVED VEHICLE ENVELOPE
# ============================================================

def create_observed_envelope(observed):

    half_length = observed["Length"] / 2
    half_width = observed["Width"] / 2

    corners = [

        (-half_length, -half_width),
        ( half_length, -half_width),
        ( half_length,  half_width),
        (-half_length,  half_width)

    ]

    global_points = [

        local_to_global(x, y, observed)

        for x, y in corners

    ]

    return Polygon(global_points)


# ============================================================
# DRAW VEHICLE ENVELOPE
# ============================================================

def draw_vehicle_envelope(ax, observed):

    polygon = create_observed_envelope(observed)

    x, y = polygon.exterior.xy

    ax.plot(

        x,

        y,

        color="red",

        linewidth=3,

        label="Observed Vehicle"

    )


# ============================================================
# DRAW LOCAL AXES
# ============================================================

def draw_local_axes(ax, observed):

    half_length = observed["Length"] / 2

    axis_length = 12

    # Forward Axis
    p1 = local_to_global(
        -half_length,
        0,
        observed
    )

    p2 = local_to_global(
        axis_length,
        0,
        observed
    )

    ax.plot(

        [p1[0], p2[0]],

        [p1[1], p2[1]],

        linestyle="--",

        color="black"

    )

    # Side Axis

    p3 = local_to_global(
        0,
        -axis_length/2,
        observed
    )

    p4 = local_to_global(
        0,
        axis_length/2,
        observed
    )

    ax.plot(

        [p3[0], p4[0]],

        [p3[1], p4[1]],

        linestyle="--",

        color="black"

    )


# ============================================================
# DRAW LTE DECISION BOUNDARIES
# ============================================================

def draw_sector_boundaries(ax, observed):

    L = observed["Length"] / 2

    W = observed["Width"] / 2

    EXT = 15

    # -----------------------------
    # Front Boundary
    # -----------------------------

    p1 = local_to_global(
        L,
        -EXT,
        observed
    )

    p2 = local_to_global(
        L,
        EXT,
        observed
    )

    ax.plot(

        [p1[0], p2[0]],

        [p1[1], p2[1]],

        color="blue",

        linewidth=2

    )

    # -----------------------------
    # Rear Boundary
    # -----------------------------

    p1 = local_to_global(
        -L,
        -EXT,
        observed
    )

    p2 = local_to_global(
        -L,
        EXT,
        observed
    )

    ax.plot(

        [p1[0], p2[0]],

        [p1[1], p2[1]],

        color="blue",

        linewidth=2

    )

    # -----------------------------
    # Left Boundary
    # -----------------------------

    p1 = local_to_global(
        -EXT,
        -W,
        observed
    )

    p2 = local_to_global(
        EXT,
        -W,
        observed
    )

    ax.plot(

        [p1[0], p2[0]],

        [p1[1], p2[1]],

        color="blue",

        linewidth=2

    )

    # -----------------------------
    # Right Boundary
    # -----------------------------

    p1 = local_to_global(
        -EXT,
        W,
        observed
    )

    p2 = local_to_global(
        EXT,
        W,
        observed
    )

    ax.plot(

        [p1[0], p2[0]],

        [p1[1], p2[1]],

        color="blue",

        linewidth=2

    )


# ============================================================
# DRAW SECTOR LABELS
# ============================================================

def draw_sector_names(ax, observed):

    labels = {

        "Front": (8, 0),

        "Front_Left": (8, -5),

        "Front_Right": (8, 5),

        "Left": (0, -5),

        "Right": (0, 5),

        "Rear_Left": (-8, -5),

        "Rear": (-8, 0),

        "Rear_Right": (-8, 5)

    }

    for name, (x, y) in labels.items():

        gx, gy = local_to_global(

            x,

            y,

            observed

        )

        ax.text(

            gx,

            gy,

            name,

            fontsize=9,

            ha="center",

            bbox=dict(

                facecolor="white",

                alpha=0.7

            )

        )


import pandas as pd
import matplotlib.pyplot as plt

from shapely.geometry import Polygon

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
# LTE SECTORS
# ============================================================

SECTORS = [

    "Front",

    "Front_Left",

    "Front_Right",

    "Left",

    "Right",

    "Rear_Left",

    "Rear_Right",

    "Rear"

]

# ============================================================
# SECTOR COLORS
# ============================================================

SECTOR_COLORS = {

    "Front":"blue",

    "Front_Left":"purple",

    "Front_Right":"purple",

    "Left":"orange",

    "Right":"orange",

    "Rear_Left":"brown",

    "Rear_Right":"brown",

    "Rear":"gray"

}

# ============================================================
# LOAD FILES
# ============================================================

def load_data():

    print("\nReading Geometry...")

    geometry = pd.read_excel(
        GEOMETRY_FILE
    )

    print(
        f"Geometry Rows : {len(geometry)}"
    )

    print("\nReading LTE...")

    lte = pd.read_excel(
        LTE_FILE
    )

    print(
        f"LTE Rows : {len(lte)}"
    )

    return geometry, lte


# ============================================================
# GET ONE FRAME
# ============================================================

def get_frame(geometry):

    frame = geometry[
        geometry["Time [s]"] == TIME_TO_PLOT
    ].copy()

    print(
        f"Vehicles : {len(frame)}"
    )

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

            f"Vehicle {OBSERVED_ID} not found."

        )

    return observed.iloc[0]


# ============================================================
# GET LTE RECORD
# ============================================================

def get_lte_record(lte):

    row = lte[

        (lte["Observed_ID"] == OBSERVED_ID)

        &

        (lte["Time"] == TIME_TO_PLOT)

    ]

    if row.empty:

        raise ValueError(

            "LTE record not found."

        )

    return row.iloc[0]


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
# FIND VEHICLE BY ID
# ============================================================

def get_vehicle(frame, vehicle_id):

    row = frame[
        frame["Track ID"] == vehicle_id
    ]

    if row.empty:

        return None

    return row.iloc[0]


# ============================================================
# DEBUG SUMMARY
# ============================================================

def print_summary(lte_record):

    print("\n========================")

    print("LTE SUMMARY")

    print("========================")

    for sector in SECTORS:

        print(

            f"{sector:12}",

            ":",

            lte_record[sector]

        )

# ============================================================
# DRAW ALL VEHICLES
# ============================================================

def draw_all_vehicles(ax, frame, lte_record):

    neighbour_ids = []

    for sector in SECTORS:

        vehicle = lte_record[sector]

        if pd.notna(vehicle):

            neighbour_ids.append(int(vehicle))

    for _, row in frame.iterrows():

        polygon = create_vehicle_polygon(row)

        x, y = polygon.exterior.xy

        track = int(row["Track ID"])

        colour = "black"

        width = 1.2

        if track == OBSERVED_ID:

            colour = "red"

            width = 3

        elif track in neighbour_ids:

            colour = "green"

            width = 3

        ax.plot(

            x,

            y,

            color=colour,

            linewidth=width

        )

        ax.scatter(

            row["Centroid_X"],

            row["Centroid_Y"],

            color=colour,

            s=18,

            zorder=5

        )

        ax.text(

            row["Centroid_X"],

            row["Centroid_Y"],

            str(track),

            fontsize=8,

            ha="center",

            va="center"

        )


# ============================================================
# DRAW LTE CONNECTIONS
# ============================================================

def draw_lte_connections(ax, lte_record):

    for sector in SECTORS:

        neighbour = lte_record[sector]

        if pd.isna(neighbour):

            continue

        ox = lte_record[f"{sector}_Observed_X"]
        oy = lte_record[f"{sector}_Observed_Y"]

        nx = lte_record[f"{sector}_Neighbor_X"]
        ny = lte_record[f"{sector}_Neighbor_Y"]

        gap = lte_record[f"{sector}_Gap"]

        colour = SECTOR_COLORS[sector]

        # --------------------------------------
        # Connection Line
        # --------------------------------------

        ax.plot(

            [ox, nx],

            [oy, ny],

            color=colour,

            linewidth=2

        )

        # --------------------------------------
        # Nearest Points
        # --------------------------------------

        ax.scatter(

            ox,

            oy,

            color="red",

            s=35,

            zorder=20

        )

        ax.scatter(

            nx,

            ny,

            color="green",

            s=35,

            zorder=20

        )

        # --------------------------------------
        # Label
        # --------------------------------------

        mx = (ox + nx) / 2

        my = (oy + ny) / 2

        ax.text(

            mx,

            my,

            f"{sector}\nGap={gap:.2f} m\nID={int(neighbour)}",

            fontsize=8,

            ha="center",

            bbox=dict(

                facecolor="white",

                alpha=0.8,

                edgecolor=colour

            )

        )


# ============================================================
# DRAW HEADING VECTOR
# ============================================================

def draw_heading(ax, observed):

    hx = observed["Heading_X"]

    hy = observed["Heading_Y"]

    cx = observed["Centroid_X"]

    cy = observed["Centroid_Y"]

    length = observed["Length"]

    ax.arrow(

        cx,

        cy,

        hx * length,

        hy * length,

        width=0.05,

        color="red",

        length_includes_head=True,

        zorder=30

    )


# ============================================================
# SET AXIS STYLE
# ============================================================

def format_plot(ax):

    ax.set_aspect("equal")

    ax.grid(True)

    ax.set_xlabel("Global X (m)")

    ax.set_ylabel("Global Y (m)")

    ax.set_title(

        f"LTE Validation\n"

        f"Observed Vehicle = {OBSERVED_ID}\n"

        f"Time = {TIME_TO_PLOT:.3f} s"

    )


# ============================================================
# MAIN
# ============================================================

def main():

    print("\n========================================")
    print("LTE VALIDATION STARTED")
    print("========================================")

    # --------------------------------------
    # Load Data
    # --------------------------------------

    geometry, lte = load_data()

    # --------------------------------------
    # Select Frame
    # --------------------------------------

    frame = get_frame(geometry)

    # --------------------------------------
    # Observed Vehicle
    # --------------------------------------

    observed = get_observed_vehicle(frame)

    # --------------------------------------
    # LTE Record
    # --------------------------------------

    lte_record = get_lte_record(lte)

    # --------------------------------------
    # Print Summary
    # --------------------------------------

    print_summary(lte_record)

    # --------------------------------------
    # Create Figure
    # --------------------------------------

    fig, ax = plt.subplots(

        figsize=(14, 10)

    )

    # --------------------------------------
    # Draw Vehicles
    # --------------------------------------

    draw_all_vehicles(

        ax,

        frame,

        lte_record

    )

    # --------------------------------------
    # Draw Heading
    # --------------------------------------

    draw_heading(

        ax,

        observed

    )

    # --------------------------------------
    # Draw LTE Connections
    # --------------------------------------

    draw_lte_connections(

        ax,

        lte_record

    )

    # --------------------------------------
    # Formatting
    # --------------------------------------

    format_plot(

        ax

    )

    plt.tight_layout()

    # --------------------------------------
    # Save Figure
    # --------------------------------------

    if SAVE_FIGURE:

        plt.savefig(

            OUTPUT_IMAGE,

            dpi=300,

            bbox_inches="tight"

        )

        print(f"\nFigure Saved : {OUTPUT_IMAGE}")

    # --------------------------------------
    # Show Plot
    # --------------------------------------

    plt.show()

    print("\n========================================")
    print("VALIDATION COMPLETED")
    print("========================================")


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    main()
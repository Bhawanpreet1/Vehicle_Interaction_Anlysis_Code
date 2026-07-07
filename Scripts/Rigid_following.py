import pandas as pd
import numpy as np
import os


# ============================================================
# FILE PATHS
# ============================================================

GEOMETRY_FILE = r"Geometry_Data\Lane_B_Geometry.xlsx"

LTE_FILE = r"LTE_Data\Lane_A_LTE.xlsx"


# ============================================================
# OUTPUT DIRECTORY
# ============================================================

OUTPUT_FOLDER = "Behavior_Data2"

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)


# ============================================================
# OUTPUT FILES
# ============================================================

FOLLOWING_OUTPUT = os.path.join(
    OUTPUT_FOLDER,
    "Following.xlsx"
)

OVERTAKING_OUTPUT = os.path.join(
    OUTPUT_FOLDER,
    "Overtaking.xlsx"
)

FILTERING_OUTPUT = os.path.join(
    OUTPUT_FOLDER,
    "Filtering.xlsx"
)

SHIFTING_OUTPUT = os.path.join(
    OUTPUT_FOLDER,
    "Shifting.xlsx"
)

SUMMARY_OUTPUT = os.path.join(
    OUTPUT_FOLDER,
    "Interaction_Summary.xlsx"
)


# ============================================================
# PARAMETERS
# ============================================================

MIN_FOLLOW_TIME = 2.0

MIN_OVERTAKE_TIME = 1.0

MIN_FILTER_TIME = 1.0

MIN_SHIFT_TIME = 1.0

MAX_GAP_BREAK = 1.0


# ============================================================
# LOAD FILES
# ============================================================

def load_files():

    print("\nReading Geometry File...")

    geometry = pd.read_excel(
        GEOMETRY_FILE
    )

    print(
        f"Geometry Records : {len(geometry)}"
    )


    print("\nReading LTE File...")

    lte = pd.read_excel(
        LTE_FILE
    )

    print(
        f"LTE Records : {len(lte)}"
    )


    return geometry, lte



# ============================================================
# PREPARE FILES
# ============================================================

def prepare_files(
    geometry,
    lte
):

    geometry = geometry.sort_values(
        [
            "Time [s]",
            "Track ID"
        ]
    ).reset_index(drop=True)


    lte = lte.sort_values(
        [
            "Time",
            "Observed_ID"
        ]
    ).reset_index(drop=True)


    return geometry, lte



# ============================================================
# CHECK COLUMNS
# ============================================================

def check_files(
    geometry,
    lte
):

    print("\nChecking Input Files...")


    print("\nGeometry Columns:")

    for col in geometry.columns:

        print(col)


    print("\nLTE Columns:")

    for col in lte.columns:

        print(col)


    print("\nInput Check Completed")


# ============================================================
# BUILD INTERACTION TABLE
# ============================================================

def build_interaction_table(lte):

    print("\nBuilding Interaction Table...")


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


    interactions = []


    for _, row in lte.iterrows():


        observed_id = row["Observed_ID"]

        current_time = row["Time"]


        for sector in sectors:


            neighbor_id = row[sector]


            # no vehicle in this sector
            if pd.isna(neighbor_id):

                continue


            neighbor_id = int(
                neighbor_id
            )


            interaction = {


                # --------------------------
                # BASIC INFORMATION
                # --------------------------

                "Time":

                    current_time,


                "Observed_ID":

                    observed_id,


                "Neighbor_ID":

                    neighbor_id,


                "Sector":

                    sector,



                # --------------------------
                # LTE INFORMATION
                # --------------------------

                "Gap":

                    row[f"{sector}_Gap"],


                "Longitudinal":

                    row[f"{sector}_Longitudinal"],


                "Lateral":

                    row[f"{sector}_Lateral"],



                # --------------------------
                # CONTACT POINTS
                # --------------------------

                "Observed_X":

                    row[f"{sector}_Observed_X"],


                "Observed_Y":

                    row[f"{sector}_Observed_Y"],


                "Neighbor_X":

                    row[f"{sector}_Neighbor_X"],


                "Neighbor_Y":

                    row[f"{sector}_Neighbor_Y"]

            }


            interactions.append(
                interaction
            )



    interaction_df = pd.DataFrame(
        interactions
    )


    print(
        f"Total Interactions : {len(interaction_df)}"
    )


    print(
        f"Unique Vehicle Pairs : "
        f"{interaction_df[['Observed_ID','Neighbor_ID']].drop_duplicates().shape[0]}"
    )


    return interaction_df



# ============================================================
# CHECK INTERACTION TABLE
# ============================================================

def check_interaction_table(interaction_df):


    print("\n==============================")

    print("INTERACTION TABLE SUMMARY")

    print("==============================")


    print(

        interaction_df.head()

    )


    print(

        "\nColumns :",

        list(interaction_df.columns)

    )


    print("==============================")

# ============================================================
# FOLLOWING DETECTION
# ============================================================

def detect_following(interaction_df):

    print("\nDetecting Following Events...")


    following_events = []


    # --------------------------------------------------------
    # Only FRONT interactions
    # --------------------------------------------------------

    front_df = interaction_df[

        interaction_df["Sector"] == "Front"

    ].copy()


    # --------------------------------------------------------
    # Group by follower-leader pair
    # --------------------------------------------------------

    grouped = front_df.groupby(

        [
            "Observed_ID",

            "Neighbor_ID"

        ]

    )


    for (follower, leader), group in grouped:


        group = group.sort_values(

            "Time"

        )


        start_time = None

        end_time = None

        gaps = []


        previous_time = None


        # ----------------------------------------------------
        # Scan interaction timeline
        # ----------------------------------------------------

        for _, row in group.iterrows():


            current_time = row["Time"]


            # start new following event

            if start_time is None:


                start_time = current_time

                end_time = current_time

                gaps = [

                    row["Gap"]

                ]


            else:


                time_gap = (

                    current_time

                    -

                    previous_time

                )


                # continuation

                if time_gap <= MAX_GAP_BREAK:


                    end_time = current_time


                    gaps.append(

                        row["Gap"]

                    )


                else:


                    duration = (

                        end_time

                        -

                        start_time

                    )


                    if duration >= MIN_FOLLOW_TIME:


                        following_events.append({

                            "Follower_ID":

                                follower,


                            "Leader_ID":

                                leader,


                            "Start_Time":

                                start_time,


                            "End_Time":

                                end_time,


                            "Duration":

                                duration,


                            "Average_Gap":

                                np.mean(gaps)

                        })


                    # restart

                    start_time = current_time

                    end_time = current_time

                    gaps = [

                        row["Gap"]

                    ]


            previous_time = current_time



        # ----------------------------------------------------
        # Save last event
        # ----------------------------------------------------

        if start_time is not None:


            duration = (

                end_time

                -

                start_time

            )


            if duration >= MIN_FOLLOW_TIME:


                following_events.append({

                    "Follower_ID":

                        follower,


                    "Leader_ID":

                        leader,


                    "Start_Time":

                        start_time,


                    "End_Time":

                        end_time,


                    "Duration":

                        duration,


                    "Average_Gap":

                        np.mean(gaps)

                })



    following_df = pd.DataFrame(

        following_events

    )


    print(

        f"Following Events Found : {len(following_df)}"

    )


    following_df.to_excel(

        FOLLOWING_OUTPUT,

        index=False

    )


    print(

        f"Saved : {FOLLOWING_OUTPUT}"

    )


    return following_df


def main():


    print("\n================================")
    print("BEHAVIOR ANALYSIS STARTED")
    print("================================")


    geometry, lte = load_files()


    geometry, lte = prepare_files(

        geometry,

        lte

    )


    check_files(

        geometry,

        lte

    )


    interaction_df = build_interaction_table(

        lte

    )


    check_interaction_table(

        interaction_df

    )


    following_df = detect_following(

        interaction_df

    )


    print("\nPart 3 Completed Successfully")



if __name__ == "__main__":

    main()
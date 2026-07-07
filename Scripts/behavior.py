import pandas as pd
import numpy as np
import os
import sys

LANE_NAME = sys.argv[1]


GEOMETRY_FILE = rf"Geometry_Data\{LANE_NAME}_Geometry.xlsx"


LTE_FILE = rf"LTE_Data\{LANE_NAME}_LTE.xlsx"

# ============================================================
# OUTPUT
# ============================================================

OUTPUT_FOLDER = rf"Behavior_Data\{LANE_NAME}"

os.makedirs(
    OUTPUT_FOLDER,
    exist_ok=True
)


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

MAX_GAP_BREAK = 1.0

MIN_SHIFT_TIME = 2.0

MIN_SHIFT_DISTANCE = 1.0


FOLLOWING_SECTORS = [

    "Front",

    "Front_Left",

    "Front_Right"

]


# ============================================================
# LOAD FILES
# ============================================================

def load_files():


    print("\nReading Geometry File...")


    geometry = pd.read_excel(
        GEOMETRY_FILE
    )


    print(
        f"Geometry Rows : {len(geometry)}"
    )


    print("\nReading LTE File...")


    lte = pd.read_excel(
        LTE_FILE
    )


    print(
        f"LTE Rows : {len(lte)}"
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
# VEHICLE TYPE DICTIONARY
# ============================================================

def get_vehicle_types(
    geometry
):


    vehicle_types = (

        geometry

        .groupby("Track ID")["Type"]

        .first()

        .to_dict()

    )


    print(

        f"Vehicle Types Loaded : {len(vehicle_types)}"

    )


    return vehicle_types


# ============================================================
# BUILD INTERACTION TABLE
# ============================================================

def build_interaction_table(lte):


    print("\nBuilding Interaction Table...")


    interactions = []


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


    # --------------------------------------------------------
    # Convert LTE wide format to interaction format
    # --------------------------------------------------------

    for _, row in lte.iterrows():


        observed_id = row["Observed_ID"]

        current_time = row["Time"]


        for sector in sectors:


            neighbor_id = row[sector]


            # No neighbor in that sector
            if pd.isna(neighbor_id):

                continue



            interaction = {


                # -------------------------------
                # Identification
                # -------------------------------

                "Time":

                    current_time,


                "Observed_ID":

                    int(observed_id),


                "Neighbor_ID":

                    int(neighbor_id),


                "Sector":

                    sector,



                # -------------------------------
                # Distance Information
                # -------------------------------

                "Boundary_Gap":

                    row[f"{sector}_Gap"],


                "Following_Gap":

                    abs(
                        row[f"{sector}_Longitudinal"]
                    ),


                "Longitudinal":

                    row[f"{sector}_Longitudinal"],


                "Lateral":

                    row[f"{sector}_Lateral"],



                # -------------------------------
                # Nearest Points
                # -------------------------------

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

        f"Interactions Created : {len(interaction_df)}"

    )


    print(

        "Unique Pairs :",

        interaction_df[

            [

                "Observed_ID",

                "Neighbor_ID"

            ]

        ].drop_duplicates().shape[0]

    )



    return interaction_df



# ============================================================
# CHECK INTERACTION TABLE
# ============================================================

def check_interaction_table(
    interaction_df
):


    print("\n==============================")

    print("INTERACTION TABLE CHECK")

    print("==============================")


    print(

        interaction_df.head()

    )


    print(

        "\nColumns :"

    )


    print(

        list(interaction_df.columns)

    )


    print("==============================")


# ============================================================
# MIXED TRAFFIC FOLLOWING DETECTOR
# ============================================================

def detect_following(
    interaction_df,
    vehicle_types
):


    print("\nDetecting Following Events...")


    following_events = []


    # --------------------------------------------------------
    # Front + Front Left + Front Right
    # --------------------------------------------------------

    follow_df = interaction_df[

        interaction_df["Sector"].isin(
            FOLLOWING_SECTORS
        )

    ].copy()



    grouped = follow_df.groupby(

        [

            "Observed_ID",

            "Neighbor_ID"

        ]

    )


    # --------------------------------------------------------
    # Analyze every vehicle pair
    # --------------------------------------------------------

    for (follower, leader), group in grouped:


        group = group.sort_values(

            "Time"

        )


        start_time = None

        end_time = None


        boundary_gaps = []

        following_gaps = []

        sectors = []


        previous_time = None



        for _, row in group.iterrows():


            current_time = row["Time"]



            # -------------------------------
            # Start event
            # -------------------------------

            if start_time is None:


                start_time = current_time

                end_time = current_time


                boundary_gaps = [

                    row["Boundary_Gap"]

                ]


                following_gaps = [

                    row["Following_Gap"]

                ]


                sectors = [

                    row["Sector"]

                ]



            else:


                time_difference = (

                    current_time

                    -

                    previous_time

                )


                # ---------------------------
                # Continue same following
                # ---------------------------

                if time_difference <= MAX_GAP_BREAK:


                    end_time = current_time


                    boundary_gaps.append(

                        row["Boundary_Gap"]

                    )


                    following_gaps.append(

                        row["Following_Gap"]

                    )


                    sectors.append(

                        row["Sector"]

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


                            "Follower_Type":

                                vehicle_types.get(
                                    follower,
                                    "Unknown"
                                ),


                            "Leader_ID":

                                leader,


                            "Leader_Type":

                                vehicle_types.get(
                                    leader,
                                    "Unknown"
                                ),


                            "Start_Time":

                                start_time,


                            "End_Time":

                                end_time,


                            "Duration":

                                duration,


                            "Dominant_Sector":

                                max(
                                    set(sectors),
                                    key=sectors.count
                                ),


                            "Average_Boundary_Gap":

                                np.mean(
                                    boundary_gaps
                                ),


                            "Average_Following_Gap":

                                np.mean(
                                    following_gaps
                                )

                        })



                    # restart

                    start_time = current_time

                    end_time = current_time


                    boundary_gaps = [

                        row["Boundary_Gap"]

                    ]


                    following_gaps = [

                        row["Following_Gap"]

                    ]


                    sectors = [

                        row["Sector"]

                    ]



            previous_time = current_time



        # ----------------------------------------------------
        # Save final event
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


                    "Follower_Type":

                        vehicle_types.get(
                            follower,
                            "Unknown"
                        ),


                    "Leader_ID":

                        leader,


                    "Leader_Type":

                        vehicle_types.get(
                            leader,
                            "Unknown"
                        ),


                    "Start_Time":

                        start_time,


                    "End_Time":

                        end_time,


                    "Duration":

                        duration,


                    "Dominant_Sector":

                        max(
                            set(sectors),
                            key=sectors.count
                        ),


                    "Average_Boundary_Gap":

                        np.mean(
                            boundary_gaps
                        ),


                    "Average_Following_Gap":

                        np.mean(
                            following_gaps
                        )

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




# ============================================================
# OVERTAKING DETECTION
# ============================================================

def detect_overtaking(
    interaction_df,
    vehicle_types
):


    print("\nDetecting Overtaking Events...")


    overtaking_events = []


    rear_sectors = [

        "Rear",

        "Rear_Left",

        "Rear_Right"

    ]


    side_sectors = [

        "Left",

        "Right"

    ]


    front_sectors = [

        "Front",

        "Front_Left",

        "Front_Right"

    ]



    grouped = interaction_df.groupby(

        [

            "Observed_ID",

            "Neighbor_ID"

        ]

    )



    for (vehicle, other_vehicle), group in grouped:


        group = group.sort_values(

            "Time"

        )


        sectors = list(

            group["Sector"]

        )


        times = list(

            group["Time"]

        )



        # ---------------------------------------------
        # Find phase indexes
        # ---------------------------------------------

        rear_index = None

        side_index = None

        front_index = None



        for i, sec in enumerate(sectors):


            if (

                rear_index is None

                and

                sec in rear_sectors

            ):


                rear_index = i



            elif (

                rear_index is not None

                and

                side_index is None

                and

                sec in side_sectors

            ):


                side_index = i



            elif (

                rear_index is not None

                and

                side_index is not None

                and

                sec in front_sectors

            ):


                front_index = i

                break



        # ---------------------------------------------
        # Valid overtaking sequence found
        # ---------------------------------------------

        if (

            rear_index is not None

            and

            side_index is not None

            and

            front_index is not None

        ):


            start_time = times[rear_index]

            end_time = times[front_index]


            duration = (

                end_time

                -

                start_time

            )



            if duration >= MIN_FOLLOW_TIME:


                side_used = sectors[side_index]


                overtaking_events.append({


                    "Overtaker_ID":

                        vehicle,


                    "Overtaker_Type":

                        vehicle_types.get(

                            vehicle,

                            "Unknown"

                        ),



                    "Overtaken_ID":

                        other_vehicle,


                    "Overtaken_Type":

                        vehicle_types.get(

                            other_vehicle,

                            "Unknown"

                        ),



                    "Start_Time":

                        start_time,


                    "End_Time":

                        end_time,


                    "Duration":

                        duration,



                    "Passing_Side":

                        side_used

                })



    overtaking_df = pd.DataFrame(

        overtaking_events

    )



    print(

        f"Overtaking Events Found : {len(overtaking_df)}"

    )



    overtaking_df.to_excel(

        OVERTAKING_OUTPUT,

        index=False

    )



    print(

        f"Saved : {OVERTAKING_OUTPUT}"

    )



    return overtaking_df



# ============================================================
# GET VEHICLE LONGITUDINAL RANGE
# ============================================================

def get_vehicle_range(
    geometry,
    vehicle_id,
    time
):


    vehicle = geometry[

        (geometry["Track ID"] == vehicle_id)

        &

        (geometry["Time [s]"] == time)

    ]


    if vehicle.empty:

        return None


    vehicle = vehicle.iloc[0]


    points = [

        vehicle["FL_X"],

        vehicle["FR_X"],

        vehicle["RL_X"],

        vehicle["RR_X"]

    ]


    return (

        min(points),

        max(points)

    )



# ============================================================
# CHECK SIDE OVERLAP
# ============================================================

def check_overlap(
    range1,
    range2
):


    if range1 is None or range2 is None:

        return False


    overlap = (

        min(

            range1[1],

            range2[1]

        )

        -

        max(

            range1[0],

            range2[0]

        )

    )


    return overlap > 0


# ============================================================
# FILTERING DETECTION
# ============================================================

def detect_filtering(
    interaction_df,
    geometry,
    vehicle_types
):
    




    print("\nDetecting Filtering Events...")


    filtering_events = []


    # --------------------------------------------------------
    # Get only side interactions
    # --------------------------------------------------------

    side_df = interaction_df[

        interaction_df["Sector"].isin(

            [

                "Left",

                "Right"

            ]

        )

    ].copy()



    grouped = side_df.groupby(

        [

            "Observed_ID",

            "Time"

        ]

    )



    # --------------------------------------------------------
    # Check each vehicle at every timestamp
    # --------------------------------------------------------

    candidates = []


    for (vehicle, time), group in grouped:


        left_vehicle = None

        right_vehicle = None



        left = group[

            group["Sector"] == "Left"

        ]


        right = group[

            group["Sector"] == "Right"

        ]



        if not left.empty:


            left_vehicle = int(

                left.iloc[0]["Neighbor_ID"]

            )



        if not right.empty:


            right_vehicle = int(

                right.iloc[0]["Neighbor_ID"]

            )



        # vehicle between two vehicles

        if (

            left_vehicle is not None

            and

            right_vehicle is not None

        ):


            left_range = get_vehicle_range(

                geometry,

                left_vehicle,

                time

            )


            right_range = get_vehicle_range(

                geometry,

                right_vehicle,

                time

            )


            overlap_status = check_overlap(

                left_range,

                right_range

            )


            if overlap_status:


                candidates.append({


                    "Time":

                        time,


                    "Filtered_ID":

                        vehicle,


                    "Left_ID":

                        left_vehicle,


                    "Right_ID":

                        right_vehicle

                })

            candidates.append({


                "Time":

                    time,


                "Filtered_ID":

                    vehicle,


                "Left_ID":

                    left_vehicle,


                "Right_ID":

                    right_vehicle

            })



    candidate_df = pd.DataFrame(

        candidates

    )


    if candidate_df.empty:


        print("Filtering Events Found : 0")


        return candidate_df



    # --------------------------------------------------------
    # Group continuous filtering events
    # --------------------------------------------------------

    grouped = candidate_df.groupby(

        [

            "Filtered_ID",

            "Left_ID",

            "Right_ID"

        ]

    )



    for (filtered, left, right), group in grouped:


        group = group.sort_values(

            "Time"

        )


        start = None

        end = None

        previous = None



        for _, row in group.iterrows():


            t = row["Time"]



            if start is None:


                start = t

                end = t



            else:


                if t - previous <= MAX_GAP_BREAK:


                    end = t



                else:


                    duration = end - start



                    if duration >= MIN_FOLLOW_TIME:


                        filtering_events.append({


                            "Filtered_ID":

                                filtered,


                            "Filtered_Type":

                                vehicle_types.get(
                                    filtered,
                                    "Unknown"
                                ),


                            "Left_ID":

                                left,


                            "Left_Type":

                                vehicle_types.get(
                                    left,
                                    "Unknown"
                                ),


                            "Right_ID":

                                right,


                            "Right_Type":

                                vehicle_types.get(
                                    right,
                                    "Unknown"
                                ),


                            "Start_Time":

                                start,


                            "End_Time":

                                end,


                            "Duration":

                                duration

                        })



                    start = t

                    end = t



            previous = t



        # save last event

        if start is not None:


            duration = end - start



            if duration >= MIN_FOLLOW_TIME:


                filtering_events.append({


                    "Filtered_ID":

                        filtered,


                    "Filtered_Type":

                        vehicle_types.get(
                            filtered,
                            "Unknown"
                        ),


                    "Left_ID":

                        left,


                    "Left_Type":

                        vehicle_types.get(
                            left,
                            "Unknown"
                        ),


                    "Right_ID":

                        right,


                    "Right_Type":

                        vehicle_types.get(
                            right,
                            "Unknown"
                        ),


                    "Start_Time":

                        start,


                    "End_Time":

                        end,


                    "Duration":

                        duration

                })



    filtering_df = pd.DataFrame(

        filtering_events

    )


    print(

        f"Filtering Events Found : {len(filtering_df)}"

    )


    filtering_df.to_excel(

    FILTERING_OUTPUT,

    index=False

)


    print(

        f"Saved : {FILTERING_OUTPUT}"

    )


    return filtering_df


# ============================================================
# SHIFTING DETECTION
# ============================================================

def detect_shifting(
    geometry,
    vehicle_types
):


    print("\nDetecting Shifting Events...")


    shifting_events = []


    grouped = geometry.groupby(
        "Track ID"
    )


    for vehicle_id, group in grouped:


        group = group.sort_values(
            "Time [s]"
        )


        start_time = None

        start_y = None

        previous_y = None



        for _, row in group.iterrows():


            current_time = row["Time [s]"]

            current_y = row["Centroid_Y"]



            if start_time is None:


                start_time = current_time

                start_y = current_y



            else:


                lateral_shift = abs(

                    current_y - start_y

                )


                duration = (

                    current_time

                    -

                    start_time

                )



                if (

                    lateral_shift >= MIN_SHIFT_DISTANCE

                    and

                    duration >= MIN_SHIFT_TIME

                ):


                    shifting_events.append({


                        "Vehicle_ID":

                            vehicle_id,


                        "Vehicle_Type":

                            vehicle_types.get(
                                vehicle_id,
                                "Unknown"
                            ),


                        "Start_Time":

                            start_time,


                        "End_Time":

                            current_time,


                        "Duration":

                            duration,


                        "Lateral_Shift":

                            lateral_shift

                    })



                    # restart after detecting shift

                    start_time = current_time

                    start_y = current_y



            previous_y = current_y



    shifting_df = pd.DataFrame(

        shifting_events

    )


    print(

        f"Shifting Events Found : {len(shifting_df)}"

    )


    shifting_df.to_excel(

        SHIFTING_OUTPUT,

        index=False

    )


    print(

        f"Saved : {SHIFTING_OUTPUT}"

    )


    return shifting_df


# ============================================================
# FINAL INTERACTION SUMMARY
# ============================================================

def create_interaction_summary(
    following_df,
    overtaking_df,
    filtering_df,
    shifting_df,
    vehicle_types
):


    print("\nCreating Interaction Summary...")


    summary_list = []

    summary_count = []


    all_vehicle_ids = sorted(

        vehicle_types.keys()

    )



    for vehicle_id in all_vehicle_ids:



        # ------------------------------------
        # FOLLOWING
        # ------------------------------------

        followed = following_df[

            following_df["Follower_ID"]
            ==
            vehicle_id

        ]["Leader_ID"].unique()



        # ------------------------------------
        # OVERTAKING
        # ------------------------------------

        overtaken = overtaking_df[

            overtaking_df["Overtaker_ID"]
            ==
            vehicle_id

        ]["Overtaken_ID"].unique()



        # ------------------------------------
        # FILTERING
        # ------------------------------------

        filtering_rows = filtering_df[

            filtering_df["Filtered_ID"]
            ==
            vehicle_id

        ]


        filtered_ids = []


        for _, row in filtering_rows.iterrows():

            filtered_ids.append(

                f'{int(row["Left_ID"])} & {int(row["Right_ID"])}'

            )



        # ------------------------------------
        # SHIFTING
        # ------------------------------------

        shifts = shifting_df[

            shifting_df["Vehicle_ID"]
            ==
            vehicle_id

        ]



        # ====================================
        # SHEET 1
        # ====================================


        summary_list.append({


            "Track ID":

                vehicle_id,


            "Type":

                vehicle_types.get(
                    vehicle_id,
                    "Unknown"
                ),


            "Followed IDs":

                ",".join(
                    map(str, followed)
                ),


            "Overtaken IDs":

                ",".join(
                    map(str, overtaken)
                ),


            "Filtered Between IDs":

                ",".join(
                    filtered_ids
                ),


            "Shifted":

                "Yes"
                if len(shifts) > 0
                else
                "No"

        })



        # ====================================
        # SHEET 2
        # ====================================


        summary_count.append({


            "Track ID":

                vehicle_id,


            "Type":

                vehicle_types.get(
                    vehicle_id,
                    "Unknown"
                ),


            "No. Followed":

                len(followed),


            "No. Overtaken":

                len(overtaken),


            "No. Filtering":

                len(filtered_ids),


            "No. Shifts":

                len(shifts)

        })



    list_df = pd.DataFrame(

        summary_list

    )


    count_df = pd.DataFrame(

        summary_count

    )


    with pd.ExcelWriter(
        SUMMARY_OUTPUT
    ) as writer:


        list_df.to_excel(

            writer,

            sheet_name="Interaction_List",

            index=False

        )


        count_df.to_excel(

            writer,

            sheet_name="Interaction_Count",

            index=False

        )



    print(

        f"Saved : {SUMMARY_OUTPUT}"

    )


    return list_df, count_df

# ============================================================
# MAIN
# ============================================================

def main():


    print("\n================================")
    print("MIXED TRAFFIC BEHAVIOR ANALYSIS")
    print("================================")


    # --------------------------------------------------------
    # Load Input Files
    # --------------------------------------------------------

    geometry, lte = load_files()



    # --------------------------------------------------------
    # Prepare Data
    # --------------------------------------------------------

    geometry, lte = prepare_files(

        geometry,

        lte

    )



    # --------------------------------------------------------
    # Vehicle Type Information
    # --------------------------------------------------------

    vehicle_types = get_vehicle_types(

        geometry

    )



    # --------------------------------------------------------
    # Build Interaction Table
    # --------------------------------------------------------

    interaction_df = build_interaction_table(

        lte

    )



    check_interaction_table(

        interaction_df

    )



    # --------------------------------------------------------
    # Detect Following
    # --------------------------------------------------------

    following_df = detect_following(

        interaction_df,

        vehicle_types

    )


    overtaking_df = detect_overtaking(

    interaction_df,

    vehicle_types

)
    

    filtering_df = detect_filtering(

    interaction_df,

    geometry,

    vehicle_types

)
    shifting_df = detect_shifting(

    geometry,

    vehicle_types
)
    summary_list, summary_count = create_interaction_summary(

    following_df,

    overtaking_df,

    filtering_df,

    shifting_df,

    vehicle_types

)


    print("\n================================")

    print("ANALYSIS COMPLETED SUCCESSFULLY")

    print("================================")



if __name__ == "__main__":


    main()
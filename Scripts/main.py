import subprocess
import time
import os


# ============================================================
# PROJECT PIPELINE CONTROLLER
# ============================================================

print("\n===================================")
print(" VEHICLE INTERACTION PIPELINE START ")
print("===================================")


start_time = time.time()


# ============================================================
# STEP 1 : CLEANING
# ============================================================

print("\n\nSTEP 1 : CLEANING RAW DATA")
print("-----------------------------------")


subprocess.run(

    [
        "python",
        "Scripts/cleaning.py"
    ],

    check=True

)


print("Cleaning Completed")


# ============================================================
# PROCESS LANES
# ============================================================

lanes = [

    "Lane_A",

    "Lane_B"

]


for lane in lanes:


    print("\n===================================")

    print(f" PROCESSING {lane}")

    print("===================================")


    # ========================================================
    # STEP 2 : GEOMETRY
    # ========================================================

    print("\nSTEP 2 : GEOMETRY CREATION")

    subprocess.run(
    [
        "python",
        "Scripts/geometry.py",
        lane
    ],
    check=True
)


    print(
        f"{lane} Geometry Completed"
    )


    # ========================================================
    # STEP 3 : LTE
    # ========================================================

    print("\nSTEP 3 : LTE CREATION")


    subprocess.run(
    [
        "python",
        "Scripts/lte.py",
        lane
    ],
    check=True
)


    print(
        f"{lane} LTE Completed"
    )


    # ========================================================
    # STEP 4 : BEHAVIOR
    # ========================================================

    print("\nSTEP 4 : BEHAVIOR ANALYSIS")


    subprocess.run(
    [
        "python",
        "Scripts/behavior.py",
        lane
    ],
    check=True
)


    print(
        f"{lane} Behavior Completed"
    )



# ============================================================
# FINISH
# ============================================================

end_time = time.time()


print("\n===================================")

print(" FULL PIPELINE COMPLETED SUCCESSFULLY")

print("===================================")


print(

    f"Total Time : {(end_time-start_time)/60:.2f} minutes"

)
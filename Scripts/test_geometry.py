import pandas as pd
import matplotlib.pyplot as plt

# ============================================================
# USER INPUT
# ============================================================

FILE = r"Cleaned_Data\Lane_A_Cleaned_Trajectory.xlsx"

# Choose a timestamp to visualize
TIME_TO_PLOT = 120.0

# ============================================================
# READ FILE
# ============================================================

df = pd.read_excel(FILE)

# Get vehicles at one timestamp
df = df[df["Time [s]"] == TIME_TO_PLOT].copy()

print(f"Vehicles at {TIME_TO_PLOT} sec =", len(df))

# ============================================================
# PLOT CENTROIDS ONLY
# ============================================================

plt.figure(figsize=(14,6))

plt.scatter(
    df["New_X"],
    df["New_Y"],
    color="blue",
    s=25
)

# Write Track IDs
for _, row in df.iterrows():

    plt.text(
        row["New_X"],
        row["New_Y"],
        str(int(row["Track ID"])),
        fontsize=8
    )

plt.xlabel("New X (m)")
plt.ylabel("New Y (m)")

plt.title(f"Vehicles at Time = {TIME_TO_PLOT} s")

plt.grid(True)

plt.axis("equal")

plt.show()
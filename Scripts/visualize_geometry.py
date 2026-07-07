
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ============================================================
# USER SETTINGS
# ============================================================

FILE = r"Cleaned_Data\Lane_A_Cleaned_Trajectory.xlsx"
TRACK_ID = 20

# ============================================================
# VEHICLE DIMENSIONS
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
# READ FILE
# ============================================================

df = pd.read_excel(FILE)

df.rename(columns={
    "New_X": "Centroid_X",
    "New_Y": "Centroid_Y"
}, inplace=True)

df["Length"] = df["Type"].map(lambda x: VEHICLE_DIMS[x][0])
df["Width"]  = df["Type"].map(lambda x: VEHICLE_DIMS[x][1])

# ============================================================
# SELECT ONE VEHICLE
# ============================================================

vehicle = df[df["Track ID"] == TRACK_ID].copy()

if vehicle.empty:
    print("Vehicle not found.")
    raise SystemExit

# Pick the middle frame of this vehicle
row = vehicle.iloc[len(vehicle)//2]

# ============================================================
# GEOMETRY
# ============================================================

theta = row["Angle [rad]"]

cx = row["Centroid_X"]
cy = row["Centroid_Y"]

L = row["Length"]
W = row["Width"]

hl = L / 2
hw = W / 2

c = np.cos(theta)
s = np.sin(theta)

FL = (
    cx + hl*c - hw*s,
    cy + hl*s + hw*c
)

FR = (
    cx + hl*c + hw*s,
    cy + hl*s - hw*c
)

RR = (
    cx - hl*c + hw*s,
    cy - hl*s - hw*c
)

RL = (
    cx - hl*c - hw*s,
    cy - hl*s + hw*c
)


import numpy as np

print("\n----- Geometry Check -----")

front_width = np.sqrt(
    (FL[0] - FR[0])**2 +
    (FL[1] - FR[1])**2
)

rear_width = np.sqrt(
    (RL[0] - RR[0])**2 +
    (RL[1] - RR[1])**2
)

left_length = np.sqrt(
    (FL[0] - RL[0])**2 +
    (FL[1] - RL[1])**2
)

right_length = np.sqrt(
    (FR[0] - RR[0])**2 +
    (FR[1] - RR[1])**2
)

print(f"Front Width : {front_width:.3f}")
print(f"Rear Width  : {rear_width:.3f}")
print(f"Left Length : {left_length:.3f}")
print(f"Right Length: {right_length:.3f}")

# ============================================================
# PLOT
# ============================================================

plt.figure(figsize=(8,8))

x = [FL[0], FR[0], RR[0], RL[0], FL[0]]
y = [FL[1], FR[1], RR[1], RL[1], FL[1]]

plt.plot(x, y, linewidth=2)
plt.scatter(cx, cy, color="red", s=70)

plt.arrow(
    cx,
    cy,
    c,
    s,
    width=0.03,
    length_includes_head=True
)

plt.text(cx, cy, str(TRACK_ID))

plt.grid(True)
plt.axis("equal")

plt.title(
    f"Track {TRACK_ID}   Time = {row['Time [s]']:.3f} s"
)

plt.show()


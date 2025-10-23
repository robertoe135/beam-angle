import math
from typing import Optional

import numpy as np
import matplotlib.pyplot as plt
import streamlit as st


st.set_page_config(page_title="Beam & Field Coverage – Sectional Visualizer", layout="centered")

st.title("Beam & Field Coverage – Sectional Visualizer")
st.caption("Compute coverage at a calculation plane and visualize a sectional diagram of the light cone(s).")

with st.sidebar:
    st.header("Inputs")
    beam_angle_deg = st.number_input("Beam angle (°) – required", min_value=0.0, max_value=180.0, value=40.0, step=0.5)
    field_angle_deg: Optional[float] = st.number_input("Field angle (°) – optional", min_value=0.0, max_value=180.0, value=0.0, step=0.5, help="Set to 0 to omit.")
    room_height_ft = st.number_input("Room height (ft)", min_value=0.1, value=10.0, step=0.1)
    room_width_ft  = st.number_input("Room width (ft) – section width", min_value=0.1, value=12.0, step=0.1)
    calc_height_ft = st.number_input("Calculation plane height above floor (ft)", min_value=0.0, value=2.5, step=0.1, help="0 = floor plane")

    st.markdown("---")
    st.write("Assumptions:")
    st.write("- Fixture is ceiling-mounted at the centerline, aiming straight down.")
    st.write("- Angles are **full** angles (edge-to-edge).")
    st.write("- Diagram is a centerline **section**.")

# Clamp calc plane within room
calc_height_ft = max(0.0, min(calc_height_ft, room_height_ft))
throw_distance_ft = room_height_ft - calc_height_ft  # vertical distance from luminaire to calc plane

def footprint_diameter(angle_deg: float, distance_ft: float) -> float:
    if angle_deg <= 0 or distance_ft <= 0:
        return 0.0
    return 2.0 * distance_ft * math.tan(math.radians(angle_deg / 2.0))

beam_diam_ft = footprint_diameter(beam_angle_deg, throw_distance_ft)
field_diam_ft = footprint_diameter(field_angle_deg, throw_distance_ft) if field_angle_deg and field_angle_deg > 0 else None

# Coverage vs room width (for the section)
coverage_within_room_ft = min(beam_diam_ft, room_width_ft)
spill_overlap_ft = max(0.0, beam_diam_ft - room_width_ft)
coverage_pct = 0.0 if room_width_ft <= 0 else (coverage_within_room_ft / room_width_ft) * 100.0

col1, col2 = st.columns(2)
with col1:
    st.subheader("Numerical Output")
    st.write(f"**Throw distance:** {throw_distance_ft:.2f} ft (ceiling to calc plane)")
    st.write(f"**Beam diameter @ calc plane:** {beam_diam_ft:.2f} ft")
    if field_diam_ft is not None:
        st.write(f"**Field diameter @ calc plane:** {field_diam_ft:.2f} ft")
    st.write(f"**Room width (section):** {room_width_ft:.2f} ft")
    st.write(f"**Coverage within room (beam):** {coverage_within_room_ft:.2f} ft ({coverage_pct:.1f}%)")
    if spill_overlap_ft > 0:
        st.write(f"**Spill beyond walls (beam):** {spill_overlap_ft:.2f} ft (total past both sides)")

with col2:
    st.subheader("Parameters")
    st.json({
        "beam_angle_deg": beam_angle_deg,
        "field_angle_deg": field_angle_deg if field_diam_ft is not None else None,
        "room_height_ft": room_height_ft,
        "room_width_ft": room_width_ft,
        "calc_height_ft": calc_height_ft,
        "throw_distance_ft": throw_distance_ft
    })

# --- Diagram ---
# Coordinate system for plot (feet)
# x: horizontal (section width), y: vertical (height). Origin at left wall/floor corner for clarity.
fig, ax = plt.subplots(figsize=(7, 6))

# Room outline
ax.plot([0, room_width_ft, room_width_ft, 0, 0], [0, 0, room_height_ft, room_height_ft, 0])

# Draw calculation plane
ax.axhline(calc_height_ft, linestyle="--", linewidth=1)
ax.text(0.02 * room_width_ft, calc_height_ft + 0.1, f"Calc plane {calc_height_ft:.2f} ft", fontsize=9, va="bottom")

# Fixture position (center on ceiling)
fixture_x = room_width_ft / 2.0
fixture_y = room_height_ft
ax.plot([fixture_x], [fixture_y], marker="o")

# Compute cone edges (beam)
def cone_edges(angle_deg: float, y0: float, y_plane: float, x_center: float):
    if angle_deg <= 0 or y_plane >= y0:
        return None
    half_spread = (y0 - y_plane) * math.tan(math.radians(angle_deg / 2.0))
    return (x_center - half_spread, y_plane), (x_center + half_spread, y_plane)

beam_edges = cone_edges(beam_angle_deg, fixture_y, calc_height_ft, fixture_x)
field_edges = cone_edges(field_angle_deg, fixture_y, calc_height_ft, fixture_x) if field_diam_ft is not None else None

# Draw beam cone down to calc plane (edge lines)
if beam_edges is not None:
    # Edge lines from fixture to calc plane intersections
    ax.plot([fixture_x, beam_edges[0][0]], [fixture_y, beam_edges[0][1]], linewidth=1)
    ax.plot([fixture_x, beam_edges[1][0]], [fixture_y, beam_edges[1][1]], linewidth=1)
    # Beam footprint at calc plane
    ax.plot([beam_edges[0][0], beam_edges[1][0]], [calc_height_ft, calc_height_ft], linewidth=3)
    # Annotate beam angle arc (near fixture)
    arc_r = min(1.2, room_height_ft * 0.12)
    arc_t = np.linspace(-math.radians(beam_angle_deg/2), math.radians(beam_angle_deg/2), 50)
    arc_x = fixture_x + arc_r * np.sin(arc_t)
    arc_y = fixture_y - arc_r * np.cos(arc_t)
    ax.plot(arc_x, arc_y, linewidth=1)
    ax.text(fixture_x + arc_r + 0.1, fixture_y - arc_r * 0.6, f"{beam_angle_deg:.1f}° beam", fontsize=9, va="center")

# Draw field cone if provided
if field_edges is not None:
    ax.plot([fixture_x, field_edges[0][0]], [fixture_y, field_edges[0][1]], linestyle=":", linewidth=1)
    ax.plot([fixture_x, field_edges[1][0]], [fixture_y, field_edges[1][1]], linestyle=":", linewidth=1)
    ax.plot([field_edges[0][0], field_edges[1][0]], [calc_height_ft, calc_height_ft], linestyle=":", linewidth=2)
    # Field angle annotation
    arc_r2 = min(1.6, room_height_ft * 0.16)
    arc_t2 = np.linspace(-math.radians(field_angle_deg/2), math.radians(field_angle_deg/2), 50)
    arc_x2 = fixture_x + arc_r2 * np.sin(arc_t2)
    arc_y2 = fixture_y - arc_r2 * np.cos(arc_t2)
    ax.plot(arc_x2, arc_y2, linewidth=1, linestyle=":")
    ax.text(fixture_x + arc_r2 + 0.1, fixture_y - arc_r2 * 0.6, f"{field_angle_deg:.1f}° field", fontsize=9, va="center")

# Shade covered portion within room at calc plane
if beam_edges is not None:
    x_left = max(0.0, beam_edges[0][0])
    x_right = min(room_width_ft, beam_edges[1][0])
    if x_right > x_left:
        ax.fill_between([x_left, x_right], [calc_height_ft, calc_height_ft], [calc_height_ft + 0.01, calc_height_ft + 0.01], alpha=0.3)

# Walls labels
ax.text(0.1, 0.2, "Wall", fontsize=8, rotation=90, va="bottom")
ax.text(room_width_ft - 0.1, 0.2, "Wall", fontsize=8, rotation=270, va="bottom", ha="right")

# Axes styling
ax.set_xlim(0, room_width_ft)
ax.set_ylim(0, room_height_ft * 1.05)
ax.set_xlabel("Section width (ft)")
ax.set_ylabel("Height (ft)")
ax.set_aspect("equal", adjustable="box")
ax.set_title("Sectional Diagram")

st.pyplot(fig, clear_figure=True)

st.markdown("---")
st.markdown("**Export**")
# Provide a quick CSV summary for downstream use
import io
import csv

csv_buf = io.StringIO()
writer = csv.writer(csv_buf)
writer.writerow(["parameter", "value"])
writer.writerow(["beam_angle_deg", beam_angle_deg])
writer.writerow(["field_angle_deg", field_angle_deg if field_diam_ft is not None else ""])
writer.writerow(["room_height_ft", room_height_ft])
writer.writerow(["room_width_ft", room_width_ft])
writer.writerow(["calc_height_ft", calc_height_ft])
writer.writerow(["throw_distance_ft", throw_distance_ft])
writer.writerow(["beam_diameter_at_calc_ft", beam_diam_ft])
writer.writerow(["field_diameter_at_calc_ft", field_diam_ft if field_diam_ft is not None else ""])
writer.writerow(["coverage_within_room_ft", coverage_within_room_ft])
writer.writerow(["spill_overlap_ft", spill_overlap_ft])
writer.writerow(["coverage_pct", coverage_pct])

st.download_button("Download summary CSV", csv_buf.getvalue(), file_name="beam_section_summary.csv", mime="text/csv")

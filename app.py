"""
====================================================================
AI DOCUMENTATION
====================================================================
AI tools used: Claude (Anthropic), used conversationally to draft,
review, and iterate on this Streamlit app.

Key prompts used:
1. "Build a Streamlit pipe-flow pressure drop calculator using the
   Darcy-Weisbach equation. Sidebar should let the user pick a fluid,
   pipe diameter, pipe length, velocity, and roughness. Show the
   Reynolds number, friction factor, and pressure drop, plus a chart
   of pressure drop vs velocity."
2. "The friction factor calculation blows up (log of a negative
   number) when Reynolds number is very low but still turbulent-ish,
   and it doesn't handle laminar flow separately. Fix this and make
   sure the app doesn't crash on edge-case inputs like a very small
   diameter or velocity near zero."
3. "Add a Pandas results table that sweeps velocity over a range and
   shows Reynolds number, friction factor, flow regime, and pressure
   drop per row, and wrap the whole calculation in proper error
   handling so bad inputs show a st.warning instead of a traceback."

Most important thing manually fixed/verified:
The AI's first draft used a single friction-factor formula
(Swamee-Jain) for all Reynolds numbers, which is only valid for
turbulent flow (Re > ~4000) and produces incorrect or NaN results
in the laminar/transitional range. I manually added the laminar
branch (f = 64/Re for Re < 2300) and verified the transition matches
standard fluid mechanics textbook values (e.g. Re < 2300 -> f
decreasing linearly, not the Colebrook-based curve) before trusting
the chart and table output.
====================================================================
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Pipe Flow Pressure Drop Calculator", page_icon="🛢️", layout="wide")

st.title("🛢️ Pipe Flow Pressure Drop Calculator")
st.caption("A Darcy-Weisbach based tool for estimating frictional pressure drop in pipe flow")

st.markdown(
    """
    **How to use this app:**
    1. Choose a fluid and set the pipe geometry in the sidebar on the left.
    2. Set the flow velocity you want to analyse.
    3. The app calculates the Reynolds number, friction factor, and pressure drop,
       plots how pressure drop varies with velocity, and shows a results table
       swept across a range of velocities.
    4. If an input is physically invalid (e.g. zero diameter), a warning is shown
       instead of the app crashing.
    """
)

st.sidebar.header("Input Parameters")

fluid = st.sidebar.selectbox("Fluid", ["Water", "Crude Oil (light)", "Natural Gas (approx. liquid-eq)"])
diameter_mm = st.sidebar.slider("Pipe internal diameter (mm)", min_value=0, max_value=500, value=100, step=5)
length_m = st.sidebar.number_input("Pipe length (m)", min_value=0.0, max_value=10000.0, value=100.0, step=10.0)
velocity = st.sidebar.slider("Flow velocity (m/s)", min_value=0.0, max_value=10.0, value=2.0, step=0.1)
roughness_mm = st.sidebar.number_input("Pipe absolute roughness (mm)", min_value=0.0, max_value=5.0, value=0.045, step=0.005,
                                        help="0.045 mm is typical for commercial steel pipe")

# Fluid property lookup (density in kg/m3, dynamic viscosity in Pa.s)
FLUID_PROPERTIES = {
    "Water": {"density": 1000.0, "viscosity": 0.001},
    "Crude Oil (light)": {"density": 850.0, "viscosity": 0.008},
    "Natural Gas (approx. liquid-eq)": {"density": 0.8, "viscosity": 0.000011},
}


def reynolds_number(rho, v, D, mu):
    """Reynolds number Re = rho * v * D / mu"""
    return (rho * v * D) / mu


def friction_factor(Re, roughness, D):
    """
    Darcy friction factor.
    Laminar (Re < 2300): f = 64/Re
    Turbulent: Swamee-Jain explicit approximation of Colebrook-White
    """
    if Re < 2300:
        return 64.0 / Re
    rel_roughness = roughness / D
    return 0.25 / (np.log10(rel_roughness / 3.7 + 5.74 / Re ** 0.9)) ** 2


def flow_regime(Re):
    if Re < 2300:
        return "Laminar"
    elif Re < 4000:
        return "Transitional"
    return "Turbulent"


def pressure_drop_pa(f, L, D, rho, v):
    """Darcy-Weisbach: dP = f * (L/D) * (rho * v^2 / 2)"""
    return f * (L / D) * (rho * v ** 2 / 2)


# --- Input validation: show a warning instead of crashing on bad inputs ---
errors = []
if diameter_mm <= 0:
    errors.append("Pipe diameter must be greater than 0 mm.")
if length_m <= 0:
    errors.append("Pipe length must be greater than 0 m.")
if velocity <= 0:
    errors.append("Flow velocity must be greater than 0 m/s.")

if errors:
    for msg in errors:
        st.warning(f"⚠️ {msg}")
    st.info("Please adjust the sidebar inputs to valid, physically meaningful values to see results.")
    st.stop()

try:
    # --- Core calculation at the chosen operating point ---
    D = diameter_mm / 1000.0
    roughness = roughness_mm / 1000.0
    rho = FLUID_PROPERTIES[fluid]["density"]
    mu = FLUID_PROPERTIES[fluid]["viscosity"]

    Re = reynolds_number(rho, velocity, D, mu)
    f = friction_factor(Re, roughness, D)
    dP = pressure_drop_pa(f, length_m, D, rho, velocity)

    col1, col2, col3 = st.columns(3)
    col1.metric("Reynolds number", f"{Re:,.0f}")
    col2.metric("Friction factor", f"{f:.4f}")
    col3.metric("Pressure drop", f"{dP/1000:,.2f} kPa")
    st.caption(f"Flow regime: **{flow_regime(Re)}**")

    # --- Chart: pressure drop vs velocity ---
    velocities = np.linspace(0.1, 10.0, 100)
    dp_curve = [
        pressure_drop_pa(friction_factor(reynolds_number(rho, v, D, mu), roughness, D), length_m, D, rho, v) / 1000
        for v in velocities
    ]

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=velocities, y=dp_curve, mode="lines", name="Pressure drop"))
    fig.add_trace(go.Scatter(x=[velocity], y=[dP / 1000], mode="markers", name="Current input",
                              marker=dict(size=12, color="red")))
    fig.update_layout(title="Pressure Drop vs. Velocity", xaxis_title="Velocity (m/s)",
                       yaxis_title="Pressure drop (kPa)")
    st.plotly_chart(fig, use_container_width=True)

    # --- Results table: sweep velocity over a range ---
    st.subheader("Results table (swept across a range of velocities)")
    sweep_velocities = np.round(np.linspace(0.5, 10.0, 20), 2)
    rows = []
    for v in sweep_velocities:
        Re_i = reynolds_number(rho, v, D, mu)
        f_i = friction_factor(Re_i, roughness, D)
        dP_i = pressure_drop_pa(f_i, length_m, D, rho, v)
        rows.append({
            "Velocity (m/s)": v,
            "Reynolds number": round(Re_i, 0),
            "Flow regime": flow_regime(Re_i),
            "Friction factor": round(f_i, 5),
            "Pressure drop (kPa)": round(dP_i / 1000, 2),
        })
    results_df = pd.DataFrame(rows)
    st.dataframe(results_df, use_container_width=True)

except (ValueError, ZeroDivisionError) as e:
    st.warning(f"⚠️ Could not compute results for these inputs: {e}")
    st.info("Try adjusting the velocity, diameter, or roughness in the sidebar.")

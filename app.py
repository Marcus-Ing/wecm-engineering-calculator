
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from calculator import MATERIALS, calculate_voltage_loss


st.set_page_config(
    page_title="WECM Engineering Calculator",
    page_icon="⚡",
    layout="wide",
)

st.title("WECM Engineering Calculator")
st.subheader("Wire Voltage Loss and Joule Heating")

# ==========================================
# SIDEBAR: INPUT PARAMETERS
# ==========================================

st.sidebar.header("Input Parameters")

# Material properties
st.sidebar.subheader("Material Properties")

material = st.sidebar.selectbox(
    "Wire material",
    list(MATERIALS.keys()),
)

rho20 = st.sidebar.number_input(
    "Electrical resistivity at 20 °C [Ω·m]",
    min_value=1e-10,
    value=MATERIALS[material]["rho"],
    step=1e-9,
    format="%.4e",
    key=f"rho_{material}",
)

alpha = st.sidebar.number_input(
    "Temperature coefficient [1/K]",
    value=MATERIALS[material]["alpha"],
    step=0.0001,
    format="%.6f",
    key=f"alpha_{material}",
)

temperature = st.sidebar.number_input(
    "Wire temperature [°C]",
    min_value=0.0,
    max_value=1000.0,
    value=20.0,
    step=5.0,
)

# Wire geometry
st.sidebar.subheader("Wire Geometry")

length = st.sidebar.number_input(
    "Exposed wire length [mm]",
    min_value=1.0,
    value=450.0,
    step=10.0,
)

diameter = st.sidebar.number_input(
    "Wire diameter [mm]",
    min_value=0.01,
    value=0.9,
    step=0.1,
    format="%.3f",
)

position_percent = st.sidebar.slider(
    "Workpiece position [% of wire length]",
    min_value=1,
    max_value=99,
    value=50,
)

position = length * position_percent / 100

st.sidebar.write(
    f"Workpiece position: {position:.2f} mm"
)

# Electrical parameters
st.sidebar.subheader("Electrical Parameters")

current = st.sidebar.number_input(
    "Machining current [A]",
    min_value=0.0,
    value=50.0,
    step=5.0,
)

supply_voltage = st.sidebar.number_input(
    "Supply voltage [V]",
    min_value=0.1,
    value=10.0,
    step=1.0,
)

contact_mode = st.sidebar.radio(
    "Electrical contact arrangement",
    ["Single-sided", "Double-sided"],
)

contact_r1 = st.sidebar.number_input(
    "Upper contact resistance [mΩ]",
    min_value=0.0,
    value=0.0,
    step=0.1,
) / 1000

contact_r2 = st.sidebar.number_input(
    "Lower contact resistance [mΩ]",
    min_value=0.0,
    value=0.0,
    step=0.1,
    disabled=contact_mode == "Single-sided",
) / 1000

duty_cycle = st.sidebar.slider(
    "Pulse duty cycle [%]",
    min_value=0,
    max_value=100,
    value=100,
)

# ==========================================
# BACKEND CALCULATION
# ==========================================

params = {
    "length_mm": length,
    "diameter_mm": diameter,
    "position_mm": position,
    "current": current,
    "supply_voltage": supply_voltage,
    "rho20": rho20,
    "alpha": alpha,
    "temperature": temperature,
    "contact_mode": contact_mode,
    "contact_r1": contact_r1,
    "contact_r2": contact_r2,
    "duty_cycle": duty_cycle,
}

try:
    result = calculate_voltage_loss(**params)
except ValueError as error:
    st.error(str(error))
    st.stop()

# ==========================================
# MAIN RESULTS
# ==========================================

st.header("Calculation Results")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Voltage Loss",
    f"{result['voltage_drop']:.3f} V",
)

c2.metric(
    "Available Gap Voltage",
    f"{result['gap_voltage']:.3f} V",
)

c3.metric(
    "Percentage Loss",
    f"{result['voltage_loss_percent']:.2f} %",
)

c4.metric(
    "Total Power Loss",
    f"{result['total_power_loss']:.2f} W",
)

if not result["feasible"]:
    st.error(
        "The specified current cannot be achieved "
        "with this supply voltage and resistance."
    )

c1, c2, c3 = st.columns(3)

c1.metric(
    "Equivalent Resistance",
    f"{result['equivalent_resistance'] * 1000:.3f} mΩ",
)

c2.metric(
    "Upper Contact Current",
    f"{result['current1']:.2f} A",
)

c3.metric(
    "Lower Contact Current",
    f"{result['current2']:.2f} A",
)

# ==========================================
# DETAILED RESULTS
# ==========================================

st.header("Detailed Results")

details = pd.DataFrame({
    "Parameter": [
        "Wire cross-sectional area",
        "Operating resistivity",
        "Upper wire length",
        "Lower wire length",
        "Upper branch resistance",
        "Lower branch resistance",
        "Upper wire current density",
        "Lower wire current density",
        "Wire power loss",
        "Contact power loss",
        "Average power loss",
    ],
    "Value": [
        f"{result['area_mm2']:.4f}",
        f"{result['resistivity']:.4e}",
        f"{result['length1_mm']:.2f}",
        f"{result['length2_mm']:.2f}",
        f"{result['resistance1'] * 1000:.3f}",
        f"{result['resistance2'] * 1000:.3f}",
        f"{result['current_density1']:.2f}",
        f"{result['current_density2']:.2f}",
        f"{result['wire_power_loss']:.2f}",
        f"{result['contact_power_loss']:.2f}",
        f"{result['average_power_loss']:.2f}",
    ],
    "Unit": [
        "mm²", "Ω·m", "mm", "mm",
        "mΩ", "mΩ", "A/mm²", "A/mm²",
        "W", "W", "W",
    ],
})

st.dataframe(
    details,
    hide_index=True,
    use_container_width=True,
)

# ==========================================
# SINGLE VS DOUBLE-SIDED COMPARISON
# ==========================================

st.header("Contact Configuration Comparison")

single = calculate_voltage_loss(
    **{**params, "contact_mode": "Single-sided"}
)

double = calculate_voltage_loss(
    **{**params, "contact_mode": "Double-sided"}
)

comparison = pd.DataFrame({
    "Parameter": [
        "Resistance [mΩ]",
        "Voltage loss [V]",
        "Gap voltage [V]",
        "Voltage loss [%]",
        "Power loss [W]",
    ],
    "Single-sided": [
        single["equivalent_resistance"] * 1000,
        single["voltage_drop"],
        single["gap_voltage"],
        single["voltage_loss_percent"],
        single["total_power_loss"],
    ],
    "Double-sided": [
        double["equivalent_resistance"] * 1000,
        double["voltage_drop"],
        double["gap_voltage"],
        double["voltage_loss_percent"],
        double["total_power_loss"],
    ],
})

st.dataframe(
    comparison.round(3),
    hide_index=True,
    use_container_width=True,
)

# ==========================================
# CURRENT SWEEP
# ==========================================

st.header("Influence of Machining Current")

max_current = st.number_input(
    "Maximum current for analysis [A]",
    min_value=1.0,
    value=200.0,
    step=10.0,
)

currents = np.linspace(0, max_current, 201)

R_single = single["equivalent_resistance"]
R_double = double["equivalent_resistance"]

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=currents,
    y=currents * R_single,
    name="Single-sided",
    mode="lines",
))

fig.add_trace(go.Scatter(
    x=currents,
    y=currents * R_double,
    name="Double-sided",
    mode="lines",
))

fig.add_hline(
    y=supply_voltage,
    line_dash="dash",
    annotation_text="Supply voltage limit",
)

fig.update_layout(
    title="Voltage Loss vs. Machining Current",
    xaxis_title="Machining current [A]",
    yaxis_title="Voltage loss [V]",
    hovermode="x unified",
)

st.plotly_chart(fig, use_container_width=True)

# ==========================================
# POWER LOSS GRAPH
# ==========================================

fig_power = go.Figure()

fig_power.add_trace(go.Scatter(
    x=currents,
    y=currents**2 * R_single,
    name="Single-sided",
))

fig_power.add_trace(go.Scatter(
    x=currents,
    y=currents**2 * R_double,
    name="Double-sided",
))

fig_power.update_layout(
    title="Joule Heating vs. Machining Current",
    xaxis_title="Machining current [A]",
    yaxis_title="Power loss [W]",
    hovermode="x unified",
)

st.plotly_chart(fig_power, use_container_width=True)

st.caption(
    "Current sweeps are theoretical. Operating points "
    "where voltage loss reaches or exceeds the supply "
    "voltage are not physically achievable."
)

# ==========================================
# EXPORT RESULTS
# ==========================================

st.header("Export Results")

export_data = pd.DataFrame([{**params, **result}])

st.download_button(
    label="Download calculation results (CSV)",
    data=export_data.to_csv(index=False),
    file_name="wecm_calculation_results.csv",
    mime="text/csv",
)

st.caption(
    "WECMII Engineering Calculator | Voltage Loss Module"
)

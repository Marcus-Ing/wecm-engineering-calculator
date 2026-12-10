import math


# Material properties at 20 degrees Celsius
MATERIALS = {
    "Tungsten": {"rho": 5.6e-8, "alpha": 0.0045},
    "Copper": {"rho": 1.68e-8, "alpha": 0.00393},
    "Brass": {"rho": 7.0e-8, "alpha": 0.0015},
    "Molybdenum": {"rho": 5.3e-8, "alpha": 0.0046},
    "Stainless Steel 304": {"rho": 7.2e-7, "alpha": 0.00094},
    "Custom": {"rho": 5.6e-8, "alpha": 0.0045},
}


def calculate_voltage_loss(
    length_mm,
    diameter_mm,
    position_mm,
    current,
    supply_voltage,
    rho20,
    alpha,
    temperature=20.0,
    contact_mode="Single-sided",
    contact_r1=0.0,
    contact_r2=0.0,
    duty_cycle=100.0,
):

    # Input validation
    if length_mm <= 0 or diameter_mm <= 0:
        raise ValueError("Length and diameter must be positive.")

    if not 0 < position_mm < length_mm:
        raise ValueError("Workpiece must be between the contacts.")

    if rho20 <= 0 or current < 0 or supply_voltage <= 0:
        raise ValueError("Invalid electrical parameters.")

    if contact_r1 < 0 or contact_r2 < 0:
        raise ValueError("Contact resistance cannot be negative.")

    if not 0 <= duty_cycle <= 100:
        raise ValueError("Duty cycle must be between 0 and 100.")

    # Convert mm to metres
    L = length_mm / 1000
    d = diameter_mm / 1000
    x = position_mm / 1000

    # Wire cross-sectional area [m²]
    A = math.pi * d**2 / 4

    # Temperature-dependent resistivity [ohm m]
    rho = rho20 * (1 + alpha * (temperature - 20))

    if rho <= 0:
        raise ValueError("Calculated resistivity must be positive.")

    # Length of each wire section [m]
    L1 = x
    L2 = L - x

    # Wire resistance [ohm]
    R_wire1 = rho * L1 / A
    R_wire2 = rho * L2 / A

    # Total branch resistance
    R1 = R_wire1 + contact_r1
    R2 = R_wire2 + contact_r2

    # Electrical contact configuration
    if contact_mode == "Single-sided":

        R_eq = R1
        I1 = current
        I2 = 0.0

    elif contact_mode == "Double-sided":

        # Parallel resistance
        R_eq = (R1 * R2) / (R1 + R2)

        # Current divider
        I1 = current * R2 / (R1 + R2)
        I2 = current * R1 / (R1 + R2)

    else:
        raise ValueError("Unknown contact configuration.")

    # Voltage drop [V]
    voltage_drop = current * R_eq

    # Remaining voltage at machining gap [V]
    gap_voltage = supply_voltage - voltage_drop

    # Percentage voltage loss
    voltage_loss_percent = (
        voltage_drop / supply_voltage
    ) * 100

    # Joule heating in each wire section [W]
    P_wire1 = I1**2 * R_wire1
    P_wire2 = I2**2 * R_wire2

    # Contact power losses [W]
    P_contact1 = I1**2 * contact_r1
    P_contact2 = I2**2 * contact_r2

    # Total power losses [W]
    P_wire = P_wire1 + P_wire2
    P_contact = P_contact1 + P_contact2
    P_total = P_wire + P_contact

    # Average power for pulsed operation
    P_average = P_total * duty_cycle / 100

    # Current density in the wire [A/mm²]
    J1 = I1 / (A * 1e6)
    J2 = I2 / (A * 1e6)

    return {
        "area_mm2": A * 1e6,
        "resistivity": rho,
        "length1_mm": L1 * 1000,
        "length2_mm": L2 * 1000,
        "resistance1": R1,
        "resistance2": R2,
        "equivalent_resistance": R_eq,
        "current1": I1,
        "current2": I2,
        "voltage_drop": voltage_drop,
        "gap_voltage": gap_voltage,
        "voltage_loss_percent": voltage_loss_percent,
        "wire_power_loss": P_wire,
        "contact_power_loss": P_contact,
        "total_power_loss": P_total,
        "average_power_loss": P_average,
        "current_density1": J1,
        "current_density2": J2,
        "feasible": gap_voltage > 0,
    }

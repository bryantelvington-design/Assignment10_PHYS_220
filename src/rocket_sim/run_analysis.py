"""Run a reproducible rocket parameter study and save plots and data."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .model import Rocket, SimulationConfig, SimulationResult, simulate

RESULTS_DIR = Path("results")


def make_rocket(
    thrust_multiplier: float = 1.0,
    payload_mass: float = 1_000.0,
    propellant_mass: float = 12_000.0,
) -> Rocket:
    """Representative research vehicle, not a real rocket design."""
    return Rocket(
        dry_mass=3_000.0,
        propellant_mass=propellant_mass,
        payload_mass=payload_mass,
        max_thrust=420_000.0 * thrust_multiplier,
        specific_impulse=290.0,
        drag_coefficient=0.45,
        reference_area=3.0,
    )


def save_csv(result: SimulationResult, path: Path) -> None:
    """Save sampled states so plots can be independently reproduced."""
    columns = (
        "time_s", "altitude_m", "velocity_m_s", "mass_kg", "thrust_N",
        "drag_N", "weight_N", "density_kg_m3", "dynamic_pressure_Pa",
    )
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(columns)
        writer.writerows(zip(
            result.time, result.altitude, result.velocity, result.mass,
            result.thrust, result.drag, result.gravity_force, result.density,
            result.dynamic_pressure,
        ))


def plot_baseline(result: SimulationResult, path: Path) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    axes[0, 0].plot(result.time, result.altitude / 1_000)
    axes[0, 0].axhline(100, color="black", linestyle="--", label="Kármán line")
    axes[0, 0].set(xlabel="Time (s)", ylabel="Altitude (km)", title="Altitude")
    axes[0, 0].legend()

    axes[0, 1].plot(result.time, result.velocity)
    axes[0, 1].set(xlabel="Time (s)", ylabel="Velocity (m/s)", title="Velocity")

    axes[1, 0].plot(result.time, result.thrust / 1_000, label="Thrust")
    axes[1, 0].plot(result.time, result.drag / 1_000, label="Drag")
    axes[1, 0].plot(result.time, result.gravity_force / 1_000, label="Weight")
    axes[1, 0].set(xlabel="Time (s)", ylabel="Force (kN)", title="Forces")
    axes[1, 0].legend()

    axes[1, 1].plot(result.time, result.dynamic_pressure / 1_000)
    axes[1, 1].set(xlabel="Time (s)", ylabel="Dynamic pressure (kPa)", title="Aerodynamic load")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def plot_thrust_study(results: dict[str, SimulationResult], path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    for label, result in results.items():
        axes[0].plot(result.time, result.altitude / 1_000, label=label)
        axes[1].plot(result.time, result.dynamic_pressure / 1_000, label=label)
    axes[0].axhline(100, color="black", linestyle="--", linewidth=1)
    axes[0].set(xlabel="Time (s)", ylabel="Altitude (km)", title="Altitude by thrust setting")
    axes[1].set(xlabel="Time (s)", ylabel="Dynamic pressure (kPa)", title="Max-Q tradeoff")
    axes[0].legend(title="Maximum thrust")
    axes[1].legend(title="Maximum thrust")
    fig.savefig(path, dpi=180)
    plt.close(fig)


def run_design_sweep(
    payload_masses: np.ndarray,
    propellant_masses: np.ndarray,
    config: SimulationConfig,
) -> list[dict[str, float | bool]]:
    """Evaluate the vehicle across payload and propellant design choices."""
    records: list[dict[str, float | bool]] = []
    for propellant_mass in propellant_masses:
        for payload_mass in payload_masses:
            result = simulate(
                make_rocket(payload_mass=payload_mass, propellant_mass=propellant_mass),
                config,
            )
            max_q_index = int(np.argmax(result.dynamic_pressure))
            records.append({
                "payload_kg": float(payload_mass),
                "propellant_kg": float(propellant_mass),
                "maximum_altitude_km": float(np.max(result.altitude) / 1_000),
                "flight_time_s": float(result.time[-1]),
                "maximum_dynamic_pressure_kpa": float(result.dynamic_pressure[max_q_index] / 1_000),
                "reached_100_km": result.reached_space,
            })
    return records


def save_sweep_csv(records: list[dict[str, float | bool]], path: Path) -> None:
    """Save one row for every payload/propellant combination."""
    columns = (
        "payload_kg", "propellant_kg", "maximum_altitude_km", "flight_time_s",
        "maximum_dynamic_pressure_kpa", "reached_100_km",
    )
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)


def plot_design_sweep(
    records: list[dict[str, float | bool]],
    payload_masses: np.ndarray,
    propellant_masses: np.ndarray,
    path: Path,
) -> None:
    """Plot the maximum altitude across the payload/propellant design space."""
    altitude = np.array([float(record["maximum_altitude_km"]) for record in records])
    altitude = altitude.reshape(len(propellant_masses), len(payload_masses))
    payload_grid, propellant_grid = np.meshgrid(payload_masses, propellant_masses)

    fig, axis = plt.subplots(figsize=(8, 5), layout="constrained")
    image = axis.pcolormesh(
        payload_grid,
        propellant_grid,
        altitude,
        shading="nearest",
        cmap="viridis",
    )
    contour = axis.contour(
        payload_grid,
        propellant_grid,
        altitude,
        levels=[100],
        colors="white",
        linewidths=2,
    )
    axis.clabel(contour, fmt="100 km threshold", inline=True, fontsize=9)
    colorbar = fig.colorbar(image, ax=axis)
    colorbar.set_label("Maximum altitude (km)")
    axis.set(
        xlabel="Payload mass (kg)",
        ylabel="Initial propellant mass (kg)",
        title="Payload-propellant design sweep",
    )
    fig.savefig(path, dpi=180)
    plt.close(fig)


def summary(result: SimulationResult) -> str:
    max_q_index = int(np.argmax(result.dynamic_pressure))
    return (
        f"maximum altitude: {np.max(result.altitude) / 1_000:.1f} km\n"
        f"final time: {result.time[-1]:.1f} s\n"
        f"final mass: {result.mass[-1]:.0f} kg\n"
        f"max Q: {result.dynamic_pressure[max_q_index] / 1_000:.1f} kPa "
        f"at {result.altitude[max_q_index] / 1_000:.1f} km\n"
        f"reached 100 km: {result.reached_space}"
    )


def main() -> None:
    RESULTS_DIR.mkdir(exist_ok=True)
    config = SimulationConfig(time_step=0.1, max_time=500.0)
    baseline = simulate(make_rocket(), config)
    save_csv(baseline, RESULTS_DIR / "baseline_flight.csv")
    plot_baseline(baseline, RESULTS_DIR / "baseline_flight.png")

    study = {
        "80%": simulate(make_rocket(0.8), config),
        "100%": baseline,
        "120%": simulate(make_rocket(1.2), config),
    }
    plot_thrust_study(study, RESULTS_DIR / "thrust_comparison.png")

    payload_masses = np.array([500.0, 2_000.0, 3_500.0, 5_000.0, 6_500.0])
    propellant_masses = np.arange(4_000.0, 14_001.0, 2_000.0)
    sweep_records = run_design_sweep(payload_masses, propellant_masses, config)
    save_sweep_csv(sweep_records, RESULTS_DIR / "payload_propellant_sweep.csv")
    plot_design_sweep(
        sweep_records,
        payload_masses,
        propellant_masses,
        RESULTS_DIR / "payload_propellant_sweep.png",
    )
    print("Baseline flight summary")
    print(summary(baseline))
    reached_count = sum(bool(record["reached_100_km"]) for record in sweep_records)
    print(f"\nSweep: {reached_count} of {len(sweep_records)} designs reached 100 km.")
    print("Created baseline and sweep CSV files plus three PNG figures in results/.")


if __name__ == "__main__":
    main()

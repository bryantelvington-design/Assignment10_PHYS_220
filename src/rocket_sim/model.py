"""A simple 1-D rocket ascent model using fourth-order Runge-Kutta.

All quantities use SI units: metres, seconds, kilograms, and newtons.
Positive velocity means upward. This is a vertical suborbital model, not an
orbital trajectory optimizer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np

G0 = 9.80665  # m/s^2, standard gravity
EARTH_RADIUS = 6_371_000.0  # m
SEA_LEVEL_DENSITY = 1.225  # kg/m^3
SCALE_HEIGHT = 8_500.0  # m; exponential-atmosphere approximation


@dataclass(frozen=True)
class Rocket:
    """Vehicle parameters for a single-stage rocket."""

    dry_mass: float
    propellant_mass: float
    payload_mass: float
    max_thrust: float
    specific_impulse: float
    drag_coefficient: float
    reference_area: float

    @property
    def initial_mass(self) -> float:
        return self.dry_mass + self.propellant_mass + self.payload_mass

    @property
    def burnout_mass(self) -> float:
        return self.dry_mass + self.payload_mass


@dataclass(frozen=True)
class SimulationConfig:
    """Integration and mission settings."""

    time_step: float = 0.1
    max_time: float = 500.0
    stop_altitude: float = 100_000.0


@dataclass(frozen=True)
class SimulationResult:
    """Arrays sampled at each integration step."""

    time: np.ndarray
    altitude: np.ndarray
    velocity: np.ndarray
    mass: np.ndarray
    thrust: np.ndarray
    drag: np.ndarray
    gravity_force: np.ndarray
    density: np.ndarray
    dynamic_pressure: np.ndarray

    @property
    def reached_space(self) -> bool:
        return bool(np.max(self.altitude) >= 100_000.0)


ThrottleFunction = Callable[[float, float, float], float]


def constant_throttle(_time: float, _altitude: float, _velocity: float) -> float:
    """A full-throttle command suitable as the default profile."""
    return 1.0


def gravity(altitude: float) -> float:
    """Gravity at altitude, using an inverse-square approximation."""
    return G0 * (EARTH_RADIUS / (EARTH_RADIUS + max(altitude, 0.0))) ** 2


def atmospheric_density(altitude: float) -> float:
    """Exponential density approximation, sufficient for this course model."""
    return SEA_LEVEL_DENSITY * np.exp(-max(altitude, 0.0) / SCALE_HEIGHT)


def _forces(
    time: float,
    altitude: float,
    velocity: float,
    mass: float,
    rocket: Rocket,
    throttle: ThrottleFunction,
) -> tuple[float, float, float, float]:
    """Return thrust, signed drag, weight magnitude, and density."""
    can_burn = mass > rocket.burnout_mass + 1e-9
    command = float(np.clip(throttle(time, altitude, velocity), 0.0, 1.0))
    thrust = rocket.max_thrust * command if can_burn else 0.0
    density = atmospheric_density(altitude)
    drag_magnitude = 0.5 * density * rocket.drag_coefficient * rocket.reference_area * velocity**2
    drag = -np.sign(velocity) * drag_magnitude
    weight = mass * gravity(altitude)
    return thrust, drag, weight, density


def simulate(
    rocket: Rocket,
    config: SimulationConfig = SimulationConfig(),
    throttle: ThrottleFunction = constant_throttle,
) -> SimulationResult:
    """Integrate a vertical launch using fixed-step fourth-order Runge-Kutta.

    The state is altitude, upward velocity, and total mass. Simulation stops at
    the requested altitude, when the vehicle returns to the ground after launch,
    or at the maximum simulation time.
    """
    if rocket.burnout_mass <= 0 or rocket.initial_mass <= rocket.burnout_mass:
        raise ValueError("Rocket must have positive dry/payload mass and propellant.")
    if rocket.max_thrust <= 0 or rocket.specific_impulse <= 0:
        raise ValueError("Thrust and specific impulse must be positive.")
    if config.time_step <= 0 or config.max_time <= 0:
        raise ValueError("Time step and maximum time must be positive.")

    def derivative(t: float, state: np.ndarray) -> np.ndarray:
        altitude, velocity, mass = state
        thrust, drag, weight, _ = _forces(t, altitude, velocity, mass, rocket, throttle)
        mass_flow = -thrust / (rocket.specific_impulse * G0)
        if mass <= rocket.burnout_mass:
            mass_flow = 0.0
        return np.array([velocity, (thrust + drag - weight) / mass, mass_flow])

    time_values: list[float] = [0.0]
    states: list[np.ndarray] = [np.array([0.0, 0.0, rocket.initial_mass], dtype=float)]
    dt = config.time_step

    while time_values[-1] < config.max_time:
        t = time_values[-1]
        y = states[-1]
        k1 = derivative(t, y)
        k2 = derivative(t + dt / 2, y + dt * k1 / 2)
        k3 = derivative(t + dt / 2, y + dt * k2 / 2)
        k4 = derivative(t + dt, y + dt * k3)
        next_state = y + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        next_state[2] = max(next_state[2], rocket.burnout_mass)
        next_time = t + dt

        time_values.append(next_time)
        states.append(next_state)
        if next_state[0] >= config.stop_altitude:
            break
        if next_time > 1.0 and next_state[0] <= 0.0:
            states[-1][0] = 0.0
            break

    state_array = np.asarray(states)
    time_array = np.asarray(time_values)
    force_rows = [_forces(t, h, v, m, rocket, throttle) for t, (h, v, m) in zip(time_array, state_array)]
    thrust, signed_drag, weight, density = (np.asarray(column) for column in zip(*force_rows))
    dynamic_pressure = 0.5 * density * state_array[:, 1] ** 2
    return SimulationResult(
        time=time_array,
        altitude=state_array[:, 0],
        velocity=state_array[:, 1],
        mass=state_array[:, 2],
        thrust=thrust,
        drag=np.abs(signed_drag),
        gravity_force=weight,
        density=density,
        dynamic_pressure=dynamic_pressure,
    )

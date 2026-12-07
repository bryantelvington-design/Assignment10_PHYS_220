"""Checks for physical behavior of the rocket model."""

import unittest

from rocket_sim.model import Rocket, SimulationConfig, atmospheric_density, gravity, simulate
from rocket_sim.run_analysis import run_design_sweep


def test_rocket() -> Rocket:
    return Rocket(
        dry_mass=1_000, propellant_mass=2_000, payload_mass=100,
        max_thrust=100_000, specific_impulse=280, drag_coefficient=0.4,
        reference_area=1.0,
    )


class EnvironmentTests(unittest.TestCase):
    def test_density_decreases_with_altitude(self) -> None:
        self.assertGreater(atmospheric_density(0), atmospheric_density(10_000))

    def test_gravity_decreases_with_altitude(self) -> None:
        self.assertGreater(gravity(0), gravity(100_000))


class SimulationTests(unittest.TestCase):
    def test_full_throttle_consumes_propellant(self) -> None:
        result = simulate(test_rocket(), SimulationConfig(max_time=20, time_step=0.05))
        self.assertLess(result.mass[-1], result.mass[0])
        self.assertGreater(result.altitude.max(), 0)

    def test_mass_never_goes_below_burnout_mass(self) -> None:
        rocket = test_rocket()
        result = simulate(rocket, SimulationConfig(max_time=300, time_step=0.1))
        self.assertGreaterEqual(result.mass.min(), rocket.burnout_mass)

    def test_invalid_time_step_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            simulate(test_rocket(), SimulationConfig(time_step=0))

    def test_design_sweep_records_each_combination(self) -> None:
        records = run_design_sweep(
            payload_masses=[500.0, 1_000.0],
            propellant_masses=[8_000.0, 10_000.0],
            config=SimulationConfig(max_time=20.0, time_step=0.1),
        )
        self.assertEqual(len(records), 4)
        self.assertTrue(all("maximum_altitude_km" in record for record in records))


if __name__ == "__main__":
    unittest.main()

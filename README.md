# Rocket ascent: thrust, drag, and fuel

A computational physics project that simulates vertical, suborbital ascent of a single-stage rocket from sea level to the 100 km Karman line. It compares how available thrust changes altitude, fuel consumption, drag, and maximum dynamic pressure (max Q).

## Question

How do thrust level, fuel mass, payload mass, and atmospheric drag affect a rocket's ability to reach space? The project models a specified vehicle rather than trying to reproduce a real rocket.

## Model

The state vector is altitude \(h\), upward velocity \(v\), and total mass \(m\). The simulator solves:

\[
\frac{dh}{dt}=v, \qquad \frac{dv}{dt}=\frac{T-D-mg(h)}{m}, \qquad \frac{dm}{dt}=-\frac{T}{I_{sp}g_0}.
\]

Drag is computed with \(D=\tfrac{1}{2}\rho(h)C_D A v^2\), where the atmosphere uses a simple exponential density model: \(\rho(h)=\rho_0e^{-h/H}\).

The code uses fixed-step fourth-order Runge-Kutta (RK4) integration with a default 0.1 s time step. All calculations use SI units.

## Assumptions and limitations

- Strictly vertical flight; this is not an orbital-launch simulation.
- A 100 km altitude marks "space" for this project.
- A single stage, fixed drag coefficient, fixed reference area, and constant specific impulse.
- No winds, pitch program, staging, Earth rotation, or changing engine efficiency.
- The atmospheric model is intentionally simplified for transparency.

These limitations are useful discussion points for the final video.

## Setup and run

Create and activate a virtual environment in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the simulation and create figures/data:

```powershell
$env:PYTHONPATH = "src"
python -m rocket_sim.run_analysis
```

Run the tests:

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

The analysis writes the following reproducible outputs into `results/`; they are ignored by Git:

- `baseline_flight.csv` and `baseline_flight.png`: the time history of the default flight.
- `thrust_comparison.png`: 80%, 100%, and 120% maximum-thrust cases.
- `payload_propellant_sweep.csv`: one summary row per payload/propellant combination.
- `payload_propellant_sweep.png`: a heat map of maximum altitude. The white contour shows the 100 km threshold.

## Planned analysis

1. Validate basic behavior: density and gravity fall with altitude; mass never drops below dry mass plus payload.
2. Run a baseline flight and identify its maximum dynamic-pressure point.
3. Compare 80%, 100%, and 120% maximum-thrust cases.
4. Sweep five payload values from 500 to 6,500 kg and six propellant values from 4,000 to 14,000 kg. Identify which designs reach 100 km.
5. Explain the engineering tradeoff: increasing propellant can raise altitude, while increasing payload lowers acceleration and makes the 100 km target harder to reach.

## Repository guide

`AGENTS.md` contains concise project-specific instructions for Codex. See the commit history for incremental project development.

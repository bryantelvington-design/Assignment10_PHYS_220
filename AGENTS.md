# Project guidance

## Goal
Build a clear, reproducible computational-physics model of a vertical, suborbital rocket launch. The repository is public and must be understandable to a college-level reader.

## Working style and efficiency
- Make small, focused changes; avoid speculative features and large dependencies.
- Prefer the standard library plus NumPy and Matplotlib.
- Keep explanations, code, and prompts concise. Reuse the existing model and tests before proposing a rewrite.
- Explain numerical assumptions in plain language and keep constants in one obvious location.

## Numerical standards
- State equations, units, assumptions, and limitations in `README.md`.
- Use SI units internally.
- Preserve a testable, deterministic simulation: no randomness is required.
- Validate changes with the test suite and a representative simulation.
- Do not present this vertical model as an orbital-launch simulator.

## Repository conventions
- Source code lives in `src/rocket_sim`; tests live in `tests`.
- Generated plots and CSV data go in `results/` and are ignored by Git.
- Keep commits small and descriptive. Before each commit, report changed files and verification performed.
- Never commit secrets, virtual environments, or editor configuration.
- Ask before pushing a commit to GitHub.

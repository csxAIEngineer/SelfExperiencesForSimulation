# Provenance

Simulation and evaluation code now lives inside each `experience/NN/` folder
(`src/`, `scripts/`, and for 15–20 also `historical/popbench_snapshot/`).
It was copied from the local working trees of the Twin-2K pricing project
(primarily the BenchMarkForSimulation dual-path / ref-price worktrees and
the earlier AI Agent checkout). `src/demo_sim` (experience 14) was copied from
BenchmarkForSimulation2. Historical `atus_expanded` modules were recovered
from git commit `b18e6c4^` of the AI Agent repository.

Those source trees did not include a LICENSE file. Copying them here does
not create a new license grant. Do not treat this repository as permission
to redistribute Twin-2K, ATUS, BDM, or PSI microdata.

No API keys or `.env` files are included.

"""Gated three-layer authenticity benchmark harness.

This package is the ruler, not a system under test. It never emits a
total score or a ranking. Official formulas, thresholds, and anchors
are frozen in constants.py and PROTOCOL.md. See README.md
for how to run the CLI and how to read a G1 card.

Module map: io (load matrices keyed by QID slots), anchors, contract,
g0–g3 (layer scores), traits, unit_mechanisms, phrasing, report, cli.
"""

__version__ = "0.1.0"

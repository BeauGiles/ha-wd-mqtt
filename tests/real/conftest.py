"""Make Home Assistant's test config load the integration from this repository."""

from pathlib import Path
import sys

# Imported before the test config's own custom_components can take the name.
sys.path.insert(0, str(Path(__file__).parents[2]))
import custom_components  # noqa: E402, F401

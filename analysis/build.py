"""Rebuild the dashboard (index.html) from the BigQuery exports in ../data."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import dash, p_fire

spec = p_fire.fire()
out = Path(__file__).resolve().parent.parent / "index.html"
dash.render(spec, out)
print("Wrote", out)
for k in spec["views"]["All London"]["kpis"]:
    print(f"  {k[0]}: {k[1]} ({k[2]})")
for x in spec["insights"]:
    print(" -", x)

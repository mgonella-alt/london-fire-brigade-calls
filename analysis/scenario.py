"""'So what' scenario: pump attendances freed if automatic false alarms (AFAs) from six
managed-building property types were halved. Uses data/07_property_type_afa.csv and data/02_incident_mix.csv."""
from pathlib import Path
import pandas as pd

D = Path(__file__).resolve().parent.parent / "data"
TYPES = ["Self contained Sheltered Housing", "Retirement/Old Persons Home", "Purpose built office",
         "Infant/Primary school", "Secondary school", "Hospital"]
DAYS = 120  # 1 Jan - 30 Apr 2017

a = pd.read_csv(D / "07_property_type_afa.csv")
a["property_type"] = a.property_type.str.strip()
s = a[a.property_type.isin(TYPES)]
mix = pd.read_csv(D / "02_incident_mix.csv")
all_pumps = mix.pumps_total.sum()
freed = s.afa_pumps.sum() / 2
print(f"AFAs from the six property types: {s.afa.sum():,} calls, {s.afa_pumps.sum():,} pump attendances, against {s.fires.sum():,} real fires")
print(f"Halving them frees {freed:,.0f} pump attendances in {DAYS} days ({freed / DAYS:.0f} a day), {freed / all_pumps * 100:.1f}% of all {all_pumps:,} pump attendances")

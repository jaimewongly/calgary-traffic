"""Quick check that the Macleod network simulates: random cars for 30 minutes.

This is NOT calibrated demand. It only proves the network is drivable.
Run:  .venv/Scripts/python scripts/smoke_test.py
"""
from __future__ import annotations

import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import sumo

ROOT = Path(__file__).resolve().parents[1]
SIM = ROOT / "sim" / "macleod"
NET = SIM / "macleod.net.xml"
BIN = Path(sumo.SUMO_HOME) / "bin"
TOOLS = Path(sumo.SUMO_HOME) / "tools"


def main(seed: int = 1) -> None:
    trips = SIM / "smoke.trips.xml"
    subprocess.run([sys.executable, str(TOOLS / "randomTrips.py"), "-n", str(NET), "-o", str(trips),
                    "-e", "1800", "-p", "1.2", "--fringe-factor", "10", "--min-distance", "800",
                    "--seed", str(seed), "--validate"], check=True)
    stats = SIM / "smoke.stats.xml"
    subprocess.run([str(BIN / "sumo"), "-n", str(NET), "-r", str(trips), "--end", "2400",
                    "--seed", str(seed), "--no-step-log", "--no-warnings",
                    "--time-to-teleport", "300", "--duration-log.statistics", "--statistic-output", str(stats)], check=True)
    root = ET.parse(stats).getroot()
    veh = root.find("vehicles").attrib
    trip = root.find("vehicleTripStatistics").attrib
    tele = root.find("teleports").attrib
    print(f"Vehicles loaded {veh['loaded']}, finished {int(veh['loaded']) - int(veh['running']) - int(veh['waiting'])}")
    print(f"Mean trip {float(trip['duration']):.0f} s, mean waiting {float(trip['waitingTime']):.0f} s, "
          f"teleports {tele['total']}")


if __name__ == "__main__":
    main()

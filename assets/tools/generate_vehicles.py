"""Generate all 27 Iteration I rebuilt Alpenfront 1985 vehicle, artillery, and helicopter recipes."""
from __future__ import annotations

from gen_ground_vehicles import build_all_ground_vehicles
from gen_helicopters import build_all_helicopters


def main() -> int:
    build_all_ground_vehicles()
    build_all_helicopters()
    print("Generated all 27 Iteration I vehicle, artillery, and helicopter recipes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

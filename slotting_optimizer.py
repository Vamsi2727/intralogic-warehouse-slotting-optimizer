import argparse
import csv
import random
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, List


ZONE_ROUND_TRIP_METERS = {
    "A": 24.0,   # Golden Zone (front of aisles / near dispatch)
    "B": 68.0,   # Mid-Aisle Zone
    "C": 125.0,  # Rear / High-Bay Zone
}


@dataclass
class SlottingConfig:
    walking_speed_mps: float = 1.1
    operating_days_per_year: int = 260
    sample_window_days: int = 5
    picker_hourly_cost_gbp: float = 18.50


def generate_synthetic_orders(num_skus: int = 250, num_lines: int = 5000, seed: int = 42) -> List[dict]:
    """Generates a realistic Pareto-skewed WMS order line dataset with legacy random slotting."""
    rng = random.Random(seed)
    skus = [f"SKU-{1000 + i}" for i in range(num_skus)]

    # Pareto weights (Zipf-like distribution: ~20% SKUs drive ~80% picks)
    weights = [1.0 / ((i + 1) ** 1.15) for i in range(num_skus)]

    # Legacy slotting (unoptimized: fast movers scattered across B and C zones)
    legacy_zone_map = {
        sku: rng.choices(["A", "B", "C"], weights=[0.20, 0.45, 0.35])[0]
        for sku in skus
    }

    orders = []
    for _ in range(num_lines):
        sku = rng.choices(skus, weights=weights)[0]
        orders.append({
            "sku": sku,
            "current_zone": legacy_zone_map[sku],
            "units": rng.randint(1, 6),
        })
    return orders


def load_orders_from_csv(filepath: str) -> List[dict]:
    orders = []
    with open(filepath, mode="r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            orders.append({
                "sku": row["sku"].strip(),
                "current_zone": row["current_zone"].strip().upper(),
                "units": int(row.get("units", 1)),
            })
    return orders


def analyze_and_optimize(orders: List[dict], config: SlottingConfig) -> dict:
    """Runs ABC Pareto classification and compares legacy vs. optimized travel distance."""
    pick_counts: Dict[str, int] = defaultdict(int)
    current_zones: Dict[str, str] = {}

    for row in orders:
        sku = row["sku"]
        pick_counts[sku] += 1
        current_zones[sku] = row["current_zone"]

    total_picks = sum(pick_counts.values())
    sorted_skus = sorted(pick_counts.items(), key=lambda x: x[1], reverse=True)

    # Assign optimal ABC zones based on cumulative pick share
    cumulative_picks = 0
    optimal_zones: Dict[str, str] = {}
    class_summary = {
        "A": {"skus": 0, "picks": 0},
        "B": {"skus": 0, "picks": 0},
        "C": {"skus": 0, "picks": 0},
    }

    for sku, count in sorted_skus:
        share_before = cumulative_picks / total_picks
        if share_before < 0.80:
            assigned = "A"
        elif share_before < 0.95:
            assigned = "B"
        else:
            assigned = "C"

        optimal_zones[sku] = assigned
        class_summary[assigned]["skus"] += 1
        class_summary[assigned]["picks"] += count
        cumulative_picks += count

    # Calculate total travel distance (meters) before vs. after re-slotting
    legacy_distance_m = 0.0
    optimized_distance_m = 0.0
    relocations_needed = 0

    for sku, count in sorted_skus:
        cur_z = current_zones[sku]
        opt_z = optimal_zones[sku]
        if cur_z != opt_z:
            relocations_needed += 1
        legacy_distance_m += count * ZONE_ROUND_TRIP_METERS.get(cur_z, 68.0)
        optimized_distance_m += count * ZONE_ROUND_TRIP_METERS[opt_z]

    distance_saved_m = legacy_distance_m - optimized_distance_m
    pct_reduction = (distance_saved_m / legacy_distance_m) * 100.0 if legacy_distance_m > 0 else 0.0

    # Annualize savings
    annual_multiplier = config.operating_days_per_year / config.sample_window_days
    annual_km_saved = (distance_saved_m / 1000.0) * annual_multiplier
    annual_hours_saved = (distance_saved_m / config.walking_speed_mps / 3600.0) * annual_multiplier
    annual_cost_saving_gbp = annual_hours_saved * config.picker_hourly_cost_gbp

    return {
        "total_skus": len(sorted_skus),
        "total_picks": total_picks,
        "class_summary": class_summary,
        "relocations_needed": relocations_needed,
        "legacy_km": round(legacy_distance_m / 1000.0, 2),
        "optimized_km": round(optimized_distance_m / 1000.0, 2),
        "pct_reduction": round(pct_reduction, 1),
        "annual_km_saved": round(annual_km_saved, 0),
        "annual_hours_saved": round(annual_hours_saved, 0),
        "annual_saving_gbp": round(annual_cost_saving_gbp, 0),
    }


def print_report(res: dict) -> None:
    print("\n" + "=" * 78)
    print("INTRALOGICAI | SKU ABC VELOCITY & WAREHOUSE SLOTTING DIAGNOSTIC")
    print("=" * 78)
    print(f"Active SKUs Analyzed : {res['total_skus']}   |   Total Order Lines : {res['total_picks']}")
    print("-" * 78)
    print(f"{'ABC Class':<16} {'Target Zone':<22} {'SKU Count':>10} {'Pick Lines':>12} {'Pick Share':>12}")
    print("-" * 78)
    zone_labels = {
        "A": "Golden Zone (24m)",
        "B": "Mid-Aisle (68m)",
        "C": "Rear / High-Bay (125m)",
    }
    for cls in ["A", "B", "C"]:
        skus = res["class_summary"][cls]["skus"]
        picks = res["class_summary"][cls]["picks"]
        share = (picks / res["total_picks"]) * 100.0
        print(f"Class {cls:<10} {zone_labels[cls]:<22} {skus:>10d} {picks:>12d} {share:>11.1f}%")
    print("-" * 78)
    print(f"SKUs Flagged for Relocation   : {res['relocations_needed']} of {res['total_skus']}")
    print(f"Sample Pick Travel (Before)   : {res['legacy_km']:,.2f} km")
    print(f"Sample Pick Travel (After)    : {res['optimized_km']:,.2f} km  (-{res['pct_reduction']}%)")
    print(f"Projected Annual Distance Cut : {res['annual_km_saved']:,.0f} km / year")
    print(f"Projected Picker Time Saved   : {res['annual_hours_saved']:,.0f} hours / year")
    print(f"Indicative Labour Cost Saving : £{res['annual_saving_gbp']:,.0f} / year")
    print("=" * 78 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="IntraLogicAI SKU ABC Velocity & Warehouse Slotting Optimizer"
    )
    parser.add_argument(
        "--csv", type=str, help="Optional CSV file with columns: sku,current_zone,units"
    )
    args = parser.parse_args()

    config = SlottingConfig()
    orders = load_orders_from_csv(args.csv) if args.csv else generate_synthetic_orders()
    results = analyze_and_optimize(orders, config)
    print_report(results)


if __name__ == "__main__":
    main()

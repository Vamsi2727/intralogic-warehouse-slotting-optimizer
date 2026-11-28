# IntraLogicAI — SKU ABC Velocity & Warehouse Slotting Optimizer

A data-driven Python tool for analyzing Warehouse Management System (WMS) order history, classifying SKUs by Pareto ABC pick velocity, and quantifying pick-travel distance and labour-hour reductions from Golden-Zone re-slotting.

Built by **[IntraLogicAI](https://intralogicai.com)** to help warehouse operations and supply chain leaders uncover high-ROI throughput gains before investing in heavy automation.

---

## What It Models
1. **Pareto ABC Velocity Classification:** Ranks SKUs by pick frequency and cumulative order share:
   * **Class A (Top 80% of picks):** Fast-movers assigned to **Golden Zone** locations near outbound dispatch/consolidation.
   * **Class B (Next 15% of picks):** Medium-movers assigned to **Mid-Aisle** zones.
   * **Class C (Bottom 5% of picks):** Slow-movers relocated to **Rear / High-Bay** reserve zones.
2. **Pick-Travel Distance Simulation:** Compares current random/legacy slotting travel distance against optimized ABC zone slotting across real or simulated order lines.
3. **Throughput & Labour Savings Report:** Calculates total kilometres saved per year, annual picker hours recovered, and indicative UK operational cost savings (£/year).

---

## Quick Start

### 1. Run with Built-In Warehouse Order Dataset (Zero external dependencies required)
```bash
python slotting_optimizer.py
```

### 2. Run on Custom WMS Order Export CSV
```bash
python slotting_optimizer.py --csv sample_orders.csv
```

---

## Engineering Methodology & Assumptions
* **Zone Travel Distances (Round-Trip Average from Dispatch/P&D):**
  * **Golden Zone (Zone A):** `24 m` round-trip
  * **Mid-Aisle (Zone B):** `68 m` round-trip
  * **Rear / High-Bay (Zone C):** `125 m` round-trip
* **Picker Walking Speed:** `1.1 m/s` (`~4.0 km/h` average warehouse travel speed including aisle turns).
* **Disclaimer:** Indicative diagnostic model for rapid slotting opportunity screening. Full slotting execution accounts for SKU cube/weight ergonomics, family grouping, and replenishment frequency.

---

## About the Author
**Vamsi Manchiraju** — Principal Technical Solutions Manager & Founder at [IntraLogicAI](https://intralogicai.com) (Coventry, UK).  
16+ years delivering warehouse automation, line-side supply, and intralogistics optimization across the UK and Middle East.

# Database dictionary index

> **GENERATED FILE. Do not edit by hand.** Source: SQLAlchemy metadata. Generated on 2026-12-07 from commit 3cdd5ead plus uncommitted changes in the working tree. Regenerate with `python docs/_tools/refresh.py`. To change this file, change the code or the generator.


**414 tables** in **19** areas.

| Area | Tables | File |
|---|---|---|
| accounts | 57 | [accounts.md](accounts.md) |
| crm | 24 | [crm.md](crm.md) |
| design | 29 | [design.md](design.md) |
| electrical | 10 | [electrical.md](electrical.md) |
| erp | 12 | [erp.md](erp.md) |
| hr | 39 | [hr.md](hr.md) |
| hydraulic | 13 | [hydraulic.md](hydraulic.md) |
| main | 19 | [main.md](main.md) |
| maintenance | 15 | [maintenance.md](maintenance.md) |
| organization | 21 | [organization.md](organization.md) |
| p2p | 29 | [p2p.md](p2p.md) |
| platform-shared | 2 | [platform-shared.md](platform-shared.md) |
| production | 21 | [production.md](production.md) |
| products | 4 | [products.md](products.md) |
| projects | 9 | [projects.md](projects.md) |
| quality | 36 | [quality.md](quality.md) |
| rnd | 23 | [rnd.md](rnd.md) |
| sales | 13 | [sales.md](sales.md) |
| store | 38 | [store.md](store.md) |

## Cross-area foreign keys

Where one area's table points at another area's table (a coupling map).

| From area | To area | Foreign keys |
|---|---|---|
| hr | main | 77 |
| accounts | main | 53 |
| quality | main | 49 |
| p2p | main | 48 |
| design | main | 46 |
| production | main | 31 |
| store | main | 30 |
| rnd | main | 25 |
| hr | organization | 24 |
| hydraulic | main | 19 |
| organization | main | 19 |
| sales | main | 19 |
| maintenance | main | 18 |
| crm | main | 16 |
| projects | main | 16 |
| accounts | organization | 15 |
| p2p | store | 15 |
| production | store | 15 |
| electrical | main | 13 |
| design | projects | 12 |
| accounts | crm | 11 |
| p2p | accounts | 10 |
| quality | store | 10 |
| store | p2p | 10 |
| erp | main | 9 |
| production | organization | 9 |
| store | accounts | 9 |
| sales | crm | 8 |
| p2p | projects | 7 |
| production | sales | 7 |
| crm | products | 6 |
| design | erp | 6 |
| production | projects | 6 |
| accounts | production | 5 |
| accounts | store | 5 |
| design | store | 5 |
| production | design | 5 |
| production | quality | 5 |
| store | projects | 5 |
| store | quality | 5 |
| accounts | p2p | 4 |
| accounts | sales | 4 |
| maintenance | store | 4 |
| p2p | organization | 4 |
| quality | projects | 4 |
| store | erp | 4 |
| store | organization | 4 |
| design | crm | 3 |
| hydraulic | store | 3 |
| main | organization | 3 |
| maintenance | accounts | 3 |
| production | erp | 3 |
| products | main | 3 |
| projects | organization | 3 |
| projects | sales | 3 |
| rnd | crm | 3 |
| rnd | erp | 3 |
| sales | erp | 3 |
| design | quality | 2 |
| electrical | projects | 2 |
| erp | accounts | 2 |
| erp | crm | 2 |
| erp | store | 2 |
| hr | accounts | 2 |
| hydraulic | projects | 2 |
| maintenance | organization | 2 |
| organization | store | 2 |
| platform-shared | main | 2 |
| platform-shared | products | 2 |
| production | accounts | 2 |
| products | store | 2 |
| quality | erp | 2 |
| quality | p2p | 2 |
| rnd | projects | 2 |
| sales | accounts | 2 |
| sales | production | 2 |
| sales | products | 2 |
| sales | store | 2 |
| store | maintenance | 2 |
| crm | accounts | 1 |
| design | organization | 1 |
| electrical | erp | 1 |
| electrical | organization | 1 |
| electrical | p2p | 1 |
| electrical | quality | 1 |
| electrical | store | 1 |
| erp | p2p | 1 |
| erp | products | 1 |
| erp | projects | 1 |
| hr | erp | 1 |
| hr | maintenance | 1 |
| hydraulic | erp | 1 |
| hydraulic | organization | 1 |
| main | hr | 1 |
| maintenance | p2p | 1 |
| maintenance | production | 1 |
| organization | accounts | 1 |
| p2p | production | 1 |
| p2p | quality | 1 |
| p2p | rnd | 1 |
| p2p | sales | 1 |
| production | crm | 1 |
| products | crm | 1 |
| projects | accounts | 1 |
| projects | crm | 1 |
| quality | maintenance | 1 |
| rnd | accounts | 1 |
| rnd | products | 1 |
| sales | organization | 1 |
| store | crm | 1 |

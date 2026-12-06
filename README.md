# GTA-VI

Research notes and derived data for GTA VI (Xbox build v1.0.2.1).

## Contents

- `GTAVI v1.0.2.1 Knowledge Dossier.md`: the knowledge dossier, with the mission table and routing notes.
- `vehicles/`: vehicle performance figures, the special-spawn list, and a ranked report built from them.
  - `fastest-vehicles.md`: the fastest road vehicles, placed spawns, and the best car in each area.
  - `vehicle-spawns.csv`: every special spawn, with its area, kind and performance figures.
  - `vehicle-performance.csv`: performance figures for all 251 vehicles.
- `crate_loot/`: container crate loot odds, prop mappings, and generator/verification scripts.
  - `README.md`: methodology, confirmed engine selection rules, and key zone odds.
  - `data/`: `crate_pool_odds.csv`, `crate_prop_names.csv`, and `crate_zone_odds.csv`.
  - `scripts/`: `build_crate_odds.py` and `crate_odds_evidence.py`.
- `traffic/`: Leonida traffic schedules, zone geometry, area vehicle mixes, and interactive traffic atlas.
  - `GTA6_TRAFFIC_MIX_BY_AREA.md`: area-by-area traffic mix report.
  - `key_lento_areas.md`: Key Lento script/area-check hashes, traffic sub-areas (`region_keylento` / `region_northkeylento`), overlapping layers, and named POIs.
  - `leonida_traffic_atlas.html` & `leonida_traffic_data.json`: interactive traffic map and dataset.
  - `gta6_area_traffic_mix.csv`, `gta6_traffic_schedules.csv`, `gta6_traffic_zones_geometry.csv`.
- `missions/`: mission flowcharts, mission order graphs, and speedrun routing notes.
  - `gta6_mission_flow_chart.md`, `mission_flow.mmd`, `mission_order.json`, `SPEEDRUN_ROUTING_NOTES.md`.
  - `flowcharts/`: chapter 1–5 and combined flowchart PNGs.
  - `variants/`: alternative `claude/` and `antigravity_draft/` mission flow exports.
- `phone_calls/`: phone call, SMS message, and between-mission real-time wait beat mechanics (`ROB_DEATH`, `SNB` / `ban_wait_bombs`, and `func_2AEE49` timers).
  - `README.md`: architecture, `func_2AEE49` parallel area/real-time timers & 10s dispatch delay, case studies, `0x03CDxxxx` accessors, and Ch.1/Ch.2 raw-file checks.
  - `data/`: `func_2AEE49_decoded.txt` and `phone_call_hashes.csv`.
  - `scripts/`: `parse_func_2AEE49.py`.
- `stats/`: native `CStatsMgr` and Stats Menu "Time Played" reverse-engineering notes (`game_scarlett_master.exe`).
  - `README.md`: `Native.STATS.*` handlers, `CStatsMgr` singleton/vtable/updaters, and `0DRP` / `data.rpf` layout references.
- `scripts/`: Python analysis, extraction, and validation scripts.
- `archive/`: archived raw extracted data (`extracted/`), intermediate dumps (`intermediate/`), and prior session logs (`session-96252013/`, `chat-96252013.*`, `MOVED-FROM.txt`).

## Disclaimer

This is an unofficial research repository. It is not affiliated with or endorsed by Rockstar Games
or Take-Two Interactive.

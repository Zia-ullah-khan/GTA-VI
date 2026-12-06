# Key Lento Areas & Zone Breakdown (GTA VI v1.0.2.1)

How **Key Lento** is partitioned across scripts, traffic-zone polygons, and the text table in `GTA6.Xbox.v1.0.2.1-CYBERLEEK`.

## 1. Script / Phone-Call Area Checks (`func_2AEE49` / `func_0F26D5`)

- **Only one Key Lento hash is checked in scripts:** `0x1648C4D5` (`"Key Lento"`).
  - `0xD2601E252151E04B.ysc.cs` line `1393094`: `func_0F26D5(v_2B4472_8, load_u64(p0, 0x68), 0x1648C4D5, 0x3A98)` (`15s` dwell check; beat `0xc8f6f754` in `../phone_calls/data/func_2AEE49_beats.csv`).
  - `0x48AF302FD6704F69.ysc.cs` line `4941`: `0x1648C4D5` appears in the district array (`p0+0x2B0`) alongside `0x3449F4D2` (`"Hamlet"`), `0x36F4173E` (`"Ambrosia"`), etc.
- **How `func_2AEE49` resolves areas:** The zone-change handler (`0xD2601E252151E04B.ysc.cs` lines `1632582`–`1632589`, calling `func_14043B` at lines `684633`–`684917`) maps `Native._0x17FA81CF6B917402(zoneId)` to a top-level district/region hash.
- **`0xC69A83A0` (`"North Key Lento"`):** Present in `table_0019be000.json`, but **0 hits** across all 746 decompiled `.ysc.cs` scripts.

## 2. Traffic & Map Zone Polygons (`leonida_traffic_data.json`)

In `leonida_traffic_data.json` (and `GTA6_TRAFFIC_MIX_BY_AREA.md`), Key Lento is divided into **2 area polygons**, overlapped by 4 corridor/parent layers, and bordered by 4 adjacent Keys zones:

### Key Lento Sub-Areas
| Name | Center `(x, y)` | Bounding Box | `za` | Schedule | Notes |
|---|---:|---|---:|---|---|
| `region_keylento` | `(-2609, -6326)` | `x: -3774..-1605`, `y: -7758..-4948` | `0.38` | `#57` (`0xaf05d29a`) | Main Key Lento polygon (19 vertices) |
| `region_northkeylento` | `(-2113, -5603)` | `x: -2755..-1605`, `y: -6300..-4948` | `0.27` | `#55` (`0xce7e59f1`) | Northern sub-polygon nested inside `region_keylento` (13 vertices; centroid and 9/13 vertices lie inside `region_keylento`) |

### Overlapping Corridor / Parent Layers Covering Key Lento
| Name | Center `(x, y)` | `za` | Schedule | Role |
|---|---:|---:|---|---|
| `keys_route` | `(-2752, -3419)` | `0.08` | `#43` (`0x5591f922`) | Keys highway corridor passing through Key Lento |
| `freeway_11` | `(-3040, -5436)` | `55.83` | `#73` (`0x937a475e`) | Highway / freeway overlay |
| `region_mariana_county` | `(-5262, -3873)` | `33.97` | `#135` (`0xfc1e1c6d`) | County layer |
| `region_leonida` | `(-3774, 952)` | `12.09` | `#130` (`0x63d793a6`) | State layer |

### Adjacent / Bordering Keys Zones
These share boundary edges with `region_keylento` (not nested inside it):
- `region_shoelesskeys` (northwest/west)
- `region_corsairkey` (northeast)
- `region_maroonkey` (west)
- `region_abismokey` (southwest)

## 3. Named POIs & Landmarks (`table_0019be000.json`)

| Hash | Label |
|---|---|
| `03adc58d`, `1648c4d5`, `5146e963` | `"Key Lento"` |
| `c69a83a0` | `"North Key Lento"` |
| `1df6340d` | `"Leonida Keys"` |
| `4b4fd0c2` | `"Key Lento Bridge East"` |
| `fe39b697` | `"Key Lento Bridge West"` |
| `89928cb0` | `"Key Lento Police Impound"` |
| `9f49284d` | `"Key Lento Auto"` |
| `21537da3` | `"Pay 'n' Spray - Key Lento"` |
| `7766a407`, `d7547f8c` | `"Fleeca - Key Lento"` |
| `aee411c4` | `"247 - Key Lento"` |
| `d3a8a0ae` | `"247 Gas - Key Lento"` |
| `198039bd` | `"Billie's Key Lento Gift Shop"` |
| `05d824f0` | `"Key Lento Larder"` |
| `0b701215` | `"Key Lento Mini-Mart"` |
| `5ff9fcd3` | `"Leonida Key Lento Mini Mart"` |
| `1cec6783` | `"Key Lento Canoes & Kayaks"` |
| `7eb17244` | `"Key Lento Antenna Mast"` |
| `871347b2`, `be78ee15` | `"Key Lento Kahuna"` |
| `8bf1e0de` | `"Key Lento Candy"` |
| `903454c4` | `"Key Lento Yard Sale"` |
| `bc291d78` | `"Marbles - Key Lento"` |
| `7ce0aade` | `"One Stop Liquor - Key Lento"` |
| `143a7aa8` | `"Chihuahua Hotdogs - Key Lento"` |
| `b19ad932` | `"Schlott Construction Key Lento"` |

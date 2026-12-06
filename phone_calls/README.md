# Phone Calls, Messages & Between-Mission Waits: GTA VI (Xbox build v1.0.2.1)

Reverse-engineered mechanics for phone calls, SMS messages, and timed between-mission `"Wait for a message"` / `"Wait for a call"` story beats, derived from the decompiled script archive (`americas_scripts_23_11_2026`), extracted PSO flow tables (`story000.rpf`, `levels.rpf`), `0DRP` localization strings (`data.rpf`), and native references in `game_scarlett_master.exe`.

## Contents

| Path | What it is |
|---|---|
| `README.md` | This file: architecture, timer mechanics, verified case studies (`ROB_DEATH`, `SNB`), and known gaps |
| `data/func_2AEE49_beats.csv` | Clean searchable CSV of all 203 `func_2AEE49` beat checks with resolved areas, dwell times, missions, contacts, and timers |
| `data/func_2AEE49_decoded.txt` | Decoded dump of all 9 condition groups and 145+ beat entries in `0xD2601E252151E04B.ysc.cs` `func_2AEE49` |
| `data/phone_call_hashes.csv` | Structured reference of verified contact, beat, text, mission, and script hashes |
| `scripts/parse_func_2AEE49.py` | Parser script that extracts and decodes `func_2AEE49` from `0xD2601E252151E04B.ysc.cs` |

---

## 1. Architecture & Where Call/Message Logic Lives

1. **Central Story Beat & Timer Scheduler — `0xD2601E252151E04B.ysc.cs`**
   - Registers all timed story-beat and call unlock conditions in `func_2AEE49` (called by `func_362480` at line `1723133`) across 9 groups (`GROUP 0`–`GROUP 8`), evaluated via `func_2AEABB`.
   - Tracks mission start/end real-time timestamps in `label_12F18E` (lines `649035–649143`) and `func_12F2AB` (lines `649148–649253`).
   - Handles mission-to-SMS/callout dispatch in `func_29F224` (lines `1357344–1357600`, registered via `func_32EAAF` / `func_331494` / `func_360A83`) and mission transition timers in `func_29F401` (lines `1357523–1357791`).
2. **Flow & Story Beat PSO Tables (`story000.rpf` & `levels.rpf`)**
   - `story000.rpf @ 0x3e2372000` (`archive/extracted/flow/tree_3e2372000.json`, `story_records.json`): stores world triggers, contact hashes, and data-driven `"Wait for a message"` / `"Wait for a call"` beat records (e.g., `ban_wait_bombs` `0xC1CE346A`, `ban_setup_wait` `0x3CA9EEEE`, `rob_wait_raul` `0x014C7C10`, `8c1268e0`).
   - `story000.rpf @ 0x3e30b5000` (`archive/extracted/flow/tree_3e30b5000.json`): stores `story_list_order` (`0xB95219D4`) and the 111-mission index array (`blocks[22].rows[6].ef2037f0`) used by `func_2AEE49`.
   - `levels.rpf @ 0x11bb116000`: mirrors world trigger positions and hour windows.
3. **Contact & Encounter Registration (`story000.ysc.cs`, `0x0DC5CFBFA0C6288D.ysc.cs`, `0x0CB4AD0F8360F51B.ysc.cs`)**
   - `story000.ysc.cs` `func_04347A` registers world-coordinate/encounter callbacks via `func_26660B` for contacts such as Karim (`0xDB158746`), Valentina (`0x58197A18`), Santino (`0xDBB4D5E2`), and Brian (`0x2913C629`).
   - `0x0DC5CFBFA0C6288D.ysc.cs` and `0x0CB4AD0F8360F51B.ysc.cs` manage contact state and character-specific phone/message handling.
4. **Native C++ Flow Accessors (`game_scarlett_master.exe` RVA `0x03CDxxxx`)**
   - Data-driven flow beats that never appear in `.ysc.cs` scripts (such as `ban_wait_bombs` `0xC1CE346A`, `ban_setup_wait` `0x3CA9EEEE`, `rob_wait_raul` `0x014C7C10`) are accessed via generic `0x03CDxxxx` PSO natives:
     - `Native._0x480014E54CD33903` (`RVA 0x03CD6C10` → `0x03CDC7F0` → `0x00410BE0`): open-addressed SIMD hash-map lookup over flow records.
     - `Native._0xF14DCB878CEA7BD8` (`RVA 0x03CD0310` → `0x03CE3B30` → `0x02F69700`): array-contains check on a flow record.
   - Additional `story000.rpf` PSOs decoded: `story000_0x11b4a0000.pso` (3 blocks, `733` + `67,678` rows) is a dialogue/asset lookup table, and `story000_0x35ff74000.pso` (`tree_35ff74000.json`) is the `.pso.meta` manifest mapping mission IDs (e.g., `f7fabd00:MTL_CONT` → `mtl_cont.pso.meta`).

---

## 2. Real-Time Timer Mechanics (`func_2AEE49`)

Script-side between-mission call timers use **real-time elapsed milliseconds**, **not** the in-game `CLOCK` hour/day system:

1. **`type_FFD96A4518FF56CA` — `func_1E4DE6(obj, state, op, key, ms)`** (lines `1040337–1040375`):
   - When `op == 0`, checks `Native.MISC._GET_GAME_TIMER_NON_SCALED_CLIPPED() - recorded_time[key] > ms` (returns `1` if `key` has not been recorded yet).
   - **Key `55`**: set to `_GET_GAME_TIMER_NON_SCALED_CLIPPED()` when a mission **starts**, and cleared when it ends (`label_12F18E`).
   - **Key `56`**: cleared when a mission starts, and set to `_GET_GAME_TIMER_NON_SCALED_CLIPPED()` when a mission **ends** (`func_12F2AB`, line `649201` — the only write to `key 56` in the script).
2. **`type_7DAA90D03374C499` — `func_0E32D1(obj, state, ms)`** (evaluated by `func_0E32A5`, lines `490790–490806`):
   - Checks `(state->0x8C + Native.MISC.GET_GAME_TIMER() - state->0x90) >= ms`.
   - `p0+0x8C` / `p0+0x90` is a real-time `GET_GAME_TIMER()` accumulator updated on mission end (`0x8C += GET_GAME_TIMER() - 0x90` at line `649253`).

### Parallel Area & Real Timer Evaluation + Dispatch Delay
- **Area timers and real timers run in parallel, not sequentially:**
  - The beat evaluator (`0xD2601E252151E04B.ysc.cs` lines `1736738–1736780`) loops over every condition in a beat's condition array (`local_56`) every tick via `Virtual.type_901C0B71235238D5.Method_4(...)` and fires once **all** conditions are simultaneously true.
  - The area dwell helper (`func_0F2752`, lines `521912–521960`) checks whether the player is currently inside the area (`Method_26`) and whether `_GET_GAME_TIMER_NON_SCALED_CLIPPED() - area_entry_time > dwell_ms` (`p0->0x14`, e.g., `20s`). `area_entry_time` starts on area entry and overlaps with any running real-time timer; leaving and re-entering resets `area_entry_time`.
- **Built-in 10s dispatch delay (`func_34AAC7`, lines `1677539–1677578`):** When a beat's conditions pass, if flag bits `0` and `1` are not set in `p0+0xD0` (e.g., Brian's `1m` beat `0xD08D30E9` at lines `1391001–1391014`, where `p3 = 32`), the dispatcher sets `local_1 = 10000` (`10s`) and calls `func_34AAC7(p0, 10000)` before firing.

### Practical Consequences for Gameplay & Speedrunning
- **Sleeping / Advancing In-Game Clock:** Does **not** advance `GET_GAME_TIMER()` or `_GET_GAME_TIMER_NON_SCALED_CLIPPED()`, so sleeping cannot skip `func_2AEE49` real-time waits.
- **Cashflow / Side Activities:** None of the `30m` (`0x1B7740`) or `20m` (`0x124F80`) condition nodes in `func_2AEE49` contain an `OR` bypass for money, cashflow, or free-roam side activities.
- **Starting/Ending Another Mission:** Completing any other mission triggers `func_12F2AB` (line `649201`), overwriting **key `56`** and **restarting** any `key 56 > ms` post-mission countdown from `0`.
- **Free-Roam Actions (shops, clothes, eating, selling items):** Do **not** call `func_12F18E` / `func_12F2AB` and do **not** reset `key 55` / `key 56`.

---

## 3. Case Study 1: Chapter 4 — *Sunset* (`ROB_DEATH`, `0x10A6AF1B`)

After **Mission #98 *VCIA Takedown*** (`AIR_FINAL`, `0x37108FFC`), unlocking **Mission #99 *Sunset*** (`ROB_DEATH`, `0x10A6AF1B`, `group_index: 160` at Y Hotel `[1959.5, 1587.9, 4.5]`) involves two real-time gates:

1. **First Wait — ~30 Minutes (`0x1B7740` = 1,800,000 ms) for Valentina's Call:**
   - Enforced in `0xD2601E252151E04B.ysc.cs` `func_2AEE49`:
     - `0xFFFFFFFFA27AC073` (line `1393659`): `func_1E4DE6(..., 0, 56, 0x1B7740)` (> 30 min since `key 56` last mission ended) + `func_1E4DE6(..., 0, 34, 10000)` (10s since `key 34`).
     - `0x7532B7E9` (line `1392268`): `0x1B7740` (30m) + flag `0xFFFFFFFFB3156907` + `key 55 > 5m` + `0x927C0` (10m).
     - `0x72984A8D` (line `1392286`): `0x1B7740` (30m) + flag `0xFFFFFFFFCC9B51B9` + `key 55 > 5m` + `0x927C0` (10m).
   - No in-game skip exists for this 30-minute wait, and completing another mission resets `key 56`.
2. **Second Wait — ~20 Minutes (`0x124F80` = 1,200,000 ms) for Santino's Call (`5166fb17`, Y Hotel Reception Letter):**
   - `ROB_DEATH` (mission index `99`) is explicitly gated in `GROUP 8` (`L1394295`: `func_1E4DE6(..., 0, 99, 0x0000EA60)`) with `0x757C8D91` (line `1394372`: `0x124F80` = 20m + `func_1E4DE6(..., 0, 99, 0x2BF20)` 3m + `key 55 > 5m`), alongside `0xFFFFFFFF9E6E79B3` (line `1392792`: `0x124F80` + flag `0xFFFFFFFFCC9B51B9` + `key 55 > 5m` + 15s since event `39`/`40`).
   - **Optional Skip / Speedup:** After Valentina's first call and Jason/Lucia's follow-up texts, calling Valentina back (`8c1268e0`: `"Call Valentina Back"`, `story_records.json` line `129648`, `group_index: 136`, tied to `58197a18` `valentina`; `236f6c1b`: *"Wait for Valentina to negotiate the hard drive deal, or call her to speed things up."*) bypasses waiting the full 20 minutes for Santino's call.
3. **Post-Note Partner Calls (`0xA4C56906E50F676B.ysc.cs`):**
   - Leaving Y Hotel for Ocean Beach Marina triggers partner calls (`d5792520`, `0d393224`, `162743fc`, `05911067`, `69e25908`) using `0x2BF20` (3-minute `GET_GAME_TIMER()` delays) and distance checks.
   - `0x0DB39FF3A1962F0D.ysc.cs` handles the Y Hotel lobby / Santino concierge (`0x7E6527FF` / `0x2F28DDE0`) and lobby volumes (`0x4A49FBBB`, `0xBB7A5EF3`).

*(Note: Individual beat hashes `0xFFFFFFFFA27AC073`, `0x7532B7E9`, `0x72984A8D`, `0xFFFFFFFF9E6E79B3`, `0x757C8D91` are not resolved to plain-text names in the script dump, so they are mapped by their unique `0x1B7740`/`0x124F80` durations and `ROB_DEATH` index `99` reference.)*

---

## 4. Case Study 2: Chapter 3 — Sinfrontera National Bank (`BAN_EXPLO` → `ban_wait_bombs` → `BAN_PKBMB`)

### SNB Mission Sequence
1. `BAN_SETUP` (`0x1FB50A82`) — *Sinfrontera National Bank* (`(-939.23, -1250.25, 4.88)`)
2. `BAN_RESCU` (`0x5288AA0F`) — *Security Expert* (`(-54.68, 3620.90, 3.34)`)
3. `BAN_EXPLO` (`0xEE41DCF6`, index `64`) — *Company Property* (`(-2595.55, -3884.25, 3.34)`): pick up the explosive charges provided by Pilot Pete (`0x2913C629`) with Brian.
4. `BAN_CARTE` (`0xB9F57AF0`, index `65`) — *The Missing Link* (`(-5282.05, -2947.26, 3.50)`): capture & interrogate Monty.
5. `BAN_SAFE` (`0x2B2CA2C9`, index `66`) — *Safe Word* (`(-350.95, 1677.02, 3.60)`): steal the practice safe.
6. `BAN_PKBMB` (`0x6BF5FC36`, index `69`) / `FT_BAN_DISTR` (`0x373641D7`) — *Hidden Charges* (`(-341.09, 1674.92, 6.23)`): plant explosives on cell towers with Karim (`0xDB158746`).
7. `BAN_FINAL` (`0xE9816D77`) — *The Cartel Heist* (`(-330.12, 1669.69, 3.16)`): vault raid climax with Raul (`0x8576521B`).

### Verified Call / Message Mechanics
- **`ban_wait_bombs` (`0xC1CE346A`) is a data-driven flow node, not a `.ysc.cs` timer:**
  - Defined in `story000_0x3e2372000.pso` (`tree_3e2372000.json` `blocks[20].rows[1943]`):
    - `acec22be`: `c1ce346a` (`ban_wait_bombs`)
    - `51ccaea7` / `f0af2c92`: `db158746` (`karim`)
    - `e649394c`: `a938937f` (`"Wait for a message"`)
    - `bce72a85`: `fcb21626` (`"Wait for a message"` UI badge hash)
    - `61082633`: `00a1607f` (SNB heist group hash shared across `BAN_*` missions)
  - Localization `160e2c1e`: *"Karim needs time to prep the explosive charges Pete provided. He'll contact you when they're ready."*
  - `0xC1CE346A` (`ban_wait_bombs`) never appears in any `.ysc.cs` script (same for `0x3CA9EEEE` `ban_setup_wait` and `0x014C7C10` `rob_wait_raul`); it only exists in `story000_0x3e2372000.pso` and `levels_0x11bb116000.pso`.
- **Karim's `"almost done"` message (`0xD89BF552`) maps directly to `BAN_PKBMB`:**
  - In `0xD2601E252151E04B.ysc.cs` `func_29F224` (lines `1357344–1357600`), `0xD89BF552` (*"Jason and Lucia, those charges are almost done. We need to take them to those cell towers. Meet me at the warehouse when you guys are ready."*) maps directly to `0x6BF5FC36` (`BAN_PKBMB`).
- **No script-side 30m/20m timer for `BAN_EXPLO` → `BAN_PKBMB`:**
  - In `func_2AEE49`, `BAN_CARTE` (index `65`) and `BAN_SAFE` (index `66`) appear with `0x000493E0` (5 min), whereas **`BAN_EXPLO` (index `64`) and `BAN_PKBMB` (index `69`) do not appear in `func_2AEE49` at all**.
  - `story000.ysc.cs` `func_04347A` (lines `102151–102294`) only registers 8 world-coordinate/encounter callbacks (`func_00A763`–`func_00AD2F`) for Karim (`0xDB158746`) and contains zero `30m`/`20m` timers.
  - `func_29F401` (lines `1357523–1357791`) only applies a `10s` (`10000`) or `3m` (`0x2BF20`) `Native._0x7F60561B4C0BEB25` transition timer when `BAN_PKBMB`/`BAN_SETUP`/`BAN_FINAL` are active, and `Method_18` (`1200933`–`1200968`) applies `func_10E2A8` `2s–30s` (`2000`–`0x7530`) / `0s–60s` (`0`–`0xEA60`) transition delays.

### Known Gap (Native C++ Flow Engine)
- Because `blocks[20].rows[1943]` in `story000_0x3e2372000.pso` has no inline millisecond timer or prerequisite field, the exact gate transitioning `BAN_EXPLO` → `ban_wait_bombs` → `BAN_PKBMB` (whether a native timer or story-flag check on `BAN_SETUP` / `BAN_RESCU` / `BAN_CARTE` / `BAN_SAFE` / `0x00A1607F`) is evaluated inside the **native C++ flow engine** (`game_scarlett_master.exe` RVA `0x03CDxxxx`, e.g., `Native._0x480014E54CD33903`, `Native._0xF14DCB878CEA7BD8`), which has not yet been disassembled.

---

## 5. Other Script-Side Timers & Transition Delays (`func_2AEE49` & `func_29F401`)

Across `0xD2601E252151E04B.ysc.cs` `func_2AEE49`, the beat scheduler uses the following condition helpers and millisecond constants:

| Helper Function | Occurrences in `func_2AEE49` | Role |
|---|---:|---|
| `func_1E4DE6` | 45 | `_GET_GAME_TIMER_NON_SCALED_CLIPPED()` elapsed-ms check against recorded timestamp keys (e.g., `key 55` mission start, `key 56` mission end, `key 34`, `key 99`) |
| `func_0F26D5` | 41 | District / region / state timer condition (e.g., `0x4E20` = 20s, `10000` = 10s, `0x7530` = 30s) |
| `func_0FA793` | 23 | Mission/beat cooldown check (commonly `5000` = 5s min / `0x927C0` = 10m max, e.g., `[0.23]`, `[0.25]`, `[2.5]`, `[4.0]`, `[4.1]`) |
| `func_10E2A8` | 20 | Delayed sub-event / mission transition wrapper (`2000`–`0x7530` or `10000`–`0x2BF20`) |
| `func_1BF771` | 10 | Indexed timer check (e.g., `0x3A98` = 15s, `0x493E0` = 5m) |
| `func_0E32D1` | 5 | `GET_GAME_TIMER()` accumulator check (`state->0x8C + GET_GAME_TIMER() - state->0x90 >= ms`), used for `0x36EE80` (60m), `0x1B7740` (30m), and `0x124F80` (20m) |
| `func_1E4E23` | 4 | Timestamp key check variant (e.g., `0x493E0` = 5m) |
| `func_0685E2` | 3 | Contact cooldown check (e.g., `0xEA60` = 60s for Brian `0x2913C629`, `0x493E0` = 5m in `GROUP 6`) |

Common millisecond constants observed in `func_2AEE49` and `func_29F401`:
- `5000` (5s), `10000` (10s), `0x3A98` (15s), `0x4E20` (20s), `0x7530` (30s), `0xEA60` (60s)
- `0x2BF20` (3m / 180,000 ms) — also used in `func_29F401` (`Native._0x7F60561B4C0BEB25`) and `0xA4C56906E50F676B.ysc.cs`
- `0x493E0` (5m / 300,000 ms) — e.g., `BAN_CARTE` (index `65`), `BAN_SAFE` (index `66`), `GROUP 6`
- `0x927C0` (10m / 600,000 ms)
- `0x124F80` (20m / 1,200,000 ms) — `ROB_DEATH` `GROUP 8` (`0x757C8D91`), `0xFFFFFFFF9E6E79B3`
- `0x1B7740` (30m / 1,800,000 ms) — `key 56` (`0xFFFFFFFFA27AC073`), `0x7532B7E9`, `0x72984A8D`
- `0x36EE80` (60m / 3,600,000 ms) — `[0.20]` (`0x2883A3C2`, `func_0E32D1(..., 0x0036EE80)`)

---

## 6. Additional Raw-File Checks (Chapter 2 `$15,000` / *Afternoon Delight* & Chapter 1 *Island Dreams*)

### Chapter 2: `$15,000` Objective & Vicki's Pre-*Afternoon Delight* (`MTL_CONT`) Call
- **Text table (`table_0019be000.json`):** Contains `45e209f5` (*"Make at least $15,000 while Dre'Quan sorts out a place to stay in Vice City. Deposit cash into BuckMe to keep it safer."*), `7b245cf7` (*"Your BuckMe ~BLIP_APP_PAYMENT~ account balance limit was increased to $15,000."*), `e37c0e60` (*"Vicki wants to rob her boss and split the cash. Meet her at Delights."*), and `bff85496` / `17ce11e7` (*"Make some money... Deposit cash into BuckMe..."*).
- **Script & binary search across all 746 `.ysc.cs` scripts, `game_scarlett_master.exe`, and extracted `flow/` PSOs:**
  - `0x45E209F5`, `0x7B245CF7`, and `0xE37C0E60` have **0 hits** in `.ysc.cs`, `game_scarlett_master.exe`, and extracted `flow/` PSOs (`0xB9CBB6F6` appears in `0x0C597BFD19CBE05E.ysc.cs` for the BuckMe intro).
  - `0x3A98` (`15000` int32) comparisons in scripts are `15,000 ms` timeouts (`Virtual.type_2F9CC3D3ED0456D2.Method_15`, `IS_INTERIOR_READY`, `IS_PED_USING_ANY_SCENARIO`, `Random.Next`), not cash gates.
  - `0x16E360` (`1,500,000` cents) appears only once (`0xBD556B134276941D.ysc.cs` at byte `2130011`, Chapter 5 `BIL_PRECI`).
  - `MTL_CONT` (`0xF7FABD00`) has an empty condition array (`NewArray(0)`) at `0xD2601E252151E04B.ysc.cs` line `1200841`, is absent from `func_29F224`, and its only `func_2AEE49` entries (`0x63b00507`, `0x505fde67` at lines `1391694`–`1391717`) are **2 minutes (`0x1D4C0`) after `MTL_CONT`**.
  - **Gap:** Any pre-*Afternoon Delight* Vicki call / `$15,000` gate lives inside `mtl_cont.pso.meta` (still packed in `story000.rpf`, per `tree_35ff74000.json` `block 1, row 494`).

### Chapter 1: *Island Dreams* (`CSC_TRH_CHART`, `0x617A1865`)
- **All 746 `.ysc.cs` scripts:** `0x617A1865` only appears in `0x0A6ECD814BD0DF36.ysc.cs` (mission script), `0xEBEE5C6E02300FEF.ysc.cs` (launcher), and `0xD2601E252151E04B.ysc.cs` (mission-ID switch at byte `21787545`), plus two `func_2AEE49` beats for `idx 9`: `0x2883A3C2` (lines `1390982`–`1390998`, paired with `AO_SHOW_L_EXP` `idx 62` and `0x36EE80` `60m`) and `0xB3E64974` (lines `1391779`–`1391799`, paired with `idx 77`, `ROB_BANK` `idx 58`, `CLB_PROMO` `idx 85`). It is not required for any Chapter 1 mission in script.
- **`story000_0x3e2372000.pso` (`story_records.json`) & `table_0019be000.json`:** Grouped under Kenton (`0x77619651`) in `group_index: 160` alongside `0x8acced29` (*"Maritime Disputes"*) and `0x8286bde8` (*"Treasure Hunter - Rivals"*).

### Key Lento Area Checks (`func_0F26D5` / `func_14043B`)
- `func_2AEE49` only checks the top-level `"Key Lento"` district hash (`0x1648C4D5`, `15s` dwell at line `1393094`); `"North Key Lento"` (`0xC69A83A0`) does not appear in any `.ysc.cs` script. See [../traffic/key_lento_areas.md](../traffic/key_lento_areas.md) for the full zone/sub-area/POI breakdown.



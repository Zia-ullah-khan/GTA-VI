# Phone Calls, Messages & Between-Mission Waits: GTA VI (Xbox build v1.0.2.1)

Reverse-engineered mechanics for phone calls, SMS messages, and timed between-mission `"Wait for a message"` / `"Wait for a call"` story beats, derived from the decompiled script archive (`americas_scripts_23_11_2026`), extracted PSO flow tables (`story000.rpf`, `levels.rpf`), `0DRP` localization strings (`data.rpf`), and native references in `game_scarlett_master.exe`.

## Contents

| Path | What it is |
|---|---|
| `README.md` | This file: architecture, timer mechanics, verified case studies (`ROB_DEATH`, `SNB`), and known gaps |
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
4. **Native C++ Flow Evaluator (`game_scarlett_master.exe` RVA `0x03CDxxxx`)**
   - Data-driven flow beats that never appear in `.ysc.cs` scripts (such as `ban_wait_bombs` `0xC1CE346A`, `ban_setup_wait` `0x3CA9EEEE`, `rob_wait_raul` `0x014C7C10`) are evaluated natively via `0x03CDxxxx` natives (e.g., `Native._0x480014E54CD33903` and `Native._0xF14DCB878CEA7BD8`).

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


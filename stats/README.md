# Stats & Time Played (`CStatsMgr`): GTA VI (Xbox build v1.0.2.1)

Static reverse-engineering notes on the in-game Stats Menu **"Time Played"** entries and the native `CStatsMgr` subsystem inside `game_scarlett_master.exe` (`ImageBase = 0x140000000`, `.text` RVA `0x1000` size `0x5f3fa00` file offset `0x400`, `.rdata` RVA `0x5f41000` size `0x8a0e00` file offset `0x5f3fe00`).

---

## 1. Stats Menu "Time Played" Localization & UI Layout

1. **`archive/extracted/text/table_0019be000.json` (`0DRP` English text table):**
   - `0x48cc6081`: `"Total Time Played"`
   - `0x8b9fdf9e`: `"Time Played as Jason"`
   - `0x1f778757`: `"Time Played as Lucia"`
   - `0x4597d183`: `"Time Played Together"`
   - `0x43c11b7a`, `0x54ef9bf0`, `0x5c4f11a1`, `0x79c856c4`, `0xcd5eb3e0`, `0xfa63ae5c`: `"Time Played"`
2. **`data.rpf`:**
   - Contains UIMovieView / `rage__fwuiSubscreenP` RBF layouts (`_timePlayed`, `TXT_TimePlayed` at `0x11e73000` and `0x11e94000`).
   - Neither `.ysc.cs` scripts nor `common.rpf` / `data.rpf` / `script.rpf` define `SP*_TOTAL_PLAYING_TIME` strings; time-played stat tracking is implemented natively in C++ inside `game_scarlett_master.exe`.

---

## 2. `Native.STATS.*` Handlers (`game_scarlett_master.exe`)

| Native | Handler VA | Implementation Chain |
|---|---|---|
| `STAT_ID_GET_FLOAT` | `0x144463D80` | `0x1420f30c0` |
| `STAT_ID_GET_INT` | `0x144463DE0` | `0x140ca3540` → `0x140ca3590` |
| `_STAT_ID_INCREMENT_FLOAT` | `0x144463EA0` | `0x14447c8a0` → `0x14332fb70` |
| `_STAT_ID_INCREMENT_INT` | `0x144463EF0` | `0x14447c850` → `0x14332fb30` |
| `STAT_ID_IS_VALID` | `0x144463F40` | `0x14447c820` → `0x1412d0610` |
| `STAT_ID_SET_INT` | `0x1444640B0` | `0x14447c600` → `0x14447c640` |

---

## 3. `CStatsMgr` Singleton, Vtable & Periodic Updaters

- **Singleton pointer:** `0x14A922F98` (allocated in `0x1459994f0` at `0x145999553`, size `0x2050`, constructed by `0x141c9ad10`).
- **Vtable (`0x1463f1b30`):**
  - `+0x10` (`0x14572f580`): `CStatsMgr::Init(mode)` — allocates periodic `CStatsUpdater` objects (`0x38` / `0x48` / `0xb0` bytes) and registers them into `[CStatsMgr + 0x4e0]` (count `[CStatsMgr + 0x4e8]`) via `0x14572f950`.
  - `+0x18` (`0x143307420`): Shutdown dispatch.
  - `+0x28` (`0x1433074b0`): `CStatsMgr::Update()` — checks `[rcx + 0x1c] != 0`, `[rcx + 0x6c] != 0`, `[0x14ab56e38] != 0`, `0x144edd480()`, then ticks `[CStatsMgr + 0x4e0]` via `0x142013820` (which calls `0x1400c71b0()` and then `[updater->vt + 0x18]` on each registered updater).
  - `+0x48` (`0x143307580`): Iterates `[CStatsMgr + 0x4e0]` and calls `[updater->vt + 0x10]`.
- **Registered `CStatsUpdater` constructors in `0x14572f580`:**
  `0x145731050`, `0x145730190`, `0x145732880`, `0x14572fd70`, `0x14572fbb0`, `0x145733b60`, `0x14572fc90`, `0x145737520`, `0x14572fa20`, `0x145734aa0`, `0x1457337f0`, `0x1457334c0`.
- **Shutdown:** `0x14332f880` (`CStatsMgr::Shutdown`, called at `0x14220ca22` and `0x14220f503`) iterates `CStatsMgr + 8` via `0x143328e70`.
- **Global millisecond timer words referenced in `CStatsMgr`:** `0x14abbef40` and `0x14abbef44`.

### Status / Open Work
- The exact `[updater->vt + 0x18]` implementation and gate conditions (pause menu, cutscenes, loading screens, replay) for `Total Time Played`, `Time Played as Jason`, `Time Played as Lucia`, and `Time Played Together` have not yet been fully disassembled.

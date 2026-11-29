import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\khans\Downloads")
SCRIPT_PATH = ROOT / "americas_scripts_23_11_2026" / "0xD2601E252151E04B.ysc.cs"
FLOW_DIR = ROOT / "GTA6-RE" / "archive" / "extracted" / "flow"
TEXT_PATH = ROOT / "GTA6-RE" / "archive" / "extracted" / "text" / "table_0019be000.json"
OUT_PATH = Path(r"C:\Users\khans\.gemini\antigravity-cli\brain\a21606bd-9e52-48c2-a1dc-a83786ee7010\scratch\func_2AEE49_decoded.txt")


def joaat(s: str) -> int:
    h = 0
    for b in s.lower().encode("utf-8"):
        h = (h + b) & 0xFFFFFFFF
        h = (h + (h << 10)) & 0xFFFFFFFF
        h ^= (h >> 6) & 0xFFFFFFFF
    h = (h + (h << 3)) & 0xFFFFFFFF
    h ^= (h >> 11) & 0xFFFFFFFF
    h = (h + (h << 15)) & 0xFFFFFFFF
    return h


def norm_hex(token: str) -> str:
    v = int(token, 16) & 0xFFFFFFFF
    return f"{v:08x}"


def build_hash_map() -> dict[str, str]:
    hmap: dict[str, str] = {}

    for fname in ("hash_names.json", "id_names.json"):
        p = FLOW_DIR / fname
        if p.exists():
            data = json.loads(p.read_text(encoding="utf-8"))
            for k, v in data.items():
                name = v[0] if isinstance(v, list) and v else str(v)
                hmap[k.lower().zfill(8)] = name

    for fname in ("missions.json", "progress_missions.json"):
        p = ROOT / "GTA6-RE" / "archive" / "intermediate" / fname
        if p.exists():
            txt = p.read_text(encoding="utf-8", errors="replace")
            for m in re.findall(r'"([A-Za-z0-9_]{3,64})"', txt):
                hmap.setdefault(f"{joaat(m):08x}", m)

    # Extra known names from this project / decomp summaries
    extra_words = [
        "BAN_SETUP", "BAN_RESCU", "BAN_EXPLO", "BAN_CARTE", "BAN_SAFE",
        "BAN_PKBMB", "BAN_FINAL", "FT_BAN_DISTR", "BAN_DISTR",
        "ROB_DEATH", "CLB_STEAL", "CLB_VIDEO", "CLB_TOWER",
        "karim", "pete", "valentina", "santino", "lucia", "jason", "boobie", "dre", "raul",
        "player_lucia", "player_jason", "player_zero", "player_one",
    ]
    # Also test substrings from hash_targets.txt or missions lists
    for fname in ("levels_records_missions.txt", "story_records_missions.txt", "hash_targets.txt"):
        p = FLOW_DIR / fname
        if p.exists():
            for m in re.findall(r"[A-Za-z][A-Za-z0-9_]{2,64}", p.read_text(encoding="utf-8", errors="replace")):
                extra_words.append(m)

    for w in extra_words:
        hmap.setdefault(f"{joaat(w):08x}", w)

    if TEXT_PATH.exists():
        # Store GXT text previews keyed by hex hash
        tmap = json.loads(TEXT_PATH.read_text(encoding="utf-8"))
        for k, v in tmap.items():
            hk = k.lower().zfill(8)
            if hk not in hmap:
                preview = str(v).replace("\n", " ")[:70]
                hmap[hk] = f'GXT:"{preview}"'
    return hmap


def resolve_expr(expr: str, sym: dict[str, str], hmap: dict[str, str]) -> str:
    expr = expr.strip()
    if expr in sym:
        return sym[expr]
    m_hex = re.fullmatch(r"0x([0-9A-Fa-f]+)(?:U|UL|L)?", expr)
    if m_hex:
        v = int(m_hex.group(1), 16)
        if v <= 0xFFFFFFFFFFFFFFFF:
            v32 = v & 0xFFFFFFFF
            hx = f"{v32:08x}"
            name = hmap.get(hx)
            if name:
                return f"0x{hx.upper()}({name})"
            return f"0x{hx.upper()}"
    return expr


def main() -> None:
    hmap = build_hash_map()
    lines = []
    with SCRIPT_PATH.open("r", encoding="utf-8", errors="replace") as f:
        for idx, line in enumerate(f, 1):
            if 1388412 <= idx <= 1394384:
                lines.append((idx, line.rstrip("\r\n")))
            elif idx > 1394384:
                break

    sym: dict[str, str] = {}
    groups = []
    current_events = []
    untracked = []

    re_assign = re.compile(r"^\s*([A-Za-z0-9_]+)\s*=\s*(.+);$")
    re_func = re.compile(r"^\s*(?:Imports\.native\.)?((?:Virtual\.[^.(]+\.)?[A-Za-z0-9_.]+)\((.*)\);$")
    re_store_ref = re.compile(r"^\s*store_ref\(([^,]+),\s*([^,]+),\s*([^)]+)\);$")
    re_arr_set = re.compile(r"^\s*Operations\.array_set_(?:ref|u32)\(([^,]+),\s*([^,]+),\s*([^)]+)\);$")
    re_new_arr = re.compile(r"^Operations\.NewArray_type_[A-Za-z0-9_]+\(([^)]+)\)$")
    re_new_obj = re.compile(r'^Vm\.NewObject\(new VmType\("([^"]+)",')

    def split_args(s: str) -> list[str]:
        args = []
        depth = 0
        cur = []
        for ch in s:
            if ch in "([":
                depth += 1
            elif ch in ")]":
                depth -= 1
            if ch == "," and depth == 0:
                args.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
        if cur:
            args.append("".join(cur).strip())
        return args

    arr_elems: dict[str, dict[str, str]] = {}
    slot_hashes: dict[str, str] = {}

    for idx, line in lines:
        s = line.strip()
        if not s or s.startswith(("VmValue", "ref VmValue", "public ")) or s in ("{", "}", "return;"):
            continue

        # Imports.native.func_02B015(Vm.Address(var, 0), 0xHASH);
        m_nat = re.match(r"^Imports\.native\.func_02B015\(Vm\.Address\(([^,]+),\s*0\),\s*(0x[0-9A-Fa-f]+)\);$", s)
        if m_nat:
            var, hx = m_nat.group(1), m_nat.group(2)
            v32 = int(hx, 16) & 0xFFFFFFFF
            hx8 = f"{v32:08x}"
            label = hmap.get(hx8, "")
            slot_hashes[var] = f"0x{hx8.upper()}" + (f"({label})" if label else "")
            continue

        m_a = re_assign.match(s)
        if m_a:
            lhs, rhs = m_a.group(1), m_a.group(2)
            m_no = re_new_obj.match(rhs)
            if m_no:
                sym[lhs] = f"<{m_no.group(1)}>"
            elif re_new_arr.match(rhs):
                n = re_new_arr.match(rhs).group(1)
                arr_elems[lhs] = {}
                sym[lhs] = f"[{n}]"
            elif rhs.startswith("zero_slots("):
                sym[lhs] = lhs
            elif rhs in sym:
                sym[lhs] = sym[rhs]
            else:
                sym[lhs] = rhs
            continue

        m_arr = re_arr_set.match(s)
        if m_arr:
            arr_var, k, val = m_arr.group(1).strip(), m_arr.group(2).strip(), m_arr.group(3).strip()
            resolved = slot_hashes.get(val[:-3], None) if val.endswith("[0]") else None
            if resolved is None:
                resolved = sym.get(val, resolve_expr(val, sym, hmap))
            arr_elems.setdefault(arr_var, {})[k] = resolved
            continue

        m_sr = re_store_ref.match(s)
        if m_sr:
            obj, off, val = m_sr.group(1).strip(), m_sr.group(2).strip(), m_sr.group(3).strip()
            if off == "0x8":
                sym["__pending_group_gate"] = f"L{idx}: " + sym.get(val, val)
            elif off == "0x10":
                groups.append((idx, sym.get("__pending_group_gate", "?"), list(current_events)))
                current_events.clear()
                sym.pop("__pending_group_gate", None)
            elif off == "0x90":
                groups.append((idx, "ALWAYS_ACTIVE (p0+0x90)", list(current_events)))
                current_events.clear()
            elif off == "0xA0":
                sym["__final_store"] = f"L{idx}: store_ref({obj}, 0xA0, {val})"
            elif off in ("0x98", "0xA8", "0xB0", "0xB8", "0xC0"):
                pass
            else:
                untracked.append((idx, s))
            continue

        m_f = re_func.match(s)
        if m_f:
            fname, arg_str = m_f.group(1), m_f.group(2)
            args = split_args(arg_str) if arg_str else []
            # Resolve each arg
            rargs = []
            for a in args:
                if a.endswith("[0]") and a[:-3] in slot_hashes:
                    rargs.append(slot_hashes[a[:-3]])
                elif a in arr_elems:
                    elems2 = [f"{kk}:{vv}" for kk, vv in arr_elems[a].items()]
                    rargs.append("{" + "; ".join(elems2) + "}")
                else:
                    rargs.append(resolve_expr(a, sym, hmap))

            if fname == "Virtual.type_603D5639CE20F957.Method_8" and len(rargs) == 2:
                current_events.append((idx, rargs[1]))
            elif len(args) >= 1 and args[0] in sym and fname.startswith("func_"):
                target = args[0]
                formatted = f"{fname}({', '.join(rargs[1:])})"
                sym[target] = formatted
            elif fname == "func_0AACD0":
                pass
            else:
                untracked.append((idx, s))
            continue

        m_sr = re_store_ref.match(s)
        if m_sr:
            obj, off, val = m_sr.group(1).strip(), m_sr.group(2).strip(), m_sr.group(3).strip()
            if off == "0x8":
                # group gate condition
                sym["__pending_group_gate"] = f"L{idx}: " + sym.get(val, val)
            elif off == "0x10":
                groups.append((idx, sym.get("__pending_group_gate", "?"), list(current_events)))
                current_events.clear()
                sym.pop("__pending_group_gate", None)
            elif off == "0xA0":
                sym["__final_store"] = f"L{idx}: store_ref({obj}, 0xA0, {val})"
            else:
                untracked.append((idx, s))
            continue

        if s.startswith("Operations.array_set_ref(v_2B47EE_58"):
            continue
        untracked.append((idx, s))

    out_lines = []
    out_lines.append(f"Parsed func_2AEE49: {len(groups)} groups stored in v_2B47EE_58, remaining events={len(current_events)}")
    for gi, (gline, ggate, evs) in enumerate(groups):
        out_lines.append("=" * 100)
        out_lines.append(f"GROUP {gi} (stored at L{gline}) GATE = {ggate}")
        out_lines.append(f"  Events count: {len(evs)}")
        for ei, (eline, edesc) in enumerate(evs):
            out_lines.append(f"  [{gi}.{ei}] L{eline}: {edesc}")
    if current_events:
        out_lines.append("=" * 100)
        out_lines.append("LEFTOVER EVENTS (after last store_ref 0x10):")
        for eline, edesc in current_events:
            out_lines.append(f"  L{eline}: {edesc}")
    out_lines.append("=" * 100)
    out_lines.append(f"UNTRACKED STATEMENTS ({len(untracked)}):")
    for uline, ustr in untracked[:80]:
        out_lines.append(f"  L{uline}: {ustr}")

    OUT_PATH.write_text("\n".join(out_lines), encoding="utf-8")
    print(f"Wrote {len(out_lines)} lines to {OUT_PATH}")
    print(f"Groups: {len(groups)}, Total events: {sum(len(e) for _,_,e in groups)}, Untracked: {len(untracked)}")
    for gi, (gline, ggate, evs) in enumerate(groups):
        print(f"GROUP {gi} ({len(evs)} events) L{gline}: {ggate}")


if __name__ == "__main__":
    main()

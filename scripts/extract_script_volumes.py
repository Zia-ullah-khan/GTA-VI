"""Extract all script volume definitions from story000_script.rpf with area and mission metadata."""

import csv
import json
import re
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pso_tree import PsoTree
from rpf_extract import read_zlib_file

RPF_PATH = Path(r"C:\Users\khans\Downloads\GTA6.Xbox.v1.0.2.1-CYBERLEEK\pack\story000\story000_script.rpf")
SCRIPTS_DIR = Path(r"C:\Users\khans\Downloads\americas_scripts_23_11_2026")
TRAFFIC_PATH = Path(r"C:\Users\khans\Downloads\GTA6-RE\output\leonida_traffic_data.json")
DECOMP_REFS_PATH = Path(r"C:\Users\khans\Downloads\GTA6-RE\work\decomp_mission_refs.json")
CMISSIONS_PATH = Path(r"C:\Users\khans\Downloads\GTA6-RE\work\cmissions.json")
OUT_DIR = Path(r"C:\Users\khans\Downloads\GTA6-RE\output")

ZLIB_PATTERN = re.compile(rb"\x78[\x01\x5e\x9c\xda]")
VOL_CALL_PATTERN = re.compile(r"_0x56681708268EE031\((0x[0-9A-Fa-f]+)\)")
SIZE_MARKER = struct.pack("<I", 0x3cba3fe6)
SHAPE_MARKER = struct.pack("<I", 0x094b07ce)


def pointInPolygon(x: float, y: float, poly: list[list[float]]) -> bool:
    inside = False
    n = len(poly)
    if n < 3:
        return False

    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def loadAreas(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    areas = []
    for area in data.get("areas", []):
        poly = area.get("p", [])
        if len(poly) < 3:
            continue
        xs = [pt[0] for pt in poly]
        ys = [pt[1] for pt in poly]
        areas.append({
            "name": area.get("n", ""),
            "za": area.get("za", 999999.0),
            "poly": poly,
            "minx": min(xs),
            "maxx": max(xs),
            "miny": min(ys),
            "maxy": max(ys),
        })
    areas.sort(key=lambda a: a["za"])
    return areas


def findArea(x: float, y: float, areas: list[dict]) -> str:
    for area in areas:
        if area["minx"] <= x <= area["maxx"] and area["miny"] <= y <= area["maxy"]:
            if pointInPolygon(x, y, area["poly"]):
                return area["name"]
    return ""


def loadScriptVolumeMap(scriptsDir: Path) -> dict[str, set[str]]:
    volToScripts: dict[str, set[str]] = {}
    for p in scriptsDir.rglob("*.cs"):
        txt = p.read_text(encoding="utf-8", errors="ignore")
        if "_0x56681708268EE031" not in txt:
            continue
        sname = p.name.replace(".ysc.cs", "")
        for m in VOL_CALL_PATTERN.finditer(txt):
            vid = f"{int(m.group(1), 16) & 0xFFFFFFFF:08x}"
            volToScripts.setdefault(vid, set()).add(sname)
    return volToScripts


def loadScriptMissionMap(decompRefsPath: Path, cmissionsPath: Path) -> tuple[dict[str, list[str]], dict[str, str]]:
    refs = json.loads(decompRefsPath.read_text(encoding="utf-8"))
    scriptToMissions: dict[str, list[str]] = {}
    for sfile, funcs in refs.items():
        sname = sfile.replace(".ysc.cs", "")
        counts: dict[str, int] = {}
        for hits in funcs.values():
            for _, mid in hits:
                counts[mid] = counts.get(mid, 0) + 1
        ordered = sorted(counts, key=lambda k: -counts[k])
        scriptToMissions[sname] = ordered

    cm = json.loads(cmissionsPath.read_text(encoding="utf-8"))
    missionToChapter = {row["id"]: row.get("grid_chapter", "") for row in cm}
    return scriptToMissions, missionToChapter


def extractVolumes(
    rpfPath: Path,
    areas: list[dict],
    volToScripts: dict[str, set[str]],
    scriptToMissions: dict[str, list[str]],
    missionToChapter: dict[str, str],
) -> list[dict]:
    blob = rpfPath.read_bytes()
    entries = []
    psoScripts: dict[str, set[str]] = {}
    seenEnd = 0

    for match in ZLIB_PATTERN.finditer(blob):
        pos = match.start()
        if pos < seenEnd:
            continue

        try:
            inflater = zlib.decompressobj()
            head = inflater.decompress(blob[pos:pos + 0x20000])
        except zlib.error:
            continue

        if not head.startswith(b"PSIN"):
            continue

        fullData, endOff, _ = read_zlib_file(blob, pos)
        seenEnd = endOff

        if SIZE_MARKER not in fullData or SHAPE_MARKER not in fullData:
            continue

        psoOff = hex(pos)
        psoScriptSet = psoScripts.setdefault(psoOff, set())
        tree = PsoTree(fullData, {})

        for blk in tree.blocks:
            rows = tree.DecodeBlock(blk)
            for row in rows:
                if not isinstance(row, dict):
                    continue
                val = row.get("063fa3f2")
                if not isinstance(val, dict) or "3cba3fe6" not in val:
                    continue

                volId = row.get("6098a50e", val.get("acec22be", ""))
                posVec = val.get("0c928991", [0.0, 0.0, 0.0])
                rotVec = val.get("8d559faf", [0.0, 0.0, 0.0])
                sizeVec = val.get("3cba3fe6", [0.0, 0.0, 0.0])
                shape = val.get("094b07ce", "")

                directScripts = volToScripts.get(volId, set())
                psoScriptSet.update(directScripts)

                entries.append({
                    "volume_id": volId,
                    "pso_offset": psoOff,
                    "area": findArea(posVec[0], posVec[1], areas),
                    "direct_scripts": sorted(directScripts),
                    "x": posVec[0],
                    "y": posVec[1],
                    "z": posVec[2],
                    "rot_x": rotVec[0],
                    "rot_y": rotVec[1],
                    "rot_z": rotVec[2],
                    "size_x": sizeVec[0],
                    "size_y": sizeVec[1],
                    "size_z": sizeVec[2],
                    "shape": shape,
                })

    for entry in entries:
        scripts = entry.pop("direct_scripts")
        if not scripts:
            scripts = sorted(psoScripts.get(entry["pso_offset"], set()))
        missions = []
        chapters = []
        for s in scripts:
            for m in scriptToMissions.get(s, []):
                if m not in missions:
                    missions.append(m)
                ch = missionToChapter.get(m, "")
                if ch and ch not in chapters:
                    chapters.append(ch)
        entry["scripts"] = ";".join(scripts)
        entry["mission_ids"] = ";".join(missions)
        entry["chapter"] = ";".join(chapters)

    return entries


def writeOutputs(entries: list[dict], outDir: Path) -> None:
    outDir.mkdir(parents=True, exist_ok=True)
    csvPath = outDir / "script_volumes.csv"
    jsonPath = outDir / "script_volumes.json"

    fieldnames = [
        "volume_id", "pso_offset", "area", "mission_ids", "chapter", "scripts",
        "x", "y", "z", "rot_x", "rot_y", "rot_z", "size_x", "size_y", "size_z", "shape",
    ]
    with csvPath.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(entries)

    byId = {}
    for entry in entries:
        byId.setdefault(entry["volume_id"], []).append(entry)
    jsonPath.write_text(json.dumps(byId, indent=2), encoding="utf-8")


def main() -> None:
    areas = loadAreas(TRAFFIC_PATH)
    volToScripts = loadScriptVolumeMap(SCRIPTS_DIR)
    scriptToMissions, missionToChapter = loadScriptMissionMap(DECOMP_REFS_PATH, CMISSIONS_PATH)
    entries = extractVolumes(RPF_PATH, areas, volToScripts, scriptToMissions, missionToChapter)
    writeOutputs(entries, OUT_DIR)

    withArea = sum(1 for e in entries if e["area"])
    withMission = sum(1 for e in entries if e["mission_ids"])
    withScript = sum(1 for e in entries if e["scripts"])
    print(f"Total: {len(entries)} | with area: {withArea} | with script: {withScript} | with mission_id: {withMission}")


if __name__ == "__main__":
    main()

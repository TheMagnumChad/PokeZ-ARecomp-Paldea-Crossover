"""Guard the lead-only Los Platos Center comparison against unresolved inputs."""
import json
import os
from pathlib import Path
import subprocess
import sys

import XG_cabo_list_a05 as seed

P = Path("D:/Games/Paldea/pc-agent-20261114/private")
OUT = seed.OUT
LABEL = "vhn-91pc02"
SNAP = Path("D:/Games/Paldea/temp/vh/snap-9746a72cee")
VY = P / "vy68-templates-all/vy68-templates-all.json"
COL_NAMES = ("xu-terrain-col-02", "xu-terrain-col-03", "xu-terrain-col-04", "xu-template-col-02")
COLLIDERS = tuple(P / name / (name + ".json") for name in COL_NAMES)
PC02 = P / "xg-pc02-safe-01/layer.json"
REVIEW = OUT / "xg-pc02-review.json"


def read(path):
    return json.loads(path.read_bytes())


def report(control):
    seed.preflight(dict(control, xg_cabo_ingredient={"layer": seed.prior.cabo.LAYER.name},
                        candidate_layers=["xg-fly-03"]))
    row, = (r for r in read(P / "xg-travel-all-04/travel.json")["rows"] if r["id"] == "PC_02")
    assert row["name"] == "Los Platos (East)" and row["tile"] == "04_02"
    blockers = []
    if not VY.is_file():
        blockers.append("vy68 building manifest missing")
    assert all(p.is_file() for p in COLLIDERS)
    assert any("0402" in s for p in COLLIDERS[1:] for s in read(p)["files"])
    stage = read(P / "xc2-centers-01/manifest.json")
    assert stage["kind"] == "xc2-centers-01"
    if not list((P.parents[0]/"shared-build/store/cand").glob("xc2-centers-01@*")):
        blockers.append("CH composite is registered but not ingested")
    if row["visibility"] == "hide":
        blockers.append("PC_02 is withheld in xg-travel-all-04")
    if not PC02.is_file():
        blockers.append("XU landing approval and corrected PC_02 jump overlay missing")
    if not REVIEW.is_file():
        blockers.append("PC_02 unlock and reviewed Fly/counter inputs missing")
    return blockers


def generate():
    plan = read(SNAP / "vhn-91w.json")
    plan.update(label=LABEL, boot_check=True, input="900:A:10,1850:PLUS:10,2080:Y:10",
                capture_frames=[2330, 5300, 6200, 7100], stop_frame=7370,
                candidate_layers=["xc2-centers-01", "xg-fly-03"])
    plan["function_profile_var"] = [5300, 6700]
    templ = read(Path("D:/Games/Paldea/temp/vh/vhn-91w-spec.json"))
    env = dict(templ["env"])
    cosmetic = ";".join(e for e in env["VH_EXTRA"].split(";") if "/xn-glint-01/" not in e)
    env["VH_EXTRA"] = cosmetic + ";" + ";".join(p.as_posix() for p in (VY, *COLLIDERS, PC02))
    path = SNAP / (LABEL+".json")
    job = dict(templ, label=LABEL, env=env,
               purpose="Blocked until PC_02 support proof: f02330 Los Platos East selected, f05300 grounded exterior, f06200 Center facade, f07100 nurse/clerk counter interaction.")
    job["command"] = [sys.executable, "-B", Path(__file__).resolve().as_posix(), path.as_posix()]
    for p, body in ((path,plan),(OUT/(LABEL+"-spec.json"),job)):
        with p.open("x",encoding="utf-8") as stream:
            stream.write(json.dumps(body,indent=2)+"\n")
    print("; ".join(report(plan)))


def run(path):
    plan = read(path)
    blockers = report(plan)
    if blockers:
        raise ValueError("; ".join(blockers))
    inputs = read(REVIEW)
    assert inputs["row"] == "PC_02" and inputs["capture_frames"] == plan["capture_frames"]
    plan["input"] = inputs["input"]
    final = OUT / (LABEL+"-reviewed.json")
    with final.open("x",encoding="utf-8") as stream:
        stream.write(json.dumps(plan,indent=2)+"\n")
    # Native preflight still runs inside the exact frozen base, before slot launch.
    return subprocess.run([sys.executable, "-B", str(SNAP/"run2.py"), str(final)],
                          cwd=Path(__file__).resolve().parent, env=os.environ, check=False).returncode


if __name__ == "__main__":
    if len(sys.argv) == 1:
        generate()
    else:
        raise SystemExit(run(Path(sys.argv[1])))

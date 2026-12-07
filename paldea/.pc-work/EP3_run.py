"""Lead-only EP3 visual capture using the merged host and W22 private route."""
import sys
from pathlib import Path
import MH_module_run as run
import W22_run as route
import W9T_run6 as trace

def main(path):
    route.PLANS = {"ep3-terapagos-a01": "EP3_terapagos-a01.json"}
    route.HOST_JOB = run.HOST_JOB = "mh-13"
    route.HOST_DIR = run.HOST_DIR = "za-mh-13"
    label, plan, env = trace.visual_env(route, path)
    if not run.host_pin():
        raise SystemExit("Missing pinned mh-13 host")
    env["LARECOMP_EP_TERA_VISUAL"] = "1"
    env.update(route.sidecar(label, route.battle_save(route.ingredient(plan["w22_ingredient"])[0])))
    runner = run.runner(env)
    runner["LAYERS"]["w22_ingredient"] = "W22_run"
    status = runner["main"](path)
    if status:
        return status
    log = (run.QA / label / "game.log").read_text(encoding="utf-8", errors="replace")
    if "[ep-tera] playback=1" not in log:
        raise SystemExit("Missing EP3 playback evidence")
    return 0

if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1])))

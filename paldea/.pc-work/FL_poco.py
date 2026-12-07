"""FL Poco traversal. Stop forward input on the observed initial ledge."""
import re
import W4T2_cliffs as cliffs
import W4T2_run as runner

LABEL = "er-poco-cliffs-a03"
original_plan = cliffs.plan


def plan(albedo, variant, label):
    result = original_plan(albedo, variant, label)
    result["input"] = cliffs.INPUT.split("9800:")[0] + "9800:STICK_UP:120"
    result["capture_frames"] = list(range(9800, 14601, 400))
    return result


cliffs.plan = plan
runner.LABEL = re.compile(re.escape(LABEL))

if __name__ == "__main__":
    raise SystemExit(runner.main())

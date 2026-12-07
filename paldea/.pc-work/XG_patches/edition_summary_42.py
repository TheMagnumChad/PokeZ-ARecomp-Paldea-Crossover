"""Render an owned-copy plan before calling the installer runner."""
from pathlib import Path

from edition_preflight_41 import REQUIRED_EDITION


def summary(steps, order, inp, active, *, mode, only=None):
    """Use W21's active predicate and the same ordered step mapping as install."""
    if mode not in ("allow", "strict"):
        raise ValueError("Choose allow or strict.")
    identity = inp.sv_identity
    edition = identity.get("edition") if isinstance(identity, dict) else None
    if edition not in ("scarlet", "violet") or edition != inp.edition:
        return "Install cannot start. The installer did not detect a consistent owned edition.", 2
    groups = {"Scheduled": [], "Skipped": [], "Would refuse the owned-copy check": []}
    blocked = False
    for sid in order:
        step = steps[sid]
        title = f"{step.get('title', sid)} [{sid}]"
        if only is not None and sid not in only:
            continue
        reason = active(step, inp)
        wrong_edition = bool(step.get("editions") and edition not in step["editions"])
        if reason or wrong_edition:
            if wrong_edition:
                reason = f"unavailable for {edition.title()}"
            groups["Skipped"].append(f"{title} — {reason}. This feature will be omitted.")
            blocked |= wrong_edition
            continue
        scripts = {Path(name).name for name in step.get("sources", ())}
        for kind in ("build", "check"):
            commands = step.get(kind) or []
            for command in (commands if commands and isinstance(commands[0], list) else [commands]):
                if command:
                    scripts.add(Path(command[0]).name)
        reasons = []
        for script in sorted(scripts & REQUIRED_EDITION.keys()):
            expected = REQUIRED_EDITION[script]
            if expected is None:
                reasons.append(f"{script} uses a retained reference")
            elif expected != edition:
                reasons.append(f"{script} requires {expected.title()} inputs")
        if reasons:
            groups["Would refuse the owned-copy check"].append(f"{title} — {', '.join(reasons)}.")
            blocked = True
        else:
            groups["Scheduled"].append(title)
    lines = [f"Install plan for your {edition.title()} copy."]
    for heading, entries in groups.items():
        lines.append(heading)
        lines.extend(f"  - {entry}" for entry in entries or ["None"])
    if blocked:
        lines.append("Strict mode blocks this plan." if mode == "strict" else
                     "Warning: this plan has edition gaps. Review the omitted and blocked features.")
    return "\n".join(lines), int(mode == "strict" and blocked)


def _self_check():
    from types import SimpleNamespace

    steps = {
        "shared": {"title": "Shared"},
        "bags": {"title": "School bags", "editions": ["violet"]},
        "reference": {"build": ["Q_raid_sites.py", "build"]},
    }
    for edition in ("violet", "scarlet"):
        inp = SimpleNamespace(edition=edition, sv_identity={"edition": edition})
        for mode, status in (("allow", 0), ("strict", 1)):
            report, code = summary(steps, steps, inp, lambda step, inp: None, mode=mode)
            assert code == status and "Shared [shared]" in report and "retained reference" in report
            assert ("unavailable for Scarlet" in report) == (edition == "scarlet")
    inp.sv_identity = None
    assert summary(steps, steps, inp, None, mode="allow")[1] == 2


if __name__ == "__main__":
    _self_check()

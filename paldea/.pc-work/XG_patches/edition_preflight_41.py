"""Owned-copy preflight proposal. Call with W21 Inputs.sv_identity before dispatch."""
from pathlib import Path
import json


# Review order favors early play. None means the current script reads a QA fixture.
REQUIRED_EDITION = {
    "R_pokedex_order.py": None,
    "W5SV_v4_build.py": None,
    "SO_school_bags.py": "violet",
    "UV_spawns.py": "violet",
    "UU_league.py": "violet",
    "UT_team_star.py": "violet",
    "SE_tm_rewards.py": "violet",
    "SL_encounters.py": "violet",
    "KB_raid_stage2.py": None,
    "Q_raid_sites.py": None,
}


def preflight(script, sv_identity, *, inputs, receipts=()):
    """Accept only resolved owned inputs; receipts must carry the W21 identity."""
    script = Path(script).name
    required = REQUIRED_EDITION[script]
    edition = sv_identity.get("edition") if isinstance(sv_identity, dict) else None
    if edition not in ("scarlet", "violet"):
        raise ValueError(f"{script}: installer did not supply a detected owned SV identity.")
    if required is None:
        raise ValueError(f"{script}: detected {edition.title()}. This script reads a retained "
                         "Violet reference. An owned-copy input route is required.")
    if edition != required:
        raise ValueError(f"{script}: detected {edition.title()}. This stage currently requires "
                         f"{required.title()} inputs.")
    inputs = tuple(inputs)
    if not inputs:
        raise ValueError(f"{script}: no resolved {edition.title()} inputs were supplied.")
    for path in map(Path, inputs):
        if not path.is_file():
            raise ValueError(f"{script}: required {edition.title()} input is missing: {path}")
    for path in map(Path, receipts):
        try:
            receipt = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as error:
            raise ValueError(f"{script}: cannot read {edition.title()} receipt {path}: {error}") from error
        if not isinstance(receipt, dict) or receipt.get("sv_identity") != sv_identity:
            raise ValueError(f"{script}: receipt {path} belongs to a different or unknown SV copy.")


def _self_check():
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as directory:
        input_path = Path(directory) / "input"
        input_path.touch()
        receipt = Path(directory) / "receipt.json"
        identity = {"edition": "violet", "test": 1}
        receipt.write_text(json.dumps({"sv_identity": identity}), encoding="utf-8")
        preflight("UV_spawns.py", identity, inputs=[input_path], receipts=[receipt])
        cases = (
            ("UV_spawns.py", None, [input_path], "did not supply"),
            ("UV_spawns.py", {"edition": "scarlet"}, [input_path], "requires Violet"),
            ("Q_raid_sites.py", identity, [input_path], "retained Violet reference"),
            ("UV_spawns.py", identity, [input_path / "missing"], "input is missing"),
            ("UV_spawns.py", {"edition": "violet"}, [input_path], "different or unknown"),
        )
        for script, detected, inputs, expected in cases:
            try:
                preflight(script, detected, inputs=inputs, receipts=[receipt])
            except ValueError as error:
                assert expected in str(error), str(error)
            else:
                raise AssertionError(f"Expected {expected} for {script}")


if __name__ == "__main__":
    _self_check()

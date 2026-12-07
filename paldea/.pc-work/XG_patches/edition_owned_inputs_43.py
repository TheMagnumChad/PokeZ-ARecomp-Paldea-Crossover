"""Resolve receipt-bound extracted inputs in the selected SV workspace."""
import json
from pathlib import Path


def owned_inputs(source, base, receipt_name, **roles):
    root = source.workspace(base).resolve()
    receipt_path = root / receipt_name
    try:
        receipt = json.loads(receipt_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"{source.edition.title()}: cannot read input receipt {receipt_path}: {error}") from error
    identity = source.identity()
    if not identity or not isinstance(receipt, dict) or receipt.get("sv_identity") != identity:
        raise ValueError(f"{source.edition.title()}: input receipt belongs to a different or unknown copy: {receipt_path}")
    declared = receipt.get('inputs')
    if not isinstance(declared, dict):
        raise ValueError(f'{receipt_path}: expected an input path for each required role')
    inputs = {}
    for role, directory in roles.items():
        relative = declared.get(role)
        if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
            raise ValueError(f"{receipt_path}: missing or invalid input path for {role}")
        path = (root / relative).resolve()
        if path == root or not path.is_relative_to(root):
            raise ValueError(f"{receipt_path}: {role} falls outside the selected copy's workspace")
        exists = path.is_dir() if directory else path.is_file()
        if not exists:
            raise ValueError(f"{receipt_path}: missing required {role}: {path}")
        inputs[role] = path
    return inputs


def _self_check():
    from tempfile import TemporaryDirectory
    from types import SimpleNamespace

    with TemporaryDirectory() as folder:
        for edition in ("violet", "scarlet"):
            root = Path(folder) / edition
            root.mkdir()
            (root / "decoded").mkdir()
            identity = {"edition": edition}
            source = SimpleNamespace(edition=edition, identity=lambda: identity, workspace=lambda _: root)
            receipt = root / "inputs.json"
            for relative, expected in (("decoded", None), ("../escape", "outside"), ("absent", "missing required")):
                receipt.write_text(json.dumps({"sv_identity": identity, "inputs": {"decoded": relative}}))
                try:
                    actual = owned_inputs(source, root, "inputs.json", decoded=True)
                except ValueError as error:
                    assert expected and expected in str(error), str(error)
                else:
                    assert expected is None and actual["decoded"] == root / "decoded"
            receipt.write_text(json.dumps({'sv_identity': {'edition': 'other'}}))
            try:
                owned_inputs(source, root, 'inputs.json', decoded=True)
            except ValueError as error:
                assert 'different or unknown copy' in str(error)
            else:
                raise AssertionError('Accepted a receipt for a different copy')


if __name__ == "__main__":
    _self_check()


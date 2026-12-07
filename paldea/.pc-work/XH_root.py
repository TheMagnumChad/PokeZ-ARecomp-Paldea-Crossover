"""Build and verify the install root patch without importing the generators."""
import argparse
import ast
import difflib
import io
import json
import os
from graphlib import TopologicalSorter
from pathlib import Path
import re
import tempfile
import tokenize

HERE = Path(__file__).resolve().parent
PATCH = HERE / "XH_root.patch"
LEGACY = re.compile(
    r"D:(?:/|\\+)+Games(?:/|\\+)+Paldea(?:/|\\+)+pc-agent-20261114"
    r"(?P<private>(?:/|\\+)+private(?=$|[/\\'\"\s]))?", re.I
)
SCRIPT = re.compile(r"\b[A-Za-z0-9_-]+\.py\b")


def sources():
    graph = json.loads((HERE / "W21_steps.json").read_text(encoding="utf-8-sig"))
    pending = set(SCRIPT.findall(json.dumps(graph))) | {"W21_install.py"}
    seen = set()
    while pending:
        name = min(pending)
        pending.remove(name)
        path = HERE / name
        # Host-build sources and VX promotion are separate from generators.
        if name in seen or name.startswith(("MH_", "VX_")) or not path.is_file():
            continue
        seen.add(name)
        raw = path.read_bytes()
        code = raw.decode("utf-8")
        tree = ast.parse(code.lstrip("\ufeff"), filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                pending.update(alias.name.split(".")[0] + ".py" for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                pending.add(node.module.split(".")[0] + ".py")
        yield path, code, tree


def rewrite(path, code, tree):
    bom = "\ufeff" if code.startswith("\ufeff") else ""
    code = code.removeprefix(bom) if bom else code
    docs = {node.body[0].lineno for node in ast.walk(tree)
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and ast.get_docstring(node, clean=False) is not None}
    was_crlf = chr(13) + chr(10) in code
    lines = code.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    edits = []
    exceptions = {
        "W21_install.py": "PRIVATE = Path(",  # Legacy fixture default and lead-slot boundary.
        "za_academy_white_landing_hdr.py": "DECODER_STRING_PREFIX = b",  # Embedded binary signature.
    }
    keep = exceptions.get(path.name)
    for token in tokenize.generate_tokens(io.StringIO(code).readline):
        value = token.string
        if not LEGACY.search(value) or (keep and lines[token.start[0] - 1].startswith(keep)):
            continue
        kind = tokenize.tok_name[token.type]
        if kind == "COMMENT" or (kind == "STRING" and token.start[0] in docs):
            value = LEGACY.sub(lambda m: "<private-root>" if m["private"] else "<private-root-parent>", value)
        elif kind == "STRING":
            prefix = re.match(r"[a-zA-Z]*", value)[0]
            if "b" in prefix.lower():
                raise ValueError(f"{path.name}:{token.start[0]}: bytes path needs review")
            quote = value[len(prefix)]
            key = '"W21_PRIVATE_ROOT"' if quote == "'" else "'W21_PRIVATE_ROOT'"
            lookup = f"__import__({key.replace('W21_PRIVATE_ROOT', 'os')}).environ[{key}]"
            def expr(match):
                root = lookup
                if not match["private"]:
                    root = f"__import__({key.replace('W21_PRIVATE_ROOT', 'pathlib')}).Path({root}).parent"
                return "{" + root + "}"
            if "f" not in prefix.lower():
                value = "f" + value.replace("{", "{{").replace("}", "}}")
            value = LEGACY.sub(expr, value)
        else:
            raise ValueError(f"{path.name}:{token.start[0]}: {kind} path needs review")
        start, end = (offsets[row - 1] + col for row, col in (token.start, token.end))
        edits.append((start, end, value))
    for start, end, value in reversed(edits):
        code = code[:start] + value + code[end:]
    if path.name == "W21_install.py":
        anchor = "    env = dict(os.environ, **(step_vars or {}))"
        addition = "    env['W21_PRIVATE_ROOT'] = str(inp.private.resolve())"
        if addition not in code:
            code = code.replace(anchor, anchor + "\n" + addition, 1)
        code = code.replace("args.private_root or PRIVATE",
                            "args.private_root or os.environ.get('W21_PRIVATE_ROOT') or PRIVATE")
        code = code.replace("W21_PRIVATE_ROOT=str(inp.private),", "W21_PRIVATE_ROOT=str(inp.private.resolve()),")
    code = code.replace(chr(13) + chr(10), chr(10)).replace(chr(10), chr(13) + chr(10)) if was_crlf else code
    ast.parse(code, filename=path.name)
    check_code = "\n".join(line for line in code.splitlines()
                           if not (keep and line.startswith(keep)))
    if LEGACY.search(check_code):
        raise ValueError(f"{path.name}: legacy root remains")
    return bom + code


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write-patch", action="store_true")
    mode.add_argument("--check", type=Path, metavar="EMPTY_PRIVATE_PARENT")
    mode.add_argument("--apply", action="store_true")
    args = cli.parse_args()
    changes = []
    scanned = 0
    for path, before, tree in sources():
        scanned += 1
        after = rewrite(path, before, tree)
        if before != after:
            changes.append((path, before, after))
    patch = "".join(line for path, before, after in changes for line in difflib.unified_diff(
        before.splitlines(keepends=True), after.splitlines(keepends=True),
        f"a/.pc-work/{path.name}", f"b/.pc-work/{path.name}"))
    if args.write_patch:
        PATCH.write_bytes(patch.encode("utf-8"))
    elif changes and PATCH.read_bytes() != patch.encode("utf-8"):
        cli.error("sources differ from the reviewed patch preimage")
    elif args.apply:
        for path, before, after in changes:
            if path.read_bytes() != before.encode("utf-8"):
                cli.error(f"{path.name} changed while validating patch")
        for path, _, after in changes:
            path.write_bytes(after.encode("utf-8"))
    else:
        graph = json.loads((HERE / "W21_steps.json").read_text(encoding="utf-8-sig"))["steps"]
        deps = {step["id"]: step["depends"] for step in graph}
        assert len(deps) == len(graph) and all(dep in deps for ds in deps.values() for dep in ds)
        assert len(tuple(TopologicalSorter(deps).static_order())) == len(graph)
        with tempfile.TemporaryDirectory(prefix="xh-", dir=args.check) as folder:
            target = Path(folder)
            for path, _, after in changes:
                (target / path.name).write_bytes(after.encode("utf-8"))
            # Evaluate only the introduced root expression, never a generator.
            demo = "p = 'D:/Games/Paldea/" + "pc-agent-20261114/private/stage'"
            relocated = rewrite(target / "sample.py", demo, ast.parse(demo))
            os.environ["W21_PRIVATE_ROOT"] = str(target / "new private")
            result = {}
            exec(relocated, result)
            assert Path(result["p"]) == target / "new private" / "stage"
    print(f"{scanned} sources scanned, {len(changes)} patched; no legacy generator paths remain outside the documented exceptions")


if __name__ == "__main__":
    main()

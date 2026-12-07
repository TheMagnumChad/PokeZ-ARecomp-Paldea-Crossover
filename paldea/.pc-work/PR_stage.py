"""Stage localized W18 text on a fresh copy of PN's W17 overlay. Static only."""

import csv
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from BI_items import read_members
import PN_dex as pn
import PR_text as local
from W9_archive import IMAGES
from W17_msg import Msg, write_dat, write_tbl
from W19_items import BANKS as ITEM_BANKS, extend_bank, message_line
from W20_moves03 import restore_info

dex = pn.dex
STAGE = pn.STAGE.with_name("overlay-pr-02")
MOD = "w17-w18-text-pr-02"
ROMFS = Path("mods") / MOD / "romfs"
MANIFEST = "overlay-manifest.json"
STOCK_BANKS = (*ITEM_BANKS, "wazaname", "wazainfo", "tokusei", "tokuseiinfo")
DESIGN = {
    row["key"]: row
    for row in json.loads((Path(__file__).parent.parent / "W18-CUSTOM-POKEMON.json").read_bytes())["species"]
}
CUSTOM = [DESIGN[k] for k in ("rushing_currents", "gnawing_vines", "restless_sparks")]
FORMS = [DESIGN[k] for k in ("decorator_smeargle", "mosslax", "mega_flygon")]
MOVES = sorted({
    move
    for row in DESIGN.values()
    for move in [
        *row.get("tms", []),
        *(entry[0] for entry in row.get("learnset", row.get("learnset_replace", []))),
        *([row["alpha_move"]] if "alpha_move" in row else []),
    ]
})
ABILITIES = sorted({slot for row in DESIGN.values() for slot in row.get("abilities", [])})


def pair(lang, bank, root="ik_message"):
    stem = f"{root}/dat/{lang}/common/{bank}"
    return stem + ".dat", stem + ".tbl"


def check_line(bank, key, allow_empty=False):
    line = bank.get(key)
    if line is None or dex.placeholder(line[0]) or (not allow_empty and not bank.text(key)):
        raise ValueError(f"Missing real text for {key}")
    return line


def stage_at(folder):
    parent, _ = pn.verify()
    files = {row["logical_path"]: (pn.STAGE / row["relative_file"]).read_bytes() for row in parent["files"]}
    stock = read_members(Path(IMAGES["za"]), [path for lang in dex.ZA_LANGS
                         for bank in STOCK_BANKS for path in pair(lang, bank)])
    sv_langs = sorted({dex.SV_LANG[lang] for lang in dex.ZA_LANGS})
    sv = read_members(Path(IMAGES["violet"]), [
        path for lang in sv_langs for path in pair(lang, "wazainfo", "message")
    ])
    ledger = []

    for lang in dex.ZA_LANGS:
        banks = {kind: Msg(*(stock[path] for path in pair(lang, kind))) for kind in STOCK_BANKS}
        for kind in ("zukan_comment_A", "zkn_type", "zkn_form"):
            banks[kind] = Msg(*(files[path] for path in pair(lang, kind)))
        name_dat, name_tbl = pair(lang, "monsname")
        banks["monsname"] = Msg((pn.W12 / name_dat).read_bytes(), (dex.ZA_FILES / name_tbl).read_bytes())
        names = banks["monsname"]

        def record(kind, key, source, *, empty=False):
            line = check_line(banks[kind], key, empty)
            ledger.append((kind, key, lang, source, line))

        def put(kind, key, value):
            bank = banks[kind]
            i = bank.index[key]
            bank.lines[i] = message_line(value, bank.lines[i][1])
            record(kind, key, "translation")

        def donor_name(slot):
            key = f"MONSNAME_{slot:03d}"
            return names.text(key)

        def substitute(template, donor, name):
            if template.count(donor) != 1:
                raise ValueError(f"{lang}: expected one species name in {template!r}")
            return template.replace(donor, name)

        category = check_line(banks["zkn_type"], "ZKN_TYPE_984")
        form_template = banks["zkn_form"].text("ZKN_FORM_003_001")
        en = lang == "English"
        for i, row in enumerate(CUSTOM):
            slot = row["slot"]
            put("monsname", f"MONSNAME_{slot:03d}", row["name"] if en else local.NAMES[lang][i])
            type_key = f"ZKN_TYPE_{slot:03d}"
            bank = banks["zkn_type"]
            bank.lines[bank.index[type_key]] = category
            record("zkn_type", type_key, "game")
            record("zkn_form", f"ZKN_FORM_{slot:03d}_000", "game", empty=True)
            put("zukan_comment_A", f"ZKN_COMMENT_A_{slot:03d}_000",
                row["dex"] if en else local.DEX[lang][i])

        for i, row in enumerate([*FORMS, {"species": 225}]):
            slot = row["species"]
            record("monsname", f"MONSNAME_{slot:03d}", "game")
            record("zkn_type", f"ZKN_TYPE_{slot:03d}", "game")
            if i < 2:
                form = row["form_name"] if en else local.RARE_FORMS[lang][i].format(name=donor_name(slot))
            else:
                form = substitute(form_template, donor_name(3), donor_name(slot))
            put("zkn_form", f"ZKN_FORM_{slot:03d}_001", form)
            description = (pn.DELIBIRD_TEXT[lang][1] if slot == 225
                           else row["dex"] if en else local.DEX[lang][i + 3])
            put("zukan_comment_A", f"ZKN_COMMENT_A_{slot:03d}_001", description)

        for kind, prefix, ids in (("tokusei", "TOKUSEI", ABILITIES),
                                  ("tokuseiinfo", "TOKUSEIINFO", ABILITIES),
                                  ("wazaname", "WAZANAME", MOVES)):
            for slot in ids:
                record(kind, f"{prefix}_{slot:03d}", "game")

        info_paths = pair(lang, "wazainfo")
        sv_info = Msg(*(sv[path] for path in pair(dex.SV_LANG[lang], "wazainfo", "message")))
        dat, tbl, _ = restore_info(*(stock[path] for path in info_paths), sv_info, MOVES)
        banks["wazainfo"] = Msg(dat, tbl)
        for move in MOVES:
            record("wazainfo", f"WAZAINFO_{move:03d}", "game")

        item_template = banks["iteminfo"].text("ITEMINFO_659")
        stone_template = banks["itemname"].text("ITEMNAME_659")
        for kind in ITEM_BANKS:
            prefix = "ITEMINFO" if kind == "iteminfo" else "ITEMNAME"
            base = pair(lang, kind)
            bank = banks[kind]
            model_key = f"{prefix}_659"
            entries = {}
            for item, slot, name in zip((2685, 2686), (225, 330), local.STONES[lang]):
                if kind == "iteminfo":
                    value = substitute(item_template, donor_name(3), donor_name(slot))
                elif lang == "Italian" and "plural" in kind:
                    value = name.removesuffix("e") + "i"
                else:
                    value = substitute(bank.text(model_key), stone_template, name)
                entries[item] = (value, bank.get(model_key)[1])
            banks[kind] = Msg(*extend_bank(*(stock[path] for path in base), kind, entries, 2686))
            for item in entries:
                record(kind, f"{prefix}_{item:03d}", "translation")

        for kind, bank in banks.items():
            paths = pair(lang, kind)
            files[paths[0]] = write_dat(bank.lines)
            files[paths[1]] = write_tbl(bank.labels_with_max())

    def write(inputs):
        rows = []
        for logical, raw in sorted(inputs.items()):
            path = ROMFS / logical
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_bytes(raw)
            rows.append(dict(logical_path=logical, relative_file=path.as_posix(),
                             size=len(raw), sha256=pn.digest(raw)))
        return rows

    (folder / pn.PLAN.name).write_bytes(pn.PLAN.read_bytes())
    portraits = {row["logical_path"]: (pn.STAGE / row["relative_file"]).read_bytes() for row in parent["portraits"]}
    manifest = dict(parent, mod=MOD, files=write(files), portraits=write(portraits),
                    parent_sha256=pn.digest((pn.STAGE / MANIFEST).read_bytes()))
    (folder / MANIFEST).write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    verify(folder)
    seen = {}
    for kind, key, lang, _, expected in ledger:
        if (kind, lang) not in seen:
            seen[kind, lang] = Msg(*((folder / ROMFS / path).read_bytes() for path in pair(lang, kind)))
        if seen[kind, lang].get(key) != expected:
            raise ValueError(f"Readback mismatch: {kind}/{lang}/{key}")
    return ledger


def selected_overlay(folder=STAGE):
    return patch.multiple(pn.native, OVERLAY=folder, PLAN=folder / pn.PLAN.name, MOD=MOD)


def verify(folder=STAGE):
    with selected_overlay(folder), patch.object(dex, "MOD_ROOT", folder / ROMFS):
        manifest, plan = pn.native.verify()
    for row in manifest["portraits"]:
        body = (folder / row["relative_file"]).read_bytes()
        if len(body) != row["size"] or pn.digest(body) != row["sha256"]:
            raise ValueError(f"Changed portrait: {row['logical_path']}")
    return manifest, plan


def main():
    if STAGE.exists():
        raise FileExistsError(STAGE)
    with tempfile.TemporaryDirectory(dir=STAGE.parent, prefix="pr-stage-") as temp:
        stage = Path(temp) / STAGE.name
        stage.mkdir()
        ledger = stage_at(stage)
        keys = {(kind, key) for kind, key, *_ in ledger}
        covered = {(kind, key, lang) for kind, key, lang, *_ in ledger}
        if len(ledger) != len(covered) or covered != {
            (kind, key, lang) for kind, key in keys for lang in dex.ZA_LANGS
        }:
            raise ValueError("Incomplete or duplicate ledger coverage")
        stage.rename(STAGE)
    with (pn.TEMP / "pr-text.tsv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, delimiter="\t")
        writer.writerow(("key", "lang", "source"))
        writer.writerows(
            (f"{kind}/{key}" if kind.startswith("itemname_") else key, lang, source)
            for kind, key, lang, source, _ in ledger
        )
    print(f"{STAGE}: verified {len(keys)} keys in {len(dex.ZA_LANGS)} language banks ({len(ledger)} rows)")


if __name__ == "__main__":
    main()

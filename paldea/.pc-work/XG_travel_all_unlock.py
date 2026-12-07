"""Create the unlock fixture and preflight the combined XG capture."""
from hashlib import sha256
import json
from pathlib import Path
from struct import Struct
import sys
from unittest.mock import patch

import VQ_transplant as vq
import W12P_pack as hashes
import XG_travel_all_qa as qa

SEED = "xg-bis-b-fly-01"
KEY = 0xed6f46e7
ROW = Struct("<QB7s")
NAMES = ("FSYS_YMAP_POKECEN_03", "FSYS_YMAP_POKECEN_23")


def derive():
    source = vq.SUP / "vq-bis-b-01"
    original = (source / "save/save_0/main").read_bytes()
    original_receipt = json.loads((source / "receipt.json").read_bytes())
    sign = vq.signer()
    assert sha256(original).hexdigest() == original_receipt["main_sha256"]
    assert sign(original[:-32]) == original[-32:]
    headers = vq.blocks(original)
    header, payload = headers[KEY]
    assert len(payload) == header.width == 2048 * ROW.size
    records = list(ROW.iter_unpack(payload))
    targets = [hashes.fnv(name) for name in NAMES]
    empty = (hashes.fnv(""), 0, bytes(7))
    updated = bytearray(payload)
    for key in targets:
        hits = [i for i, row in enumerate(records) if row[0] == key]
        assert len(hits) <= 1
        i = hits[0] if hits else records.index(empty)
        entry = (key, 1, records[i][2])
        ROW.pack_into(updated, i * ROW.size, *entry)
        records[i] = entry
    body = bytearray(original[:-32])
    at = header.offset
    body[at:at + len(payload)] = bytes(c ^ old ^ new for c, old, new in
                                       zip(body[at:at + len(payload)], payload, updated, strict=True))
    raw = bytes(body) + sign(body)
    readback = vq.blocks(raw)
    assert all(readback[k][1] == (bytes(updated) if k == KEY else old[1]) for k, old in headers.items())
    assert all(sum(row[0] == key and row[1] == 1 for row in ROW.iter_unpack(readback[KEY][1])) == 1
               for key in targets)
    dest = vq.SUP / SEED
    (dest / "save/save_0").mkdir(parents=True)
    for part in ("main", "backup"):
        (dest / "save/save_0" / part).write_bytes(raw)
    receipt = {"kind": "user_supplied_za_save", "source_archive_unchanged": True,
               "size": len(raw), "main_sha256": sha256(raw).hexdigest(),
               "fixture": "vq-bis-b-01 with two registered W7 Fly enable flags set"}
    (dest / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


def prepare():
    path = qa.check.OUT / (qa.LABEL + ".json")
    spec = qa.check.OUT / (qa.LABEL + "-spec.json")
    with patch.object(qa.check, "SEED", SEED):
        plan = qa.plan_for()
        qa.preflight(plan)
    job = json.loads(spec.read_bytes())
    job["command"][-2] = Path(__file__).resolve().as_posix()
    for file, data in ((path, plan), (spec, job)):
        file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("Derived seed passed the original runner digest and copy assertions; overlay passed")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        derive()
        prepare()
    else:
        with patch.object(qa.check, "SEED", SEED):
            raise SystemExit(qa.replay(Path(sys.argv[1])))

"""Stage verified SV icon texture blocks into the private map-atlas output."""
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from

from HT_hud_assets import Bntx, sarc_read
from XG_map_icon_art import ARC, BNTX, SLOTS
from TC_map_atlas import fast_hash
from violet_poco_heightmap import swizzle_tools
import sv_source

FORMATS = {0x1C01: ("bc3", 16), 0x1E01: ("bc5", 16), 0x2001: ("bc7", 16)}
ROLES = {"flying_taxi": 0, "pokemon_center": 1, "town": 2, "team_star_base": 3}


def build(sv, out):
    out = Path(out).resolve()
    if out.drive.upper() != "D:":
        raise ValueError("SV icon textures must be staged on private D:")
    source = sv_source.compass(sv, allow_partial=True)
    owner, data, error = sv_source.read_layered([ARC], layer=source, image=sv.romfs, limit=64 << 20)[ARC]
    if not data or error:
        raise ValueError(f"SV icon archive unavailable: {error}")
    body = sarc_read(data)[0][BNTX]
    pack = Bntx(body)
    names = {pack.name_of(t): t for t in pack.textures()}
    deswizzle = swizzle_tools()["deswizzle"]
    icons = {}
    for kind, role in ROLES.items():
        name = SLOTS[kind][1]
        t = names[name]
        fmt = pack.u32(t+0x1c)
        mode = unpack_from("<H", body, t+0x12)[0]
        mip_count = unpack_from("<H", body, t+0x16)[0]
        width, height = unpack_from("<II", body, t+0x24)
        block_height = pack.u32(t+0x34) & 7
        available = pack.u32(t+0x50)
        offset = pack.u64(pack.u64(t+0x70))
        components = list(body[t+0x58:t+0x5c])
        suffix, block_bytes = FORMATS[fmt]
        assert mode in (0, 1) and mip_count == 1 and offset + available <= len(body)
        assert components == ([2, 2, 2, 3] if suffix == "bc5" else [2, 3, 4, 5])
        assert 0 < width <= 128 and 0 < height <= 128
        size = ((width+3)//4)*((height+3)//4)*block_bytes
        raw = bytes(deswizzle(width, height, 4, 4, False, block_bytes, mode, block_height,
                             body[offset:offset+available])[:size])
        assert len(raw) == size
        rel = f"host/map/icons/{kind}.{suffix}"
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("xb") as f:
            f.write(raw)
        icons[kind] = {"role": role, "name": name, "file": rel, "bytes": size, "format": suffix,
                       "width": width, "height": height, "components": components,
                       "sha256": sha256(raw).hexdigest(), "fast_hash": fast_hash(raw)}
    index = {"kind": "xg_sv_map_icon_blocks_v1", "owner": owner, "arc_sha256": sha256(data).hexdigest(),
             "bntx_sha256": sha256(body).hexdigest(), "icons": icons}
    p = out / "host/map/icons/manifest.json"
    p.write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return {"file": p.relative_to(out).as_posix(), "sha256": sha256(p.read_bytes()).hexdigest()}


def check(out, record):
    out = Path(out)
    p = out / record["file"]
    content = p.read_bytes()
    assert sha256(content).hexdigest() == record["sha256"]
    manifest = json.loads(content)
    assert set(manifest["icons"]) == set(ROLES)
    for icon in manifest["icons"].values():
        raw = (out / icon["file"]).read_bytes()
        assert (len(raw), sha256(raw).hexdigest(), fast_hash(raw)) == (
            icon["bytes"], icon["sha256"], icon["fast_hash"])

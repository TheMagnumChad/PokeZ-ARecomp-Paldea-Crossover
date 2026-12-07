"""PS top layer: W24_sv_layer (over PS_layer) and then PS_layer.finish (the row-merge of the six tables DY and the W6T stack both
ship). run_unified_za_qa key `w24_sv_ingredient` -> this module (PS_run.py sets it). Value = W24_sv_layer's."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import PS_layer  # noqa: E402
import W24_sv_layer  # noqa: E402


def mount(value, data):
    res = W24_sv_layer.mount(value, data)
    return dict(res, ps_tables=PS_layer.finish(data))


def dry_check(value):
    return dict(W24_sv_layer.dry_check(value), ps_tables=sorted(PS_layer.OVERLAPS))

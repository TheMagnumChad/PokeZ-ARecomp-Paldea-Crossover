"""Build the W8 host with its input-to-main helpers kept out of the host exports."""

import sys
from unittest.mock import patch

import za_ride_mount as ride


BUILD = 'ride-mount-03'
OUT = ride.lobby.PRIVATE / f'za-{BUILD}'
INTERNAL = ('qa_w8_ride_request', 'qa_w8_ride_dash', 'qa_w8_ride_glide')


def build():
    relink = ride.lobby.relink

    def relink_private(out, originals, patched, receipt, *, private_symbols):
        return relink(out, originals, patched, receipt, private_symbols=(*private_symbols, *INTERNAL))

    with (patch.multiple(ride, BUILD=BUILD, OUT=OUT),
          patch.object(ride.lobby, 'relink', relink_private)):
        ride.build()


if __name__ == '__main__':
    if sys.argv[1:] == ['build']:
        build()
    else:
        ride.self_test()
        _, patched, _ = ride.sources()
        for name in INTERNAL:
            assert f'void {name}('.encode() in patched[ride.lobby.MAIN]
            assert f'extern void {name}('.encode() in patched[ride.INPUT]

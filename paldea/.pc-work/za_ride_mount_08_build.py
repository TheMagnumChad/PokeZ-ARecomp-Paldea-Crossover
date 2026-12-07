"""Build ride-mount-08: za_ride_mount.py as of the rebind, forced dismount, layout pass, velocity probe, runaway guard, climb caps, jump lift, QA teleport,
into a new private folder so ride-mount-07 stays as built. usage: za_ride_mount_08_build.py build"""
import sys
from unittest.mock import patch
import za_ride_mount as ride

BUILD = 'ride-mount-08b'  # lead: -08 failed to compile (Windows 'near' macro)
OUT = ride.lobby.PRIVATE / f'za-{BUILD}'

if __name__ == '__main__':
    with patch.multiple(ride, BUILD=BUILD, OUT=OUT):
        ride.build() if sys.argv[1:] == ['build'] else ride.self_test()

"""Build ride-mount-05: za_ride_mount.py as of the SV ride controls (R mount, LSTICK dash toggle, B jump, B-B glide),
into a new private folder so ride-mount-04 stays as built. usage: za_ride_mount_05_build.py build"""
import sys
from unittest.mock import patch
import za_ride_mount as ride

BUILD = 'ride-mount-05'
OUT = ride.lobby.PRIVATE / f'za-{BUILD}'

if __name__ == '__main__':
    with patch.multiple(ride, BUILD=BUILD, OUT=OUT):
        ride.build() if sys.argv[1:] == ['build'] else ride.self_test()

"""Build ride-mount-06: za_ride_mount.py as of the host-driven jump, glide and climb (motion mode),
into a new private folder so ride-mount-05 stays as built. usage: za_ride_mount_05_build.py build"""
import sys
from unittest.mock import patch
import za_ride_mount as ride

BUILD = 'ride-mount-06'
OUT = ride.lobby.PRIVATE / f'za-{BUILD}'

if __name__ == '__main__':
    with patch.multiple(ride, BUILD=BUILD, OUT=OUT):
        ride.build() if sys.argv[1:] == ['build'] else ride.self_test()

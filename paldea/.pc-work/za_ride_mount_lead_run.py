"""Run the W8 comparisons with fresh labels and a left turn off the Gare wall."""

import sys

import za_ride_mount_lead_build as build
import za_ride_mount_run as run


WALK = '900:A:10,3070:STICK_LEFT:80,3230:STICK_UP:240,3490:B:10'
RIDE = ('900:A:10,2950:STICK_LEFT:80,3060:STICK_UP:180,3250:PLUS:10,3490:STICK_UP:180,'
        '3680:LSTICK:180,3680:STICK_UP:180,3870:B:10,3900:A:300,3900:STICK_UP:300,'
        '4220:PLUS:10,4250:STICK_UP:180')


def main(variant):
    label, _, _, extra, layer, _ = run.VARIANTS[variant]
    if variant.startswith('w81'):
        control = (label[:-1] + '4', WALK, [2950, 3060, 3210, 3340, 3470, 3570], extra, layer, 3620)
    else:
        if variant == 'w84r2':
            extra = extra | {'LARECOMP_QA_RIDE_MODES': 'dash,swim,show,glide,rotoflag'}
        control = (label[:-1] + 'b', RIDE, list(range(2950, 4451, 100)), extra, layer, 4500)
    run.VARIANTS[variant] = control
    run.ride.BUILD, run.ride.OUT = build.BUILD, build.OUT
    run.main(variant)


if __name__ == '__main__':
    main(sys.argv[1])

"""Replay the two verified Driver branches with fresh private labels."""

import sys

import za_station_driver_train_talk as driver


LABELS = {'t11': 'cl-drv-no1', 't13': 'cl-drv-yes1'}


if __name__ == '__main__':
    variant = sys.argv[1]
    _, inputs, frames = driver.VARIANTS[variant]
    driver.VARIANTS[variant] = LABELS[variant], inputs, frames
    driver.main(variant)

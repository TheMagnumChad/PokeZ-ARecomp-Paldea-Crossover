"""Run the existing Violet W21 route with the League ingredient selected."""
import os
import sys

from W21_install import main


if __name__ == '__main__':
    os.environ['W21_SV_LEAGUE'] = '1'
    sys.exit(main())

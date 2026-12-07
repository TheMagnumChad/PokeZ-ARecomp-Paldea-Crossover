"""Replay the ER traversal using the corrected W4T2 fixture."""
import re

import W4T2_cliffs as cliffs

fixture_root = cliffs.OUT
import ER_poco as er

cliffs.OUT = fixture_root
er.runner.LABEL = re.compile('er-poco-cliffs-a02')

if __name__ == '__main__':
    raise SystemExit(er.runner.main())

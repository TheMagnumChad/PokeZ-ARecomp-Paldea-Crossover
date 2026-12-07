"""Replay FM Poco with fresh FT comparison labels."""
import re

import FM_poco as fm

if __name__ == "__main__":
    fm.cliffs.plan = fm.plan
    fm.runner.LABEL = re.compile(r"ft-er-(on|off)[a-z0-9]*")
    raise SystemExit(fm.runner.main())

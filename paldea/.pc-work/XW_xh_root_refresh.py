"""XW: XH_root.patch regenerated from today's sources into XW_xh_root_refresh.patch (XH's own generator, unchanged;
XH_root.patch is left as it is). Static: reads sources, writes only the new patch and a disposable check folder.
  XW_xh_root_refresh.py write   regenerate (XH_root.py --write-patch, redirected to the XW file)
  XW_xh_root_refresh.py check   XH_root.py --check D:/Games/Paldea/temp against the XW file (no generator imported)
To apply later (lead, quiet window): XH_root.py --apply after copying this file over XH_root.patch, or this script's
`apply` (same code path, the XW file as the reviewed preimage).
"""
import sys

import XH_root

XH_root.PATCH = XH_root.HERE / 'XW_xh_root_refresh.patch'

if __name__ == '__main__':
    mode = {'write': ['--write-patch'], 'check': ['--check', 'D:/Games/Paldea/temp'], 'apply': ['--apply']}[sys.argv[1]]
    sys.argv = ['XH_root.py', *mode]
    XH_root.main()

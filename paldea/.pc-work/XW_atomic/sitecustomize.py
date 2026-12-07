"""XW: every Path.write_bytes / Path.write_text in a generator child becomes write-to-temp + rename (opt-in: the
runner puts this folder on the child's PYTHONPATH, XW_ATOMIC=1). A reader (a mounting game, the composer, a hard link
into a sealed stage) then sees the old file or the whole new one, never half of one, and a hard-linked published file
is never written through. Bytes written are unchanged. Not covered: open(..., 'w') (the first-play generators use it
only for append logs and W6T's root patch, which refuses linked files) and shutil.copy* (callers unlink first)."""
import os
import pathlib

if os.environ.get('XW_ATOMIC') == '1':
    _wb, _wt = pathlib.Path.write_bytes, pathlib.Path.write_text

    def _swap(self, write, data, *a, **k):
        tmp = self.with_name(f'{self.name}.{os.getpid()}.xwtmp')
        n = write(tmp, data, *a, **k)
        try:
            os.replace(tmp, self)
        except PermissionError:        # (Windows: the target is open or being replaced; retry once, then keep the error)
            import time
            time.sleep(0.2)
            os.replace(tmp, self)
        return n

    pathlib.Path.write_bytes = lambda self, data: _swap(self, _wb, data)
    pathlib.Path.write_text = lambda self, data, *a, **k: _swap(self, _wt, data, *a, **k)

# The interpreter's own sitecustomize (Blender's Python has one) is shadowed by this file: run it too.
_here = os.path.normcase(os.path.dirname(os.path.abspath(__file__)))
for _p in __import__('sys').path:
    _f = os.path.join(_p or '.', 'sitecustomize.py')
    if os.path.normcase(os.path.abspath(_p or '.')) != _here and os.path.isfile(_f):
        exec(compile(open(_f, encoding='utf-8').read(), _f, 'exec'), {'__name__': 'sitecustomize', '__file__': _f})
        break

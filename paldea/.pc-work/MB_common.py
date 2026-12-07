"""MB shared helpers for the storage-retention scripts (no heavy work at import)."""
import os, re, sys, json, time
WS = 'C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work/'
PRIV = 'D:/Games/Paldea/pc-agent-20261114/private/'
QA = PRIV + 'unified-za-qa/'
TEMP = 'D:/Games/Paldea/temp/'
PROT_FILE = TEMP + 'qa-protected.txt'
ACTIVE = TEMP + 'native-test-active.json'      # written by lead_slot_runner.py while a native test runs
TOKEN = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*')

def native_active():
    """True if a native test (lead_slot_runner) is running. Heavy disk scripts must not execute then."""
    try: d = json.load(open(ACTIVE, encoding='utf-8'))
    except (OSError, ValueError): return False
    try:
        import subprocess
        out = subprocess.run(['tasklist', '/FI', 'PID eq %d' % d['pid'], '/NH'], capture_output=True, text=True).stdout
        return str(d['pid']) in out
    except Exception: return True

def require_idle(execute):
    if execute and native_active():
        raise SystemExit('REFUSED: a native test is active (%s). Retry after it ends.' % ACTIVE)

def norm(p): return p.replace(chr(92), '/')

def source_files():
    """.pc-work/*.py|*.json|*.md plus D:/temp held*/queue* lists: the reference corpus."""
    out = []
    for d, ok in ((WS, lambda n: n.endswith(('.py', '.json', '.md'))),
                  (TEMP, lambda n: n.endswith('.txt') and (n.startswith('held') or 'queue' in n.lower()))):
        try:
            for e in os.scandir(d):
                if e.is_file() and ok(e.name): out.append(e.path)
        except OSError: pass
    return out

def references(names):
    """{name: [file basenames naming it]} for a set of tokens; a file whose own name contains the token is ignored
    (a run's own spec/report). Reads each source file once."""
    want = set(names); hits = {}
    for sp in source_files():
        base = os.path.basename(sp)
        try: txt = open(sp, encoding='utf-8', errors='replace').read()
        except OSError: continue
        for t in set(TOKEN.findall(txt)) & want:
            if t in base: continue
            hits.setdefault(t, []).append(base)
    return hits

def protected_labels(labels):
    """QA labels never to prune: qa-protected.txt + anything referenced by code/queue/held."""
    prot = {}
    try:
        for ln in open(PROT_FILE, encoding='utf-8'):
            if ln.startswith('#') or not ln.strip(): continue
            prot.setdefault(ln.split(chr(9))[0].strip(), 'qa-protected.txt')
    except OSError: pass
    for t, fs in references(labels).items(): prot.setdefault(t, 'named in ' + fs[0])
    return prot

def rm_tree(path, execute, log):
    """Remove a tree without following links (links are unlinked). Returns logical bytes."""
    import stat
    n = 0
    try: st = os.lstat(path)
    except FileNotFoundError: return 0
    if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
        if execute:
            try: os.unlink(path)
            except OSError: os.rmdir(path)
        return 0
    if stat.S_ISDIR(st.st_mode):
        for e in list(os.scandir(path)): n += rm_tree(e.path, execute, log)
        if execute:
            try: os.rmdir(path)
            except OSError as ex: log('rmdir failed %s %s' % (path, ex))
        return n
    if execute:
        try: os.unlink(path)
        except PermissionError:
            os.chmod(path, stat.S_IWRITE); os.unlink(path)
    return st.st_size

def logger(name):
    f = TEMP + name
    def log(msg):
        line = time.strftime('%F %T ') + msg; print(line)
        with open(f, 'a', encoding='utf-8') as h: h.write(line + chr(10))
    return log

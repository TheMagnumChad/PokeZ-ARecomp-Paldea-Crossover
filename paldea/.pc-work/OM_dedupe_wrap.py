import os, sys, runpy
P = 'D:/Games/Paldea/pc-agent-20261114/private/'
roots = [d for d in sorted(os.listdir(P)) if d != 'unified-za-qa' and os.path.isdir(P + d)]
sys.argv = ['MB_dedupe.py', '--roots', ','.join(roots), '--min-mb', os.environ.get('OM_MIN','64'), '--out', os.environ.get('OM_OUT','D:/Games/Paldea/temp/om-dedupe-dry-full.txt')]
runpy.run_path('C:/Users/sjbel/OneDrive/Documents/ChatGPT/Pokemon Legends Paldea/.pc-work/MB_dedupe.py', run_name='__main__')

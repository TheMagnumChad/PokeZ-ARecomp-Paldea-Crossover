"""Use directional pocket navigation observed in the actual stock Bag UI; preserve the seed and originals."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_stock_candy_use_29.py').read_text().replace('party-candy-use-29','party-candy-use-30')
for tick in (3700,3900,4100,4300):
    old=str(tick)+' R 10';assert source.count(old)==1;source=source.replace(old,str(tick)+' RIGHT 10')
runner=P/'mailbox/run_stock_candy_use_30.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')

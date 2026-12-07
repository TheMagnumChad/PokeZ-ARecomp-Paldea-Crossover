"""Continue stock candy presentation, cancel normally, observe native eligibility, then use stock Save on a fresh copy."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_stock_candy_use_30.py').read_text().replace('party-candy-use-30','party-candy-cancel-33')
source=source.replace("LP_EXIT_AFTER_PRESENTS='3300'","LP_EXIT_AFTER_PRESENTS='8200'").replace("TOTK_SHOTS='2200-3100:300'","TOTK_SHOTS='3200-8000:600'")
old=r'5700 A 10\n';assert source.count(old)==1
extra=''.join(str(tick)+' B 10\\n' for tick in range(6700,13501,200))
source=source.replace(old,old+r'6500 A 10\n'+extra+r'14200 X 10\n14700 R 10\n15100 A 10\n')
old='(O/\'probe.lua\').write_text("return \'LP_BAG_NAVIGATION native_input_only\'\\n")';assert source.count(old)==1
source=source.replace(old,"(O/'probe.lua').write_bytes(Path(__file__).with_name('party_positive_eligibility_33.lua').read_bytes())")
source=source.replace('timeout=180','timeout=300').replace('len(shots)==4','len(shots)==9')
runner=P/'mailbox/run_stock_candy_cancel_33.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')

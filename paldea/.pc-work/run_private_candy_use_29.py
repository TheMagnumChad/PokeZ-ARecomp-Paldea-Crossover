"""Drive the stock candy-use UI on a fresh private copy; collect native renderer evidence for the next step."""
import runpy
from pathlib import Path
P=Path(r'D:\Games\Paldea\pc-agent-20261114')
source=(P/'mailbox/run_private_bag_navigation_28.py').read_text()
source=source.replace('party-bag-navigation-28','party-candy-use-29')
source=source.replace("LP_EXIT_AFTER_PRESENTS='2400'","LP_EXIT_AFTER_PRESENTS='3300'").replace("TOTK_SHOTS='1800-2200:400'","TOTK_SHOTS='2200-3100:300'")
old=r"1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n"
new=r"1200 A 20\n2600 X 10\n3000 RIGHT 10\n3300 A 10\n3700 R 10\n3900 R 10\n4100 R 10\n4300 R 10\n4500 A 10\n4800 A 10\n5100 A 10\n5400 DOWN 10\n5700 A 10\n"
assert source.count(old)==1;source=source.replace(old,new)
source=source.replace("'inventory_or_evolution_mutator_calls':0","'direct_inventory_or_evolution_mutator_calls':0,'ordinary_stock_item_use_inputs_supplied':True")
source=source.replace('party-bag-navigation-28.json','party-candy-use-29.json').replace('len(shots)==2','len(shots)==4')
runner=P/'mailbox/run_stock_candy_use_29.py';runner.write_text(source);runpy.run_path(str(runner),run_name='__main__')

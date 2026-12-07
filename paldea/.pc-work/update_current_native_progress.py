import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]
p=root/'PC-CURRENT.json'
s=json.loads(p.read_text())
s.update(
 cloud_source_commit_fetched='e27504c; fetched origin/agent/cloud-source, not merged. Cloud implementing concrete native scalar callback core/provider.',
 current_test='ACTIVE paldea-za-throw-observation-20261115-b, session43844. Hidden/muted private desktop, owned child Job/shared slot. Normal A gate admission then one ordinary throw from own native travel-save seed. No forced result.',
 current_owned_test='All prior leases released: map04, travel05/06/07, throw08, static hit audit01. Map PLUS, Y travel list and MINUS Zones filter visually verified. Normal travel to WildZone1 and native auto-save preserved in own private seed. Throw08 spent one ball outside gate; zero Judge hits, correctly reported.',
 next_native_proof='Review throw09 native renderer shots and actual Judge pre/accessor events. Source save copies and native binaries remain protected. Use normal wild target admission; no fabricated native objects or Violet pointers passed into Z-A. Continue full backport after any checkpoint.',
 cloud_cursor='0b0a1d96-d080-439a-a8c9-4471124cdfd3:156',
 peer_cursor='986057dc-0a9a-48ae-8d45-f38ec9cba67f:297',
 za_control_mapping='PLUS map; Y travel list; MINUS filter: All, Facilities, Pokemon Centers, Cafes, Zones. Down four then A selects Zones; first entry WildZone1, A then native Yes. Travel auto-saves own copy; gate requires A Enter. ZR hold aim / release throw. No global input.',
 native_za_hit_audit='Task035 static PASS: exact FDE26abce8..26abfa0/174 instructions,12 direct sites11 distinct,2 indirect,1PCref. Two callers35f4b8/73 and2af04f4/209. Initial3 smallest services cleanup/error only;503 total inspected. Read raw root locally: target handle resolution/atomic lifetime, multiple gates/dedup-like services and virtual dispatch. No inline authoritative HP effect proven, no hit invocation/game launch. Candidate effect service8c1a74 unresolved. Report za-hit-boundary-audit-01.json; raw lift local only.',
 latest_za_preservation='Normal native travel07 and throw08 passed; original252-file ZA save and selected binaries/settings unchanged. Private travel seed07 unchanged by later copied test. All SV original/prototype profiles remain protected.'
)
p.write_text(json.dumps(s,indent=2)+'\n')
print('updated current project checkpoint')

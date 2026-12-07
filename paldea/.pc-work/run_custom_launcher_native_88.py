"""Validate one real launcher route; only its existing local adapter acquires the authoritative game lease."""
import argparse,hashlib,json,os,shutil,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114');L=P/'playable/custom-launcher-01'
parser=argparse.ArgumentParser();parser.add_argument('game',choices=('sv','za'));parser.add_argument('--tag',required=True);args=parser.parse_args()
assert args.tag.replace('-','').isalnum()
assert json.loads((P/'reports/custom-launcher-preparation-87.json').read_text())['passed']
O=P/'private'/('custom-launcher-native-'+args.tag);assert not O.exists();O.mkdir();(O/'shots').mkdir()
def inventory(root):
    return {str(f.relative_to(root)):(f.stat().st_size,hashlib.sha256(f.read_bytes()).hexdigest())
        for f in root.rglob('*') if f.is_file()}
sv_original=Path(r'D:\Games\PokemonViolet\KarPur\build\profile')
za_original=Path(r'D:\Games\PokeZA\Lumiose Online Release\save')
sv_default=P/'playable/native-prototype-02/profile';za_default=P/'private/custom-launcher-za-data-01/save'
protected=[sv_original,za_original,sv_default,za_default]
before=[inventory(root) for root in protected]
seed=P/'private/profile-progress-original-01' if args.game=='sv' else za_default
shutil.copytree(seed,O/'profile')
if args.game=='sv':
    (O/'input.txt').write_text('1200 A 30\n2600 X 10\n3600 B 10\n')
    options={'profile':str(O/'profile'),'input':str(O/'input.txt'),'presents':2400,'shots':'1400-2100:700',
        'shots_dir':str(O/'shots'),'receipt':str(O/'adapter-receipt.json')}
else:
    options={'profile':str(O/'profile'),'input':'900:A:10,1500:A:10,2100:A:10','exit_frame':2500,
        'receipt':str(O/'adapter-receipt.json')}
option_path=O/'options.json';option_path.write_text(json.dumps(options,indent=2)+'\n')
config=json.loads((L/'launcher.local.json').read_text())
config[args.game]['play_adapter']['command']+=['--smoke',str(option_path)]
config_path=O/'launcher-test.json';config_path.write_text(json.dumps(config,indent=2)+'\n')
author=P/'mailbox/run_za_judge_observation.py';source=author.read_text();ns={}
exec(compile(source[:source.index('\nresume=OUT.exists()')],str(author),'exec'),ns)
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_','PYTHON'))}
env.update(PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=str(L))
python=Path(r'C:\Users\sjbel\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe')
# No outer lease: the exact configured adapter/pc_slot_runner owns admission through game cleanup.
# This controller and launcher run on a non-input desktop, so even child consoles stay off the user's desktop.
native=ns['isolated_run']([str(python),'-m','launcher','--config',str(config_path),'play',args.game],L,env,O/'launcher.log',1200)
preserved=all(inventory(root)==values for root,values in zip(protected,before))
receipt=json.loads((O/'adapter-receipt.json').read_text())
if args.game=='sv':
    session=Path(receipt['session_config']).parent
    game_log=(session/'game.log').read_text(errors='replace')
    route=receipt['exact_existing_prototype_and_authoritative_runner'] and 'LP_PARTY_EVOLVE' in game_log
    shots=list((O/'shots').glob('*.png'))
else:
    session=Path(receipt['session']);game_log=(session/'game.log').read_text(errors='replace')
    result=json.loads((session/'native-result.json').read_text())
    route=receipt['native_original_library'] and result['exit_code']==0 and result['explicit_private_desktop_requested']
    shots=list((session/'data/build/frames').glob('*.png'))
checks={'launcher_and_owned_route_exit_clean':native['exit_code']==0,'intended_native_route':route,
    'native_renderer_images_produced':bool(shots),'original_and_default_profiles_preserved':preserved,
    'real_adapter_receipt_and_game_log':bool(game_log)}
report={'passed':all(checks.values()),'game':args.game,'checks':checks,'native':native,
    'renderer_captures':len(shots),'image_review_pending':True,'authored_launcher_only':True,
    'local_authoritative_adapter_owns_full_game_lease':True,'private_test_profile_only':True,
    'game_specific_components_outside_launcher_package':True,'full_backport_or_unified_world_claimed':False}
(O/'private-route-location.json').write_text(json.dumps({'session':str(session),'shots':[str(f) for f in shots]},indent=2)+'\n')
(P/'reports'/('custom-launcher-native-'+args.tag+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report),flush=True)
assert report['passed']

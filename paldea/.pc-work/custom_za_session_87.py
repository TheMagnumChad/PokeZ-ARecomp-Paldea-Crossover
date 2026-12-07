"""Owned native Z-A child. Existing runtime/library remain unchanged; all output and saves are separate."""
import json,os,subprocess,sys
from pathlib import Path
sys.dont_write_bytecode=True
P=Path(r'D:\Games\Paldea\pc-agent-20261114');ZA=Path(r'D:\Games\PokeZA\Lumiose Online Release')
ROOT=P/'private/custom-launcher-za-data-01'
path=Path(sys.argv[1]).resolve(strict=True);assert path.is_relative_to((ROOT/'sessions').resolve())
cfg=json.loads(path.read_text());session=Path(cfg['session']);assert session.resolve()==path.parent
profile=Path(cfg['profile']).resolve(strict=True);assert profile.is_relative_to((P/'private').resolve())
settings=Path(cfg['settings']).resolve(strict=True);assert settings==ROOT/'settings.ini'
env={k:v for k,v in os.environ.items() if not k.upper().startswith(('LP_','TOTK_','LARECOMP_','LUMIOSE_'))}
env.update(LARECOMP_NO_LAUNCHER='1',LARECOMP_DATA_ROOT=str(ROOT/'data'),LARECOMP_DATA_HOME=str(session/'data-home'),
    LARECOMP_SAVE_DIR=str(profile),LARECOMP_SETTINGS=str(settings),LARECOMP_GAME_LIB=str(ZA/'extracted/lasgame.dll'),
    LUMIOSE_TEST_MODULE='')
argv=[str(ZA/'lasrecomp.exe'),'--play',str(ZA/'extracted')]
if cfg['hidden']:
    assert isinstance(cfg['exit_frame'],int) and 1200<=cfg['exit_frame']<=5000
    settings=session/'hidden-settings.ini';settings.write_text((ROOT/'settings.ini').read_text(encoding='utf-8-sig').rstrip()+'\nfullscreen = 0\nvolume = 0\nmovie_audio = 0\nbg_input = 0\n')
    # Native screenshots go to the session's own data root; reuse only the established private shader cache.
    data=session/'data';data.mkdir();(data/'build').mkdir()
    cache=ROOT/'data/cache';link=data/'cache'
    command="New-Item -ItemType Junction -Path '"+str(link)+"' -Target '"+str(cache.resolve())+"' | Out-Null"
    child=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,text=True,
        timeout=15,creationflags=subprocess.CREATE_NO_WINDOW);assert child.returncode==0
    env.update(LARECOMP_HIDDEN='1',LARECOMP_NO_USER_INPUT='1',LARECOMP_WINDOW='1280x720',
        LARECOMP_DATA_ROOT=str(data),LARECOMP_SETTINGS=str(settings),LARECOMP_INPUT=cfg['input'],
        LARECOMP_SHOT_AT=str(cfg['exit_frame']-200),LARECOMP_WINDOW_SHOT=str(cfg['exit_frame']),
        LARECOMP_SCREENSHOT_EVERY='0',LARECOMP_EXIT_AFTER_SHOT='1')
    author=P/'mailbox/run_za_judge_observation.py';source=author.read_text();ns={}
    exec(compile(source[:source.index('\nresume=OUT.exists()')],str(author),'exec'),ns)
    result=ns['isolated_run'](argv,session,env,session/'game.log',180)
    (session/'native-result.json').write_text(json.dumps(result,indent=2)+'\n')
    raise SystemExit(result['exit_code'])
with (session/'game.log').open('w') as log:
    child=subprocess.run(argv,cwd=session,env=env,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
raise SystemExit(child.returncode)

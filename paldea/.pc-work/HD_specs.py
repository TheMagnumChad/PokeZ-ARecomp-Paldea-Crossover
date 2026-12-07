"""Generate short, private, one-process production gym controls from local staged manifests."""
import hashlib
import json
import math
from pathlib import Path
import sys

import IR_tf21 as IR
import W25b_run as replay
from W25_glaseado import replay as ski_route

HERE = Path(__file__).resolve().parent
PRIVATE = replay.R.w.PRIVATE
ET = PRIVATE / ('chatgpt/ET/r1' + IR.SUFFIX)
OUT = IR.out('hd')
READY = IR.ready('hd-ready.txt')


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=1) + '\n', encoding='utf-8')


class Chain:
    def __init__(self):
        self.field = read(ET / 'stock-production/manifest.json')
        self.pg = ET / IR.PG_DIR / 'stock-production/manifest.json'
        dk = read(PRIVATE / IR.DK_RELEASE / self.field['dk_stage'] / 'stock/manifest.json')
        self.positions = {a['name']: a['position'] for a in self.field['actors']}
        self.positions.update({a['role']: a['position'] for a in dk['actors']})
        self.prev = None
        self.prior = []
        self.specs = []

    def leg(self, name, actor, steps, sets=(), clears=(), note=None, module=None, pos=None):
        label = IR.label(f'hd-{self.gym}-{name}')
        x, y, z = self.positions[actor]
        value = dict(area='p1_wrld', travel_position=pos or [x, y, z-1.2],
                     w6t=self.field['base_stage'], link_readonly_w4_assets=True, qa_label=label,
                     league_profile='stock', league_sha256=self.field['dk_manifest_sha256'], option=1,
                     nemona_team='kusa', w25_gate='production', w25_layout='field', et_combined=True,
                     w25_sha256=read(self.pg)['w25_sha256'], pg_sha256=hashlib.sha256(self.pg.read_bytes()).hexdigest())
        events, caps, tick = [], [4220, 8900], 9200
        for step in steps:
            if step[0] == 'wait':
                caps.extend([tick+15, tick+step[1]-15])
                tick += step[1]
            elif step[0] == 'press':
                if step[2] > 60:
                    caps.extend([tick+20, tick+step[2]//2, tick+step[2]-10])
                elif step[1] in ('A','B','X','Y') and len(caps)<11:
                    caps.append(tick+4)
                events.append((tick, step[1], step[2]))
                tick += step[3]
            elif step[0] == 'course':
                course = ski_route(ET / 'stock-production', self.field)
                for item in course['input'].split(','):
                    f, button, length = item.split(':')
                    if int(f) >= 9200:
                        events.append((int(f), button, int(length)))
                caps = course['capture_frames']
                tick = course['stop_frame'] - 120
            else:
                ev, frames, tick = replay.schedule([step], 0, start=tick)
                events.extend(ev)
                caps.extend(frames)
        if name == 'reload':
            boot = '900:A:10'
        else:
            boot = replay.R.BOOT
        caps = sorted(set(caps + [tick+40]))
        stop = tick+180
        assert stop <= 15800 and len(caps) <= 18, (label, stop, len(caps))
        expect = dict(before_set=self.prior, after_set=list(sets), after_clear=list(clears))
        if name in ('lock','pass'):
            expect['before_clear'] = [self.passed]
        if name == 'lock':
            expect['before_clear'].append(self.badge)
        plan = dict(label=label, stop_frame=stop, capture_frames=caps, input=','.join(
            [boot] + [f'{t}:{b}:{n}' for t,b,n in sorted(events)]), trace_reads=True,
            w6t_ingredient=value, w25_expect=expect, hd_observation=note or name)
        if module:
            plan.update({k:v for k,v in read(HERE / f'W25M_w25m-{module}-a02.json').items() if k.endswith('_host')})
        plan['qa_save_seed' if self.prev else 'supplied_save_seed'] = self.prev or 'lumiose-open-01'
        control = OUT / f'{label}.json'
        spec = OUT / f'{label}-spec.json'
        write(control, plan)
        write(spec, dict(label='paldea-unified-za-'+label, purpose=plan['hd_observation'], cwd=HERE.as_posix(),
                         timeout_seconds=3600, command=[sys.executable,'-B',(HERE/'HD_run.py').as_posix(),
                         '--stock','--doubles','skip','--w12','03b',IR.FLAG,control.as_posix()],
                         env=dict(PYTHONIOENCODING='utf-8', BX_SV_FIXTURE='1', **IR.ENV)))
        self.specs.append(spec)
        self.prev, self.prior = label, list(sets)

    def begin(self, gym):
        self.gym = gym
        self.passed = f'CROSSOVER_SV_GYMTEST_{gym.upper()}_PASSED'
        self.badge = f'FSYS_YMAP_SCENARIO_GYM_CLEAR_{gym.upper()}'
        self.leader = f'gym_{gym}_leader_01'
        self.leg('lock', self.leader, [talk(4), SAVE], clears=[self.passed,self.badge],
                 note='Inspect the named leader refusal and field return before the test.')

    def end(self):
        self.leg('reload', self.leader, [], [self.passed], [self.badge],
                 note='Fresh Continue only. Inspect loaded field and authenticated pass flag.')
        self.leg('leader', self.leader, [talk(2), ('battle',3200), SAVE], [self.passed,self.badge],
                 note='Inspect leader introduction, battle and return. Require the earned badge.')


def talk(pages):
    return ('talk',0,pages)


SAVE = ('save',)


def generate():
    c = Chain()
    def flag(s):
        return f'CROSSOVER_W25_{c.gym.upper()}_{s}'
    def leg(name, actor, steps, flags, **kw):
        c.leg(name, actor, [*steps,SAVE], flags, [] if name=='pass' else [c.passed], **kw)
    def visit(name, actor, pages, state):
        leg(name,actor,[talk(pages)],[flag(state)])
    def passed(actor,pages):
        leg('pass',actor,[talk(pages)],[c.passed])

    c.begin('mushi')
    visit('start','mushi_staff',5,'TALKED')
    ball = c.positions['mushi_olive']
    goal = c.field['sv_positions']['mushi_goal']['xyz']
    dx,dz = goal[0]-ball[0],goal[2]-ball[2]
    distance = math.hypot(dx,dz)
    for i in (1,2):
        trainer = f'gym_mushi_0{i}'
        leg(f'gate{i}',trainer,[talk(2),('battle',2400)],[f'CROSSOVER_SV_GYMTEST_MUSHI_GATE{i}_OPEN'])
    angle = round(math.degrees(math.atan2(-dz,dx)))%360
    leg('roll','mushi_olive',[('press',f'STICK_{angle}',2000,2050)],
        ['CROSSOVER_SV_GYMTEST_MUSHI_OLIVE_GOAL'], module='olive',
        pos=[ball[0]-dx/distance,ball[1],ball[2]-dz/distance])
    passed('mushi_staff',3)
    c.end()

    c.begin('kusa')
    visit('start','kusa_keeper',6,'TALKED')
    for i in (1,2,3,9,10,4,5,6,7,8):
        actor = f'kusa_pk_{i:03}' if i not in range(4,9) else f'gym_kusa_test_{i-3:02}'
        steps = [talk(2)] if i not in range(4,9) else [talk(1),('battle',2400)]
        leg(f'find{i}',actor,steps,[flag(f'FOUND_PK_{i:03}')])
    passed('kusa_keeper',2)
    c.end()

    c.begin('denki')
    visit('start','denki_iono',20,'TALKED')
    c.leg('decoy','denki_decoy_11',[talk(2),SAVE],[flag('TALKED')],[flag('ROUND1_FOUND'),c.passed],
          note='Inspect wrong target dialogue. Retry with the correct first target in the next leg.')
    for i in (1,2,3):
        visit(f'find{i}',f'denki_walksabout_{i}',2,f'ROUND{i}_FOUND')
        if i<3:
            trainer=f'gym_denki_{2*i:02}'
            leg(f'fight{i}',trainer,[talk(2),('battle',2600)],[f'CROSSOVER_W6T_DK_{trainer.upper()}_WON'])
    passed('denki_iono',4)
    c.end()

    c.begin('mizu')
    visit('start','mizu_reception',12,'TALKED')
    leg('fight','gym_mizu_01',[talk(5),('battle',2400)],['CROSSOVER_W6T_DK_GYM_MIZU_01_WON'])
    visit('wallet','mizu_kofu',28,'WALLET_RETURNED')
    leg('loss','mizu_mc',[('menu',0,2,3)],[flag('PRICE_10000'),flag('AUCTION_OPEN')],note='Inspect lost auction and restored starting price.')
    leg('retry','mizu_mc',[('menu',0,1,2),('menu',0,0,2),('menu',0,0,2)],[flag('AUCTION_WON')])
    visit('tip','mizu_kofu',7,'TIP_PAID')
    passed('mizu_reception',3)
    c.end()

    c.begin('normal')
    visit('start','normal_reception',9,'TALKED')
    for name,dish in [('wrong',1),('pass',0)]:
        steps=[('menu',0,dish,0),('choose',1,0),('choose',2,0),('choose',1,8)]
        leg(name,'normal_waiter',steps,[c.passed if name=='pass' else flag('TALKED')],
            note='Inspect regular dish failure.' if dish else 'Inspect correct order and pass.')
    c.end()

    c.begin('ghost')
    visit('start','ghost_reception',7,'TALKED')
    mc='gym_ghost_03'
    begin=[talk(3),('choose',0,0)]
    c.leg('loss',mc,begin+[('wait',4800),talk(2),SAVE],[flag('STAGE')],[flag('SHOW_LIVE'),flag('DONE'),c.passed],
          note='Observe first battle, defeat and field return. Inactivity assumes the private party loses before Save.')
    leg('retry',mc,[('menu',0,0,0)]+[('battle',1730)]*3,[flag('DONE')],note='Restart at Tas and win all three chained battles.')
    visit('ending',mc,14,'SHOW_ENDED')
    passed('ghost_reception',3)
    c.end()

    c.begin('esper')
    visit('start','esper_reception',8,'TALKED')
    d='esper_dendra'
    leg('fail',d,[talk(8),('wait',1550)],[flag('EX1_FAILED')],module='esp')
    for r in (1,2):
        sequence=c.field['esp']['sequences'][str(r)]
        buttons=c.field['esp']['buttons']
        steps=[talk(3 if r==1 else 2),('wait',60)]
        steps.extend(('press',buttons[e],8,60) for e in sequence)
        steps.append(('wait',500))
        leg(f'round{r}',d,steps,[flag(f'EX{r}_DONE')],module='esp')
        trainer=f'gym_esper_0{r}'
        leg(f'fight{r}',trainer,[talk(1),('battle',2500)],[f'CROSSOVER_W6T_DK_{trainer.upper()}_WON'])
    visit('report',d,3,'DONE_TOLD')
    passed('esper_reception',4)
    c.end()

    c.begin('koori')
    staff=c.field['course']['staff']['xyz']
    pos=[staff[0]+1,staff[1]+1.5,staff[2]]
    active=flag('TIMER_ACTIVE')
    c.leg('timeout','dz_instructor',[('talk',6,2),('wait',5450),SAVE],[],[active,c.passed],
          pos=pos,note='Inspect timer start, expiry and failure notice. Retry from the instructor next.')
    c.leg('pass','dz_instructor',[('course',)],[c.passed,'CROSSOVER_SV_GYMTEST_GLASEADO_PASSED'],[active],pos=pos)
    c.end()
    READY.write_text(''.join(str(p)+'\n' for p in c.specs),encoding='utf-8')


if __name__=='__main__':
    OUT.mkdir(exist_ok=True,parents=True)
    generate()

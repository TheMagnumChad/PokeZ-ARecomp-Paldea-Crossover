"""VY: vhn-85x3 = vhn-85x2 with vy72-ambient-fx-poco-02 (fountain + stock Florges fountain sound) in place of vy72, plus
vy73-ambient-fx-towns-01 (Los Platos chimney smoke, tile 04_02; off-camera for this plan, carried for the stack check)."""
from LEAD_clone_vh import clone
from pathlib import Path
assert not Path('D:/Games/Paldea/temp/vh/vhn-85x3-spec.json').exists()
clone('85x2', '85x3', 'VY 85x3: 85x2 with vy72-02 (fountain04 + stock pe_AudioGeneratorComponent PLAY_IK_ENV_POS_FOUNTAIN_'
      'FLORGES_LP, sibling of the particle as in Lumiose t1_clod01_1) + vy73 Los Platos smoke. Expect visuals as 85x2; '
      'fountain loop audible near (2443.55, 36.88, -741.64) if the Lumiose env bank is resident (else silent, harmless).',
      drop=['vy72-ambient-fx-poco'], add=['vy72-ambient-fx-poco-02/vy72-ambient-fx-poco-02.json',
                                          'vy73-ambient-fx-towns-01/vy73-ambient-fx-towns-01.json'])
print('ok')

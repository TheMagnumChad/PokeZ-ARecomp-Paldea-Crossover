"""XP round 35: warm-shader A/B + per-frame timing on the complete scene (not queued). Clones of vhn-201tv (za-mh-75, 60 cap).
  201tw  201tv + LOG_PACE=1 + VK_PROF=1 (cold, as 201tv): per-frame period / cpu / render cpu / gpu for the 120 Hz forecast
  201tx  201tw + XP_SHADER_SEED (shader_code_game.bin) + LARECOMP_SHADER_LIST=paldea_list.txt: warm prep at boot
         ("[shader] prepared N + M ... total X ms" = the prepare time on the owner's GPU; compile frames in battle -> ~0)
Usage: XP_specs104.py build"""
import sys
from LEAD_clone_vh import clone
assert sys.argv[1:] == ['build'], __doc__
T = {'LARECOMP_LOG_PACE': '1', 'LARECOMP_VK_PROF': '1'}
S = {'XP_SHADER_SEED': 'D:/Games/Paldea/temp/xp-shader-seed', 'LARECOMP_SHADER_LIST': 'D:/Games/Paldea/temp/xp-shader-seed/paldea_list.txt'}
print(clone('201tv', '201tw', 'XP 201tw: 201tv cold + per-frame [pace] + VK_PROF: the per-frame CPU/GPU split of the complete Cabo Poco '
            'court (input to the 120 Hz forecast). Same class as 201tv (vy90 resident layer).', env=T))
print(clone('201tv', '201tx', 'XP 201tx: 201tw WARM shaders (seed + Paldea list). Pass: "[shader] prepared" >= 4,400 with not found ~0 and its total '
            'ms (the prepare time on this GPU); battle-start compile frames (201tv f5594 182 ms, f10102 319 ms) gone or < 20 ms.', env={**T, **S}))

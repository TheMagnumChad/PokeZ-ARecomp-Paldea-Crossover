# XD14 notes (titan-scale-04, pins, Zero Gate, proof map, install steps)

## titan-scale-04 (private/xd/titan-scale-04, unmounted; XD8 overlay copies it by name)
- model_param = xr-interact-01 whole file + 03d's six Titan form rows appended (931/1 944/1 952/6 959/1 962/1 986/1).
  692 shared rows equal 03d, 428 differ (XR's interaction fixes; XR said 389 served rows, the rest is likely
  rows unserved in XR's count or base w12@e83ebd8ddf vs 03d's base - XR to confirm).
- Clips: xr-titan-clips-01 for pm1066/pm1048/pm1090 (31 files incl. titan_base.tracr). Dondozo pm1035 left out.
- Intros: ik_demo/ee/m_bousou_cmn/m_bousou_pm0962/0944/0986.trtml from stock pm0718_010: Zygarde message,
  roar particle track and ATK roars removed; f88 SetInt once_action_int=10 + SetTrigger on ATK and DEF;
  tail moved to 88+chain+20 (586/930/895 f). Klawf: ATK SetTranslation (0,-4.232,0) relative, eased, f135-196.
- Unproven (t05 settles): (a) per-dev file name is what the game reads for a Titan (trace_reads); (b) frame
  rate 60 vs 30 (Klawf lands mid-air or sinks); (c) cameras end at f202, last framing holds to the tail.

## Unproven items -> where to look
| item | spec | frames / log |
|---|---|---|
| Arven speaking from a battle result row (code 3 in kind 12) | xd-arven-l02 | f16000-17100 (post-battle lines in the same talk), game.log setflag CROSSOVER_PATH_LEGENDS_DONE |
| text line inside a battle result | xd-arven-l02 | same frames; blank box = bank not served in result context |
| spawn conditions re-checked live (Arven hidden -> shown after 5 EVENT_END) | xd-arven-l02 | f9200/9480 (QA talk sets flags), f9800/9900 (Arven + Mabosstiff appear) |
| Klawf entrance (wall cling + drop) | xd-klawf-t05 | f9300-9750 (17 captures), trace_reads m_bousou_pm0962 |
| cmd-25 Herba after host patch | none queued | needs the next MH label with XD12_tf_grant_anycaller.patch; then an xd-klawf-t04 twin: log `[tf-open] resolved gift 2709` + Bag row |

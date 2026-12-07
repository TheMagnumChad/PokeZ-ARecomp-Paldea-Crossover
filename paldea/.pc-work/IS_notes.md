# IS trainer intro and Kitakami restage

The English btl_std single-opponent template BTL_STRID_STD_Encount_NPC1 takes the opponent through VAR 019E(0), preceded by VAR 1300(0,0). The NPC1_Band variant has identical text, so the screenshot alone cannot distinguish the two dispatches. Neither template contains Arrowita.

The a16c Distan control uses npc_sub004_001, model 101, with npcInfoList[0].name = sub_004 (Distan). IE verified the a23h trainer row still resolves MSG_TRTYPE_PRINCE to Rich Boy. Its schoolkid asset npc_schoolkids_m_00 instead has a null name. The differing name input explains why the stock lookup cannot supply Distan. The source of the literal fallback Arrowita remains untraced.

The is22 run copies a23i with the same inputs, party, and prebattle call. The new -20b-tf22 generator appends a private copy of the model 124 asset named sub_004. Decoding the staged placement table confirmed the targeted Youngster uses the alias in both placements and the second Youngster retains its original asset. Expect Distan the Rich Boy as a diagnostic control. Gameplay confirmation is pending. Deep lint passed with a 254-character mount path warning.

The second queued spec uses the FS Kitakami arguments and mesh index setting with the default W4D stage destination. EC expects private/claude2/w4-staging/p1_dk1b. The lead owns this heavy job. The slot spec passed static lint.

# FN — Cortondo loading stall

The fk-ct trace records 17,869 successful reads. Column 4 is milliseconds since observer initialization and column 5 is read duration in microseconds (see build_violet_reference_pack_trace.py). The final 2,000 rows span only 96,945–98,436 ms. Their 500th, 1,000th and 1,500th rows land at 97,369, 97,532 and 97,946 ms. The final olive mesh buffer read completed in 4.238 ms. Rendering continued at 60 fps through frame 15,773 at game time 302.3 s. Independently of the two clock origins, the read log's last write preceded the game log's last write by 177 s. The observed load stopped making successful RomFS reads well before shutdown.

## Asset check

The final olive model names one local material and three mesh levels. All four exist in the mounted tree. Its material names two local LOD textures and eight relative shared textures for olive branches, trunk and the tree decal. All ten resolve. Across the final 2,000 reads, 255 distinct model/material paths matched the descriptor filter. A static scan of the available descriptors found zero unresolved NUL-terminated ASCII paths ending in .bntx, .trmsh, .trmmt or .trmtr against the two mounted roots. This checks named files only. A present file can still fail to parse or leave a dependent job pending.

## Fix and verification

The capture identifies a loading stall but supplies no failed path or pending-job identity. Replacing the last olive buffer or trimming LODs has no evidentiary basis. The diagnostic fix is to record failed RomFS opens with normalized path and result code, alongside outstanding scene-load jobs (owner, dependency and state) after successful reads go quiet. The first persistent unmet dependency would distinguish an absent asset from a registered job that never signals completion. A data repair and staged rerun depend on that evidence.

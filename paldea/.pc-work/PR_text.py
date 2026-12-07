"""Original W18 localization. Species names and stock naming patterns are supplied at staging time."""

# Paradox names in slot order: 881 (water), 882 (vines), 883 (sparks).
NAMES = {
    "French": ("Flot Furieux", "Liane Vorace", "Furie-Éclair"),
    "German": ("Reißstrom", "Beißranken", "Rastlosfunken"),
    "Italian": ("Fiumimpeto", "Lianafauce", "Scintirrequieto"),
    "JPN": ("アレルナガレ", "カジルツル", "ヤマヌヒバナ"),
    "Korean": ("거센물살", "갉는덩굴", "쉼없는불꽃"),
    "LATAM": ("Corrientefuria", "Lianavoraz", "Chisparaz"),
    "Simp_Chinese": ("奔流", "噬藤", "躁动火花"),
    "Spanish": ("Corrientefuria", "Lianavoraz", "Chispainquieta"),
    "Trad_Chinese": ("奔流", "噬藤", "躁動火花"),
}
NAMES["JPN_KANJI"] = NAMES["JPN"]

# The first rare-form label contains the localized species name.
RARE_FORMS = {
    "French": ("{name} décorateur", "Ronflex mousseux"),
    "German": ("Deko-{name}", "Moos-Relaxo"),
    "Italian": ("{name} decoratore", "Muschio-Snorlax"),
    "JPN": ("かざりつけのすがた", "コケゴン"),
    "JPN_KANJI": ("飾り付けの姿", "コケゴン"),
    "Korean": ("장식가의 모습", "이끼잠만보"),
    "LATAM": ("{name} decorador", "Musgo-Snorlax"),
    "Simp_Chinese": ("装饰家形态", "苔比兽"),
    "Spanish": ("{name} decorador", "Musgo-Snorlax"),
    "Trad_Chinese": ("裝飾家形態", "苔比獸"),
}

# Dex prose in order: 881, 882, 883, Decorator Smeargle, Mosslax, Mega Flygon.
DEX = {
    "French": (
        "Les canons de sa carapace projettent de l’eau chargée d’électricité. Jadis, il aurait creusé des vallées en remontant les fleuves sous l’orage.",
        "Ses lianes se terminent par des gueules de dragon capables de broyer la pierre. Il pourrait être le dragon fleuri qui, dit-on, dévorait des forêts entières.",
        "Ses cornes et ses crocs rappellent un chasseur des plaines d’autrefois. Plus il reste sans combattre, plus ses étincelles s’affolent. Il ne se repose jamais.",
        "Ce Queulorior a un rare talent de décorateur. Il peint sur son corps des motifs de son invention et ne crée jamais deux fois le même.",
        "Il a dormi si longtemps au même endroit que l’herbe et la mousse ont pris racine sur son corps. Il se nourrit à même le sol en dormant.",
        "La Méga-Évolution accélère tant le battement de ses ailes qu’elle soulève une tempête de sable rouge. Caché en son centre, il chante pour attirer ses proies.",
    ),
    "German": (
        "Die Kanonen auf seinem Panzer verschießen elektrisch geladenes Wasser. Einst soll es bei Gewittern flussaufwärts gezogen sein und ganze Täler gegraben haben.",
        "An seinen Ranken sitzen Drachenmäuler, die Stein zermalmen. Vielleicht ist es der gewaltige Blumendrache, der einst ganze Wälder verschlungen haben soll.",
        "Hörner und Reißzähne erinnern an einen Jäger der Urzeit. Je länger es nicht kämpft, desto wilder sprühen seine Funken. Es kommt nie zur Ruhe.",
        "Dieses Farbeagle hat ein seltenes Talent fürs Verzieren. Es bemalt seinen Körper mit eigenen Mustern und wiederholt keines davon.",
        "Es hat so lange am selben Ort geschlafen, dass Moos und Gras auf ihm Wurzeln schlugen. Im Schlaf zieht es Nährstoffe aus dem Boden.",
        "Die Mega-Entwicklung lässt seine Flügel so schnell schlagen, dass ein roter Sandsturm entsteht. In dessen Auge lockt es singend seine Beute an.",
    ),
    "Italian": (
        "I cannoni sul guscio sparano acqua carica di elettricità. Si dice che un tempo risalisse i fiumi durante i temporali, scavando intere vallate.",
        "I suoi tralci terminano in fauci di drago che frantumano la pietra. Forse è il drago fiorito che, secondo i racconti, divorava intere foreste.",
        "Ha le corna e le zanne di un antico cacciatore delle pianure. Più a lungo resta senza lottare, più le sue scintille si agitano. Non riposa mai.",
        "Questo Smeargle ha un raro talento per le decorazioni. Si dipinge addosso motivi di sua invenzione, sempre diversi tra loro.",
        "Ha dormito così a lungo nello stesso posto che muschio ed erba hanno messo radici sul suo corpo. Mentre dorme assorbe nutrimento dal terreno.",
        "La megaevoluzione accelera il battito delle sue ali fino a sollevare una tempesta di sabbia rossa. Nascosto al centro, attira le prede cantando.",
    ),
    "JPN": (
        "こうらの たいほうから でんきを おびた みずを はなつ。 むかし あらしに のって かわを さかのぼり たにを ほったと いう。",
        "つるの さきの りゅうの あごは いわをも かみくだく。 もりを まるごと たべた はなを さかせる りゅうの しょうたいかも しれない。",
        "むかしの そうげんの かりゅうどに にた つのと きばを もつ。 たたかわずに いると ひばなが はげしくなり やすめない。",
        "かざりつけが とくいな めずらしい ドーブル。 からだに じぶんで かんがえた もようを えがく。 おなじ もようは ふたつと ない。",
        "おなじ ばしょで ねむりつづけ からだじゅうに コケや くさが ねづいた。 ねむりながら つちの ようぶんを すいとる。",
        "メガシンカで はばたきが はやまり あかい すなあらしを おこす。 あらしの まんなかに ひそみ うたで えものを おびきよせる。",
    ),
    "JPN_KANJI": (
        "甲羅の 大砲から 電気を 帯びた 水を 放つ。 昔 嵐に 乗って 川を さかのぼり 谷を 掘ったと いう。",
        "つるの 先の 竜の あごは 岩をも かみ砕く。 森を 丸ごと 食べた 花を 咲かせる 竜の 正体かも しれない。",
        "昔の 草原の 狩人に 似た 角と 牙を 持つ。 戦わずに いると 火花が 激しくなり 休めない。",
        "飾り付けが 得意な 珍しい ドーブル。 体に 自分で 考えた 模様を 描く。 同じ 模様は 二つと ない。",
        "同じ 場所で 眠り続け 体中に コケや 草が 根付いた。 眠りながら 土の 養分を 吸い取る。",
        "メガシンカで 羽ばたきが 速まり 赤い 砂嵐を 起こす。 嵐の 真ん中に 潜み 歌で 獲物を おびき寄せる。",
    ),
    "Korean": (
        "등껍질의 대포에서 전기를 띤 물을 쏜다. 먼 옛날 폭풍을 타고 강을 거슬러 오르며 골짜기를 팠다고 한다.",
        "덩굴 끝에 달린 용의 턱은 바위도 씹어 부순다. 숲을 통째로 삼켰다는 꽃이 핀 용의 정체일지도 모른다.",
        "옛 초원의 사냥꾼을 닮은 뿔과 송곳니가 있다. 배틀을 하지 않을수록 불꽃이 거세져 한시도 쉬지 못한다.",
        "꾸미는 재주가 뛰어난 희귀한 루브도다. 몸에 직접 고안한 무늬를 그리며 같은 무늬는 두 번 그리지 않는다.",
        "한 곳에서 너무 오래 잠든 탓에 온몸에 이끼와 풀이 뿌리를 내렸다. 자면서 흙에서 양분을 빨아들인다.",
        "메가진화로 날갯짓이 빨라져 붉은 모래바람을 일으킨다. 폭풍의 눈에 숨어 노래로 먹잇감을 꾀어 낸다.",
    ),
    "LATAM": (
        "Los cañones de su caparazón disparan agua cargada de electricidad. Se dice que antaño remontaba los ríos en plena tormenta y excavaba valles.",
        "Sus lianas terminan en fauces de dragón que trituran piedra. Tal vez sea el dragón florido que, según se cuenta, devoró bosques enteros.",
        "Tiene los cuernos y colmillos de un antiguo cazador de las llanuras. Entre más tiempo pasa sin combatir, más se agitan sus chispas. Nunca descansa.",
        "Este Smeargle tiene un don poco común para la decoración. Se pinta el cuerpo con diseños propios, sin repetir jamás un motivo.",
        "Durmió tanto tiempo en un mismo sitio que el musgo y el pasto echaron raíces en su cuerpo. Absorbe nutrientes del suelo mientras duerme.",
        "La megaevolución acelera el batir de sus alas y levanta una tormenta de arena roja. Se esconde en el centro y canta para atraer a sus presas.",
    ),
    "Spanish": (
        "Los cañones de su caparazón disparan agua cargada de electricidad. Se dice que antaño remontaba los ríos en plena tormenta y excavaba valles.",
        "Sus lianas terminan en fauces de dragón capaces de triturar piedra. Podría ser el dragón florido que, según cuentan, devoraba bosques enteros.",
        "Tiene los cuernos y colmillos de un antiguo cazador de las llanuras. Cuanto más tiempo pasa sin combatir, más se agitan sus chispas. Nunca descansa.",
        "Este Smeargle tiene un don insólito para la decoración. Se pinta el cuerpo con diseños propios y nunca repite un motivo.",
        "Ha dormido tanto tiempo en el mismo sitio que el césped y el musgo han arraigado en su cuerpo. Absorbe nutrientes del suelo mientras duerme.",
        "La megaevolución acelera el batir de sus alas y levanta una tormenta de arena roja. Se oculta en el ojo de la tormenta y atrae a sus presas cantando.",
    ),
    "Simp_Chinese": (
        "甲壳上的炮管会喷射带电的水。据说它曾乘着暴风雨逆流而上，在远古的大地上冲出河谷。",
        "藤蔓末端的龙颚能嚼碎岩石。传说中吞下整片森林的巨型花龙，或许就是它。",
        "它的角和獠牙像是远古草原猎手的。越久没对战，身上的火花就越猛烈，让它无法安歇。",
        "罕见的擅长装饰的图图犬。它用自己设计的花纹装点全身，从不画两个相同的图案。",
        "它在同一个地方睡了太久，苔藓和青草在全身扎了根。它一边打盹，一边从土壤吸收养分。",
        "超级进化使它振翅快到卷起红色沙暴。它藏在风眼里，用歌声引诱猎物。",
    ),
    "Trad_Chinese": (
        "甲殼上的炮管會噴射帶電的水。據說牠曾乘著暴風雨逆流而上，在遠古的大地上沖出河谷。",
        "藤蔓末端的龍顎能嚼碎岩石。傳說中吞下整片森林的巨型花龍，或許就是牠。",
        "牠的角和獠牙像是遠古草原獵手的。越久沒對戰，身上的火花就越猛烈，讓牠無法安歇。",
        "罕見的擅長裝飾的圖圖犬。牠用自己設計的花紋裝點全身，從不畫兩個相同的圖案。",
        "牠在同一個地方睡了太久，苔蘚和青草在全身扎了根。牠一邊打盹，一邊從土壤吸收養分。",
        "超級進化使牠振翅快到捲起紅色沙暴。牠藏在風眼裡，用歌聲引誘獵物。",
    ),
}

# Stone names ordered by item ID: 2685 (Delibird), 2686 (Flygon).
STONES = {
    "English": ("Delibitite", "Flygonite"),
    "French": ("Cadoizoïte", "Libégonite"),
    "German": ("Botogelit", "Libelldranit"),
    "Italian": ("Delibirdite", "Flygonite"),
    "JPN": ("デリバードナイト", "フライゴナイト"),
    "Korean": ("딜리버드나이트", "플라이곤나이트"),
    "LATAM": ("Delibirdíta", "Flygonita"),
    "Simp_Chinese": ("信使鸟进化石", "沙漠蜻蜓进化石"),
    "Spanish": ("Delibirdita", "Flygonita"),
    "Trad_Chinese": ("信使鳥進化石", "沙漠蜻蜓進化石"),
}
STONES["JPN_KANJI"] = STONES["JPN"]

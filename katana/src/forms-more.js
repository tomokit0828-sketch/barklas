// The other 179 forms: id, role, name, what it is for, skeleton (skeletons.js), blades of light (beams.js: shape@emitter*size, ~ mirrored).
// Picked from about 3,100 combinations so that no two outlines are alike; tools/distinct.mjs checks it.
import { SKELETON, read, windows } from './skeletons.js';
const TABLE = `
jito_ikarib|連|背錨立二刀|抜いた脇差を直角に構える。両側に鉤を持つ光の錨を打ち込む。|jito|ikari@tipB*1.35~
shini_moon_lancee|連|月錐大鎌|長柄を刀身へ直角に立てる。三日月の光刃を張り、滑らせて斬る。長い光の錐で一点を貫く。|shini|moon@head*1.3 lance@butt*1.35
nagakama_whip|斬|鞭長鎌|長柄の先を直角より深く折る。長い光の鞭で、間合いの外から打つ。|nagakama|whip@tip*1.35
ryu_lance|刺|錐龍尾|節を峰の側へしならせる。長い光の錐で一点を貫く。|ryu|lance@tip*1.35
kaeru_whipb|連|背鞭逆羽|棟を後ろへ倒し、背後にも刃を向ける。長い光の鞭で、間合いの外から打つ。|kaeru|whip@tipB*1.35~
tsuru_ken_kenb|連|双剣鶴嘴|刃と棟を左右へ直角に張る。両方の先から光刃を出す。真っ直ぐな光の大剣で斬り下ろす。|tsuru|ken@tip*1.2 ken@tipB*1.2~
futaken_whipb|連|背鞭鋏拳|拳の先で刃と棟を開く。長い光の鞭で、間合いの外から打つ。|futaken|whip@tipB*1.35~
ken_ogaman|斬|元弧拳刃|柄を直角に折り、拳の先に刃を置く。大きな弧の光刃で広く刈り取る。|ken|ogama@neck*1.3
ikari_hook|斬|鉤大錨|刃と棟を上下へ割る。光の鉤で掛けて引き倒す。|ikari|hook@tip*1.35
futaken_thorns_thornsb|連|双茨鋏拳|拳の先で刃と棟を開く。両方の先から光刃を出す。返しの並ぶ光の茨で、刺さると抜けない。|futaken|thorns@tip*1.2 thorns@tipB*1.2~
ikari_whip_whipb|連|双鞭大錨|刃と棟を上下へ割る。両方の先から光刃を出す。長い光の鞭で、間合いの外から打つ。|ikari|whip@tip*1.2 whip@tipB*1.2~
hebiken_thorns|刺|茨蛇拳|拳の先から節をほどく。返しの並ぶ光の茨で、刺さると抜けない。|hebiken|thorns@tip*1.35
kaeru_coil_coilb|連|双渦逆羽|棟を後ろへ倒し、背後にも刃を向ける。両方の先から光刃を出す。渦の光刃で巻き込んで断つ。|kaeru|coil@tip*1.2 coil@tipB*1.2~
shini_whip|斬|鞭大鎌|長柄を刀身へ直角に立てる。長い光の鞭で、間合いの外から打つ。|shini|whip@tip*1.35
tate|斬|立刃|切先側を峰へ直角に起こす。引く動きを長い斬りに変える。|tate|
shini_cleaver|重|鉈大鎌|長柄を刀身へ直角に立てる。幅広の光刃を叩きつける。|shini|cleaver@head*1.3
jito_whip_whipb|連|双鞭立二刀|抜いた脇差を直角に構える。両方の先から光刃を出す。長い光の鞭で、間合いの外から打つ。|jito|whip@tip*1.2 whip@tipB*1.2~
uzu_whip|斬|鞭巻蛇|折った先で節を巻き込む。長い光の鞭で、間合いの外から打つ。|uzu|whip@tip*1.35
nagamatsu_ringb|連|背輪竿松葉|長柄の先で二本の刃を開く。回る光の輪で触れたものを断つ。|nagamatsu|ring@tipB*1.35~
chokaku|連|角刃|棟を直角に立てる。一振りで二筋を入れる。|chokaku|
kaeru_ogama|連|弧逆羽|棟を後ろへ倒し、背後にも刃を向ける。大きな弧の光刃で広く刈り取る。|kaeru|ogama@head*1.3
chokaku_whipb|連|背鞭角刃|棟を直角に立てる。長い光の鞭で、間合いの外から打つ。|chokaku|whip@tipB*1.35~
ken_bow|刺|弓拳刃|柄を直角に折り、拳の先に刃を置く。光の弓を張り、光の矢を射る。|ken|bow@hub*1.2
ikari_ringb|斬|背輪大錨|刃と棟を上下へ割る。回る光の輪で触れたものを断つ。|ikari|ring@tipB*1.35~
shini_combu|斬|上櫛大鎌|長柄を刀身へ直角に立てる。八本の光の歯を並べ、一度に八筋を入れる。|shini|comb@headU*1.3~
ken_combn_combnu|連|双櫛拳刃|柄を直角に折り、拳の先に刃を置く。両方の先から光刃を出す。八本の光の歯を並べ、一度に八筋を入れる。|ken|comb@neck*1.2 comb@neckU*1.2~
geki_ken_kenb|連|双剣戟|刃を横へ倒し、棟を穂先に残す。両方の先から光刃を出す。真っ直ぐな光の大剣で斬り下ろす。|geki|ken@tip*1.2 ken@tipB*1.2~
matsuba_whipb|連|背鞭松葉|棟を起こし、二本の刃を開く。長い光の鞭で、間合いの外から打つ。|matsuba|whip@tipB*1.35~
shini_kama_kamae|連|双鎌大鎌|長柄を刀身へ直角に立てる。両方の先から光刃を出す。鎌の光刃で掛け、引き斬る。|shini|kama@tip*1.35 kama@butt*1.35
ukabi_kenb|連|背剣重二刀|抜いた脇差を前へ重ねる。真っ直ぐな光の大剣で斬り下ろす。|ukabi|ken@tipB*1.35~
ryonagi_comb|連|櫛両薙刀|長柄の両端に刃を置く。八本の光の歯を並べ、一度に八筋を入れる。|ryonagi|comb@head*1.3
jito|連|立二刀|抜いた脇差を直角に構える。一振りで二筋を入れる。|jito|
nagamatsu_ogamau|連|上弧竿松葉|長柄の先で二本の刃を開く。大きな弧の光刃で広く刈り取る。|nagamatsu|ogama@headU*1.3~
nagakama_hook|斬|鉤長鎌|長柄の先を直角より深く折る。光の鉤で掛けて引き倒す。|nagakama|hook@tip*1.35
ikari_ring_ringb|連|双輪大錨|刃と棟を上下へ割る。両方の先から光刃を出す。回る光の輪で触れたものを断つ。|ikari|ring@tip*1.2 ring@tipB*1.2~
uzu_kama|斬|鎌巻蛇|折った先で節を巻き込む。鎌の光刃で掛け、引き斬る。|uzu|kama@tip*1.35
hebiken_axeu|重|上斧蛇拳|拳の先から節をほどく。広い斧頭の光刃で割る。|hebiken|axe@headU*1.3~
uzu_hasami|連|鋏巻蛇|折った先で節を巻き込む。二枚の光刃で挟み切る。|uzu|hasami@tip*1.35
jito_combu|連|上櫛立二刀|抜いた脇差を直角に構える。八本の光の歯を並べ、一度に八筋を入れる。|jito|comb@headU*1.3~
jito_halo|連|日輪立二刀|抜いた脇差を直角に構える。手元を回る光の輪で、近づく腕ごと斬る。|jito|halo@hub*1.2
ikari_ken|斬|剣大錨|刃と棟を上下へ割る。真っ直ぐな光の大剣で斬り下ろす。|ikari|ken@tip*1.35
oriken_comb|斬|櫛拳斧|拳の先に畳んだ刀身を置く。八本の光の歯を並べ、一度に八筋を入れる。|oriken|comb@head*1.3
futaken_ogamau|連|上弧鋏拳|拳の先で刃と棟を開く。大きな弧の光刃で広く刈り取る。|futaken|ogama@headU*1.3~
ryonagi_wingb|連|背翼両薙刀|長柄の両端に刃を置く。六枚の光の羽で一度に薙ぐ。|ryonagi|wing@tipB*1.35~
tate_thorns|刺|茨立刃|切先側を峰へ直角に起こす。返しの並ぶ光の茨で、刺さると抜けない。|tate|thorns@tip*1.35
tsuru_kama_kamab|連|双鎌鶴嘴|刃と棟を左右へ直角に張る。両方の先から光刃を出す。鎌の光刃で掛け、引き斬る。|tsuru|kama@tip*1.2 kama@tipB*1.2~
nagamatsu_bow|連|弓竿松葉|長柄の先で二本の刃を開く。光の弓を張り、光の矢を射る。|nagamatsu|bow@hub*1.2
hebiken|斬|蛇拳|拳の先から節をほどく。引く動きを長い斬りに変える。|hebiken|
nagahebi_cleaveru|重|上鉈長蛇|長柄の先で節をほどく。幅広の光刃を叩きつける。|nagahebi|cleaver@headU*1.3~
oriken_hook|斬|鉤拳斧|拳の先に畳んだ刀身を置く。光の鉤で掛けて引き倒す。|oriken|hook@tip*1.35
uzu_combu|斬|上櫛巻蛇|折った先で節を巻き込む。八本の光の歯を並べ、一度に八筋を入れる。|uzu|comb@headU*1.3~
futaken_ken|連|剣鋏拳|拳の先で刃と棟を開く。真っ直ぐな光の大剣で斬り下ろす。|futaken|ken@tip*1.35
ikari_kenb|斬|背剣大錨|刃と棟を上下へ割る。真っ直ぐな光の大剣で斬り下ろす。|ikari|ken@tipB*1.35~
oriken_ogamau|斬|上弧拳斧|拳の先に畳んだ刀身を置く。大きな弧の光刃で広く刈り取る。|oriken|ogama@headU*1.3~
shini_wing_winge|連|双翼大鎌|長柄を刀身へ直角に立てる。両方の先から光刃を出す。六枚の光の羽で一度に薙ぐ。|shini|wing@tip*1.35 wing@butt*1.35
jito_ogama|連|弧立二刀|抜いた脇差を直角に構える。大きな弧の光刃で広く刈り取る。|jito|ogama@head*1.3
nito|連|二刀|棟を抜いて脇差にする。一振りで二筋を入れる。|nito|
matsuba_ring_ringb|連|双輪松葉|棟を起こし、二本の刃を開く。両方の先から光刃を出す。回る光の輪で触れたものを断つ。|matsuba|ring@tip*1.2 ring@tipB*1.2~
oriken|重|拳斧|拳の先に畳んだ刀身を置く。重さを一点に集めて打つ。|oriken|
chokaku_kamab|連|背鎌角刃|棟を直角に立てる。鎌の光刃で掛け、引き斬る。|chokaku|kama@tipB*1.35~
ikari_wing|連|翼大錨|刃と棟を上下へ割る。六枚の光の羽で一度に薙ぐ。|ikari|wing@tip*1.35
futaken_comb|連|櫛鋏拳|拳の先で刃と棟を開く。八本の光の歯を並べ、一度に八筋を入れる。|futaken|comb@head*1.3
chokaku_kama|連|鎌角刃|棟を直角に立てる。鎌の光刃で掛け、引き斬る。|chokaku|kama@tip*1.35
geki_rake_rakeb|連|双熊手戟|刃を横へ倒し、棟を穂先に残す。両方の先から光刃を出す。五本の光の爪で掻き裂く。|geki|rake@tip*1.2 rake@tipB*1.2~
soto_ogamau|連|上弧双頭刃|子刀を柄尻に継ぐ。大きな弧の光刃で広く刈り取る。|soto|ogama@headU*1.3~
matsuba|連|松葉|棟を起こし、二本の刃を開く。一振りで二筋を入れる。|matsuba|
futaken_coilb|連|背渦鋏拳|拳の先で刃と棟を開く。渦の光刃で巻き込んで断つ。|futaken|coil@tipB*1.35~
ukabi_kamab|連|背鎌重二刀|抜いた脇差を前へ重ねる。鎌の光刃で掛け、引き斬る。|ukabi|kama@tipB*1.35~
ukabi_halo|連|日輪重二刀|抜いた脇差を前へ重ねる。手元を回る光の輪で、近づく腕ごと斬る。|ukabi|halo@hub*1.2
chokaku_tsuki_tsukib|連|双弦月角刃|棟を直角に立てる。両方の先から光刃を出す。前へ開いた月形の光刃で受けて突く。|chokaku|tsuki@tip*1.2 tsuki@tipB*1.2~
nagi_lance_lancee|連|双錐薙刀|長柄の先を反らせて薙ぐ。両方の先から光刃を出す。長い光の錐で一点を貫く。|nagi|lance@tip*1.35 lance@butt*1.35
tsuru|重|鶴嘴|刃と棟を左右へ直角に張る。重さを一点に集めて打つ。|tsuru|
kama_bow|刺|弓折鎌|切先側を刃の内へ折る。光の弓を張り、光の矢を射る。|kama|bow@hub*1.2
tsuru_ikari|重|錨鶴嘴|刃と棟を左右へ直角に張る。両側に鉤を持つ光の錨を打ち込む。|tsuru|ikari@tip*1.35
tsuru_lanceb|刺|背錐鶴嘴|刃と棟を左右へ直角に張る。長い光の錐で一点を貫く。|tsuru|lance@tipB*1.35~
ukabi_cleaver|連|鉈重二刀|抜いた脇差を前へ重ねる。幅広の光刃を叩きつける。|ukabi|cleaver@head*1.3
oriken_halo|連|日輪拳斧|拳の先に畳んだ刀身を置く。手元を回る光の輪で、近づく腕ごと斬る。|oriken|halo@hub*1.2
kaeru_ikarib|連|背錨逆羽|棟を後ろへ倒し、背後にも刃を向ける。両側に鉤を持つ光の錨を打ち込む。|kaeru|ikari@tipB*1.35~
ryonagi|連|両薙刀|長柄の両端に刃を置く。一振りで二筋を入れる。|ryonagi|
hebiken_ogama|斬|弧蛇拳|拳の先から節をほどく。大きな弧の光刃で広く刈り取る。|hebiken|ogama@head*1.3
tate_bow|刺|弓立刃|切先側を峰へ直角に起こす。光の弓を張り、光の矢を射る。|tate|bow@hub*1.2
shini_wing|連|翼大鎌|長柄を刀身へ直角に立てる。六枚の光の羽で一度に薙ぐ。|shini|wing@tip*1.35
hebi_ogamanu|斬|背弧蛇腹|節をほどいて刃の内へしならせる。大きな弧の光刃で広く刈り取る。|hebi|ogama@neckU*1.3~
tate_wing|連|翼立刃|切先側を峰へ直角に起こす。六枚の光の羽で一度に薙ぐ。|tate|wing@tip*1.35
hebi|斬|蛇腹|節をほどいて刃の内へしならせる。引く動きを長い斬りに変える。|hebi|
futaken_combu|連|上櫛鋏拳|拳の先で刃と棟を開く。八本の光の歯を並べ、一度に八筋を入れる。|futaken|comb@headU*1.3~
ken|刺|拳刃|柄を直角に折り、拳の先に刃を置く。真っ直ぐ突き通す。|ken|
nagamatsu_kenb|連|背剣竿松葉|長柄の先で二本の刃を開く。真っ直ぐな光の大剣で斬り下ろす。|nagamatsu|ken@tipB*1.35~
nagakama_tsuki|刺|弦月長鎌|長柄の先を直角より深く折る。前へ開いた月形の光刃で受けて突く。|nagakama|tsuki@tip*1.35
ryonagi_bow|連|弓両薙刀|長柄の両端に刃を置く。光の弓を張り、光の矢を射る。|ryonagi|bow@hub*1.2
jito_axe|連|斧立二刀|抜いた脇差を直角に構える。広い斧頭の光刃で割る。|jito|axe@head*1.3
oriken_lance|刺|錐拳斧|拳の先に畳んだ刀身を置く。長い光の錐で一点を貫く。|oriken|lance@tip*1.35
kaeru_axe|連|斧逆羽|棟を後ろへ倒し、背後にも刃を向ける。広い斧頭の光刃で割る。|kaeru|axe@head*1.3
nageikari_halo|連|日輪投錨|柄尻の錨を光の線で投げる。手元を回る光の輪で、近づく腕ごと斬る。|nageikari|halo@hub*1.2
chokaku_hasamib|連|背鋏角刃|棟を直角に立てる。二枚の光刃で挟み切る。|chokaku|hasami@tipB*1.35~
tsuru_tsuki_tsukib|連|双弦月鶴嘴|刃と棟を左右へ直角に張る。両方の先から光刃を出す。前へ開いた月形の光刃で受けて突く。|tsuru|tsuki@tip*1.2 tsuki@tipB*1.2~
chokaku_ken|連|剣角刃|棟を直角に立てる。真っ直ぐな光の大剣で斬り下ろす。|chokaku|ken@tip*1.35
sori_wing|連|翼反刀|切先側を起こして反りを深める。六枚の光の羽で一度に薙ぐ。|sori|wing@tip*1.35
nageikari|重|投錨|柄尻の錨を光の線で投げる。重さを一点に集めて打つ。|nageikari|
kata_waveb|斬|背波片鎌|棟だけを起こして掛け刃にする。波打つ光刃で、引くたびに裂く。|kata|wave@tipB*1.35~
uzu_moonu|斬|上月巻蛇|折った先で節を巻き込む。三日月の光刃を張り、滑らせて斬る。|uzu|moon@headU*1.3~
hebiken_kama|斬|鎌蛇拳|拳の先から節をほどく。鎌の光刃で掛け、引き斬る。|hebiken|kama@tip*1.35
oriken_ko|重|戈拳斧|拳の先に畳んだ刀身を置く。横へ張る光刃を打ち込む。|oriken|ko@head*1.3
batsu_wingb|連|背翼交差二刀|抜いた脇差を斜めに交える。六枚の光の羽で一度に薙ぐ。|batsu|wing@tipB*1.35~
batsu|連|交差二刀|抜いた脇差を斜めに交える。一振りで二筋を入れる。|batsu|
hebiken_combu|斬|上櫛蛇拳|拳の先から節をほどく。八本の光の歯を並べ、一度に八筋を入れる。|hebiken|comb@headU*1.3~
sori_kama|斬|鎌反刀|切先側を起こして反りを深める。鎌の光刃で掛け、引き斬る。|sori|kama@tip*1.35
tatenaga_hasami|連|鋏竿立|長柄の先に刃を直角に起こす。二枚の光刃で挟み切る。|tatenaga|hasami@tip*1.35
tsuru_sasumatab|刺|背刺股鶴嘴|刃と棟を左右へ直角に張る。二股の光刃で首や腕を捉える。|tsuru|sasumata@tipB*1.35~
choto_axen|重|元斧大太刀|刀身を送り出して間合いを伸ばす。広い斧頭の光刃で割る。|choto|axe@neck*1.3
kata|刺|片鎌|棟だけを起こして掛け刃にする。真っ直ぐ突き通す。|kata|
kaeru_kamab|連|背鎌逆羽|棟を後ろへ倒し、背後にも刃を向ける。鎌の光刃で掛け、引き斬る。|kaeru|kama@tipB*1.35~
ken_hasami|連|鋏拳刃|柄を直角に折り、拳の先に刃を置く。二枚の光刃で挟み切る。|ken|hasami@tip*1.35
tate_cleaveru|重|上鉈立刃|切先側を峰へ直角に起こす。幅広の光刃を叩きつける。|tate|cleaver@headU*1.3~
nagi_wing_winge|連|双翼薙刀|長柄の先を反らせて薙ぐ。両方の先から光刃を出す。六枚の光の羽で一度に薙ぐ。|nagi|wing@tip*1.35 wing@butt*1.35
uzu_leaf|刺|笹巻蛇|折った先で節を巻き込む。笹の葉形の光刃で深く刺す。|uzu|leaf@tip*1.35
tatenaga_bow|刺|弓竿立|長柄の先に刃を直角に起こす。光の弓を張り、光の矢を射る。|tatenaga|bow@hub*1.2
uzu|斬|巻蛇|折った先で節を巻き込む。引く動きを長い斬りに変える。|uzu|
tate_ikari|重|錨立刃|切先側を峰へ直角に起こす。両側に鉤を持つ光の錨を打ち込む。|tate|ikari@tip*1.35
ukabi_bow|連|弓重二刀|抜いた脇差を前へ重ねる。光の弓を張り、光の矢を射る。|ukabi|bow@hub*1.2
ukabi|連|重二刀|抜いた脇差を前へ重ねる。一振りで二筋を入れる。|ukabi|
nagakama_hammer|重|鎚長鎌|長柄の先を直角より深く折る。光の鎚で叩き、前の杭で貫く。|nagakama|hammer@head*1.3
nagamatsu_axe|連|斧竿松葉|長柄の先で二本の刃を開く。広い斧頭の光刃で割る。|nagamatsu|axe@head*1.3
kaeru|連|逆羽|棟を後ろへ倒し、背後にも刃を向ける。一振りで二筋を入れる。|kaeru|
tate_hasami|連|鋏立刃|切先側を峰へ直角に起こす。二枚の光刃で挟み切る。|tate|hasami@tip*1.35
ukabi_rakeb|連|背熊手重二刀|抜いた脇差を前へ重ねる。五本の光の爪で掻き裂く。|ukabi|rake@tipB*1.35~
nagakama_halo|連|日輪長鎌|長柄の先を直角より深く折る。手元を回る光の輪で、近づく腕ごと斬る。|nagakama|halo@hub*1.2
kata_ringb|斬|背輪片鎌|棟だけを起こして掛け刃にする。回る光の輪で触れたものを断つ。|kata|ring@tipB*1.35~
tatenaga|斬|竿立|長柄の先に刃を直角に起こす。引く動きを長い斬りに変える。|tatenaga|
tatenaga_wave|斬|波竿立|長柄の先に刃を直角に起こす。波打つ光刃で、引くたびに裂く。|tatenaga|wave@tip*1.35
matsuba_ken_kenb|連|双剣松葉|棟を起こし、二本の刃を開く。両方の先から光刃を出す。真っ直ぐな光の大剣で斬り下ろす。|matsuba|ken@tip*1.2 ken@tipB*1.2~
oyari_bow|刺|弓大槍|柄と刀身を伸ばしきる。光の弓を張り、光の矢を射る。|oyari|bow@hub*1.2
juken_tsukubo_tsukubob|連|双突棒銃剣|棟を前へ送り、握りを折って突く。両方の先から光刃を出す。横一列の光の歯で押し突く。|juken|tsukubo@tip*1.2 tsukubo@tipB*1.2~
kama_halo|連|日輪折鎌|切先側を刃の内へ折る。手元を回る光の輪で、近づく腕ごと斬る。|kama|halo@hub*1.2
batsu_lanceb|連|背錐交差二刀|抜いた脇差を斜めに交える。長い光の錐で一点を貫く。|batsu|lance@tipB*1.35~
sori|斬|反刀|切先側を起こして反りを深める。引く動きを長い斬りに変える。|sori|
nagamatsu_hook_hookb|連|双鉤竿松葉|長柄の先で二本の刃を開く。両方の先から光刃を出す。光の鉤で掛けて引き倒す。|nagamatsu|hook@tip*1.2 hook@tipB*1.2~
ryonagi_cleaveru|連|上鉈両薙刀|長柄の両端に刃を置く。幅広の光刃を叩きつける。|ryonagi|cleaver@headU*1.3~
sori_moonn|斬|元月反刀|切先側を起こして反りを深める。三日月の光刃を張り、滑らせて斬る。|sori|moon@neck*1.3
kama_hasami|連|鋏折鎌|切先側を刃の内へ折る。二枚の光刃で挟み切る。|kama|hasami@tip*1.35
ken_cleaveru|重|上鉈拳刃|柄を直角に折り、拳の先に刃を置く。幅広の光刃を叩きつける。|ken|cleaver@headU*1.3~
nagamatsu|連|竿松葉|長柄の先で二本の刃を開く。一振りで二筋を入れる。|nagamatsu|
nito_cleaver|連|鉈二刀|棟を抜いて脇差にする。幅広の光刃を叩きつける。|nito|cleaver@head*1.3
tatenaga_wing|連|翼竿立|長柄の先に刃を直角に起こす。六枚の光の羽で一度に薙ぐ。|tatenaga|wing@tip*1.35
kagi_hammer_hooke|連|鎚鉤鉤薙|長柄の先を内へ倒す。光の鎚で叩き、前の杭で貫く。光の鉤で掛けて引き倒す。|kagi|hammer@head*1.3 hook@butt*1.35
hebiken_hammer|重|鎚蛇拳|拳の先から節をほどく。光の鎚で叩き、前の杭で貫く。|hebiken|hammer@head*1.3
matsuba_boltb|連|背雷松葉|棟を起こし、二本の刃を開く。稲妻形の光刃で、突いた傷を広げる。|matsuba|bolt@tipB*1.35~
gyaku_bow|刺|弓逆反|切先側を刃の内へわずかに倒す。光の弓を張り、光の矢を射る。|gyaku|bow@hub*1.2
ryu_coil|斬|渦龍尾|節を峰の側へしならせる。渦の光刃で巻き込んで断つ。|ryu|coil@tip*1.35
matsuba_sasumatab|連|背刺股松葉|棟を起こし、二本の刃を開く。二股の光刃で首や腕を捉える。|matsuba|sasumata@tipB*1.35~
ken_axenu|重|背斧拳刃|柄を直角に折り、拳の先に刃を置く。広い斧頭の光刃で割る。|ken|axe@neckU*1.3~
sori_axen_axenu|連|双斧反刀|切先側を起こして反りを深める。両方の先から光刃を出す。広い斧頭の光刃で割る。|sori|axe@neck*1.2 axe@neckU*1.2~
ori_rake|斬|熊手折刃|刀身を畳んで先に重さを集める。五本の光の爪で掻き裂く。|ori|rake@tip*1.35
kata_lance_lanceb|連|双錐片鎌|棟だけを起こして掛け刃にする。両方の先から光刃を出す。長い光の錐で一点を貫く。|kata|lance@tip*1.2 lance@tipB*1.2~
nagakama_lance|刺|錐長鎌|長柄の先を直角より深く折る。長い光の錐で一点を貫く。|nagakama|lance@tip*1.35
nito_hasamib|連|背鋏二刀|棟を抜いて脇差にする。二枚の光刃で挟み切る。|nito|hasami@tipB*1.35~
nagi_hasami|連|鋏薙刀|長柄の先を反らせて薙ぐ。二枚の光刃で挟み切る。|nagi|hasami@tip*1.35
tatenaga_hammeru|重|上鎚竿立|長柄の先に刃を直角に起こす。光の鎚で叩き、前の杭で貫く。|tatenaga|hammer@headU*1.3~
ryonagi_hasamib|連|背鋏両薙刀|長柄の両端に刃を置く。二枚の光刃で挟み切る。|ryonagi|hasami@tipB*1.35~
hebi_moonu|斬|上月蛇腹|節をほどいて刃の内へしならせる。三日月の光刃を張り、滑らせて斬る。|hebi|moon@headU*1.3~
ori_ring|斬|輪折刃|刀身を畳んで先に重さを集める。回る光の輪で触れたものを断つ。|ori|ring@tip*1.35
matsuba_hammeru|連|上鎚松葉|棟を起こし、二本の刃を開く。光の鎚で叩き、前の杭で貫く。|matsuba|hammer@headU*1.3~
nito_hammeru|連|上鎚二刀|棟を抜いて脇差にする。光の鎚で叩き、前の杭で貫く。|nito|hammer@headU*1.3~
hebi_cleaveru|重|上鉈蛇腹|節をほどいて刃の内へしならせる。幅広の光刃を叩きつける。|hebi|cleaver@headU*1.3~
hebi_wave|斬|波蛇腹|節をほどいて刃の内へしならせる。波打つ光刃で、引くたびに裂く。|hebi|wave@tip*1.35
batsu_whip_whipb|連|双鞭交差二刀|抜いた脇差を斜めに交える。両方の先から光刃を出す。長い光の鞭で、間合いの外から打つ。|batsu|whip@tip*1.2 whip@tipB*1.2~
ori_halo|連|日輪折刃|刀身を畳んで先に重さを集める。手元を回る光の輪で、近づく腕ごと斬る。|ori|halo@hub*1.2
geki_ikarib|重|背錨戟|刃を横へ倒し、棟を穂先に残す。両側に鉤を持つ光の錨を打ち込む。|geki|ikari@tipB*1.35~
tatenaga_halo|連|日輪竿立|長柄の先に刃を直角に起こす。手元を回る光の輪で、近づく腕ごと斬る。|tatenaga|halo@hub*1.2
nageikari_moonu|斬|上月投錨|柄尻の錨を光の線で投げる。三日月の光刃を張り、滑らせて斬る。|nageikari|moon@headU*1.3~
hebi_ikari|重|錨蛇腹|節をほどいて刃の内へしならせる。両側に鉤を持つ光の錨を打ち込む。|hebi|ikari@tip*1.35
kata_tsukubob|刺|背突棒片鎌|棟だけを起こして掛け刃にする。横一列の光の歯で押し突く。|kata|tsukubo@tipB*1.35~
nito_leafb|連|背笹二刀|棟を抜いて脇差にする。笹の葉形の光刃で深く刺す。|nito|leaf@tipB*1.35~
nagae_moonn_moonnu|連|双月長巻|長柄で両手の幅を広げる。両方の先から光刃を出す。三日月の光刃を張り、滑らせて斬る。|nagae|moon@neck*1.2 moon@neckU*1.2~
nagi_lance|刺|錐薙刀|長柄の先を反らせて薙ぐ。長い光の錐で一点を貫く。|nagi|lance@tip*1.35
nito_hookb|連|背鉤二刀|棟を抜いて脇差にする。光の鉤で掛けて引き倒す。|nito|hook@tipB*1.35~
batsu_hibana|連|光芒交差二刀|抜いた脇差を斜めに交える。手元から八方へ光の棘を突き出す。|batsu|hibana@hub*1.2
batsu_sasumata_sasumatab|連|双刺股交差二刀|抜いた脇差を斜めに交える。両方の先から光刃を出す。二股の光刃で首や腕を捉える。|batsu|sasumata@tip*1.2 sasumata@tipB*1.2~
sori_rake|斬|熊手反刀|切先側を起こして反りを深める。五本の光の爪で掻き裂く。|sori|rake@tip*1.35
`;
export const MORE = TABLE.trim().split('\n').map(l => {
  const [id, role, name, note, s, w] = l.split('|'), p = read(SKELETON[s]), lights = w ? w.split(' ') : [];
  return [id, role, name, note, { ...p, lights, glow: +Math.min(1, .55 + .2 * lights.length + .1 * (p.slide || 0)).toFixed(2) }, windows(p)];
});

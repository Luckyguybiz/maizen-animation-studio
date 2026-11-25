# Эпизод 1: карта сокращений речи

Монтажёр, 25.11.2026. Решение владельца: «на треть, добавить действия». Речь сокращается примерно на треть, вместо неё на экране действие. Порядок (правило владельца 25.11: монтаж только после принятого финала анимации): по этой карте Сценарист переписывает `script/a1.txt`-`a5.txt` → монтажёр заказывает голоса v4 только на оставшиеся и изменённые реплики, когда текст заморожен → аниматор ставит по длинам этих дублей → одобрение и финал анимации → монтаж по финалу. Сокращение речи делается в сценарии и голосах, не в монтаже.

**Основа:** реплики `render/film.json` от 25.11 15:36 (план черновика «Ночи: эпизод 1»). Номер `сцена:бит` (бит с 0, `python series/tools/beat.py s18:4`); у ручных сцен `scene1`-`scene3` бита нет: их реплики снимаются правкой `voice/extra.json` и плана ручной сцены до заказа голосов (тогда лишний голос не заказывается), а не в `a*.txt`.

**Что не трогаем:** хук s00, шутки и их добивки, сюжетные реплики (книга, свадьба, противоядие, «I DO... throw THIS!»), обрывы актов (их Сценарист переписывает по монтажному листу: вопрос в конце актов 1 и 3).

**Что режем:** объяснения того, что видно в кадре; повторы («my queen», угрозы «tonight»); пересказ сюжета; самоописание («Phew», «Hehe», «Whoa» на каждом шаге); лишние «хм» жителей; планы-монологи (s16, s18, s20, s24).

## Итог

| | Сейчас | После карты |
|---|---|---|
| Реплик | 499 | 408 (убрано 91, сжато 153) |
| Слов | 2 390 | 1 614 (−32%) |
| Слов в минуту (при 22:45) | 106 | 71 (цель около 70, эталон выпусков с диалогом 51-64) |
| Речи снято | | около 330 с |
| Рост голосами v4 (JJ +36%, Майки +21% по замеру заказа) | | около +120 с |
| Длина (черновик 12:58 после сжатия пауз 21:25) | 21:25 | около 17:54 без нового действия |
| **Действия добавить** | | **около 280 с (4,7 мин)**, по сценам ниже (около 0,85 снятого в сцене) |
| Длина с действием | | около 22:34 (запас 34 с над 22:00) |

Счёт длины грубый: снятая реплика забирает свой дубль и 0,42 с плана; сжатая реплика забирает долю дубля по словам. После переписки Сценаристом и постановки длину мерит `tempo.mjs` по новому плану, монтажёр докладывает, если вышло меньше 22:00.

## По сценам

### s00: слов 16 → 16, речи снято 0 с, действия добавить около 0 с

- реплики без изменений

### s01: слов 38 → 34, речи снято 4 с, действия добавить около 4 с

**Без слов показать:** книга светится в руках сестры; луч сердец бьёт в жителя, у него сердечки в глазах.

- `s01:1` SIS: «Hehehe... it's finally ready!» → «Hehehe... it's ready!»
- `s01:7` VIL2: убрать «Hmm-hmm!» (лишнее «хм»)
- `s01:11` SIS: убрать «Hehehe!» (смех повтор)

### s02: слов 34 → 18, речи снято 8 с, действия добавить около 7 с

**Без слов показать:** летучая мышь влетает в окно, роняет письмо, JJ ловит; вставка письма крупно.

- `s02:0` JJP: убрать «Hehe...» (смешок)
- `s02:1` JJP: убрать «Mmm... what a beautiful morning!» (дублирует «Good morning, world!»)
- `s02:3` JJ: «Huh? What's that sound?» → «Huh?»
- `s02:5` JJ: убрать «A bat?! With... a letter?» (видно: летучая мышь роняет письмо)
- `s02:7` JJ: «Dear JJ... You are invited...» → «"Dear JJ... you're invited to OUR wedding!"»
- `s02:8` JJ: убрать «...to OUR wedding! Tomorrow!» (слито в 22)

### s03: слов 74 → 42, речи снято 14 с, действия добавить около 12 с

**Без слов показать:** JJ суёт письмо Майки под нос; Майки читает, глаза круглые, давится смехом; гордо стучит себя в панцирь.

- `s03:0` JJ: «My sister wants to marry ME! This is a disaster!» → «This is a disaster!»
- `s03:1` MIK: «Hey JJ! I'm here! Got any snacks?» → «Hey JJ! Got any snacks?»
- `s03:2` MIK: «Whoa, why are you crying, buddy?» → «Why are you crying, buddy?»
- `s03:3` JJ: убрать «Look! Read this!» (JJ суёт письмо Майки: видно)
- `s03:4` MIK: убрать «You are invited to our wedding...» (письмо уже прочитано в s02)
- `s03:8` MIK: убрать «Love... spells?» (реакция лицом)
- `s03:9` MIK: «Don't worry, buddy! Mikey is on the case!» → «Mikey is on the case!»
- `s03:10` JJ: убрать «Really?!» (реакция лицом)
- `s03:11` MIK: «Of course! But first... ice cream. I think better with ice cream!» → «But first... ice cream!»

### s04: слов 56 → 36, речи снято 9 с, действия добавить около 8 с

**Без слов показать:** продавец протягивает торт вместо мороженого, Майки обнимает торт; JJ трясёт Майки за плечи.

- `s04:0` MIK: «One ice cream, please! The biggest one!» → «The biggest ice cream, please!»
- `s04:3` JJ: «Mikey! Focus! The wedding is TOMORROW!» → «Mikey! Focus!»
- `s04:7` VIL: убрать «Hmm?!» (лишнее «хм»)
- `s04:8` JJ: убрать «Everybody in town will laugh at me!» (то же скажет s05 «EVERYBODY knows»)
- `s04:9` MIK: «Trust me, nobody will laugh! To the square, plan time!» → «To the square! Plan time!»
- `s04:10` JJ: убрать «Phew...» (вздох)

### s05: слов 47 → 32, речи снято 7 с, действия добавить около 6 с

**Без слов показать:** жители показывают пальцами и несут JJ цветы (вставка букета); Майки откусывает торт, крошки.

- `s05:3` VIL3: убрать «Hmmm!» (лишнее «хм»)
- `s05:5` VIL2: убрать «Hmm-hmm! Hmmmm!» (лишнее «хм»)
- `s05:7` MIK: «Don't panic! Act normal. Eat some cake.» → «Act normal. Eat cake.»
- `s05:8` JJ: «Mikey, how can I eat cake at a time like this?!» → «Cake?! At a time like this?!»
- `s05:9` MIK: «Easy! Like this! Nom nom nom!» → «Easy! Like this!»

### s06: слов 44 → 29, речи снято 5 с, действия добавить около 5 с

**Без слов показать:** сестра достаёт кольцо из-за спины, крупно кольцо; JJ пятится; Майки встаёт между ними.

- `s06:3` SIS: убрать «Look what I got for you, sweetie!» (видно: сестра достаёт кольцо)
- `s06:5` SIS: «Tomorrow we get married! Isn't it wonderful?» → «Isn't it wonderful?»
- `s06:6` JJ: «NO WAY! I'm not marrying you! You're my SISTER!» → «NO WAY! You're my SISTER!»

### s07: слов 29 → 23, речи снято 5 с, действия добавить около 4 с

**Без слов показать:** залп сердец летит в JJ, Майки толкает JJ в сторону, сердца попадают в курицу или жителя, тот влюбляется в сестру.

- `s07:0` SIS: «Fine! Then JJ will love me... RIGHT NOW!» → «Fine! Then love me RIGHT NOW!»
- `s07:1` SIS: убрать «Love spell!» (видно: залп сердец)
- `s07:3` JJ: убрать «Whoa!» (реакция)
- `s07:6` SIS: убрать «Grr!» (реакция)

### s08: слов 32 → 22, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** JJ спотыкается о ящик с арбузами, падает лицом в песок (звук, частицы), Майки поднимает его, сестра бежит следом.

- `s08:1` SIS: «You can't run forever, sweetie!» → «You can't run forever!»
- `s08:2` VIL: убрать «Hmm?!» (лишнее «хм»)
- `s08:4` MIK: «JJ! Get up, get up!» → «Get up, get up!»
- `s08:6` SIS: убрать «Hehehe... got you now!» (злорадство, видно по лицу)
- `s08:7` MIK: «This way! Behind the stall!» → «Behind the stall!»
- `s08:8` MIK: убрать «Haha!» (смешок)

### s08b: слов 33 → 22, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** сестра исчезает в облачке и появляется перед ними (хлопок, частицы); на «THREE!» оба проскакивают у неё под руками.

- `s08b:4` JJ: убрать «Whoa!» (реакция)
- `s08b:7` SIS: «Magic, little turtle! You can't escape love!» → «Magic, little turtle!»
- `s08b:8` JJ: «Mikey... on three, we run past her! One... two...» → «On three! One... two...»
- `s08b:10` JJ: убрать «Hehe!» (смешок)

### s09: слов 50 → 33, речи снято 9 с, действия добавить около 8 с

**Без слов показать:** JJ и Майки прячутся за прилавком (вне линии взгляда сестры, #140); житель молча показывает пальцем не в ту сторону.

- `s09:1` SIS: «JJ? Where are you, my sweetie?» → «Where are you, sweetie?»
- `s09:3` VIL: убрать «Hmm?» (лишнее «хм»)
- `s09:4` SIS: «You, villager! Did you see my husband?» → «Did you see my husband?»
- `s09:7` SIS: «Ugh! Fine! I'll find you later, JJ!» → «Ugh! I'll find you later!»
- `s09:8` SIS: убрать «Grr!» (рык)
- `s09:9` JJ: убрать «Phew... she's gone.» (видно: ушла)
- `s09:11` JJ: «For now... but she'll come back. She always comes back!» → «She always comes back!»

### s10: слов 39 → 24, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** закат; Майки машет и убегает вприпрыжку; JJ один, тень удлиняется, он запирает дверь.

- `s10:0` MIK: убрать «Uh-oh!» (неясное «Uh-oh»)
- `s10:1` MIK: «Okay JJ, I have to go home and feed my fish.» → «I have to go feed my fish.»
- `s10:3` MIK: «Just for a moment! Lock the door. I'll be back soon!» → «Lock the door! I'll be back soon!»
- `s10:5` JJ: «Hurry back, Mikey... before it gets dark!» → «Hurry back, Mikey!»
- `s10:6` JJ: убрать «Phew...» (вздох)

### s10b: слов 53 → 35, речи снято 8 с, действия добавить около 7 с

**Без слов показать:** вставка: цветок в горшке ловит сердце и расцветает; сестра у окна видит отражение, сердце отскакивает в неё.

- `s10b:2` SIS: «I need better aim. Practice time!» → «Practice time!»
- `s10b:4` SIS: «Bullseye! The flower loves me!» → «Bullseye!»
- `s10b:5` SIS: убрать «Now, cute face! The window is my mirror!» (видно: сестра позирует у окна)
- `s10b:9` SIS: «Oh! It's ME! Hehe... I AM pretty!» → «It's ME! I AM pretty!»

### scene1: слов 81 → 44, речи снято 14 с, действия добавить около 12 с (ручная сцена: правка extra.json и её плана)

**Без слов показать:** JJ мечется по комнате, баррикадирует дверь стулом; Майки ногой открывает дверь; облачко, и Майки в костюме охранника.

- `scene1` SIS: убрать «Tonight, JJ will be MINE! Hehehe...» (повтор угрозы s10b «I'm coming TONIGHT» (ручная сцена: резать монтажом))
- `scene1` JJ: «My dark sister said she'll marry me tonight! What do I do?!» → «What do I do?!»
- `scene1` JJ: убрать «What if she finds me?!» (повтор)
- `scene1` MIK: «Knock knock! JJ, it's me, Mikey! Open up!» → «Knock knock! It's Mikey!»
- `scene1` MIK: «Hey JJ! Why do you look so scared?» → «Why so scared?»
- `scene1` JJ: убрать «My dark sister wants to marry me tonight!» (повтор 128)
- `scene1` MIK: убрать «Hmm...» (хмыканье)

### scene2: слов 66 → 40, речи снято 16 с, действия добавить около 14 с (ручная сцена: правка extra.json и её плана)

**Без слов показать:** ручная сцена: сокращения монтажом по планам, без нового действия.

- `scene2` MIKS: «All quiet tonight. Nobody's getting in.» → «All quiet.»
- `scene2` SIS: убрать «Hehe... he's asleep.» (видно: крадётся)
- `scene2` SIS: убрать «Sweet dreams, bodyguard...» (видно)
- `scene2` SIS: убрать «Hello, my sweet JJ...» (видно)
- `scene2` JJP: убрать «Mmm... hehe...» (сонное)
- `scene2` SIS: убрать «Hehehe...» (смешок)
- `scene2` MIKS: убрать «You're not getting JJ!» (повтор)
- `scene2` MIKS: убрать «Whoa!» (реакция)
- `scene2` MIKS: «And stay away from my best friend!» → «And stay away!»

### s13b: слов 37 → 26, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** Майки бьёт тренировочный манекен из сена (удар, частицы, манекен падает), сам падает, засыпает стоя.

- `s13b:0` MIKS: убрать «Haha!» (смешок)
- `s13b:1` MIKS: «Ha! She ran away! Bodyguard Mikey wins again!» → «Bodyguard Mikey wins again!»
- `s13b:6` MIKS: «Training complete. Now... just stand here... and watch...» → «Training complete!»

### scene3: слов 68 → 59, речи снято 5 с, действия добавить около 4 с (ручная сцена: правка extra.json и её плана)

**Без слов показать:** ручная сцена: сокращения монтажом по планам.

- `scene3` SIS: «I got stronger! Hehehe!» → «I got stronger!»
- `scene3` MIKS: убрать «You're not getting past me!» (повтор)
- `scene3` MIKS: «Huh? Where'd she go?» → «Where'd she go?»
- `scene3` JJP: убрать «Huh? Voices?» (реакция: видно, что проснулся)

### s14: слов 66 → 36, речи снято 11 с, действия добавить около 9 с

**Без слов показать:** Майки выходит из-за угла с бантиком и сердцами в глазах, несёт букет; JJ трясёт его, Майки отмахивается и уходит.

- `s14:0` JJ: «Mikey? Mikey, are you there? Last night was crazy!» → «Mikey? You there?»
- `s14:2` JJ: убрать «Mikey! You're okay!» (облегчение лицом)
- `s14:3` MIKC: «I am more than okay. I am in LOVE.» → «I am in LOVE.»
- `s14:4` JJ: «In... love? With who?» → «With who?»
- `s14:5` MIKC: «With my beautiful queen, of course! The Dark Sister!» → «My beautiful queen! The Dark Sister!»
- `s14:6` JJ: «WHAT?! Mikey, she charmed you!» → «WHAT?! She charmed you!»
- `s14:7` MIKC: «And today she will marry you. I will help her!» → «I'll help her marry you!»
- `s14:8` JJ: «You're my best friend! You're supposed to help ME!» → «You're my best friend!»

### s15: слов 69 → 50, речи снято 7 с, действия добавить около 6 с

**Без слов показать:** сестра щёлкает пальцами, Майки кланяется до земли и уходит за ней с букетом; JJ остаётся один.

- `s15:0` SIS: «Good morning, my darlings! Hehehe!» → «Good morning, darlings!»
- `s15:2` SIS: «Just a little love spell. He's my loyal helper now!» → «Just a little love spell!»
- `s15:5` SIS: «The wedding is at noon, at the square. Don't be late, sweetie!» → «The wedding is at noon! Don't be late!»
- `s15:6` SIS: «Mikey, bring my husband there. Even if he cries!» → «Mikey, bring him. Even if he cries!»
- `s15:7` MIKC: убрать «Of course, my queen!» (повтор «my queen»)
- `s15:9` JJ: «I have to save Mikey... and myself! But how?» → «I have to save Mikey! But how?»

### s16: слов 44 → 18, речи снято 8 с, действия добавить около 7 с

**Без слов показать:** вставка торта; JJ несёт торт во двор, ставит, прячется за дерево, проверяет приманку.

- `s16:0` JJ: «Think, JJ, think... What does Mikey love more than anything?» → «What does Mikey love most?»
- `s16:2` JJ: убрать «If I put a cake in the yard, he'll come to eat it...» (видно: JJ ставит торт во дворе)
- `s16:3` JJ: убрать «...and then I'll talk to him alone!» (то же)
- `s16:5` JJ: убрать «Hehe!» (смешок)

### s16b: слов 41 → 30, речи снято 5 с, действия добавить около 4 с

- `s16b:0` JJ: «Trap's set! Practice time!» → «Trap's set!»
- `s16b:2` JJ: «Was that my tummy? I skipped breakfast!» → «My tummy! I skipped breakfast!»
- `s16b:7` VIL3: убрать «Hmm-hmm...» (лишнее «хм»)
- `s16b:8` JJ: «Hurry up, Mikey... before I eat it myself!» → «Hurry up, Mikey!»

### s17: слов 50 → 32, речи снято 7 с, действия добавить около 6 с

**Без слов показать:** Майки ест торт (звук еды, крошки), потом поднимает весь торт над головой и уносит.

- `s17:1` JJ: убрать «It's working!» (видно: Майки идёт на запах)
- `s17:3` JJ: «Mikey! It's me, JJ. Remember? We eat cake together every day!» → «Mikey! It's me, JJ! Remember?»
- `s17:5` JJ: «Yes! Yes! You remember!» → «You remember!»
- `s17:6` MIKC: «...My queen would LOVE this cake! I'll take it to her!» → «My queen would LOVE this cake!»
- `s17:9` JJ: «Plan A failed... even CAKE doesn't work!» → «Even CAKE doesn't work!»

### s17b: слов 40 → 27, речи снято 5 с, действия добавить около 4 с

**Без слов показать:** JJ играет на гитаре или нотном блоке (ноты-частицы); Майки начинает пританцовывать, потом кружит воображаемую королеву.

- `s17b:0` JJ: «Plan B! Our favorite song! Mikey ALWAYS dances to it!» → «Plan B! Our song!»
- `s17b:2` MIKC: убрать «Hmm? That song...» (видно: замер, слушает)
- `s17b:4` JJ: «Yes! YES! Remember, Mikey?!» → «Remember, Mikey?!»
- `s17b:5` MIKC: «My queen would dance so beautifully to this...» → «My queen would dance to this...»

### s17c: слов 44 → 29, речи снято 5 с, действия добавить около 5 с

- `s17c:0` JJ: «Plan C. If I scare him really hard, maybe the spell breaks!» → «Plan C. Scare him!»
- `s17c:5` JJ: «It's working! Mikey, it's me! Wake up!» → «It's working! Wake up!»
- `s17c:8` JJ: убрать «Plan C failed too...» (видно: не сработало)

### s18: слов 62 → 23, речи снято 15 с, действия добавить около 13 с

**Без слов показать:** мимо скамейки проходит очарованный житель с сердцами в глазах (крупно, связка взгляда); житель показывает на него и на розовый дом.

- `s18:1` JJ: «Mikey is under a spell, my sister wants to marry me... What do I do?» → «What do I do?»
- `s18:3` VIL: убрать «Hmm-hmm?» (лишнее «хм»)
- `s18:4` JJ: убрать «My sister has a book of love spells. She charmed my best friend.» (объяснение: картинка уже показала)
- `s18:6` VIL: убрать «Hmm! Hmm-hmm!» (лишнее «хм»)
- `s18:8` VIL: убрать «Hmmm!» (лишнее «хм»)
- `s18:9` JJ: «The book! If it has love spells... it must have a cure!» → «The book must have a cure!»
- `s18:11` JJ: убрать «I'm coming, Mikey!» (повтор)

### s19: слов 34 → 21, речи снято 5 с, действия добавить около 5 с

**Без слов показать:** JJ крадётся вдоль стены, заглядывает в окно; вставка: книга на столе, светится.

- `s19:0` JJ: убрать «Phew...» (вздох)
- `s19:1` JJ: «The pink house... my sister's lair.» → «My sister's lair.»
- `s19:5` JJ: «Okay. Find the book, find the cure, get out. Easy.» → «Find the cure. Get out.»
- `s19:6` JJ: убрать «There! On the table!» (вставка: книга на столе)

### s20: слов 34 → 19, речи снято 5 с, действия добавить около 4 с

**Без слов показать:** вставки страниц: цветок, яблоко, светокамень, рисунок «бросить зелье»; JJ водит пальцем, лицо видно снизу.

- `s20:1` JJ: убрать «Come on, come on... there must be a cure!» (видно: листает)
- `s20:2` JJ: «Here! "The Cure for Any Love Spell"!» → «Here! The cure!»
- `s20:6` JJ: «That's it! I can do this!» → «I can do this!»

### s21: слов 52 → 40, речи снято 5 с, действия добавить около 4 с

**Без слов показать:** JJ прячется за шкаф вне взгляда сестры; Майки принюхивается и тянется носом к шкафу; JJ выскакивает в окно с книгой.

- `s21:0` SIS: «Home sweet home! Mikey, put the cake over there.» → «Mikey, put the cake there.»
- `s21:3` SIS: «Now... where did I leave my spellbook?» → «Where's my spellbook?»
- `s21:4` JJ: убрать «Uh-oh...» (реакция)
- `s21:6` SIS: «JJ? Here? Hehehe... come out, sweetie!» → «JJ? Come out, sweetie!»

### s21b: слов 51 → 32, речи снято 7 с, действия добавить около 6 с

**Без слов показать:** погоня по саду: JJ ныряет в кусты, Майки нюхает в шаге от него.

- `s21b:1` MIKC: «Give back my queen's book, JJ!» → «Give back the book!»
- `s21b:2` JJ: «Mikey, this book is the reason you're like this!» → «This book did this to you!»
- `s21b:3` JJ: убрать «Whoa!» (реакция)
- `s21b:4` MIKC: «Where are you? I can smell your hoodie!» → «I can smell your hoodie!»
- `s21b:6` SIS: «MIKEY! Stop playing! I need you for the wedding cake!» → «MIKEY! The wedding cake!»
- `s21b:8` JJ: «Phew... saved by the cake. Now, the ingredients!» → «Saved by the cake!»

### s21c: слов 53 → 42, речи снято 5 с, действия добавить около 4 с

- `s21c:0` SIS: «Mikey, go bake the cake! I'll catch JJ MYSELF! Hehehe!» → «I'll catch JJ MYSELF!»
- `s21c:4` SIS: «I heard that! Here, brother, brother...» → «I heard that!»
- `s21c:8` JJ: «Phew... now SHE knows how it feels! Hehe!» → «Now SHE knows how it feels!»

### s22: слов 31 → 15, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** вставка: розовые цветы в саду; JJ выбирает, срывает, цветок щекочет нос, чих сдувает лепестки.

- `s22:0` JJ: убрать «Phew...» (вздох)
- `s22:1` JJ: «Ingredient one: a pink flower. Her garden is full of them!» → «A pink flower!»
- `s22:2` JJ: «This one... no, this one! The pinkest!» → «The pinkest!»
- `s22:3` JJ: убрать «Got it!» (видно: сорвал)

### s23: слов 35 → 24, речи снято 6 с, действия добавить около 5 с

**Без слов показать:** житель трёт пальцы (деньги), JJ выворачивает пустые карманы; объятие, житель тает и отдаёт яблоко (вставка яблока).

- `s23:1` JJ: «Hello again! Do you have a golden apple?» → «Do you have a golden apple?»
- `s23:2` VIL: убрать «Hmm!» (лишнее «хм»)
- `s23:4` JJ: «Money? Oh no, I don't have any money...» → «Money? I don't have any...»
- `s23:6` VIL: убрать «Hmm?!» (лишнее «хм»)
- `s23:8` JJ: убрать «Hehe!» (смешок)
- `s23:9` JJ: «A golden apple! Thank you!» → «Thank you!»

### s24: слов 35 → 12, речи снято 8 с, действия добавить около 7 с

**Без слов показать:** вставка: фонарь со светокамнем; JJ лезет на столб, отколупывает кусок, тот падает ему в руки.

- `s24:0` JJ: убрать «Yes!» (возглас)
- `s24:1` JJ: «A glowing stone... where can I find a glowing stone?» → «A glowing stone... where?»
- `s24:2` JJ: убрать «Hmm...» (хмыканье)
- `s24:3` JJ: «The lamp! The town lamp has a glowing stone!» → «The lamp!»
- `s24:5` JJ: «YES! All three!» → «All three!»
- `s24:6` JJ: убрать «Now I just need to mix them!» (видно: идёт варить)

### s25: слов 22 → 17, речи снято 2 с, действия добавить около 2 с

**Без слов показать:** котёл или варочная стойка: JJ бросает три ингредиента, всплески, пар, пузыри меняют цвет; бутылка зелья крупно.

- `s25:5` JJ: убрать «Huh?!» (реакция)
- `s25:7` JJ: «Hold on, Mikey. I'm coming for you!» → «Hold on, Mikey!»

### s25b: слов 61 → 35, речи снято 10 с, действия добавить около 9 с

**Без слов показать:** JJ подкрадывается к жителю, капает зелье, брызги летят на JJ (частицы), JJ ощупывает себя в поисках перьев.

- `s25b:0` JJ: «The cure is ready! But... what if it doesn't work?» → «But... what if it doesn't work?»
- `s25b:2` JJ: «The charmed villager! Perfect for a test!» → «Perfect for a test!»
- `s25b:3` JJ: «Just one drop... Please don't turn into a chicken!» → «Please don't turn into a chicken!»
- `s25b:4` VIL2: убрать «Hmmmm!» (лишнее «хм»)
- `s25b:5` JJ: «AAH! It splashed on ME! Am I a chicken?!» → «AAH! Am I a chicken?!»
- `s25b:6` VIL2: убрать «Hmm-hmm?» (лишнее «хм»)
- `s25b:7` JJ: «Phew, no feathers! But I'm not charmed... so that test doesn't count!» → «No feathers! But that test doesn't count!»
- `s25b:8` JJ: «Nope! No more tests! Every drop is for Mikey!» → «Every drop is for Mikey!»

### s26: слов 47 → 32, речи снято 7 с, действия добавить около 6 с

**Без слов показать:** площадь украшают: жители несут цветы и торт, сестра командует жестами (то же место, что хук s00, #130).

- `s26:1` SIS: «Flowers here! Cake there! Everything must be PERFECT!» → «Everything must be PERFECT!»
- `s26:2` MIKC: «Yes, my queen! The prettiest flowers for you!» → «The prettiest flowers for you!»
- `s26:4` VIL2: убрать «Hmmm!» (лишнее «хм»)
- `s26:5` SIS: «Only one thing is missing... my groom! Mikey!» → «Only my groom is missing! Mikey!»
- `s26:6` MIKC: «I'll bring him right away, my queen!» → «Right away, my queen!»
- `s26:8` MIKC: убрать «My queen...» (повтор «my queen»)

### s26b: слов 36 → 26, речи снято 4 с, действия добавить около 4 с

**Без слов показать:** Майки размахивается и кидает горшок с цветком (полёт, попадание в жителя, черепки).

- `s26b:1` SIS: «Welcome, welcome! Sit down! The wedding starts soon!» → «Sit down! The wedding starts soon!»
- `s26b:2` MIKC: «My queen, I am practicing throwing the flower petals!» → «Practicing my petal throw!»
- `s26b:5` MIKC: «Oops! Sorry! Petals only, no flower pots!» → «Oops! Petals only, no flower pots!»
- `s26b:6` SIS: «Mikey! Focus! Go and get my groom! NOW!» → «Mikey! Go get my groom! NOW!»

### s27: слов 33 → 23, речи снято 4 с, действия добавить около 4 с

**Без слов показать:** JJ прячет бутылку за спину; Майки тащит его за руку к площади.

- `s27:1` JJ: «Okay JJ. Stay calm. The potion is ready.» → «Stay calm. The potion is ready.»
- `s27:2` MIKC: «There you are! My queen is waiting!» → «There you are! Come on!»
- `s27:4` MIKC: «Come on, groom! Time to get married!» → «Time to get married!»
- `s27:5` JJ: «Okay, okay! I'll go...» → «Okay, okay!»
- `s27:6` JJ: убрать «Whoa!» (возглас)

### s27b: слов 44 → 34, речи снято 4 с, действия добавить около 3 с

**Без слов показать:** вставка из-за спины JJ: бутылка зелья в руке.

- `s27b:2` SIS: «Hmm... what are you hiding behind your back, sweetie?» → «What's behind your back, sweetie?»
- `s27b:5` SIS: «How ROMANTIC! You planned a toast for us!» → «How ROMANTIC! A toast!»
- `s27b:7` SIS: «Come on! Everybody is waiting!» → «Everybody is waiting!»

### s28: слов 43 → 35, речи снято 2 с, действия добавить около 2 с

- `s28:2` SIS: «Hehe... this is the best day of my life!» → «Best day of my life!»
- `s28:3` JJ: «Mikey is right there... I need a clear shot.» → «I need a clear shot.»

### s28b: слов 46 → 34, речи снято 5 с, действия добавить около 4 с

- `s28b:4` JJ: убрать «Almost your turn, little potion... hehe!» (видно: гладит бутылку)
- `s28b:5` MIKC: «Waaah! So beautiful! I ALWAYS cry at weddings!» → «I ALWAYS cry at weddings!»
- `s28b:6` SIS: «Ugh! Just let him say I DO already!» → «Just say I DO already!»

### s29: слов 27 → 23, речи снято 2 с, действия добавить около 2 с

**Без слов показать:** КУЛЬМИНАЦИЯ без слов: JJ бросает бутылку, полёт (вставка), бутылка разбивается о Майки, розовое облако, сердца слетают, бантик пропадает.

- `s29:3` MIKS: «Ugh... my head... JJ? Where am I?» → «My head... JJ? Where am I?»
- `s29:5` JJ: «Mikey! You're back! The cure worked!» → «You're back! The cure worked!»
- `s29:6` MIKS: «Cure? Wait... is this... a WEDDING?!» → «Is this... a WEDDING?!»

### s30: слов 29 → 25, речи снято 2 с, действия добавить около 2 с

**Без слов показать:** Майки встаёт между сестрой и JJ, гости разбегаются, сестра поднимает книгу, глаза горят.

- `s30:1` SIS: «NOOO! My perfect wedding! You RUINED everything!» → «NOOO! You RUINED everything!»
- `s30:3` VIL2: убрать «Hmm!» (лишнее «хм»)

### s31: слов 24 → 17, речи снято 3 с, действия добавить около 2 с

**Без слов показать:** бой: сестра стреляет магией, Майки уворачивается кувырком (средний план), JJ смотрит на торт (вставка торта).

- `s31:3` MIKS: убрать «Uh-oh!» (возглас)
- `s31:4` JJ: «Mikey needs help! But how?» → «Mikey needs help!»
- `s31:6` JJ: «Hang on, Mikey! I have a plan!» → «I have a plan!»

### s31b: слов 45 → 32, речи снято 5 с, действия добавить около 5 с

**Без слов показать:** общий план: три сестры по кругу; вставка: у одной фиолетовые искры; Майки бьёт не ту, она лопается облачком.

- `s31b:0` SIS: «You want to fight? Then fight ALL of me!» → «Then fight ALL of me!»
- `s31b:1` SIS: убрать «Hehehe!» (смех)
- `s31b:3` SIS2: «Which one is the real me? Hehehe!» → «Which one is real? Hehehe!»
- `s31b:6` JJ: «Mikey! The REAL one has purple magic! Hit the OTHER one!» → «The REAL one has purple magic!»
- `s31b:8` SIS: «Grrr! You're smarter than you look!» → «Grrr! Smarter than you look!»

### s31c: слов 27 → 23, речи снято 2 с, действия добавить около 1 с

- `s31c:0` SIS: «Come here, my husband! You can't escape!» → «Come here, my husband!»
- `s31c:4` MIKS: «Hahaha! Good one, JJ!» → «Good one, JJ!»

### s32: слов 18 → 16, речи снято 2 с, действия добавить около 2 с

**Без слов показать:** JJ размахивается, торт летит (вставка), шлёп в лицо сестры: торт остаётся на голове (реквизит, #38).

- `s32:1` JJ: убрать «Hehe!» (смешок)
- `s32:3` JJ: убрать «Whoa!» (возглас)

### s33: слов 26 → 18, речи снято 3 с, действия добавить около 3 с

**Без слов показать:** JJ трясёт бутылку, последние капли летят в сестру, розовое облако.

- `s33:0` SIS: «You two... I'll put a spell on BOTH of you!» → «I'll put a spell on BOTH of you!»
- `s33:1` JJ: «Wait... there's a little potion left!» → «There's a little potion left!»
- `s33:2` MIKS: «Then do it, JJ! Cure her too!» → «Cure her too!»
- `s33:4` SIS: убрать «Grr!» (рык)

### s34: слов 63 → 42, речи снято 8 с, действия добавить около 7 с

**Без слов показать:** глаза сестры из красных становятся голубыми (крупно), она снимает торт с головы.

- `s34:0` JJ: убрать «Whoa!» (возглас)
- `s34:1` SISL: «Huh? JJ? Mikey? What... what happened?» → «JJ? Mikey? What happened?»
- `s34:3` SISL: «Why am I wearing... is that cake on my face?!» → «Is that cake on my face?!»
- `s34:4` MIKS: «You were the Dark Sister! You wanted to marry JJ!» → «You wanted to marry JJ!»
- `s34:6` SISL: «I found a strange book... and then everything went dark. I'm so sorry!» → «I found a strange book... I'm so sorry!»
- `s34:7` JJ: «It's okay, sis. It wasn't really you. It was the book!» → «It wasn't you. It was the book!»

### s35: слов 26 → 23, речи снято 2 с, действия добавить около 2 с

- `s35:2` JJ: убрать «Hehe!» (смешок)
- `s35:3` MIKS: «Hey! Group hug! Don't forget the hero!» → «Group hug! Don't forget the hero!»
- `s35:4` MIKS: убрать «Haha!» (смешок)

### s35b: слов 30 → 20, речи снято 3 с, действия добавить около 3 с

- `s35b:1` MIKS: «Oh, sorry, mister! No wedding today!» → «Sorry, mister! No wedding!»
- `s35b:3` SISL: «Don't be sad! There's a SECOND cake... and nobody to eat it!» → «There's a SECOND cake!»

### s36: слов 43 → 33, речи снято 3 с, действия добавить около 3 с

**Без слов показать:** праздник: жители танцуют, Майки ест торт целиком; JJ капает зелье на жителя, сердца лопаются.

- `s36:2` MIKS: «Party time! And this time the cake is ALL MINE!» → «Party time! The cake is ALL MINE!»
- `s36:3` JJ: «Haha! You earned it, buddy!» → «You earned it, buddy!»
- `s36:5` SISL: «Oh no... that villager is still under my spell!» → «That villager is still charmed!»
- `s36:6` JJ: «Good thing I saved one last drop!» → «I saved one last drop!»

### s36c: слов 45 → 36, речи снято 4 с, действия добавить около 3 с

**Без слов показать:** сестра бросает книгу в фонтан: всплеск (звук воды игры), пузыри, книга тонет (вставка).

- `s36c:2` SISL: «Don't worry. I'm not opening it... I'm SINKING it!» → «I'm not opening it... I'm SINKING it!»
- `s36c:4` MIKS: «Ker-SPLASH! Bye-bye, book!» → «Bye-bye, book!»
- `s36c:5` JJ: убрать «It's gone! Gone for good!» (видно: книга утонула)

### s36b: слов 28 → 23, речи снято 3 с, действия добавить около 3 с

- `s36b:3` SISL: «This is way more fun than a wedding!» → «Way more fun than a wedding!»
- `s36b:4` JJ: «Hahaha! Mikey, your dance is terrible!» → «Mikey, your dance is terrible!»
- `s36b:6` JJ: убрать «Yes!» (возглас)
- `s36b:6` SISL: убрать «Wow!» (возглас)

### s37: слов 59 → 37, речи снято 9 с, действия добавить около 8 с

**Без слов показать:** закат: трое сидят у фонтана, общий план с медленным отъездом в конце.

- `s37:0` JJ: убрать «Phew...» (вздох)
- `s37:2` JJ: «Haha. Thanks for saving me, Mikey.» → «Thanks for saving me, Mikey.»
- `s37:3` MIK: «Hey, you saved ME first! With the cake... and the potion... and the hug!» → «You saved ME first!»
- `s37:4` SISL: «Boys, that spellbook stays at the bottom of the fountain. No more love spells. Promise!» → «No more love spells. Promise!»

### s38: слов 30 → 25, речи снято 2 с, действия добавить около 2 с

**Без слов показать:** вставка письма крупно; летучая мышь улетает.

- `s38:0` MIK: «What a day... Finally, some peace and quiet.» → «Finally, some peace and quiet.»
- `s38:3` MIK: «Dear Mikey... will you marry me? Love... your Dark Mikey Sister.» → «"Will you marry me? Love, your Dark Mikey Sister."»

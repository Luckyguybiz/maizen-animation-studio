# Публикация видео 2 (пляж)

## Файлы

| Что | Файл |
|---|---|
| Ролик: 1920x1080, 22:17 | `series/ep2-beach/film/ep2-beach.mp4` (собран `build-film.sh` по `scenes/film-order.txt`) |
| Обложки для теста A/B/C (1280x720, JPEG до 2 МБ) | `thumb-a.jpg` (есть), `thumb-b.jpg`, `thumb-c.jpg` (ещё не сделаны) |
| Три названия к ним | `titles.json` (A «SHARK Attack at the Beach?!», B «JJ's Sister Got ANGRY at the Beach!», C «Who Wins the Sand Castle Contest?») |
| Описание с главами и музыкой | `description.md` (английский: крючок, главы, авторы музыки, оговорка о фан-контенте как у эпизода 1, три хэштега) |
| Теги | `tags.txt` (через запятую, 363 знака из 500) |
| Главы отдельно | `chapters.txt` |

Оценок vidIQ у названий и обложек нет: платные инструменты не запускались.

## Главы

Времена посчитаны по настоящей длине каждого ролика сцены (`ffprobe scenes/<s>/<s>.mp4`), сложенных в порядке `film-order.txt`. Сумма сцен 22:16, фильм 22:17 (около секунды набегает на склейках), поэтому поздние главы могут отставать от фильма меньше чем на секунду.

| Время | Глава | Сцены |
|---|---|---|
| 0:00 | Shark Attack?! | part12 |
| 1:00 | Beach Volleyball Showdown | part2v |
| 2:05 | Free Cake for the Hero | x01 |
| 3:20 | The Bandits' Secret Plan | x02 |
| 4:23 | Buried in the Sand | part3 |
| 5:29 | The Sandcastle Contest | x11, part4, part4m, x03 |
| 8:27 | Sister's Sand Tornado | part5, part6 |
| 10:06 | Cheaters Caught! | part7, part8 |
| 10:59 | The Beach Games | x04, x05 |
| 14:17 | Race and Cake Contest | x06, x07 |
| 17:00 | King of the Sand Hill | x08, x09 |
| 19:55 | Sister Wins! | x10 |
| 21:02 | The Chest Won't Budge! | x12 |
| 20:47 | Sunset on the Beach | part8s, part8b, part9 |

Если сцены перемонтируют или поменяют порядок, главы надо пересчитать заново.

## Музыка

Kevin MacLeod (incompetech.com), лицензия CC BY 4.0. В описании перечислены все треки из `series/ep2-beach/music/CREDITS.txt`; треки новых сцен (`CREDITS-new-scenes.txt`: Merry Go, Carefree, Hidden Agenda) в нём уже есть.

## Порядок загрузки

1. Загрузить `ep2-beach.mp4` как есть, отложенная публикация (закрытый ролик с датой выхода).
2. Название A и обложка A как основные. Описание из `description.md`, теги из `tags.txt`.
3. Отметки: не для детей или для детей решает владелец канала; язык английский; категория «Игры» или «Фильмы и анимация».
4. Вопрос про ИИ-контент: голоса сделаны синтезом речи, обложки моделью картинок; честный ответ «да, есть изменённый или синтетический контент».
5. После выхода (тест возможен только на открытом ролике): YouTube Studio, «Test & compare», вид «Title and thumbnail», три пары A, B, C из `titles.json`.

## Правила фан-контента

Персонажи JJ и Майки принадлежат Maizen. Их правила (maizen.com/usage-guidelines) разрешают фан-видео со значительной долей своей работы и рекламу на YouTube. В описании стоит оговорка о неофициальности со ссылкой на правила. Сюжет, постановка и анимация свои; сюжет только берёт жанр и места у референса (см. `series/ep2-beach/README.md`).

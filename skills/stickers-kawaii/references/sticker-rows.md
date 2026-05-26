# Sticker Rows

The sticker atlas uses one fixed sheet: 8 columns, 9 rows, 192x208 pixels per cell.

| Row | State | GIF label | Used columns | Durations |
| --- | --- | --- | ---: | --- |
| 0 | 早安 | 早安 | 0-5 | 160, 160, 160, 160, 160, 280 ms |
| 1 | 晚安 | 晚安 | 0-5 | 180, 180, 180, 180, 180, 360 ms |
| 2 | 哈哈 | 哈哈 | 0-5 | 110, 110, 110, 110, 110, 220 ms |
| 3 | 谢谢 | 谢谢 | 0-5 | 150, 150, 150, 150, 150, 300 ms |
| 4 | 委屈 | 委屈 | 0-5 | 170, 170, 170, 170, 170, 340 ms |
| 5 | 疑惑 | 疑惑 | 0-5 | 160, 160, 160, 160, 160, 320 ms |
| 6 | 开心 | 开心 | 0-5 | 120, 120, 120, 120, 120, 240 ms |
| 7 | 累了 | 累了 | 0-5 | 180, 180, 180, 180, 180, 360 ms |
| 8 | 生气 | 生气 | 0-5 | 140, 140, 140, 140, 140, 280 ms |

Unused cells after column 5 must be fully transparent.

## Row Purposes

- `早安`: bright greeting, gentle wake-up energy, small wave or stretch.
- `晚安`: sleepy good-night, drowsy blink, curled or nodding motion.
- `哈哈`: laughing reaction, closed-eye laugh, cheerful bob.
- `谢谢`: thankful bow, paws together, gentle nod.
- `委屈`: wronged and soft, teary eyes or drooping pose; tears must touch the face if present.
- `疑惑`: puzzled head tilt, blinking, small lean; no floating question marks in generated rows.
- `开心`: happy bounce, delighted eyes, lively tail/paw motion.
- `累了`: tired droop, slow blink, sleepy slump.
- `生气`: cute angry pout, puffed cheeks or stompy pose; not scary, no detached anger symbols.

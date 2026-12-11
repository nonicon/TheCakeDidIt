# The Cake Did It

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/nonicon/TheCakeDidIt/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/nonicon/TheCakeDidIt/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

One image of a fridge's secret 3 a.m. night life: an interrogation under the
fridge bulb. A slice of cake stands in the spotlight with a bite missing,
frosting smeared across its guilty face, one hand raised in innocence and
the other hiding a frosting-tipped fork behind its back. The milk carton
detective points at the accused while holding a magnifying glass over the
crumb trail, the ketchup bottle gasps with its hands on its cheeks, and the
wall clock reads three o'clock sharp. Sleepy eggs, jam, pickles, leftovers,
broccoli and cheese fill the other shelves, pretending they saw nothing.

## How it works

`main.py` is a self-contained Python program using only the standard
library. It contains a small scanline rasteriser (ellipses, polygons,
rounded rectangles, thick lines and arcs, supersampled 2x and
box-downsampled for smooth edges) that draws the whole scene from code and
writes a 1024x1024 PNG to `/output/entry.png`. No third-party packages and
no network are needed. Set the `OUTPUT_DIR` environment variable to write
the image somewhere else.

## Run

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_DIR=. python3 main.py
```

## License

MIT. See [LICENSE](LICENSE).

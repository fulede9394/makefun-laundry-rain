# Rain Starts the Second the Laundry Goes Out

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/fulede9394/makefun-laundry-rain/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/fulede9394/makefun-laundry-rain/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)

One image, one gag: a clothesline of fresh laundry under a clear blue sky
and a shining sun — except for the single dark cloud parked directly
overhead, half-lidded and smug, delivering its first fat raindrops onto
the washing. Splash bursts land on the shirts, wet patches spread, and
the owner freezes mid-reach with a laundry basket on one hip and a
clothespin still in the raised hand, staring up in disbelief. The sky
waited for exactly this moment.

## Run

```sh
python3 main.py
```

Writes a deterministic 1024×1024 PNG to `/output/entry.png`
(falling back to `./output/entry.png`). Pure Python standard library:
the scene is painted on a 2048×2048 canvas, box-downsampled by two for
anti-aliasing, and encoded with a hand-rolled PNG writer
(`zlib` + `struct`). No third-party packages needed.

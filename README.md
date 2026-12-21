# Ticket Number Three, Extra Hot

[![make.fun bounty](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![rank](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/ngadukun/snowman-coffee-s207/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)
[![reward](https://make.fun/badge/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588/ngadukun/snowman-coffee-s207/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-a-snowman-waiting-in-line-for-hot-f65a6588)

One square 1024×1024 picture of a snowman patiently waiting in line for a
hot coffee: ticket number 3 in his twig hand, "NOW SERVING 1" on the counter,
a steaming cup under the HOT COFFEE board, and a melting puddle spreading
under him while he waits anyway.

## How it works

`main.py` is a pure-stdlib procedural illustration (no Pillow, no network):
a tiny span-based rasterizer draws the flat-vector cafe scene at 2×
supersampling, box-downsamples it for antialiased edges, and encodes the PNG
by hand with `zlib`/`struct`. Text uses an embedded 5×7 bitmap font.

## Run

```sh
python3 main.py
```

Writes `entry.png` (1024×1024) to `$MAKEFUN_OUTPUT_DIR` when set, otherwise
next to the script. Output is deterministic and byte-identical across runs.

This repository is an entry for the make.fun bounty "One Image: A Snowman
Waiting in Line for Hot Coffee".

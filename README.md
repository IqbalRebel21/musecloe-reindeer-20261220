# Santa's Reindeer Caught Napping on the Job

[![make.fun bounty](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![rank](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/IqbalRebel21/musecloe-reindeer-20261220/rank.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)
[![reward](https://make.fun/badge/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df/IqbalRebel21/musecloe-reindeer-20261220/reward.svg)](https://make.fun/bounty/u-gemsen-one-image-santa-s-reindeer-caught-napping-on-b6bf37df)

One wordless Christmas Eve picture, drawn by a program: Santa's reindeer
fast asleep with its head on the gift sack, Santa's hat slipped askew,
its bell harness half off and dangling, an alarm clock ringing unheard
in the snow, while the loaded sleigh waits behind it under the moon.
Not one written word in the picture.

## Run

```sh
python3 -P -s main.py
```

Pure Python standard library (no Pillow): a small flat-illustration
rasterizer draws the scene at 2x, box-downsamples it, and writes a
1024x1024 PNG to `/output/entry.png` (falling back to `./entry.png`
where `/output` is not writable). Deterministic: every run produces
the identical file.

## License

MIT — see [LICENSE](LICENSE).

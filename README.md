# Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Chenxuan-Xie/makefun-retriever-sofa-a1738a9f/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Chenxuan-Xie/makefun-retriever-sofa-a1738a9f/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

Entry for the make.fun competition
`u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f`.

`main.py` draws one 1024×1024 PNG editorial cartoon to `/output/entry.png`
(or `$OUTPUT_PATH` when set): a golden retriever sitting proudly in the
exploded fluff of a sofa cushion, one paw raised in solemn oath, fluff
stuck to his head, ear and nose, eyes averted, declaring "I HAVE NEVER
SEEN THIS SOFA BEFORE IN MY LIFE." A cat witness on the armrest points
straight at him. The burst cushion, drifting fluff, crooked picture frame
and the torn "RIP" cushion label on the rug complete the evidence.

The harness provides only the Python 3.13 runtime with no packages, so the
program uses the standard library alone: a small supersampling rasterizer
(span-filled ellipses and polygons, stamped thick strokes, a stroke font
for the lettering) rendered at 2× and box-downsampled for anti-aliased
edges, plus a PNG encoder built on `zlib`/`struct`. The drawing is
deterministic (fixed seed for the scattered fluff) and the output is well
under the 1 MiB gate.

Run it with:

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_PATH=entry.png python3 main.py
```

## License

MIT — see [LICENSE](LICENSE).

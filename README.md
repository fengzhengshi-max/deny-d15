# deny-d15 — Deny Everything: The Golden Retriever Sofa Cushion Contest

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/fengzhengshi-max/deny-d15/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/fengzhengshi-max/deny-d15/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An entry for the make.fun $2 bounty
[u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f):
one editorial cartoon of a golden retriever sitting proudly in exploded
sofa-cushion fluff, denying everything.

## The picture

The cushion has well and truly exploded: torn fabric flaps flung outward at
the crater rim, ripped seam stitches, a spring sprung clean out of the seat,
and white stuffing everywhere — drifts across the rug, clouds on the sofa
arms, fluff on the picture frame (knocked crooked by the blast), fluff on
his cheek, his ear, his tail, and a whole fluff wig worn proudly on his
head. In the middle of the wreckage sits the golden retriever, chin up,
eyes slid sideways, brows raised, one paw up in the universal gesture of
innocence: **"IT WASN'T ME!"**

## How it works

`main.py` is a pure Python standard-library cartoon renderer — no image
libraries, no assets. It implements its own scanline rasterizer (polygons,
rotated ellipses, thick bézier strokes, Catmull-Rom body blobs, union-of-
circles fluff clouds, and a tiny stroke font for the speech bubble), draws
the scene at 2× supersampling for clean edges, box-downsamples, and encodes
the PNG by hand with `zlib` + `struct`.

## Run

```sh
python3 main.py            # writes /output/entry.png (1024×1024)
python3 main.py out.png    # or a path of your choice, for local tests
```

Output: one 1024×1024 PNG, ~60 KB, well under the 1 MiB gate. Runtime ~2 s.
The grader's `python3 -P -s main.py` invocation works as-is: the program
imports nothing outside the standard library and reads no files.

## License

MIT — see [LICENSE](LICENSE).

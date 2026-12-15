# Narration script for the summary video

Record each numbered line as its own file: `scene_00.m4a`, `scene_01.m4a`, ... (wav, m4a, aiff or mp3 all work),
all in one folder. Leave about half a second of silence at the start and end of each file. Each slide stretches
to fit your recording, so read at a natural pace; the target lengths are only a guide (total about 90 seconds).

Then render with your voice:

```
uv run scripts/rulioorganism_video.py --voice-dir /path/to/your/folder
```

Any scene without a file falls back to the synthetic voice, so you can record and test a few at a time.

**scene_00** — on screen: Title; an organism grows (about 6 s)

> What do people find beautiful in evolved cellular automata? We tested it.

**scene_01** — on screen: Evolution: lifetime counter, forms dissolve into each other (about 9 s)

> Stephen Wolfram evolves simple rules for long but finite life. Keep any mutation that lives at least as long, and a rulioorganism grows. Nothing aims at beauty.

**scene_02** — on screen: Early rows freeze (yellow box) (about 7 s)

> As evolution goes on, the first rows freeze early while everything below keeps changing, much as Wolfram describes.

**scene_03** — on screen: Five engines grow the same organism (about 7 s)

> We built the model in five engines. All five grow the same organism, cell for cell.

**scene_04** — on screen: Which is more beautiful? 225 (about 6 s)

> Then two hundred and twenty-five people chose the more beautiful of two forms.

**scene_05** — on screen: Evolved vs never-evolved, side by side (about 8 s)

> For a fair test, each evolved organism was paired with a rule nobody evolved, matched in lifetime, width and ink.

**scene_06** — on screen: 53.5%  47%  54% (about 8 s)

> Evolved forms barely beat matched, unevolved ones, fifty-three percent, and not at all in colour. Wolfram-like picks added little.

**scene_07** — on screen: Six image traits, less vs more (about 6 s)

> Holes, ragged edges, busy texture, colour, shape: each moved choices by a few points at most.

**scene_08** — on screen: Symmetric vs asymmetric: 90% (about 7 s)

> But symmetric organisms won nine times in ten, even against asymmetric ones that stood upright.

**scene_09** — on screen: Same organism morphing: 92.5% (about 8 s)

> Even for the same organism, mirrored, or with its symmetry broken, ninety-two percent chose the symmetric version.

**scene_10** — on screen: Earlier research, four studies (about 8 s)

> That fits decades of research: people tend to prefer symmetry, in patterns, shapes and faces. But not everyone, and not for every kind of image.

**scene_11** — on screen: Closing line over the gallery (about 9 s)

> Symmetry is built into these rules by the modeller. In our tests, people's choices tracked that design choice far more than evolution.

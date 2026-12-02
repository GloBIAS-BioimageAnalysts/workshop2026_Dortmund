# Cell Instance Segmentation — Handoff

## What this is

`segment_cells.py` is a standalone Python script for instance segmentation
of tubulin (green)-stained cells in `.tif` images. It is meant to be run
manually by the user with the `globias` micromamba environment
(`C:\Software\micromamba\envs\globias\python.exe`).

`DATA_FOLDER` and `OUTPUT_FOLDER` are defined as constants at the top of
the script:

```python
DATA_FOLDER = r"C:\path\to\globias\data"
OUTPUT_FOLDER = r"C:\path\to\globias\results\bio_claude_opus_5_5"
```

The script processes every `scene*.tif` file in `DATA_FOLDER` and writes
one output per input: for `sceneN.tif` it writes `sceneN_cells.tif` into
`OUTPUT_FOLDER`. `OUTPUT_FOLDER` is created if it doesn't already exist.

## Method

Segmentation uses **Cellpose-SAM** (`cellpose` package, version 4.1.1,
confirmed installed in the `globias` env with CUDA/GPU support available).
Cellpose-SAM is a generalist deep-learning whole-cell segmentation model.
It was chosen over a classic threshold+watershed pipeline because:

- The images are single-channel tubulin staining with no nuclear channel,
  so there are no reliable watershed seed points (no nucleus blobs to use
  as markers).
- Cells can touch, branch, and overlap in complex, non-convex shapes;
  Cellpose's flow-field instance representation handles this kind of
  topology better than distance-transform/watershed seeding, which tends
  to over- or under-split branching/thin structures.

Pipeline per image:

1. Read the image with `tifffile` (grayscale, `uint16`).
2. Run `CellposeModel.eval()` with `channels=None` (single grayscale
   channel, no second channel) and `diameter=None` (Cellpose estimates
   the typical cell diameter automatically from the image).
3. The returned `masks` array is a label image: background = 0, each
   detected cell = a unique integer id (1, 2, 3, ...).
4. Count cells as `masks.max()` and print it to the console per image.
5. Cast the label image down to the smallest unsigned-int dtype that can
   hold the max label (`uint8` / `uint16` / `uint32`) and write it with
   `tifffile.imwrite`.

## Parameters

Exposed as constants near the top of the script in case the segmentation
needs tuning for images other than the example (`scene1.tif`):

- `USE_GPU = True` — set to `False` to force CPU inference
- `DIAMETER = None` — fix to a pixel value if auto-estimation is wrong/unstable
- `FLOW_THRESHOLD = 0.4` — higher = more permissive mask shapes (more objects kept)
- `CELLPROB_THRESHOLD = 0.0` — lower = more/bigger detected objects
- `MIN_SIZE = 15` — minimum object size in pixels; smaller objects are discarded

## Dependencies

`numpy`, `tifffile`, `cellpose` (and its own dependency `torch`). All
confirmed present in `C:\Software\micromamba\envs\globias`.
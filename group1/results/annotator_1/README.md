# Tubulin cell segmentation

Instance segmentation of HeLa cells from a single tubulin channel (AF488, green).
The images have no nucleus stain. Each cell gets its own integer ID.

## Result

| Image | Cells | Complete | Touch the border |
|---|---|---|---|
| scene1 | 11 | 5 | 6 |
| scene2 | 14 | 7 | 7 |
| scene3 | 14 | 8 | 6 |
| scene4 | 12 | 6 | 6 |
| **Total** | **51** | 26 | 25 |

The count includes cells that the image border cuts. The column `touches_border`
in `results/cell_measurements.csv` marks these cells. If you want only whole
cells, filter that column.

## Input data

- Four single-plane 16-bit TIFF files, 512 x 512 pixels.
- Pixel size 0.4151 micron, from the TIFF resolution tag (2.408867 pixels per micron).
- Source: `hela_prolongdiamond_dapi_tubulin-af488_mitochondria-af568_40x.czi`, scenes 1 to 4.
- The scene files hold the tubulin channel only.

## Pipeline

The script is `scripts/segment_tubulin.py`. It has five steps.

### 1. Read the image

Read the raw 16-bit plane. The pipeline does no denoising, no background
subtraction, and no contrast stretch before segmentation. Cellpose normalizes
each image internally with a 1 to 99 percentile stretch.

### 2. Segment with Cellpose-SAM

The model is `cpsam`, the default model of Cellpose 4. It is a generalist model
that predicts cell outlines from texture, not from a nucleus marker. This fits
tubulin data, because the dense perinuclear tubulin cage marks the cell center
and the thin microtubule bundles mark the cell edge.

Parameters:

| Parameter | Value | Reason |
|---|---|---|
| `diameter` | `None` | Cellpose-SAM is scale free. The image stays at native resolution. |
| `augment` | `True` | Eight-fold flip and rotate averaging. This stabilizes the boundaries. |
| `flow_threshold` | `0.4` | Default. It rejects masks with an inconsistent flow field. |
| `cellprob_threshold` | `0.0` | Default. It sets how far a mask grows into dim cytoplasm. |

The model separates cells that touch. It does this with a per-pixel flow field
that points to one center per cell. Two cells that share a border therefore get
two separate labels, even where their tubulin signal is continuous.

### 3. Remove debris

Delete every object below 300 pixels (52 square micron). A HeLa cell covers 300
to 1700 square micron, so an object of this size is debris or an out-of-focus
particle. This step removed one object, a 146 pixel speck in the background of
scene2. It kept every border fragment, because the smallest true fragment is
614 pixels.

### 4. Renumber the labels

Renumber the remaining objects from 1 to N with no gaps. Background stays 0.

### 5. Write the output

Write the label mask, an overlay for visual control, and two CSV tables.

## Output files in `results/`

| File | Content |
|---|---|
| `sceneN_labels.tif` | 16-bit instance mask. 0 is background. 1 to N are the cells. ImageJ-readable, with the pixel size. |
| `sceneN_overlay.png` | The raw image with colored masks, yellow outlines, and the cell ID. |
| `cell_counts.csv` | One row per image: cell count, complete cells, border cells, removed objects. |
| `cell_measurements.csv` | One row per cell: area, centroid, equivalent diameter, solidity, mean tubulin intensity, border flag. |
| `summary.json` | The total count and all parameters. |

## How to run

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv numpy scipy scikit-image tifffile matplotlib imageio "cellpose>=4,<5"
.venv/bin/python scripts/segment_tubulin.py
```

Options:

```bash
.venv/bin/python scripts/segment_tubulin.py --input "data/scene*.tif" --outdir results --min-area 300
```

The run takes about 20 seconds for four images on an Apple Silicon GPU (MPS).
Cellpose downloads the `cpsam` weights on the first run.

## Validation

Three checks support the count.

1. **Unassigned signal.** A threshold at the background median plus four robust
   standard deviations marks all tubulin signal. After segmentation, no
   connected unassigned region larger than 600 pixels remains in any image. No
   cell is missed.
2. **Parameter stability.** The count was tested over 16 combinations of
   `diameter` (auto, 80, 110, 140), `augment`, and `cellprob_threshold` (0.0,
   -1.0). The count varied by at most one cell per image. The variation came
   only from small border fragments.
3. **Visual control.** Each overlay was inspected. Cells that touch, and cells
   that overlap with their processes, are split correctly.

## A classical alternative, and why it was rejected

A first version used a classical pipeline:

1. Median and Gaussian denoising.
2. Background flattening with a large Gaussian.
3. A hysteresis threshold from the Otsu level.
4. Seeds from the h-maxima of the strongly smoothed image, one per
   perinuclear region.
5. A seeded watershed on the inverted smoothed intensity.

The script is `scripts/classical.py`. It fails on this data for two reasons.
The tubulin intensity falls by a factor of ten from the perinuclear cage to the
cell edge, so no single threshold holds both. The mask then covers only the
bright core and loses the thin processes. Also, the h-maxima seeds split some
single cells in two, because a large cell can have two bright regions.

Use this script only as a no-deep-learning reference. The Cellpose result in
`results/` is the one to use.

## Notes and limits

- The masks are 2D. The source data is a 14-plane z-stack. The scene files are
  single planes, so a cell with a part outside the plane is incomplete.
- Border cells are included in the count. Filter `touches_border` to drop them.
- A thin tubulin streak at the top of scene1 stays unassigned. It is below the
  600 pixel check limit and does not change the count.

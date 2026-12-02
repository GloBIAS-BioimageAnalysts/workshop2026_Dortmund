# Cell instance masks: tubulin scenes

Instance segmentation of the four tubulin (green channel) images in the parent
folder `scenes/` (`scene1.tif` … `scene4.tif`).

## Contents

| File | Cells |
|---|---|
| `scene1_mask.tif` | 11 |
| `scene2_mask.tif` | 15 |
| `scene3_mask.tif` | 14 |
| `scene4_mask.tif` | 12 |
| **Total** | **52** |

Each mask is a 512 × 512 `uint16` label image: background = 0 and each cell has
its own ID, numbered 1, 2, 3 … with no gaps.

## Input

- 512 × 512 single-channel `uint16` images. They show tubulin staining only,
  with no nuclear marker.
- The images are noisy. Some cells stand alone and others touch through
  processes or larger contacts. Some cells are cut off by the image border.

## Method

- **Tool:** Cellpose-SAM (`cpsam`, the default model in Cellpose 4.2.1), run on
  a GPU in the conda environment `/g/cba/miniconda3/envs/bia`.
- **Input to the model:** the raw images, with no preprocessing.
- **Parameters:**
  - `diameter=None`
  - `flow_threshold=0.4` (default)
  - `cellprob_threshold=-1.5`. The default is 0.0. Lowering it makes the masks
    reach the faint tubulin at the cell edges. The cell count was the same at
    both values.
- **Post-processing:** none. Cellpose already numbers the labels with no gaps.
- **Checking:** cell outlines were drawn over each image and inspected by eye.
  Touching cells are split along sensible boundaries.

```python
from cellpose import models
import tifffile, numpy as np

model = models.CellposeModel(gpu=True)  # cpsam
img = tifffile.imread("scene1.tif")
masks, _, _ = model.eval(img, diameter=None, flow_threshold=0.4, cellprob_threshold=-1.5)
tifffile.imwrite("scene1_mask.tif", masks.astype(np.uint16))
```

## Known limitations

- **scene1:** at the top border (around x ≈ 400), a thin protrusion from a cell
  that is mostly outside the image was not given a label.
- **Partial cells at the border:** these are included, and some are small (for
  example, a 263-pixel label at the top of scene2). Remove small labels that
  touch the border if you only want whole cells.
- These masks come from the model only and have not been corrected by hand.

Created 2026-11-04.

# Tubulin cell instance segmentation

Date: 2026-11-04.

Input directory: `/path/to/GloBIAS_workshop/scenes_codex/`.
The supplied path `/wrong/path/...` did not exist; the four scene TIFFs were found under `/path/to/...`.

## Output and counts

Each `sceneN_labels.tif` is a 512 x 512 single-channel uint16 label image aligned pixel-for-pixel with its input. Background is 0; object IDs are consecutive integers 1 through N, restarting in each image. These are instance masks, not binary masks, probabilities, RGB masks, or outlines. Display using a categorical label LUT in Fiji or as a Labels layer in napari; standard grayscale display may look almost black. Original input images were not modified.

Counts below are segmented cell-like objects, including predicted border fragments, not a verified biological cell census.

| Image | Objects (IDs 1-N) | Objects touching border | Objects not touching border |
|---|---:|---:|---:|
| scene1.tif | 11 | 5 | 6 |
| scene2.tif | 14 | 6 | 8 |
| scene3.tif | 14 | 6 | 8 |
| scene4.tif | 12 | 6 | 6 |
| Total | 51 | 23 | 28 |

## Procedure

1. Read each original TIFF as its native uint16 2D intensity image. All four inputs are grayscale, so no RGB green-channel extraction was necessary. No nuclear channel was used.
2. Apply pretrained Cellpose-SAM (`cpsam`, local weights `/home/user/.cellpose/models/cpsam`) to each image independently. This model predicts cell probability and per-instance spatial flows, allowing adjacent foreground regions to receive different IDs rather than treating each connected foreground region as a cell.
3. Run 2D inference at original resolution, with Cellpose percentile normalization enabled (default 1st/99th percentiles), diameter=None (no diameter-based rescaling), flow_threshold=0.4, cellprob_threshold=0.0, min_size=100 pixels, batch_size=4; other settings are library defaults. Run on CPU with float32 model weights (`use_bfloat16=False`) and 8 PyTorch threads.
4. Visually inspect predicted contours and IDs over contrast-adjusted input images. Contrast adjustment was only for review, not an additional segmentation preprocessing step. No manual boundary edits were applied.
5. Save native instance labels as uint16 TIFFs; check dimensions, integer dtype, presence of background 0, consecutive IDs, and counts. Border-touching instances were retained. No postprocessing by foreground connected components was used to decide cell identity.

## Limitations and interpretation

These masks are automated estimates, not ground truth. Tubulin alone does not uniquely resolve cell identity where branches cross, cells overlap, or boundaries are weak. A 2D integer label image assigns each pixel to at most one cell: it cannot represent two overlapping cells at the same pixel or recover hidden boundaries. Thin branches can be omitted or assigned to the wrong cell; small edge tips may be missed, and disconnected fragments can be counted separately. The minimum area threshold also excludes small predictions. Border counts indicate masks touching the frame, not independently verified partial-cell counts. Absence of nuclear staining prevents an independent nucleus-based count. Review ambiguous contacts and edge fragments before quantitative biological use. Counts in the table describe the saved masks exactly.

The existing label files in the parent workshop directory were not used as training data, segmentation inputs, or ground truth.

## Reproduction

Environment Python: `/path/to/conda_envs/cellposesam_ipykernel/bin/python`.

Versions: Cellpose 4.1.1; PyTorch 2.2.1; NumPy 1.24.4; tifffile 2023.2.28.

Core inference for each input:

```python
import torch, tifffile, numpy as np
from cellpose import models

torch.set_num_threads(8)
model = models.CellposeModel(
    gpu=False, use_bfloat16=False,
    pretrained_model='/home/user/.cellpose/models/cpsam')
image = tifffile.imread(input_path)
labels, _, _ = model.eval(
    image, diameter=None, normalize=True, flow_threshold=0.4,
    cellprob_threshold=0.0, min_size=100, batch_size=4)
tifffile.imwrite(output_path, labels.astype(np.uint16),
                 photometric='minisblack', metadata={'axes': 'YX'})
```

Output TIFFs preserve the pixel grid; no physical pixel-size calibration is encoded. Input scene1 reports approximately 0.415 micrometers/pixel, but physical calibration was not needed for segmentation.

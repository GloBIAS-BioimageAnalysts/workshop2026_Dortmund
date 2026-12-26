# Cell Instance Segmentation — Handoff

## What this is

`segment_cells.py` is a standalone Python script that performs instance segmentation of cells in `.tif` images. It is meant to be run manually by the user; it was not executed as part of producing this handoff beyond a syntax check.

`DATA_FOLDER` and `OUTPUT_FOLDER` are defined as constants at the top of the script:

```py
DATA_FOLDER = r"C:\path\to\globias\data"
OUTPUT_FOLDER = r"C:\path\to\globias\results\cs_claude_opus_5_5"
```

The script processes every `*.tif` / `*.tiff` file in `DATA_FOLDER` and writes one output per input: for `sceneN.tif` it writes `sceneN_cells.tif` into `OUTPUT_FOLDER`. Both folders are created if they don't already exist.

## Method

For each image:

1. **Denoise** with a Gaussian filter (`skimage.filters.gaussian`) to suppress the speckle noise visible in the raw images.  
2. **Threshold** the smoothed image with a global Otsu threshold (`skimage.filters.threshold_otsu`) to get a foreground/background mask.  
3. **Clean up the mask**: morphological closing (`skimage.morphology.closing`) to bridge small gaps in the noisy cell texture, then `remove_small_objects` to drop noise speckles.  
4. **Fill holes** (`scipy.ndimage.binary_fill_holes`) so that cells with a dim interior (e.g. a dimmer nucleus region in the middle of a brighter cytoplasm) are represented as solid, hole-free objects rather than rings.  
5. **Separate touching cells**: compute the Euclidean distance transform of the foreground mask, smooth it slightly, and find local maxima (`skimage.feature.peak_local_max`) to use as one seed per cell body. Thin branches that extend from a cell toward/into a neighbor don't carry their own distance-transform peak, so they stay attached to their parent cell instead of being split into separate objects or merged into the neighbor.  
6. **Marker-controlled watershed** (`skimage.segmentation.watershed`), restricted to the foreground mask, grows each seed into its full cell footprint, splitting cells that are touching or overlapping.  
7. **Per-label hole filling** is reapplied as a safety net after watershed, then regions are relabeled to a compact `1..N` id range.  
8. Border-touching objects are **kept** — the mask is never cleared at the image border.  
9. The result is saved as an **8-bit label image** (`uint8`) with `tifffile.imwrite`: background \= 0, each cell \= a unique id `1..N` within that image.

### 8-bit id limit

An 8-bit image can only encode 255 distinct non-zero ids. If a given image segments into more than 255 objects, the script keeps the 255 largest objects and drops the smallest excess ones, emitting a `warnings.warn(...)` message naming how many were dropped. This did not occur on the one example image (`scene1.tif`, \~11 cells) but is handled defensively for the other three images.

## Parameters

Tuned by eye against `scene1.tif` (512×512, cells roughly 80–150 px in diameter). They're exposed as constants near the top of the script in case the other three images need different values:

- `GAUSSIAN_SIGMA = 2.0` — denoising strength before thresholding  
- `CLOSING_RADIUS = 3` — morphological closing disk radius  
- `MIN_OBJECT_SIZE = 300` — px, drops noise speckles after thresholding  
- `DISTANCE_SMOOTH_SIGMA = 2.0` — smooths the distance map before peak finding  
- `MIN_MARKER_DISTANCE = 25` — px, minimum separation between cell seeds  
- `MIN_FINAL_OBJECT_SIZE = 150` — px, drops tiny spurious watershed fragments

## Dependencies

`numpy`, `scipy`, `scikit-image`, `tifffile`.

&nbsp;
# Cell instance segmentation

This folder contains the results of running `segment_cells.py` on `scene1.tif` through `scene4.tif` on 2026-11-04. The inputs are 512 × 512, single-channel, uint16 images. The original images were not modified.

## Files and results

| Input | Output mask | Instances |
| --- | --- | ---: |
| scene1.tif | scene1_mask.tif | 12 |
| scene2.tif | scene2_mask.tif | 15 |
| scene3.tif | scene3_mask.tif | 15 |
| scene4.tif | scene4_mask.tif | 15 |

Each mask is a 512 × 512 unsigned 8-bit integer TIF. Zero means background; consecutive values 1 through N identify individual objects. IDs are local to each image and do not identify matching cells across images. These are label images: display them with a categorical color lookup table to distinguish adjacent IDs.

`segmentation_qc.png` shows the original images beside colored segmentation overlays, with IDs printed near object centroids. `segment_cells.py` is the executable source.

## Method and exact parameters

The method uses NumPy, scikit-image, tifffile, and SciPy; Matplotlib generates the QC image. It does not use a trained model, manual cell annotations, or the contents of `masks_biologist/`.

1. Smooth the image with a Gaussian filter, sigma **1.3 pixels**, preserving the intensity scale.
2. Estimate background from pixels at or below the smoothed image's 50th percentile: background is their median, and noise is **1.4826 × median absolute deviation**.
3. Compute an Otsu threshold for bright cell bodies. Set the foreground threshold to the larger of **background + 6 × noise** and **0.55 × Otsu threshold**.
4. Close the foreground with a radius-**2-pixel** disk, fill enclosed holes, and remove connected components smaller than **60 pixels**.
5. Build cell markers by thresholding at the Otsu threshold, filling holes, opening with a radius-**4-pixel** disk, and removing marker components smaller than **80 pixels**. Each connected marker receives an ID.
6. For foreground components without a marker, place one marker at the maximum of the Euclidean distance transform. Discard such components smaller than **250 pixels** unless they touch the image border.
7. Run marker-controlled watershed on the **negative foreground distance transform**, restricted to the foreground, with watershed lines enabled. This separates touching regions according to their markers and shape.
8. Fill holes independently in each instance, assigning only unoccupied pixels; relabel consecutively and save as uint8. Reject results with more than **255 instances** instead of allowing integer overflow.

No convex hull is applied, so concave outlines and detected branches can remain. Border components are not cleared. However, the initial 60-pixel filter also applies at the border, so extremely small border fragments can be removed.

## Checks performed

The script reread every output TIF and verified that it is uint8 and exactly matches the generated mask. For each nonzero ID it checked that the object is a single connected component under scikit-image's default 2-D connectivity (8-connected), and that binary hole filling does not change it. All four outputs passed these checks.

The QC overlays were visually inspected during parameter adjustment. An initial version merged several neighboring cells and split some branches; the final version uses brighter cell-body markers and a higher foreground threshold. Automated checks establish file integrity and label topology, not biological segmentation accuracy. There was no quantitative comparison against reference annotations.

## How to review

Open `segmentation_qc.png` for an overview, then inspect the original and label TIF together in an image viewer using a categorical label display. Check touching cell bodies, crossing branches, dim extensions, and truncated border objects. Adjacent cells must have different nonzero IDs; a dark grayscale appearance alone does not indicate an empty mask.

Thresholding can miss faint branches or include bright background. Multiple body markers can split one cell, and a shared marker can merge cells. A single-channel 2-D image cannot unambiguously assign overlapping branches to their source cells. Small residual fragments can also receive their own IDs, including border fragments. Counts above are algorithm outputs, not independently verified biological cell counts.

## Rerun

The execution environment used was `/home/user/mtoc_env/bin/python`, with scikit-image 0.22.0. Required packages are `numpy scipy scikit-image tifffile matplotlib`.

From this folder:

```bash
/home/user/mtoc_env/bin/python segment_cells.py .
```

To write a new review run into a separate directory:

```bash
/home/user/mtoc_env/bin/python segment_cells.py . --output-dir ./review_run
```

The script processes top-level `*.tif` files whose names do not end in `_mask`; it does not recurse into subfolders. It overwrites matching output mask filenames and `segmentation_qc.png` in the output directory. Algorithm parameters are defined in the `segment()` function.

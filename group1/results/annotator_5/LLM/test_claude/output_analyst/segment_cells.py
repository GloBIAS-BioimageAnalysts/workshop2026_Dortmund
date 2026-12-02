#!/usr/bin/env python3
"""Instance segmentation of tubulin-stained cells (no nuclear marker).

Classical pipeline built on scikit-image, tifffile and numpy:
  1. Denoise with a Gaussian filter.
  2. Foreground mask = smoothed image above (background level + k * background noise),
     then cleaned (remove specks, fill holes).
  3. Seeds = h-maxima of a strongly smoothed image (the bright perinuclear
     tubulin of each cell), so that one seed lands in each cell body.
  4. Marker-controlled watershed on the inverted, lightly smoothed intensity,
     restricted to the foreground, separates touching cells along the dim
     contact lines.
  5. Per-cell post-processing: fill holes, keep the largest connected piece,
     remove tiny objects; objects touching the image border are kept.
  6. Relabel 1..N and save as uint8 TIF.

Usage:  python segment_cells.py <input_dir> <output_dir>
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from scipy import ndimage as ndi
from skimage import filters, measure, morphology, segmentation

# ---- parameters (pixels, for 512x512 images) --------------------------------
SIGMA_DENOISE = 2.0      # Gaussian sigma for the foreground mask
K_NOISE = 4.0            # threshold = background median + K_NOISE * robust std
SIGMA_SEED = 8.0         # Gaussian sigma for seed detection
SEED_H = 0.2             # h-maxima height, as fraction of the foreground intensity range
SIGMA_WATERSHED = 3.0    # Gaussian sigma of the intensity surface flooded by the watershed
MIN_CELL_AREA = 150      # smaller objects are discarded
MIN_HOLE_AREA = 2000     # holes up to this size are filled in the foreground


def robust_background(img):
    """Median and robust std of the background (darkest half of the pixels)."""
    dark = img[img < np.percentile(img, 50)]
    med = np.median(dark)
    mad = np.median(np.abs(dark - med)) * 1.4826
    return med, mad


def foreground_mask(img):
    smooth = filters.gaussian(img, SIGMA_DENOISE, preserve_range=True)
    bg, sd = robust_background(smooth)
    fg = smooth > bg + K_NOISE * sd
    fg = morphology.binary_opening(fg, morphology.disk(2))
    fg = morphology.remove_small_objects(fg, MIN_CELL_AREA)
    fg = morphology.remove_small_holes(fg, MIN_HOLE_AREA)
    return fg


def seed_markers(img, fg):
    """One marker per cell: significant maxima (h-maxima) of the strongly
    smoothed tubulin signal, i.e. the bright perinuclear region of each cell.
    Requiring a minimum height h avoids several seeds in elongated cells."""
    smooth = filters.gaussian(img, SIGMA_SEED, preserve_range=True)
    smooth[~fg] = smooth[fg].min()
    h = SEED_H * np.ptp(smooth[fg])
    peaks = morphology.h_maxima(smooth, h).astype(bool) & fg
    markers = measure.label(peaks)
    # every foreground component without a seed gets one (its own region)
    comp = measure.label(fg)
    unseeded = np.setdiff1d(np.unique(comp[fg]), np.unique(comp[markers > 0]))
    nxt = markers.max() + 1
    for c in unseeded:
        markers[comp == c] = nxt
        nxt += 1
    return markers


def postprocess(labels):
    out = np.zeros_like(labels)
    nxt = 1
    for r in measure.regionprops(labels):
        sl = r.slice
        obj = labels[sl] == r.label
        # keep the largest connected piece only
        cc = measure.label(obj)
        if cc.max() > 1:
            obj = cc == (np.argmax(np.bincount(cc.ravel())[1:]) + 1)
        obj = ndi.binary_fill_holes(obj)
        if obj.sum() < MIN_CELL_AREA:
            continue
        region = out[sl]
        region[obj & (region == 0)] = nxt
        nxt += 1
    return out


def segment(img):
    img = img.astype(np.float32)
    fg = foreground_mask(img)
    markers = seed_markers(img, fg)
    surface = filters.gaussian(img, SIGMA_WATERSHED, preserve_range=True)
    labels = segmentation.watershed(-surface, markers, mask=fg)
    labels = postprocess(labels)
    labels, _, _ = segmentation.relabel_sequential(labels)
    if labels.max() > 255:
        raise ValueError("More than 255 objects: cannot store as uint8")
    return labels.astype(np.uint8)


def main(in_dir, out_dir):
    in_dir, out_dir = Path(in_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in sorted(in_dir.glob("scene*.tif")):
        lab = segment(tifffile.imread(f))
        tifffile.imwrite(out_dir / f"{f.stem}_mask.tif", lab)
        print(f"{f.name}: {lab.max()} cells")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])

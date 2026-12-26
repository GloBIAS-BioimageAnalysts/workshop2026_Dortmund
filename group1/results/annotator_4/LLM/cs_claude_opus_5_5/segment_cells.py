"""
Instance segmentation of noisy fluorescence-microscopy cell images.

Pipeline (per image):
  1. Denoise with a Gaussian filter.
  2. Global Otsu threshold to separate cell signal from background.
  3. Morphological closing + small-object removal to clean up speckle noise.
  4. Fill holes so cell interiors (e.g. dim nucleus regions) are solid.
  5. Euclidean distance transform of the foreground mask.
  6. Local-maxima detection on a smoothed distance map to seed one marker
     per cell body (this is what separates touching cells, while thin
     branches - which never carry their own distance-transform peak -
     stay attached to their parent cell instead of being split off).
  7. Marker-controlled watershed, restricted to the foreground mask, to
     grow each marker into its full cell footprint (including branches
     that touch/overlap neighboring cells).
  8. Per-label hole filling as a final safety net.
  9. Save as an 8-bit instance label image (background = 0, cells = 1..N).

Border-touching cells are kept (the mask is never cleared at the border).

Dependencies: numpy, scipy, scikit-image, tifffile.
"""

import os
import glob
import warnings

import numpy as np
import tifffile
from scipy import ndimage as ndi
from skimage.filters import gaussian, threshold_otsu
from skimage.morphology import closing, disk, remove_small_objects
from skimage.feature import peak_local_max
from skimage.segmentation import watershed

# ----------------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------------
DATA_FOLDER = r"C:\path\to\globias\data"
OUTPUT_FOLDER = r"C:\path\to\globias\results\cs_claude_opus_5_5"

# Pipeline parameters (tuned on scene1.tif, 512x512 fluorescence images with
# ~80-150 px diameter cells; adjust if cell size / pixel size differs).
GAUSSIAN_SIGMA = 2.0            # denoising strength before thresholding
CLOSING_RADIUS = 3              # disk radius for morphological closing
MIN_OBJECT_SIZE = 300           # px; drops noise speckles after thresholding
DISTANCE_SMOOTH_SIGMA = 2.0     # smooths the distance map before peak finding
MIN_MARKER_DISTANCE = 25        # px; minimum separation between cell seeds
MIN_FINAL_OBJECT_SIZE = 150     # px; drops tiny spurious watershed fragments


def segment_image(img):
    """Run the full segmentation pipeline on a single 2D image array.

    Returns a uint8 label image (0 = background, 1..N = individual cells).
    """
    img = img.astype(np.float64)

    # 1-2. Denoise + global threshold.
    smooth = gaussian(img, sigma=GAUSSIAN_SIGMA, preserve_range=True)
    thr = threshold_otsu(smooth)
    mask = smooth > thr

    # 3. Clean up the binary mask.
    mask = closing(mask, disk(CLOSING_RADIUS))
    mask = remove_small_objects(mask, min_size=MIN_OBJECT_SIZE)

    # 4. Fill holes (e.g. dim nucleus regions inside a cell) so cells are solid.
    mask = ndi.binary_fill_holes(mask)
    mask = remove_small_objects(mask, min_size=MIN_OBJECT_SIZE)

    if not mask.any():
        return np.zeros(img.shape, dtype=np.uint8)

    # 5-6. Distance transform + marker seeding for touching-cell separation.
    distance = ndi.distance_transform_edt(mask)
    distance_smooth = gaussian(distance, sigma=DISTANCE_SMOOTH_SIGMA, preserve_range=True)

    coords = peak_local_max(
        distance_smooth,
        min_distance=MIN_MARKER_DISTANCE,
        labels=mask,
        exclude_border=False,
    )
    markers_mask = np.zeros(mask.shape, dtype=bool)
    markers_mask[tuple(coords.T)] = True
    markers, _ = ndi.label(markers_mask)

    # 7. Marker-controlled watershed restricted to the foreground mask.
    labels = watershed(-distance_smooth, markers, mask=mask)

    # Drop tiny spurious fragments that can appear at watershed boundaries.
    labels = remove_small_objects(labels, min_size=MIN_FINAL_OBJECT_SIZE)

    # 8. Per-label hole filling (safety net): each watershed region is
    #    filled independently, so filling one cell's interior holes can
    #    never bleed into a neighboring cell's region.
    filled_labels = np.zeros(labels.shape, dtype=labels.dtype)
    for lbl in np.unique(labels):
        if lbl == 0:
            continue
        obj_mask = ndi.binary_fill_holes(labels == lbl)
        filled_labels[obj_mask] = lbl
    labels = filled_labels

    # Relabel to a compact, contiguous 1..N range (remove_small_objects and
    # the hole-filling step above can leave gaps in the id sequence).
    labels, num_labels = ndi.label(labels > 0, structure=np.ones((3, 3)))

    if num_labels > 255:
        warnings.warn(
            f"{num_labels} objects found but only 255 IDs fit in an 8-bit "
            f"image; the {num_labels - 255} smallest objects will be dropped."
        )
        sizes = ndi.sum(np.ones_like(labels), labels, index=np.arange(1, num_labels + 1))
        order = np.argsort(sizes)[::-1]  # largest first
        keep_ids = set((order[:255] + 1).tolist())
        remap = np.zeros(num_labels + 1, dtype=np.int32)
        new_id = 1
        for old_id in range(1, num_labels + 1):
            if old_id in keep_ids:
                remap[old_id] = new_id
                new_id += 1
        labels = remap[labels]

    return labels.astype(np.uint8)


def main():
    os.makedirs(DATA_FOLDER, exist_ok=True)
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    tif_paths = sorted(glob.glob(os.path.join(DATA_FOLDER, "*.tif")) +
                        glob.glob(os.path.join(DATA_FOLDER, "*.tiff")))

    if not tif_paths:
        print(f"No .tif files found in {DATA_FOLDER}")
        return

    for path in tif_paths:
        name = os.path.splitext(os.path.basename(path))[0]
        img = tifffile.imread(path)

        if img.ndim > 2:
            # Use the first channel/plane if the file isn't a plain 2D image.
            img = np.squeeze(img)
            if img.ndim > 2:
                img = img[0]

        labels = segment_image(img)

        out_path = os.path.join(OUTPUT_FOLDER, f"{name}_cells.tif")
        tifffile.imwrite(out_path, labels, dtype=np.uint8)
        print(f"{name}: {labels.max()} cells -> {out_path}")


if __name__ == "__main__":
    main()

"""
Instance segmentation of tubulin (green) stained cells.

For every file "sceneN.tif" found in DATA_FOLDER, this script segments
individual cells (instance segmentation: cell 1 gets label 1, cell 2 gets
label 2, etc. - not just foreground/background) and writes the resulting
label image to OUTPUT_FOLDER as "sceneN_cells.tif".

Segmentation is done with Cellpose-SAM (cellpose>=4), which is a generalist
whole-cell segmentation model that works well on single-channel cytoplasmic/
filamentous stains (such as tubulin) even without a nuclear channel, and can
separate touching/branching cells.

Run with:
    C:\\Software\\micromamba\\envs\\globias\\python.exe segment_cells.py
"""

import glob
import os

import numpy as np
import tifffile
from cellpose import models

# ---------------------------------------------------------------------------
# Configuration - change these two paths as needed
# ---------------------------------------------------------------------------
DATA_FOLDER = r"C:\path\to\globias\data"
OUTPUT_FOLDER = r"C:\path\to\globias\results\bio_claude_opus_5_5"

# Cellpose parameters (tune here if segmentation is too greedy / too strict)
USE_GPU = True
DIAMETER = None          # None = let Cellpose-SAM estimate the cell diameter automatically
FLOW_THRESHOLD = 0.4      # higher = more permissive mask shapes
CELLPROB_THRESHOLD = 0.0  # lower = more (and bigger) detected objects
MIN_SIZE = 15             # minimum object size in pixels, smaller objects are discarded


def main():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)

    image_paths = sorted(glob.glob(os.path.join(DATA_FOLDER, "scene*.tif")))
    if not image_paths:
        print(f"No 'scene*.tif' files found in {DATA_FOLDER}")
        return

    model = models.CellposeModel(gpu=USE_GPU)

    for image_path in image_paths:
        name = os.path.splitext(os.path.basename(image_path))[0]
        img = tifffile.imread(image_path)

        masks, flows, styles = model.eval(
            img,
            channels=None,
            diameter=DIAMETER,
            flow_threshold=FLOW_THRESHOLD,
            cellprob_threshold=CELLPROB_THRESHOLD,
            min_size=MIN_SIZE,
        )

        n_cells = int(masks.max())
        print(f"{name}: {n_cells} cells")

        # use the smallest unsigned int dtype that can hold all the labels
        if n_cells <= np.iinfo(np.uint8).max:
            masks = masks.astype(np.uint8)
        elif n_cells <= np.iinfo(np.uint16).max:
            masks = masks.astype(np.uint16)
        else:
            masks = masks.astype(np.uint32)

        out_path = os.path.join(OUTPUT_FOLDER, f"{name}_cells.tif")
        tifffile.imwrite(out_path, masks)
        print(f"  saved -> {out_path}")


if __name__ == "__main__":
    main()

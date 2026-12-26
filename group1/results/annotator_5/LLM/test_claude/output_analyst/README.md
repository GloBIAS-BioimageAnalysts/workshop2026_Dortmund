# Cell instance masks: classical pipeline

Instance segmentation of the four tubulin images in the parent folder
`scenes/` (`scene1.tif` … `scene4.tif`). The pipeline uses scikit-image,
tifffile and numpy, plus `scipy.ndimage` for the distance transform and hole
filling. It uses no deep learning.

## Contents

| File | What it is |
|---|---|
| `segment_cells.py` | The segmentation script |
| `scene1_mask.tif` … `scene4_mask.tif` | Label masks |

| Image | Cells | Touching the border |
|---|---|---|
| scene1 | 12 | 8 |
| scene2 | 15 | 8 |
| scene3 | 15 | 9 |
| scene4 | 11 | 5 |
| **Total** | **53** | |

Mask format: 512 × 512 `uint8` TIF. Background is 0, and cells are numbered
1 to N within each image, with no gaps.

These properties were checked on the saved files:
- No cell contains holes.
- Each cell is a single connected piece.
- Touching cells have different IDs.
- Cells touching the image border are kept.

## Run

```
python3 segment_cells.py /path/to/GloBIAS_workshop/scenes /path/to/GloBIAS_workshop/scenes/masks_analyst
```

The masks were made with Python 3 and scikit-image 0.25.2.

## Method

1. **Denoise.** A Gaussian blur with σ = 2 reduces the noise.
2. **Foreground.** A pixel counts as cell if it is brighter than the background
   level by at least 4 times the background noise. Both values are estimated
   robustly from the darkest half of the pixels. This threshold is low enough
   to include the faint tubulin at the cell edges. The mask is then cleaned:
   an opening with a disk of radius 2, removal of objects smaller than 150 px,
   and filling of holes up to 2000 px.
3. **One seed per cell.** The image is blurred strongly (σ = 8), and the bright
   region around each nucleus becomes that cell's seed. The seeds are h-maxima:
   a peak only counts if it rises at least 0.2 × the foreground intensity range
   above its surroundings. This stops long cells from getting several seeds.
   A foreground region that gets no seed becomes a cell of its own.
4. **Split touching cells.** A marker-controlled watershed runs on the inverted
   image, blurred with σ = 3, and is restricted to the foreground. Each seed
   grows outward until it meets a neighbour, so touching cells and branches are
   separated along the dim lines where they meet.
5. **Clean up each cell.** Each cell keeps only its largest connected piece,
   its holes are filled, and objects under 150 px are dropped. The labels are
   then renumbered to 1..N and saved as `uint8`.

All parameters are at the top of `segment_cells.py`.

## Tuning and validation

There is no hand-made ground truth. The parameters were tuned against the
Cellpose-SAM masks in `../masks_biologist` and checked by eye on outline
overlays.

- **First version.** Seeds were placed at local maxima of the blurred image
  combined with the distance to the background. This split long cells into
  several pieces, giving 80 cells against 52 in Cellpose.
- **Final version.** With h-maxima seeds, a noise factor of 4 for the
  foreground threshold, and a σ = 3 watershed surface, 51 of the 52 Cellpose
  cells have a matching cell (overlap IoU > 0.5, mean IoU ≈ 0.85). The
  foreground overlap with Cellpose is 0.87–0.92 per image.

| Image | This pipeline | Cellpose |
|---|---|---|
| scene1 | 12 | 11 |
| scene2 | 15 | 15 |
| scene3 | 15 | 14 |
| scene4 | 11 | 12 |

## Known limitations

- **Two extra edge pieces.** This pipeline labels two cell fragments at the
  image border that Cellpose missed: at the top of scene1 (x ≈ 400) and the
  top-right of scene3.
- **One missed cell.** In scene4, a small partial cell on the left border
  (around y ≈ 374, about 970 px) is merged into the cell below it, because it
  has no bright region of its own to seed it. Lowering the seed height (h)
  would separate it but would bring back the over-splitting of long cells.
- **Rough outlines.** Cell edges are rougher than Cellpose's, because there is
  no shape model smoothing them.
- **Tuned for these images.** The parameters fit these four 512 × 512 images.
  Images with a different pixel size or cell density will probably need
  `SIGMA_SEED`, `SEED_H` and `K_NOISE` adjusted.

Created 2026-11-04.

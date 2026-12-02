"""Segment noisy 2-D fluorescence cells; background=0, instances=1..255.

Run: python segment_cells.py INPUT_DIRECTORY [--output-dir OUTPUT_DIRECTORY]
Requires numpy, scipy, scikit-image, tifffile (matplotlib for the QC overlay).
"""
import argparse
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
import tifffile
from skimage import filters, morphology, segmentation, measure, color


def segment(image):
    if image.ndim != 2:
        raise ValueError(f'Expected a 2-D image, got {image.shape}')
    smooth = filters.gaussian(image.astype(float), sigma=1.3, preserve_range=True)
    # Estimate the noise floor from the darker half of the field.
    dark = smooth[smooth <= np.percentile(smooth, 50)]
    background = np.median(dark)
    noise = 1.4826 * np.median(np.abs(dark - background))
    body_threshold = filters.threshold_otsu(smooth)
    threshold = max(background + 6 * noise, .55 * body_threshold)
    foreground = smooth > threshold
    foreground = morphology.binary_closing(foreground, morphology.disk(2))
    foreground = ndi.binary_fill_holes(foreground)
    foreground = morphology.remove_small_objects(foreground, min_size=60)
    distance = ndi.distance_transform_edt(foreground)
    # Thick body cores avoid treating thin branches as additional cells.
    bodies = ndi.binary_fill_holes(smooth > body_threshold)
    cores = morphology.binary_opening(bodies, morphology.disk(4))
    cores = morphology.remove_small_objects(cores, min_size=80)
    markers = measure.label(cores)
    # Retain thin and truncated cells without a large core, including borders.
    components = measure.label(foreground)
    for region in measure.regionprops(components):
        coords = region.coords
        if not np.any(markers[coords[:, 0], coords[:, 1]]):
            touches_border = np.any((coords == 0) | (coords == np.array(image.shape) - 1))
            if region.area < 250 and not touches_border:
                foreground[coords[:, 0], coords[:, 1]] = False
                continue
            k = np.argmax(distance[coords[:, 0], coords[:, 1]])
            markers[tuple(coords[k])] = markers.max() + 1
    labels = segmentation.watershed(-distance, markers, mask=foreground,
                                    watershed_line=True)
    # Fill each object independently, without overwriting another instance.
    for value in range(1, int(labels.max()) + 1):
        filled = ndi.binary_fill_holes(labels == value)
        labels[filled & (labels == 0)] = value
    labels, _, _ = segmentation.relabel_sequential(labels)
    if labels.max() > 255:
        raise ValueError('More than 255 cells: cannot represent unique IDs in uint8')
    return labels.astype(np.uint8)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input_dir', type=Path)
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args()
    output = args.output_dir or args.input_dir
    output.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in args.input_dir.glob('*.tif')
                   if not p.stem.endswith('_mask'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(len(files), 2, figsize=(12, 6 * len(files)), squeeze=False)
    for row, path in enumerate(files):
        image = tifffile.imread(path)
        labels = segment(image)
        dest = output / f'{path.stem}_mask.tif'
        tifffile.imwrite(dest, labels, photometric='minisblack', metadata={'axes': 'YX'})
        reread = tifffile.imread(dest)
        assert reread.dtype == np.uint8 and np.array_equal(reread, labels)
        for value in np.unique(labels)[1:]:
            obj = labels == value
            assert measure.label(obj).max() == 1, (path.name, value, 'disconnected')
            assert np.array_equal(ndi.binary_fill_holes(obj), obj), (path.name, value, 'hole')
        low, high = np.percentile(image, [1, 99.7])
        gray = np.clip((image.astype(float) - low) / (high - low), 0, 1)
        axes[row, 0].imshow(gray, cmap='gray')
        axes[row, 1].imshow(color.label2rgb(labels, image=gray, bg_label=0, alpha=.35))
        for region in measure.regionprops(labels):
            y, x = region.centroid
            axes[row, 1].text(x, y, str(region.label), color='yellow', fontsize=8)
        axes[row, 0].set_title(path.name)
        axes[row, 1].set_title(f'{int(labels.max())} instances')
        for ax in axes[row]:
            ax.axis('off')
        print(f'{dest}: {int(labels.max())} cells; uint8; connectivity and holes checked', flush=True)
    fig.tight_layout()
    fig.savefig(output / 'segmentation_qc.png', dpi=130)
    plt.close(fig)


if __name__ == '__main__':
    main()

# 2026 GloBIAS Workshop Benchmarking - Group 1

This project compares cell segmentations made by hand with segmentations made by
LLM coding agents. It was put together for the GloBIAS workshop with all members from Group 1.

Team members did two things on the same four images:

1. **Manual annotation.** They drew a label image of the cells by hand, using
   napari or FIJI.
2. **LLM segmentation.** They gave an LLM agent (for example Claude Code or
   Codex) two shared prompts, and the agent wrote and ran its own segmentation
   pipeline:
   - a **biologist** prompt, written the way a biologist would describe the task
   - an **analyst / expert** prompt, written the way an image analyst would
     describe it (some folders call this one `cs` or `expert`)

The `exploration/` notebook then measures how much the segmentations agree
(IoU), both between annotators and between manual and LLM results.

## Repository layout

```
data/           input images (4 scenes)
results/        one folder per team member, with manual and LLM segmentations
exploration/    analysis notebook, pixi environment, and exported IoU tables
presentation/   workshop slides and the figures used in them
```

### `data/`

`scene1.tif` to `scene4.tif` are single 2D planes: **channel 2, middle z-plane**
of scenes 1 to 4 from this Zenodo dataset: https://doi.org/10.5281/zenodo.17235949

### `results/`

There is one folder per annotator: `annotator_1` to `annotator_5`.
Each folder usually contains:

- `manual/`: hand-drawn label images, one per scene
- `LLM/`: label images from the LLM runs, one per scene and prompt. Many also
  include the script the agent wrote, QC overlays, and the agent's notes
  (`README.md` / `HANDOFF.md`).
- `README.md`: that person's notes on tools, models, and observations

File names and folder structure differ from person to person. Check each
person's `README.md` for details such as which model they used and how they
annotated.

### `exploration/`

- `main.ipynb`: the Jupyter notebook that loads all segmentations and computes IoUs
- `output/`: the exported tables
  - `iou_human_variability.csv`: IoU between annotators' manual segmentations
  - `iou_human_variability_summary.csv`: summary statistics of the table above
  - `iou_prompts.csv`: IoU between manual annotations and the biologist/expert
    prompt results
  - `iou_prompts_summary.csv`: summary statistics of the table above
- `pixi.toml` / `pixi.lock`: the environment definition

### `presentation/`

- `workshop_group1.pptx`: the Group 1 slides presented at the workshop
- `screenshots/`: figures and animations used in the slides, such as the
  manual annotations, manual and LLM uncertainty, the majority-vote ground
  truth, and the biologist vs. expert prompt comparison

## How to run the exploration

### Installation

1. Install pixi from <https://pixi.prefix.dev/>.
2. Go to the `exploration/` folder. pixi installs everything else the first time
   you run a task. The environment is set up for Linux and Windows.

### Run it

Open the notebook in JupyterLab to work with the code:

```bash
cd exploration
pixi run start
```

Or render the notebook to static PDF and HTML files to read the code and results:

```bash
cd exploration
pixi run render
```

This writes `main.pdf` and `main.html` to `exploration/`.

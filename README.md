# FiberQuant

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24630709.svg)](https://doi.org/10.5281/zenodo.24630709)

FiberQuant provides reference-fiber information retrieval, feature entry,
two-level assisted identification, and result archiving for traditional
handmade-paper fibers. This repository also contains the separate scripts and
input data used for regular-expression quantification, PCA, and MCA in the paper.

## Download the application

Download [FiberQuant.exe](https://github.com/VincentLee1221/FiberQuant/releases/download/v8-2026-12-03-datafix/FiberQuant.exe)
from the [current distribution](https://github.com/VincentLee1221/FiberQuant/releases/tag/v8-2026-12-03-datafix).
The executable and source archive are also available from
[Zenodo](https://doi.org/10.5281/zenodo.24630709).

The application starts in **English**. The language button switches to Chinese.
Python is not required for the executable. The build has been checked on
64-bit Windows 11; other operating systems have not been validated for it.

## Repository contents

| Directory | Contents |
| --- | --- |
| `02_Source` | Application source, English-named image resources, dependencies, launch and build scripts. |
| `03_Analysis` | Quantification, PCA, corrected/uncorrected MCA, a portable runner, and input data. |
| `03_Analysis/data` | English reading tables and preserved inputs for reproducing the coding and analyses. |

`01_Software` is the local executable directory. The executable is distributed as
a Release asset rather than committed to Git. No personal history, test output,
build cache, or manuscript is included in the public source archive.

## Run the source

Install Python 3.12 with Tkinter. In `02_Source`, run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.venv\Scripts\python.exe FiberQuant.py
```

Keep `images`, `fiber_app.ico`, and `fiber_icon_256.png` beside the source.
`run_source.cmd` launches it with the Python launcher. To build the Windows
executable in an activated environment:

```powershell
python -m PyInstaller --noconfirm --distpath ../01_Software --workpath build_cache FiberQuant.spec
```

The source retains Chinese internal reference keys and optional Chinese interface
strings for compatibility. Comments, docstrings, public filenames, and primary
usage instructions are in English. These localization changes do not alter the
feature codes, MCA models, or candidate-ranking calculations.

## Reproduce the paper analyses

In `03_Analysis`, run:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_analysis.py --step all
```

The runner reads `data` and writes `outputs`. It verifies that the regenerated
33-reference feature matrix equals the archived matrix. Use `--step
quantification`, `pca`, `mca`, or `raw_mca` for one stage. Plots and console messages
are English by default. Add `--language both` for optional Chinese plots; these
require a supported CJK font.

The scripts can also run individually. Paths are relative to their directory,
rather than to the author's Desktop. `export_readable_data.py` regenerates the
English reading tables from the existing translations and feature codes without
launching the application.

## Read the data in English

| File in `03_Analysis/data` | Purpose |
| --- | --- |
| `reference_descriptions_en.csv` | English display descriptions, dimensions, scientific names, and classes for 33 references. |
| `reference_features_en.csv` | The 33 × 16 feature codes with English labels and reference names. |
| `diagnostic_features_en.csv` | Four diagnostic associated-cell features for nine local references. |
| `feature_dictionary.csv` | English feature identifiers, original source-column keys, and allowed codes. |
| `fiber_name_mapping.csv` | English/scientific names, original Chinese keys, and English image filenames. |
| `source_descriptions_zh.xlsx` | Preserved Chinese descriptions used by the regular-expression rules. |
| `coded_features.xlsx` | Preserved coded matrix with the original column keys used by analysis scripts. |

English descriptions are the application's existing display translations. They
are reading aids, not replacement inputs to the Chinese regular expressions.
The workbooks and Chinese mapping keys are intentionally preserved: translating
matching strings would change computational inputs. All 528 feature codes and
all 36 diagnostic codes in the English tables match the preserved matrices.

## Checked results and scope

- PCA: 43.8% cumulative variance in the first two components and 57.4% in the first three.
- Global MCA: 38.1% raw inertia in the first two dimensions; 86.4% corrected inertia in the first two and 94.2% in the first three.
- Local paper MCA: nine references and 20 features; 97.1% corrected inertia in the first two dimensions.

The paper's local analysis uses all 20 features. The application's local model
screens its input and retains 11. Candidate distances use three dimensions, while
plots display two. Reference reprojection and software examples do not establish
identification accuracy for independent paper samples.

The English distribution retains the maintenance fix for Level-2 Top-3 fields in
batch-history Excel export. Reprojection, bilingual interface, image-resource,
PDF/Excel, and analysis checks were repeated after reorganization. These checks
do not constitute fresh-machine or cross-platform compatibility testing.

## Citation and version history

### Reference-data correction 2026-12-03

In `03_Analysis/data/source_descriptions_zh.xlsx`, the maximum and minimum
widths of the non-widened end region of Japanese gampi were corrected to
23.6 and 8.6 micrometres, respectively. These two dimensions are not inputs
to the feature-coding rules. The 33 x 16 coded matrix, analysis scripts,
application source, micrographs, and Windows executable are unchanged.

Please cite the archived version used:

> Li, L. (2026). *FiberQuant: Software and analysis code for handmade-paper fiber characterization and two-level assisted identification* (Version v8-2026-12-03-datafix) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24630709

Software author: Linfeng Li. Acknowledgments: Xiaohui Yi, Yiming Yang, and Bin Han.

The [earlier distribution](https://doi.org/10.5281/zenodo.24630085) remains
available for traceability. The DOI for all versions is
[10.5281/zenodo.24630084](https://doi.org/10.5281/zenodo.24630084).

## Materials and rights

Reference descriptions and micrographs derive from Yi (2022), *Microscopic Atlas
of Plant Fibers of Ancient Chinese Paper and Traditional Handmade Paper*.
The depositor has confirmed permission to publish the included photographs and
descriptions. Third-party materials retain their applicable rights.

Copyright (C) 2026 Linfeng Li. All rights reserved. Public availability does not
grant additional permission to modify or redistribute the software, code, data,
photographs, or descriptions.

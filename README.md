# FiberQuant

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24630085.svg)](https://doi.org/10.5281/zenodo.24630085)

FiberQuant provides reference-fiber information retrieval, regular-expression
feature coding, PCA/MCA analysis, and two-level assisted identification for
traditional handmade-paper fibers. The source repository contains the desktop application source and the separate
scripts used for the paper analyses. The Windows executable is provided separately
as a Release asset.

## Contents

| Directory | Contents |
| --- | --- |
| [Software download (Releases)](https://github.com/VincentLee1221/FiberQuant/releases/tag/v8-2026-11-28) | Windows executable and SHA-256 checksum. |
| `02 软件源码` | Desktop application source, image resources, dependency lists, and build configuration. |
| `03 论文分析代码` | Quantification, PCA, corrected/uncorrected MCA scripts, input workbooks, and a portable runner. |

The Chinese source directory names mean **software source** and **paper analysis
code**, respectively. Keep the resource directories alongside
their source files. No visitor history or personal runtime records are included.

## Desktop application

Download [FiberQuant.exe](https://github.com/VincentLee1221/FiberQuant/releases/download/v8-2026-11-28/FiberQuant.exe)
from the [paper-version Release](https://github.com/VincentLee1221/FiberQuant/releases/tag/v8-2026-11-28).
The executable was built for 64-bit Windows; Python is not required.
The current local build was checked on Windows 11. Other operating systems have
not been validated for the executable.

To run the source, install Python 3.12 with Tkinter and open a terminal in
`02 软件源码`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.venv\Scripts\python.exe FiberQuant.py
```

The window title and release filenames use **FiberQuant**. The underlying desktop
version is V8, with a maintenance fix dated 2026-11-28 for Level-2 candidate fields
in batch history Excel export. The fix does not change the numerical models.

## Reproduce the paper analyses

Open a terminal in `03 论文分析代码`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe run_analysis.py --step all
```

The runner reads `输入数据` (input data) and writes `运行结果` (outputs). Use
`--step quantification`, `pca`, `mca`, or `raw_mca` to run one part. Chinese labels
require an available supported CJK font. The preserved individual scripts contain
their original paths; use the runner for portable execution.

## Checked numerical results

- Quantification: 33 reference fibers and 16 coded features; all 528 feature values
  match the paper's supplementary matrix.
- PCA: 43.8% cumulative variance in the first two components; 57.4% in the first three.
- Global MCA: 38.1% raw inertia in the first two dimensions; after Benzécri correction,
  86.4% in the first two and 94.2% in the first three.
- Local paper MCA: nine references and 20 features, with 97.1% corrected inertia in
  the first two dimensions.

The paper's local analysis uses all 20 features. The desktop application's local
model applies its own variance screening and retains 11. These configurations are
documented separately in the manuscript. Candidate distances are computed in three
dimensions; plots display two. Reference reprojection and software regression
checks do not establish identification accuracy for independent paper samples.

## Citation and materials

Reference descriptions and micrographs derive from Yi (2022), *Microscopic Atlas
of Plant Fibers of Ancient Chinese Paper and Traditional Handmade Paper*.
The author has confirmed permission to publish the included reference photographs
and descriptions with this project. Third-party materials retain their applicable
rights. Copyright (C) 2026 Linfeng Li. All rights reserved. Public availability does
not grant additional permission to modify or redistribute the software, code,
data, photographs, or descriptions.

## Versioned archive and citation

The source code, reference resources, paper-analysis scripts, and Windows
executable for **v8-2026-11-28** are archived in
[Zenodo](https://doi.org/10.5281/zenodo.24630085).
The source archive corresponds to release commit
`166a3ce72af86187cb44329c5bde0be95430d338`; later README and citation updates do
not change the archived software or numerical results.

Please cite the specific archived version used:

> Li, L. (2026). *FiberQuant: Software and analysis code for handmade-paper fiber characterization and two-level assisted identification* (Version v8-2026-11-28) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.24630085

Software author: Linfeng Li. Acknowledgments: Xiaohui Yi, Yiming Yang, and Bin Han.

The DOI for all archived versions is
[10.5281/zenodo.24630084](https://doi.org/10.5281/zenodo.24630084).
Use the version DOI above when reproducing the paper's materials.

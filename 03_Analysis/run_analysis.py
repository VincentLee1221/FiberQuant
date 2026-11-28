"""Run preserved paper scripts with local input/output paths; calculations unchanged."""
from pathlib import Path
import argparse
import ast
import shutil
import os

ROOT = Path(__file__).resolve().parent
SCRIPTS = {
    'quantification': '01_quantify_features.py',
    'pca': '02_pca.py',
    'mca': '03_mca_corrected.py',
    'raw_mca': '04_mca_uncorrected.py',
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step', choices=['all', *SCRIPTS], default='all')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'outputs')
    parser.add_argument('--language', choices=['en', 'zh', 'both'], default='en')
    args = parser.parse_args()
    os.environ['FIBERQUANT_PLOT_LANGUAGE'] = args.language
    output = args.output_dir.resolve()
    inputs = output / 'working_data'
    inputs.mkdir(parents=True, exist_ok=True)
    for name in ['source_descriptions_zh.xlsx', 'coded_features.xlsx']:
        original = ROOT / 'data' / name
        destination = inputs / name
        if original.resolve() == destination.resolve():
            raise RuntimeError('Output must not overwrite the archived input data.')
        shutil.copy2(original, destination)
    steps = list(SCRIPTS) if args.step == 'all' else [args.step]
    for step in steps:
        script = ROOT / SCRIPTS[step]
        folder = output / ('raw_mca' if step == 'raw_mca' else 'figures')
        folder.mkdir(parents=True, exist_ok=True)
        replacements = {
            'INPUT_DIR': str(inputs), 'OUTPUT_DIR': str(folder),
            'file_path': str(inputs / 'source_descriptions_zh.xlsx'),
            'output_path': str(inputs / 'coded_features.xlsx'),
        }
        tree = ast.parse(script.read_text(encoding='utf-8-sig'))
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                name = node.targets[0]
                if isinstance(name, ast.Name) and name.id in replacements:
                    node.value = ast.Constant(replacements[name.id])
        ast.fix_missing_locations(tree)
        print('Running:', script.name)
        exec(compile(tree, str(script), 'exec'), {'__name__': '__main__', '__file__': str(script)})
        if step == 'quantification':
            import pandas as pd
            generated = pd.read_excel(inputs / 'coded_features.xlsx')
            reference = pd.read_excel(ROOT / 'data' / 'coded_features.xlsx')
            pd.testing.assert_frame_equal(generated, reference, check_dtype=False)
            print('Verified: regenerated matrix matches the archived reference.')
    print('Output:', output)

if __name__ == '__main__':
    main()

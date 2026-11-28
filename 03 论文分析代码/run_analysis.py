"""Run preserved paper scripts with local input/output paths; calculations unchanged."""
from pathlib import Path
import argparse
import ast
import shutil

ROOT = Path(__file__).resolve().parent
SCRIPTS = {
    'quantification': 'Regularexpression.py',
    'pca': '02_PCA_图2.py',
    'mca': '03_MCA_Benzecri_图3和图4.py',
    'raw_mca': '04_MCA未修正_附图1.py',
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--step', choices=['all', *SCRIPTS], default='all')
    parser.add_argument('--output-dir', type=Path, default=ROOT / '运行结果')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    inputs = output / '临时输入'
    inputs.mkdir(parents=True, exist_ok=True)
    for name in ['纤维信息.xlsx', '定量转换结果.xlsx']:
        original = ROOT / '输入数据' / name
        destination = inputs / name
        if original.resolve() == destination.resolve():
            raise RuntimeError('Output must not overwrite the archived input data.')
        shutil.copy2(original, destination)
    steps = list(SCRIPTS) if args.step == 'all' else [args.step]
    for step in steps:
        script = ROOT / SCRIPTS[step]
        folder = output / ('未修正MCA图件' if step == 'raw_mca' else '图件')
        folder.mkdir(parents=True, exist_ok=True)
        replacements = {
            'INPUT_DIR': str(inputs), 'OUTPUT_DIR': str(folder),
            'file_path': str(inputs / '纤维信息.xlsx'),
            'output_path': str(inputs / '定量转换结果.xlsx'),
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
            generated = pd.read_excel(inputs / '定量转换结果.xlsx')
            reference = pd.read_excel(ROOT / '输入数据' / '定量转换结果.xlsx')
            pd.testing.assert_frame_equal(generated, reference, check_dtype=False)
            print('Verified: regenerated matrix matches the archived reference.')
    print('Output:', output)

if __name__ == '__main__':
    main()

"""Convert the lab's tab-separated exports to lossless, unmapped CSV tables."""

import argparse
import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXPORT_COLUMNS = {
    '2d': ('Run_nr', 'Time', 'Alpha', 'Delta_Pb', 'P_bar', 'T', 'rpm', 'rho',
           *(f'P{i:03}' for i in range(1, 114))),
    '3d': ('Run_nr', 'Time', 'Alpha', 'Delta_Pb', 'P_bar', 'T', 'Fx', 'Fy',
           'Fz', 'rpm', 'Rho'),
}


def read_export(path, model):
    lines = [(number, line) for number, line in enumerate(
        path.read_text(encoding='utf-8-sig').splitlines(), 1) if line.strip()]
    if len(lines) < 3:
        raise ValueError(f'{path}: expected two header lines and measurement rows')
    fields = lambda line: tuple(cell.strip() for cell in line.split('\t'))
    columns = fields(lines[0][1])
    units = fields(lines[1][1])
    if columns != EXPORT_COLUMNS[model] or len(units) != len(columns):
        raise ValueError(f'{path}: unexpected columns or units header')
    rows = []
    for number, line in lines[2:]:
        row = fields(line)
        if len(row) != len(columns) or any(not cell for cell in row):
            raise ValueError(f'{path}:{number}: missing or extra fields')
        rows.append(row)
    return columns, units, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'data/raw/acquisition')
    parser.add_argument('--output', type=Path, default=ROOT/'data/raw/acquisition/converted')
    args = parser.parse_args()
    data = {}
    for model in EXPORT_COLUMNS:
        source = args.input/model/f'raw_{model.upper()}_data.txt'
        data[model] = (source, *read_export(source, model))
    targets = [args.output/f'raw_{model.upper()}_data.csv' for model in data]
    units_path = args.output/'recorded_units.json'
    for path in [*targets, units_path]:
        if path.exists():
            parser.error(f'{path} already exists. Choose an unused output directory.')
    args.output.mkdir(parents=True, exist_ok=True)
    units_by_file = {}
    for target, (source, columns, units, rows) in zip(targets, data.values(), strict=True):
        with target.open('x', encoding='utf-8', newline='') as output:
            writer = csv.writer(output)
            writer.writerow(columns)
            writer.writerows(rows)
        units_by_file[target.name] = {'source': source.name, 'columns': dict(zip(columns, units, strict=True))}
        print(f'{target}: {len(rows)} rows')
    with units_path.open('x', encoding='utf-8') as output:
        json.dump(units_by_file, output, indent=2)
        output.write('\n')


if __name__=='__main__':
    main()

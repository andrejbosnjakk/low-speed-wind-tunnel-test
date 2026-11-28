"""Map the 27 November lab exports into the analysis inputs."""
import argparse
import csv
import json
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

import numpy as np

from prepare_tunnel_exports import read_export
from windtunnel.importers import read_xflr5_cp_graph, read_xflr5_cp_operating_point
from windtunnel.pipeline import SCHEMAS


ROOT = Path(__file__).resolve().parents[1]
NS = {'x': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}


def probe_map(path):
    with ZipFile(path) as book:
        strings_xml = ElementTree.fromstring(book.read('xl/sharedStrings.xml'))
        strings = [''.join(node.itertext()) for node in strings_xml.findall('x:si', NS)]
        sheet = ElementTree.fromstring(book.read('xl/worksheets/sheet1.xml'))
    cells = {}
    for cell in sheet.findall('.//x:sheetData/x:row/x:c', NS):
        value = cell.findtext('x:v', namespaces=NS)
        if value is not None:
            cells[cell.attrib['r']] = strings[int(value)] if cell.get('t') == 's' else value
    taps = [(cells[f'A{n}'], 'upper' if n <= 27 else 'lower',
             float(cells[f'B{n}']) / 100, float(cells[f'C{n}']) / 100) for n in range(3, 52)]
    total = [(cells[f'E{n}'], float(cells[f'F{n}']) / 1000) for n in range(3, 50)]
    static = [(cells[f'H{n}'], float(cells[f'I{n}']) / 1000) for n in range(3, 15)]
    if ([p[0] for p in taps + total + static] !=
            [f'P{i:03}' for i in [*range(1, 97), *range(98, 110)]] or
            (cells['K3'], cells['K4']) != ('P097', 'P110')):
        raise ValueError('Workbook channel order does not match the verified field layout')
    if any(np.any(np.diff([p[1] for p in probes]) <= 0) for probes in (total, static)):
        raise ValueError('Wake probe positions must increase strictly')
    return taps, total, static


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    root = parser.parse_args().root
    acquisition = root/'data/raw/acquisition'
    raw = root/'data/raw/3d'
    taps, total, static = probe_map(acquisition/'2d/SLT practical coordinates.xlsx')
    total_y = np.array([p[1] for p in total])
    static_y = np.array([p[1] for p in static])
    overlap = np.union1d(total_y[(total_y >= static_y[0]) & (total_y <= static_y[-1])], static_y)
    if overlap[0] < total_y[0] or overlap[-1] > total_y[-1]:
        raise ValueError('Static probes extend beyond the total-pressure grid')
    tables = {name: [] for name in ('runs', 'surface', 'wake', 'balance')}
    for model, count in [('2d', 39), ('3d', 31)]:
        columns, _, rows = read_export(acquisition/model/f'raw_{model.upper()}_data.txt', model)
        if len(rows) != count or [int(row[0]) for row in rows] != list(range(1, count+1)):
            raise ValueError(f'Unexpected {model} run sequence')
        for row in rows:
            r = dict(zip(columns, row, strict=True))
            number = int(r['Run_nr'])
            run_id = f'{model}_{number:02}'
            if model == '2d':
                sweep = 'up' if number <= 17 else ('turnaround' if number <= 19 else 'down')
                pt_wall, ps_wall, datum = r['P097'], r['P110'], 'scanner'
                for channel, side, x, z in taps:
                    tables['surface'].append([run_id, side, x, z, r[channel], channel])
                pts = np.interp(overlap, total_y, [float(r[p[0]]) for p in total])
                pss = np.interp(overlap, static_y, [float(r[p[0]]) for p in static])
                tables['wake'].extend([run_id, y, pt, ps] for y, pt, ps in zip(overlap, pts, pss, strict=True))
            else:
                sweep = 'up' if number <= 20 else 'down'
                pt_wall, ps_wall, datum = '', '', 'unavailable'
                # Zero additional tare is the as-exported convention. Moment is unavailable.
                tables['balance'].append([run_id, r['Fy'], r['Fx'], '', 0, 0, '', r['Fz']])
            tables['runs'].append([run_id, model, r['Alpha'], r['T'], float(r['P_bar'])*100,
                                   r['Delta_Pb'], pt_wall, ps_wall, sweep, datum, r['Time'], r[columns[7] if model == '2d' else 'Rho']])
    headers = {'runs': ['pressure_datum', 'time', 'reported_density_kg_m3'],
               'surface': ['channel'], 'wake': [], 'balance': ['unidentified_fz_n']}
    cp_graph = root/'xflr5/polars/Cp_Re0.213_alpha4_Graph.csv'
    cp_rows = read_xflr5_cp_graph(cp_graph) if cp_graph.is_file() else []
    for export in sorted((cp_graph.parent/'Wind_tunnel_test').glob('sd6060-Re170000-alpha*-opp.txt')):
        cp_rows.extend(read_xflr5_cp_operating_point(export))
    if cp_rows:
        tables['numerical_cp'] = cp_rows
        headers['numerical_cp'] = []
    config_path = root/'scripts/config/project.json'
    paths = [*(raw/f'{name}.csv' for name in tables), config_path]
    if any(p.exists() for p in paths):
        raise FileExistsError('An analysis input or local configuration already exists. Preserve it before regenerating.')
    config = json.loads((root/'scripts/config/project.example.json').read_text(encoding='utf-8'))
    config['balance']['axes'] = 'wind'
    config['balance']['notes'] = 'Working assumption: Fy lift, Fx drag, as exported, with no additional tare or support correction. Fz unidentified.'
    config['linear_fit_alpha_deg'] = [-2, 6]
    config['experimental_notes'] = [
        '3D balance uses the agreed wind-axis interpretation, with no additional tare or support correction. No verified pitching moment.',
        '2D scanner pressures are on a common scanner datum. 3D reference total and static pressure were unavailable.',
        'Wake drag integrates only the shared 43.5–175.5 mm probe coverage. Inspect the edge checks before interpreting it.',
        'The common pre-stall fit uses the increasing sweeps from -2 to 6 degrees.',
    ]
    if cp_graph.is_file():
        config['experimental_notes'].append('The 4-degree XFLR5 Cp comparison uses Re 170,000 from the export header.')
    raw.mkdir(parents=True,exist_ok=True)
    for name, rows in tables.items():
        with (raw/f'{name}.csv').open('x', encoding='utf-8', newline='') as out:
            writer = csv.writer(out)
            writer.writerow(SCHEMAS[name]+headers[name])
            writer.writerows(rows)
    with config_path.open('x', encoding='utf-8') as out:
        json.dump(config, out, indent=2)
        out.write('\n')
    print('Prepared ' + ', '.join(f'{len(rows)} {name}' for name, rows in tables.items()))


if __name__ == '__main__':
    main()

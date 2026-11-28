"""Convert XFOIL / XFLR5 / AVL output into rows of data/raw/3d/numerical_polar.csv.

The solvers still have to be run by hand; this only transcribes their output.
Moment convention: XFLR5 reports Cm about the CoG/reference point and AVL about Xref.
Set those to the quarter chord (x = 0.04 m for c = 0.16 m) before running, or cm_c4 is wrong.
"""
import csv
import math
import re
from pathlib import Path

# Exact header names (case-sensitive: XFLR5 wing polars contain both 'CL' (lift) and 'Cl' (roll)).
COLUMN_NAMES = {'alpha': ['alpha'], 'cl': ['CL'], 'cd': ['CD'], 'cdi': ['CDi'], 'cm_c4': ['Cm', 'CM']}


def parse_table(path):
    """XFOIL polar (pacc), XFLR5 foil or wing polar text/CSV export."""
    lines = Path(path).read_text(errors='ignore').splitlines()
    try:
        i = next(n for n, l in enumerate(lines) if l.strip().lower().startswith('alpha'))
    except StopIteration:
        raise ValueError(f'{path}: no header line starting with "alpha"')
    split = (lambda line: [cell.strip() for cell in next(csv.reader([line]))]) if ',' in lines[i] else str.split
    header = split(lines[i])
    index = {}
    for key, names in COLUMN_NAMES.items():
        index[key] = next((header.index(n) for n in names if n in header), None)
    if index['alpha'] is None or index['cl'] is None:
        raise ValueError(f'{path}: need alpha and CL columns, header was {header}')
    rows = []
    for number, line in enumerate(lines[i + 1:], i + 2):
        tokens = split(line)
        if not tokens or not tokens[0] or set(tokens[0])=={'-'}:
            continue
        try:
            values = {k: float(tokens[j]) if j is not None and j < len(tokens) and tokens[j] else None
                      for k,j in index.items()}
        except ValueError as exc:
            raise ValueError(f'{path}:{number}: invalid coefficient') from exc
        rows.append(values)
    if not rows:
        raise ValueError(f'{path}: no numeric rows found')
    return rows


def parse_avl(path):
    """One or more AVL total-force dumps (OPER -> FT), concatenated in one file."""
    text = Path(path).read_text(errors='ignore')
    number = r'(-?\d+\.?\d*(?:[eE][-+]?\d+)?)'
    rows = []
    for block in re.split(r'(?=Alpha\s*=)', text)[1:]:
        get = lambda name: (lambda m: float(m.group(1)) if m else None)(re.search(name + r'\s*=\s*' + number, block))
        rows.append({'alpha': get('Alpha'), 'cl': get('CLtot'), 'cd': get('CDtot'),
                     'cdi': get('CDind'), 'cm_c4': get('Cmtot')})
    rows = [r for r in rows if r['alpha'] is not None and r['cl'] is not None]
    if not rows:
        raise ValueError(f'{path}: no AVL "Alpha = ... CLtot = ..." blocks found')
    return rows


def import_polar(source, fmt, solver, model, regime, reynolds, target, *, quarter_chord=True):
    """Append converted rows to target numerical_polar.csv (created with header if missing)."""
    from .pipeline import SCHEMAS

    if model not in ('2d', '3d'):
        raise ValueError('model must be 2d or 3d')
    if not reynolds or not math.isfinite(reynolds) or reynolds <= 0:
        raise ValueError('Give the Reynolds number the solver was run at')
    rows = parse_avl(source) if fmt == 'avl' else parse_table(source)
    for row in rows:
        if any(row[key] is None or not math.isfinite(row[key]) for key in ('alpha','cl','cd')):
            raise ValueError('Each polar row needs finite alpha, lift and drag')
        if any(value is not None and not math.isfinite(value) for value in row.values()):
            raise ValueError('Polar coefficients must be finite')
    angles = [row['alpha'] for row in rows]
    if len(set(angles)) != len(angles):
        raise ValueError('Duplicate angles in source polar')
    target = Path(target)
    new = not target.exists() or target.stat().st_size == 0
    if not new:
        with target.open(newline='',encoding='utf-8-sig') as fh:
            existing = csv.DictReader(fh)
            for row in existing:
                if (row['solver'],row['model'],row['regime'],float(row['reynolds'])) == (solver,model,regime,reynolds) and float(row['alpha_deg']) in angles:
                    raise ValueError('This solver case already contains one or more of these angles')
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(SCHEMAS['numerical_polar'])
        for r in rows:
            w.writerow([solver, model, regime, reynolds, r['alpha'], r['cl'], r['cd'],
                        r['cm_c4'] if quarter_chord else '',
                        '' if r['cdi'] is None else r['cdi']])
    return len(rows)


def read_xflr5_cp_graph(path):
    """Read paired viscous/inviscid series, using metadata from the graph header."""
    with Path(path).open(newline='',encoding='utf-8-sig') as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = [row for row in reader if any(cell.strip() for cell in row)]
    curves = []
    for i, field in enumerate(header[:-1]):
        if field.strip() != 'X':
            continue
        label = header[i+1]
        condition = re.search(r'Re=\s*([\d.eE+-]+)\s*-Alpha=\s*([+-]?[\d.]+)',label)
        if not condition:
            raise ValueError(f'{path}: missing Reynolds number or angle in {label!r}')
        reynolds,alpha = map(float,condition.groups())
        points = [(float(row[i]),float(row[i+1])) for row in rows if row[i].strip() and row[i+1].strip()]
        regime = 'inviscid' if 'inviscid' in label.lower() else 'viscous'
        curves.extend(_xflr5_cp_rows(path, points, regime, reynolds, alpha))
    if not curves:
        raise ValueError(f'{path}: no chordwise Cp series')
    return curves


def read_xflr5_cp_operating_point(path):
    """Read the inviscid and viscous Cp columns from a converged OpPoint export."""
    lines = Path(path).read_text(encoding='utf-8-sig').splitlines()
    condition = re.search(r'Alpha\s*=\s*([+-]?[\d.]+)\s*,\s*Re\s*=\s*([\d.eE+-]+)', '\n'.join(lines))
    if not condition:
        raise ValueError(f'{path}: missing operating point angle or Reynolds number')
    alpha, reynolds = map(float, condition.groups())
    header = next((i for i, line in enumerate(lines) if line.split() == ['x', 'Cpi', 'Cpv', 'Qi', 'Qv']), None)
    if header is None:
        raise ValueError(f'{path}: missing operating point pressure columns')
    points = [tuple(map(float, line.split()[:3])) for line in lines[header + 1:] if line.strip()]
    return [
        row
        for index, regime in ((1, 'inviscid'), (2, 'viscous'))
        for row in _xflr5_cp_rows(path, [(point[0], point[index]) for point in points], regime, reynolds, alpha)
    ]


def _xflr5_cp_rows(path, points, regime, reynolds, alpha):
    x_values = [x for x, _ in points]
    edge = x_values.index(min(x_values)) if x_values else 0
    if not (0 < edge < len(points) - 1 and x_values[edge] == 0 and x_values[0] == x_values[-1] == 1
            and all(a > b for a, b in zip(x_values[:edge], x_values[1:edge + 1]))
            and all(a < b for a, b in zip(x_values[edge:-1], x_values[edge + 1:]))):
        raise ValueError(f'{path}: expected upper TE→LE and lower LE→TE ordering')
    for side, branch in [('upper', points[:edge + 1]), ('lower', points[edge:])]:
        yield from (('XFLR5', regime, reynolds, alpha, side, x, cp) for x, cp in branch)

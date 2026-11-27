"""Convert XFOIL / XFLR5 / AVL output into rows of data/raw/3d/numerical_polar.csv.

The solvers still have to be run by hand; this only transcribes their output.
Moment convention: XFLR5 reports Cm about the CoG/reference point and AVL about Xref.
Set those to the quarter chord (x = 0.04 m for c = 0.16 m) before running, or cm_c4 is wrong.
"""
import csv
import re
from pathlib import Path

from .pipeline import SCHEMAS

# Exact header names (case-sensitive: XFLR5 wing polars contain both 'CL' (lift) and 'Cl' (roll)).
COLUMN_NAMES = {'alpha': ['alpha'], 'cl': ['CL'], 'cd': ['CD'], 'cdi': ['CDi'], 'cm_c4': ['Cm', 'CM']}


def parse_table(path):
    """XFOIL polar (pacc), XFLR5 foil or wing polar text/CSV export."""
    lines = Path(path).read_text(errors='ignore').splitlines()
    try:
        i = next(n for n, l in enumerate(lines) if l.strip().lower().startswith('alpha'))
    except StopIteration:
        raise ValueError(f'{path}: no header line starting with "alpha"')
    split = (lambda l: [t.strip() for t in l.split(',')]) if ',' in lines[i] else str.split
    header = split(lines[i])
    index = {}
    for key, names in COLUMN_NAMES.items():
        index[key] = next((header.index(n) for n in names if n in header), None)
    if index['alpha'] is None or index['cl'] is None:
        raise ValueError(f'{path}: need alpha and CL columns, header was {header}')
    rows = []
    for line in lines[i + 1:]:
        tokens = split(line)
        try:
            values = [float(t) for t in tokens if t != '']
        except ValueError:
            continue  # separator lines such as ------
        if len(values) <= index['cl']:
            continue
        rows.append({k: (values[j] if j is not None and j < len(values) else None) for k, j in index.items()})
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


def import_polar(source, fmt, solver, model, regime, reynolds, target):
    """Append converted rows to target numerical_polar.csv (created with header if missing)."""
    if model not in ('2d', '3d'):
        raise ValueError('model must be 2d or 3d')
    if not reynolds or reynolds <= 0:
        raise ValueError('Give the Reynolds number the solver was run at')
    rows = parse_avl(source) if fmt == 'avl' else parse_table(source)
    target = Path(target)
    new = not target.exists() or target.stat().st_size == 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('a', newline='', encoding='utf-8') as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(SCHEMAS['numerical_polar'])
        for r in rows:
            w.writerow([solver, model, regime, reynolds, r['alpha'], r['cl'], r['cd'], r['cm_c4'],
                        '' if r['cdi'] is None else r['cdi']])
    return len(rows)

import argparse
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description='AE2130-II analysis workspace')
    parser.add_argument('command',choices=['analyze','dashboard','demo','templates','import-polar'])
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--port',type=int,default=8765)
    g=parser.add_argument_group('import-polar (XFOIL/XFLR5/AVL output -> data/raw/3d/numerical_polar.csv)')
    g.add_argument('--file',type=Path,help='solver output file')
    g.add_argument('--format',choices=['table','avl'],default='table',
                   help='table: XFOIL pacc / XFLR5 polar export; avl: concatenated FT dumps')
    g.add_argument('--solver',help='label, e.g. XFLR5-LLT, XFLR5-VLM2, AVL, XFOIL')
    g.add_argument('--model',choices=['2d','3d'])
    g.add_argument('--regime',help='viscous or inviscid')
    g.add_argument('--reynolds',type=float)
    args=parser.parse_args()
    if args.command=='dashboard':
        from .dashboard import serve
        serve(args.root,args.port)
    elif args.command=='import-polar':
        from .importers import import_polar
        missing=[k for k in ('file','solver','model','regime','reynolds') if getattr(args,k) is None]
        if missing: parser.error('import-polar needs --'+', --'.join(missing))
        n=import_polar(args.file,args.format,args.solver,args.model,args.regime,args.reynolds,
                       args.root/'data/raw/3d/numerical_polar.csv')
        print(f'Appended {n} rows to data/raw/3d/numerical_polar.csv')
    elif args.command=='templates':
        from .pipeline import SCHEMAS
        folder=args.root/'data/templates'; folder.mkdir(parents=True,exist_ok=True)
        for name,columns in SCHEMAS.items():
            (folder/f'{name}.csv').write_text(','.join(columns)+'\n',encoding='utf-8')
        print(f'CSV headers ready in {folder}')
    else:
        if args.command=='demo':
            from .demo import make_demo
            result=make_demo(args.root,args.root/'data/processed/demo')
        else:
            from .pipeline import analyze
            result=analyze(args.root)
        print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()

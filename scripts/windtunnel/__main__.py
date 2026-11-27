import argparse
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description='AE2130-II analysis workspace')
    parser.add_argument('command',choices=['analyze','dashboard','demo','templates'])
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args()
    if args.command=='dashboard':
        from .dashboard import serve
        serve(args.root,args.port)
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

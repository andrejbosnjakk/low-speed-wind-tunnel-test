"""Loopback-only dashboard. Data and task state stay in this project folder."""
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import json
import mimetypes
import threading
from urllib.parse import unquote, urlparse
from .pipeline import analyze, SCHEMAS


def serve(root,port=8765):
    root=Path(root).resolve(); lock=threading.Lock()
    statefile=root/'scripts/config/progress.json'
    class Handler(BaseHTTPRequestHandler):
        def reply(self,value,status=200):
            body=json.dumps(value,allow_nan=False).encode()
            self.send_response(status); self.send_header('Content-Type','application/json')
            self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            path=unquote(urlparse(self.path).path)
            if path=='/api/state':
                cfg=json.loads((root/'scripts/config/project.json').read_text(encoding='utf-8'))
                statuspath=root/'data/processed/analysis/status.json'
                status=json.loads(statuspath.read_text()) if statuspath.exists() else {'state':'waiting','steps':{},'run_count':0,'warnings':[],'files':[]}
                manifestpath=root/'data/processed/analysis/manifest.json'
                if manifestpath.exists():
                    import hashlib
                    manifest=json.loads(manifestpath.read_text(encoding='utf-8'))
                    current={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (root/'data/raw/3d').glob('*.csv')}
                    status['stale']=manifest.get('scripts/config')!=cfg or manifest.get('inputs')!=current
                    if status['stale']:
                        status['warnings'].insert(0,'Inputs or setup changed since the last successful analysis. Rerun analysis; displayed outputs are outdated.')
                progress=json.loads(statefile.read_text()) if statefile.exists() else {}
                return self.reply({'scripts/config':cfg,'analysis':status,'progress':progress,
                    'csv':{name: (root/'data/raw/3d'/f'{name}.csv').exists() for name in SCHEMAS}})
            if path=='/': target=Path(__file__).parent/'web/index.html'
            elif path.startswith('/outputs/'):
                target=(root/'data/processed'/path.removeprefix('/outputs/')).resolve()
                if not any(target.is_relative_to(root/'data/processed'/name) for name in ('analysis','demo')): return self.reply({'error':'Not found'},404)
            elif path.startswith('/templates/'):
                target=(root/'data/templates'/Path(path).name).resolve()
                if not target.is_relative_to(root/'data/templates'):
                    return self.reply({'error':'Not found'},404)
            else: return self.reply({'error':'Not found'},404)
            if not target.is_file(): return self.reply({'error':'Not found'},404)
            body=target.read_bytes(); self.send_response(200)
            self.send_header('Content-Type',mimetypes.guess_type(str(target))[0] or 'application/octet-stream')
            self.send_header('Content-Length',str(len(body))); self.end_headers(); self.wfile.write(body)

        def do_POST(self):
            # Only this local browser page may mutate the project.
            origin=self.headers.get('Origin')
            allowed={f'http://127.0.0.1:{port}',f'http://localhost:{port}'}
            if origin and origin not in allowed: return self.reply({'error':'Origin rejected'},403)
            if self.headers.get('Content-Type','').split(';')[0]!='application/json':
                return self.reply({'error':'Expected JSON'},415)
            size=int(self.headers.get('Content-Length','0'))
            if size>10_000_000: return self.reply({'error':'Upload limit is 10 MB'},413)
            try:
                value=json.loads(self.rfile.read(size))
                with lock:
                    if self.path=='/api/analyze':
                        result=analyze(root)
                        return self.reply(result)
                    if self.path=='/api/progress':
                        if not isinstance(value,dict): raise ValueError('Expected task map')
                        valid={'preparation','geometry','calibration','numerical_runs','uncertainty_review','figures_review','report','final_review'}
                        if not set(value)<=valid: raise ValueError('Unknown task')
                        state={k:str(v)[:30] for k,v in value.items()}
                        if any(v not in ('todo','doing','done') for v in state.values()): raise ValueError('Invalid task status')
                        statefile.write_text(json.dumps(state,indent=2),encoding='utf-8')
                        return self.reply({'ok':True})
                    if self.path=='/api/config':
                        cfg=json.loads((root/'scripts/config/project.json').read_text(encoding='utf-8'))
                        for key in ('chord_m','span_m','area_m2'):
                            v=value.get(key)
                            if v is not None:
                                v=float(v)
                                if not 0<v<100: raise ValueError(f'{key} must be positive and less than 100')
                            cfg['geometry'][key]=v
                        interval=value.get('linear_fit_alpha_deg')
                        if interval is not None:
                            if len(interval)!=2 or not -90<float(interval[0])<float(interval[1])<90:
                                raise ValueError('Invalid angle interval')
                            interval=list(map(float,interval))
                        cfg['linear_fit_alpha_deg']=interval
                        (root/'scripts/config/project.json').write_text(json.dumps(cfg,indent=2),encoding='utf-8')
                        return self.reply({'ok':True})
                    if self.path=='/api/upload':
                        name=value.get('name')
                        if name not in SCHEMAS: raise ValueError('Unknown CSV category')
                        import csv,io
                        content=value['content'].lstrip('\ufeff')
                        reader=csv.reader(io.StringIO(content)); header=next(reader,[])
                        if not set(SCHEMAS[name])<=set(header): raise ValueError('CSV headers do not match the selected template')
                        dest=root/'data/raw/3d'/f'{name}.csv'
                        if dest.exists():
                            from datetime import datetime
                            archive=root/'data/raw/upload_history'; archive.mkdir(parents=True,exist_ok=True)
                            import shutil
                            shutil.copy2(dest,archive/f'{name}_{datetime.now():%Y%m%d_%H%M%S_%f}.csv')
                        dest.write_text(content,encoding='utf-8')
                        return self.reply({'ok':True})
                self.reply({'error':'Not found'},404)
            except Exception as exc:
                self.reply({'error':str(exc)},400)

        def log_message(self,*args): pass

    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'Dashboard: http://127.0.0.1:{port}',flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import json
import tempfile
import shutil
import pandas as pd
from windtunnel.pipeline import analyze,load_csv

ROOT=Path(__file__).resolve().parents[2]

class WorkflowTests(unittest.TestCase):
    def workspace(self,path):
        (path/'scripts/config').mkdir(parents=True); (path/'data/raw/3d').mkdir(parents=True)
        shutil.copy2(ROOT/'scripts/config/project.example.json',path/'scripts/config/project.json')

    def test_no_measurements_produces_no_fake_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.workspace(p)
            result=analyze(p)
            self.assertEqual(result['state'],'waiting')
            self.assertFalse(any(result['steps'].values()))
            self.assertEqual(result['files'],[])

    def test_bad_schema_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'runs.csv').write_text('wrong\n1\n')
            with self.assertRaisesRegex(ValueError,'missing columns'): load_csv(p,'runs')

    def test_unknown_run_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.workspace(p)
            (p/'data/raw/3d/wake.csv').write_text('run_id,y_m,pt_pa,ps_pa\nunknown,0,1000,900\n')
            with self.assertRaisesRegex(ValueError,'unknown run_id'): analyze(p)

    def test_nonfinite_measurement_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'wake.csv').write_text('run_id,y_m,pt_pa,ps_pa\na,0,NaN,900\n')
            with self.assertRaisesRegex(ValueError,'finite'): load_csv(p,'wake')

    def test_report_body_empty(self):
        for p in (ROOT/'report/sections').glob('*.tex'):
            self.assertEqual(p.read_text().strip(),'')

if __name__=='__main__': unittest.main()

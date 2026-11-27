import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import json
import tempfile
import shutil
import pandas as pd
from windtunnel.pipeline import analyze,load_csv,publish_outputs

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

    def test_publish_updates_generated_files_and_preserves_audit_notes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            stage,out=base/'stage',base/'output'
            for path in (stage,out):
                (path/'tables').mkdir(parents=True)
            (stage/'tables/new.csv').write_text('new\n')
            (out/'tables/old.csv').write_text('old\n')
            (out/'audit.txt').write_text('review notes')
            (out/'status.json').write_text(json.dumps({'files':['tables/old.csv']}))
            (stage/'status.json').write_text(json.dumps({'files':['tables/new.csv']}))
            (stage/'manifest.json').write_text('{}')
            publish_outputs(stage,out,['tables/new.csv'])
            self.assertEqual((out/'tables/new.csv').read_text(),'new\n')
            self.assertFalse((out/'tables/old.csv').exists())
            self.assertEqual((out/'audit.txt').read_text(),'review notes')

    def test_bad_schema_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'runs.csv').write_text('wrong\n1\n')
            with self.assertRaisesRegex(ValueError,'missing columns'): load_csv(p,'runs')

    def test_measured_half_wing_loads_use_full_wing_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.workspace(p)
            cfgpath=p/'scripts/config/project.json'; cfg=json.loads(cfgpath.read_text())
            cfg['balance'].update(axes='wind',moment_reference_x_c=0.25); cfgpath.write_text(json.dumps(cfg))
            raw=p/'data/raw/3d'
            (raw/'runs.csv').write_text(
                'run_id,model,alpha_deg,temperature_c,p_atm_pa,delta_pb_pa,pt_inf_pa,ps_measured_pa,sweep\n'
                'wing,3d,4,20,101325,200,101500,,up\n')
            (raw/'balance.csv').write_text(
                'run_id,lift_n,drag_n,moment_nm,tare_lift_n,tare_drag_n,tare_moment_nm\n'
                'wing,13,2,-0.4,3,1,-0.1\n')
            analyze(p)
            output=p/'data/processed/analysis/tables'
            loads=pd.read_csv(output/'aerodynamic_coefficients.csv').iloc[0]
            q=pd.read_csv(output/'reference_conditions.csv').iloc[0].q_pa
            self.assertAlmostEqual(loads.lift_n,20)
            self.assertAlmostEqual(loads.drag_n,2)
            self.assertAlmostEqual(loads.moment_nm,-0.6)
            self.assertAlmostEqual(loads.cl,20/(q*0.132292))
            self.assertAlmostEqual(loads.cd,2/(q*0.132292))
            self.assertAlmostEqual(loads.cm_c4,-0.6/(q*0.132292*0.16))

    def test_unknown_run_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); self.workspace(p)
            (p/'data/raw/3d/wake.csv').write_text('run_id,y_m,pt_pa,ps_pa\nunknown,0,1000,900\n')
            with self.assertRaisesRegex(ValueError,'unknown run_id'): analyze(p)

    def test_nonfinite_measurement_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); (p/'wake.csv').write_text('run_id,y_m,pt_pa,ps_pa\na,0,NaN,900\n')
            with self.assertRaisesRegex(ValueError,'finite'): load_csv(p,'wake')

if __name__=='__main__': unittest.main()

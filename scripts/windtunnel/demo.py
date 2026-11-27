"""Synthetic fixtures for software checks, never experimental evidence."""
import csv
import json
from pathlib import Path
import numpy as np
from .physics import reference
from .pipeline import SCHEMAS, analyze


def make_demo(root, output):
    root, output=Path(root),Path(output)
    workspace=output/'synthetic_workspace'
    raw=workspace/'data/raw/3d'; raw.mkdir(parents=True,exist_ok=True)
    (workspace/'scripts/config').mkdir(parents=True,exist_ok=True)
    cfg=json.loads((root/'scripts/config/project.json').read_text(encoding='utf-8'))
    cfg['synthetic']=True
    cfg['geometry'].update(chord_m=.1,span_m=.4,area_m2=.04,balance_load_basis='half_wing')
    cfg['balance'].update(axes='wind',moment_reference_x_c=.25)
    cfg['linear_fit_alpha_deg']=[-4,8]
    cfg['corrections'].update(verified=True,sigma=.005,notes='SYNTHETIC TEST ONLY; assumed coefficients')
    (workspace/'scripts/config/project.json').write_text(json.dumps(cfg),encoding='utf-8')
    rows={key:[] for key in SCHEMAS}
    for model in ('2d','3d'):
        for alpha in (-4,0,4,8,12,16):
            rid=f'DEMO_{model}_{alpha}'
            ref=reference(20,101325,280,101500,.1,cfg['calibration']['q_coefficients_ascending'])
            q,p=ref['q_pa'],ref['p_inf_pa']
            cl=5.8*np.deg2rad(alpha+2); cl3=3.7*np.deg2rad(alpha+2)
            rows['runs'].append([rid,model,alpha,20,101325,280,101500,p+1,'up'])
            if model=='2d':
                for side,sign in [('upper',-1),('lower',1)]:
                    for x in np.linspace(0,1,41):
                        z=-sign*.07*np.sin(np.pi*x)
                        cp=sign*cl*.5
                        rows['surface'].append([rid,side,x,z,p+q*cp])
                        rows['numerical_cp'].append(['XFOIL','viscous',ref['reynolds'],alpha,side,x,cp*.97])
                    rows['observations'].append([rid,side,.4-.01*alpha,.95-.015*max(alpha,0),'synthetic','SYNTHETIC'])
                for y in np.linspace(-.08,.08,61):
                    u=ref['u_inf_m_s']*(1-.08*np.exp(-(y/.015)**2))
                    ps=p-1.2*np.exp(-(y/.02)**2)
                    rows['wake'].append([rid,y,ps+.5*ref['rho_kg_m3']*u*u,ps])
            else:
                cd=.018+cl3**2/(np.pi*4*.8)
                rows['balance'].append([rid,q*.02*cl3,q*.02*cd,-.02*q*.02*.1,0,0,0])
            cln=cl if model=='2d' else cl3
            cdi=0 if model=='2d' else cln**2/(np.pi*4*.8)
            rows['numerical_polar'].append(['XFOIL' if model=='2d' else 'XFLR5',model,'viscous',
                    ref['reynolds'],alpha,cln*.98,.018+cdi,-.02,cdi])
    for key,values in rows.items():
        with (raw/f'{key}.csv').open('w',newline='',encoding='utf-8') as f:
            w=csv.writer(f); w.writerow(SCHEMAS[key]); w.writerows(values)
    result=analyze(workspace,output=output/'analysis')
    (output/'SYNTHETIC_ONLY.txt').write_text('Software demonstration only. Not measured data. Never use as report evidence.\n')
    return result

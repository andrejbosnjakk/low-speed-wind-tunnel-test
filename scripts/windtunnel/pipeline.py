"""Validated CSV ingestion and reproducible figure/table exports."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import tempfile

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from .physics import (reference, surface_forces, wake_drag, correction, fit_lift, efficiency,
                      balance_coefficients, finite_wing_slopes, drag_polar_fit)

SCHEMAS = {
    'runs': ['run_id','model','alpha_deg','temperature_c','p_atm_pa','delta_pb_pa','pt_inf_pa','ps_measured_pa','sweep'],
    'surface': ['run_id','surface','x_c','z_c','p_pa'],
    'wake': ['run_id','y_m','pt_pa','ps_pa'],
    'balance': ['run_id','lift_n','drag_n','moment_nm','tare_lift_n','tare_drag_n','tare_moment_nm'],
    'observations': ['run_id','surface','transition_x_c','separation_x_c','method','notes'],
    'numerical_polar': ['solver','model','regime','reynolds','alpha_deg','cl','cd','cm_c4','cdi'],
    'numerical_cp': ['solver','regime','reynolds','alpha_deg','surface','x_c','cp'],
}
TEXT = {'run_id','model','surface','solver','regime','sweep','method','notes'}


def load_csv(raw, name):
    path = raw/f'{name}.csv'
    if not path.exists():
        return pd.DataFrame(columns=SCHEMAS[name])
    frame = pd.read_csv(path, dtype={k:'str' for k in SCHEMAS[name] if k in TEXT})
    missing = set(SCHEMAS[name])-set(frame.columns)
    if missing:
        raise ValueError(f'{path.name}: missing columns {sorted(missing)}')
    for col in set(SCHEMAS[name])-TEXT:
        frame[col] = pd.to_numeric(frame[col], errors='raise')
        optional = (name in ('numerical_polar','numerical_cp','observations') or
                    col in ('ps_measured_pa','pt_inf_pa','moment_nm','tare_moment_nm'))
        if not optional and not np.isfinite(frame[col]).all():
            raise ValueError(f'{path.name}: {col} must contain finite numbers')
        if np.isinf(frame[col]).any():
            raise ValueError(f'{path.name}: {col} contains infinity')
    for col in (set(frame.columns)&TEXT)-{'notes'}:
        if frame[col].isna().any() or (frame[col].str.strip()=='').any():
            raise ValueError(f'{path.name}: blank {col}')
    return frame


def tex_escape(value):
    mapping = {'\\':r'\textbackslash{}','_':r'\_','%':r'\%','&':r'\&','#':r'\#','$':r'\$',
               '{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}
    return ''.join(mapping.get(c,c) for c in str(value))


def table(frame, name, out):
    frame.to_csv(out/'tables'/f'{name}.csv', index=False)
    # Split wide tables into groups so each fragment remains usable in a report.
    columns = list(frame.columns)
    chunks = [columns[i:i+6] for i in range(0,len(columns),6)]
    lines = []
    for chunk in chunks:
        lines += [r'\begin{tabular}{'+'l'*len(chunk)+'}',r'\toprule',
                  ' & '.join(map(tex_escape, chunk))+r' \\',r'\midrule']
        for row in frame[chunk].itertuples(index=False, name=None):
            vals = [f'{v:.6g}' if isinstance(v,(float,np.floating)) and np.isfinite(v)
                    else ('--' if pd.isna(v) else str(v)) for v in row]
            lines.append(' & '.join(map(tex_escape,vals))+r' \\')
        lines += [r'\bottomrule',r'\end{tabular}', '']
    (out/'tables'/f'{name}.tex').write_text('\n'.join(lines),encoding='utf-8')


def save_plot(fig, name, out):
    if (out/'SYNTHETIC_ONLY.txt').exists():
        fig.text(.99,.005,'SYNTHETIC DATA - SOFTWARE TEST ONLY',ha='right',va='bottom',fontsize=7,color='#9b5824')
    fig.tight_layout()
    for ext in ('png','pdf','svg'):
        fig.savefig(out/'figures'/f'{name}.{ext}', dpi=180, bbox_inches='tight')
    plt.close(fig)


def curve(frame, x, ys, xlabel, ylabel, name, out):
    fig, ax = plt.subplots(figsize=(6.4,4.2))
    grouping = [c for c in ('model','method','sweep') if c in frame.columns]
    groups = frame.groupby(grouping, dropna=False) if grouping else [('data', frame)]
    markers=['o','s','^','v','D','x','+']
    for gi,(label,g) in enumerate(groups):
        g=g.sort_values(x)
        for y in ys:
            if y in g and g[y].notna().any():
                display=' / '.join(label) if isinstance(label,tuple) else str(label)
                ax.plot(g[x],g[y], marker=markers[gi%len(markers)],linestyle='-', markersize=3,
                        label=f'{display}: {y}')
    ax.set(xlabel=xlabel.replace('alpha [deg]',r'$\alpha$ [deg]'),ylabel=ylabel)
    ax.grid(alpha=.25)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(fontsize=7)
    save_plot(fig,name,out)


def analyze(root, raw=None, output=None):
    root=Path(root)
    raw=Path(raw or root/'data/raw/3d')
    output=Path(output or root/'data/processed/analysis')
    # Render outside the sync folder. Publish individual files because sync clients
    # can hold directory handles open on Windows and prevent directory renames.
    with tempfile.TemporaryDirectory(prefix='windtunnel-') as working:
        stage=Path(working)
        status=_analyze(root,raw,stage)
        publish_outputs(stage,output,status['files'])
        return status


def publish_outputs(stage, output, files):
    output=output.resolve()
    output.mkdir(parents=True,exist_ok=True)
    old_status=output/'status.json'
    previous=json.loads(old_status.read_text(encoding='utf-8')).get('files',[]) if old_status.is_file() else []
    for relative in [*files,'manifest.json','status.json']:
        target=output/relative
        target.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.windtunnel-', delete=False) as handle:
            temp=Path(handle.name)
        try:
            shutil.copyfile(stage/relative,temp)
            temp.replace(target)
        finally:
            temp.unlink(missing_ok=True)
    for relative in set(previous)-set(files):
        target=(output/relative).resolve()
        if (target.name=='SYNTHETIC_ONLY.txt' and target.parent==output
                or any(target.is_relative_to(output/folder) for folder in ('tables','figures'))):
            if target.is_file():
                target.unlink()


def _analyze(root, raw, stage):
    cfg=json.loads((root/'scripts/config/project.json').read_text(encoding='utf-8'))
    if cfg['geometry']['moment_reference_x_c']!=0.25:
        raise ValueError('This project requires moments about c/4')
    for folder in ('tables','figures'): (stage/folder).mkdir(parents=True,exist_ok=True)
    if cfg.get('synthetic'):
        (stage/'SYNTHETIC_ONLY.txt').write_text('Synthetic software-test data. Not experimental evidence.\n')
    status={'generated_at':datetime.now(timezone.utc).isoformat(),'state':'waiting',
            'warnings':list(cfg.get('experimental_notes', [])), 'steps':{}, 'raw_directory':str(raw.resolve()), 'run_count':0}
    data={n:load_csv(raw,n) for n in SCHEMAS}
    runs=data['runs']
    if runs.run_id.duplicated().any(): raise ValueError('runs.csv: run_id must be unique')
    if not set(runs.model)<= {'2d','3d'}: raise ValueError('model must be 2d or 3d')
    for name in ('surface','wake','balance','observations'):
        orphan=set(data[name].run_id)-set(runs.run_id)
        if orphan: raise ValueError(f'{name}.csv: unknown run_id {sorted(orphan)}')
    if data['balance'].run_id.duplicated().any(): raise ValueError('balance.csv: one row per run')
    for name in ('surface','observations','numerical_cp'):
        if not set(data[name].surface)<= {'upper','lower'}:
            raise ValueError(f'{name}: surface must be upper or lower')
    for name in ('surface','observations','numerical_cp'):
        for col in ('x_c','transition_x_c','separation_x_c'):
            if col in data[name] and not data[name][col].dropna().between(0,1).all():
                raise ValueError(f'{name}: {col} must be within [0,1]')
    nc=data['numerical_cp']
    if len(nc) and (nc[['reynolds','alpha_deg','x_c','cp']].isna().any().any() or (nc.reynolds<=0).any()):
        raise ValueError('Numerical Cp requires positive Reynolds number and finite alpha, x/c, Cp')
    status['run_count']=len(runs)
    chord=cfg['geometry']['chord_m']
    refs=[]; forces=[]; wakes=[]; cps=[]; corrections=[]
    if len(runs) and (chord is None or chord<=0):
        raise ValueError('Set measured geometry.chord_m before analysis')
    for run in runs.itertuples(index=False):
        pressure_datum=getattr(run,'pressure_datum','absolute')
        ref=reference(run.temperature_c,run.p_atm_pa,run.delta_pb_pa,run.pt_inf_pa,chord,
                      cfg['calibration']['q_coefficients_ascending'],pressure_datum=pressure_datum)
        ref['pressure_datum']=pressure_datum
        ref['static_difference_pa']=run.ps_measured_pa-ref['p_inf_pa']
        unc=cfg['reference_standard_uncertainty']
        if all(v is not None for v in unc.values()):
            if any(v<0 for v in unc.values()): raise ValueError('Standard uncertainties must be nonnegative')
            coeff=cfg['calibration']['q_coefficients_ascending']
            dq=np.polynomial.polynomial.polyval(run.delta_pb_pa,
                         np.polynomial.polynomial.polyder(coeff))
            urho=ref['rho_kg_m3']*np.hypot(unc['p_atm_pa']/run.p_atm_pa,
                                                    unc['temperature_c']/ref['temperature_k'])
            uq=abs(dq)*unc['delta_pb_pa']
            urel=0.5*np.hypot(uq/ref['q_pa'],urho/ref['rho_kg_m3'])
            ref.update(u_rho_kg_m3=urho,u_q_pa=uq,u_velocity_m_s=ref['u_inf_m_s']*urel)
        base={'run_id':run.run_id,'model':run.model,'alpha_deg':run.alpha_deg,'sweep':run.sweep}
        refs.append({**base,**ref})
        s=data['surface'][data['surface'].run_id==run.run_id]
        w=data['wake'][data['wake'].run_id==run.run_id]
        b=data['balance'][data['balance'].run_id==run.run_id]
        if (len(s) or len(w)) and not np.isfinite(ref['p_inf_pa']):
            raise ValueError(f'{run.run_id}: need a reference total pressure for 2D pressure reduction')
        if len(s):
            if run.model!='2d': raise ValueError('Surface integration is 2D; use balance for 3D wing')
            vals=surface_forces(s,ref['p_inf_pa'],ref['q_pa'],run.alpha_deg,
                                cfg['geometry']['moment_reference_x_c'])
            forces.append({**base,'method':'surface',**vals,
                           'lift_n_per_m':vals['cl']*ref['q_pa']*chord,
                           'drag_n_per_m':vals['cd']*ref['q_pa']*chord,
                           'moment_nm_per_m':vals['cm_c4']*ref['q_pa']*chord**2})
            cp=s.copy(); cp['cp']=(cp.p_pa-ref['p_inf_pa'])/ref['q_pa']; cp['alpha_deg']=run.alpha_deg
            cps.append(cp)
            fig,ax=plt.subplots(figsize=(6.4,4.2))
            for side,g in cp.groupby('surface'):
                g=g.sort_values('x_c'); ax.plot(g.x_c,g.cp,'o-',label=side)
            # Match numerical pressures by alpha AND Reynolds number (within 5%).
            nc=data['numerical_cp']
            nc=nc[(abs(nc.alpha_deg-run.alpha_deg)<1e-5)&
                  (abs(nc.reynolds/ref['reynolds']-1)<=.05)]
            for label,g in nc.groupby(['solver','regime','surface']):
                g=g.sort_values('x_c'); ax.plot(g.x_c,g.cp,'--',label=str(label))
            ax.set(xlabel='x/c [-]',ylabel='$C_p$ [-]',title=f'{run.run_id}: alpha = {run.alpha_deg:g} deg')
            ax.invert_yaxis(); ax.legend(fontsize=7); ax.grid(alpha=.25)
            save_plot(fig,f'cp_{len(refs):03}',stage)
        if len(w):
            if run.model!='2d': raise ValueError('Wake momentum integration is per span for 2D runs')
            vals,u=wake_drag(w,ref['rho_kg_m3'],ref['u_inf_m_s'],ref['p_inf_pa'],ref['q_pa'],chord)
            wakes.append({**base,**vals})
            wp=w.sort_values('y_m').copy(); wp['u_m_s']=u; wp['u_over_u_inf']=u/ref['u_inf_m_s']
            table(wp,f'wake_profile_{len(refs):03}',stage)
            fig,ax=plt.subplots(figsize=(6.4,4.2)); ax.plot(wp.u_over_u_inf,wp.y_m,'o-')
            ax.set(xlabel=r'$U(y)/U_\infty$ [-]',ylabel='y [m]',title=f'{run.run_id}: wake')
            ax.grid(alpha=.25); save_plot(fig,f'wake_{len(refs):03}',stage)
            if abs(u[0]/ref['u_inf_m_s']-1)>.02 or abs(u[-1]/ref['u_inf_m_s']-1)>.02:
                status['warnings'].append(f'{run.run_id}: wake edges differ from freestream by >2%; check rake coverage')
        if len(b):
            area=cfg['geometry']['area_m2']
            if area is None or area<=0: raise ValueError('Set measured geometry.area_m2 for balance data')
            row=b.iloc[0]
            load_basis=cfg['geometry'].get('balance_load_basis','half_wing')
            if run.model=='3d' and load_basis not in ('half_wing','full_wing'):
                raise ValueError('geometry.balance_load_basis must be half_wing or full_wing')
            scale=2 if run.model=='3d' and load_basis=='half_wing' else 1
            bcfg=cfg.get('balance',{})
            if np.isfinite(row.moment_nm) and not np.isfinite(row.tare_moment_nm):
                raise ValueError(f'{run.run_id}: supplied pitching moment requires a tare value')
            # Tare is subtracted in the balance's own axes; the half->full scaling is linear,
            # so it commutes with the axis conversion and moment transfer below.
            vals=balance_coefficients(scale*(row.lift_n-row.tare_lift_n),scale*(row.drag_n-row.tare_drag_n),
                                      scale*(row.moment_nm-row.tare_moment_nm),run.alpha_deg,ref['q_pa'],
                                      area,chord,bcfg.get('axes'),bcfg.get('moment_reference_x_c'),
                                      cfg['geometry']['moment_reference_x_c'])
            forces.append({**base,'method':'balance',**vals,'balance_load_scale':scale})
    if refs:
        rf=pd.DataFrame(refs); table(rf,'reference_conditions',stage)
        curve(rf,'alpha_deg',['u_inf_m_s'],r'$\alpha$ [deg]',r'$U_\infty$ [m/s]','reference_speed',stage)
        curve(rf,'alpha_deg',['reynolds'],r'$\alpha$ [deg]','Re [-]','reynolds_number',stage)
        curve(rf,'alpha_deg',['static_difference_pa'],r'$\alpha$ [deg]',r'$p_{s,meas}-p_\infty$ [Pa]','static_pressure_check',stage)
    if cps: table(pd.concat(cps),'pressure_coefficients',stage)
    f=pd.DataFrame(forces); wake=pd.DataFrame(wakes)
    if len(f):
        # Combine independently measured Cn and wake Cd (manual Eq 2.5).
        if len(wake):
            combined=f[f.method=='surface'].merge(wake[['run_id','cd_wake']],on='run_id')
            for _,row in combined.iterrows():
                a=np.deg2rad(row.alpha_deg)
                if abs(np.cos(a))<1e-6: raise ValueError('Cn/wake lift undefined at alpha=90 deg')
                new=row.to_dict(); new.update(method='surface_wake',cd=row.cd_wake,
                    cl=row.cn/np.cos(a)-row.cd_wake*np.tan(a))
                # Pressure-only dimensional forces do not describe this combined estimate.
                for key in ('lift_n_per_m','drag_n_per_m','moment_nm_per_m'): new.pop(key,None)
                f=pd.concat([f,pd.DataFrame([new])],ignore_index=True)
        table(f,'aerodynamic_coefficients',stage)
        for y,label in [('cl','$C_L$ [-]'),('cd','$C_D$ [-]'),('cm_c4','$C_{m,c/4}$ [-]')]:
            curve(f,'alpha_deg',[y],'alpha [deg]',label,y+'_alpha',stage)
        curve(f,'cd',['cl'],'$C_D$ [-]','$C_L$ [-]','drag_polar',stage)
        if 'x_cp_c' in f:
            curve(f[f.method=='surface'],'alpha_deg',['x_cp_c'],'alpha [deg]','$x_{cp}/c$ [-]','centre_of_pressure',stage)
        numeric=[c for c in ('cl','cd','cm_c4') if c in f]
        repeat=f.groupby(['model','method','sweep','alpha_deg'])[numeric].agg(['mean','std','count'])
        repeat.columns=['_'.join(c) for c in repeat.columns]; repeat=repeat.reset_index()
        table(repeat,'repeat_statistics',stage)
        if (repeat.cl_count>1).any():
            fig,ax=plt.subplots(figsize=(6.4,4.2))
            for label,g in repeat.groupby(['model','method','sweep']):
                g=g.sort_values('alpha_deg')
                ax.errorbar(g.alpha_deg,g.cl_mean,yerr=g.cl_std,fmt='o-',capsize=3,label=' / '.join(label))
            ax.set(xlabel=r'$\alpha$ [deg]',ylabel=r'$C_L$ [-] (sample SD)')
            ax.legend(fontsize=7); ax.grid(alpha=.25); save_plot(fig,'repeatability_lift',stage)
        if cfg['corrections']['verified']:
            for row in f[f.model=='2d'].to_dict('records'):
                vals=correction(row['cl'],row['cd'],row['cm_c4'],chord,
                                cfg['geometry']['tunnel_height_m'],cfg['corrections'])
                corrections.append({**row,**vals})
            if corrections:
                corrected=pd.DataFrame(corrections); table(corrected,'tunnel_corrections',stage)
                curve(corrected,'alpha_deg',['cl','cl_corrected'],'alpha [deg]','$C_L$ [-]','raw_corrected_lift',stage)
                curve(corrected,'alpha_deg',['cd','cd_corrected'],'alpha [deg]','$C_D$ [-]','raw_corrected_drag',stage)
                curve(corrected,'alpha_deg',['epsilon_solid','epsilon_wake','sigma'],'alpha [deg]','Correction [-]','correction_contributions',stage)
        else: status['warnings'].append('Tunnel corrections pending: verify slide 16 formula and enter sigma in scripts/config/project.json')
    if len(wake):
        table(wake,'wake_drag',stage)
        curve(wake,'alpha_deg',['cd_wake','cd_momentum','cd_static'],'alpha [deg]','$C_D$ [-]','wake_drag_contributions',stage)
    fits=[]; eff=None; induced=None
    interval=cfg['linear_fit_alpha_deg']
    if len(f) and interval is not None:
        if len(interval)!=2 or interval[0]>=interval[1]: raise ValueError('Choose increasing linear fit alpha range')
        for (model,method,sweep),g in f.groupby(['model','method','sweep']):
            g=g[g.alpha_deg.between(*interval)]
            if g.alpha_deg.nunique()>=3:
                fit=fit_lift(g.alpha_deg,g.cl)
                fits.append({'model':model,'method':method,'sweep':sweep,**fit})
                fig,ax=plt.subplots(figsize=(6.4,4.2))
                ax.plot(g.alpha_deg,g.cl,'o',label='Raw experiment')
                xx=np.array([g.alpha_deg.min(),g.alpha_deg.max()])
                yy=fit['slope_per_rad']*np.deg2rad(xx-fit['zero_lift_alpha_deg'])
                ax.plot(xx,yy,'--',label='Selected linear fit')
                ax.set(xlabel=r'$\alpha$ [deg]',ylabel=r'$C_L$ [-]',title=f'{model} / {method} / {sweep}')
                ax.legend(); ax.grid(alpha=.25); save_plot(fig,f'lift_fit_{len(fits):03}',stage)
        if fits:
            fitsdf=pd.DataFrame(fits); table(fitsdf,'lift_slopes',stage)
            # Prefer Cn+wake 2D; fall back to pressure-only, explicitly labeled.
            twod=fitsdf[fitsdf.model=='2d']; threed=fitsdf[(fitsdf.model=='3d')&(fitsdf.method=='balance')]
            if len(twod) and len(threed):
                span,area=cfg['geometry']['span_m'],cfg['geometry']['area_m2']
                if span is None or area is None or min(span,area)<=0:
                    raise ValueError('Set measured span and reference area for wing efficiency')
                estimates=[]; induced=[]
                for _,r3 in threed.iterrows():
                    t=twod[twod.sweep==r3.sweep]
                    preferred=t[t.method=='surface_wake']; t=preferred if len(preferred) else t[t.method=='surface']
                    if not len(t): continue
                    r2=t.iloc[0]; ar=span**2/area
                    values=efficiency(r2.slope_per_rad,r3.slope_per_rad,ar)
                    tau=values['tau']
                    physical=tau>=0
                    if not physical:
                        status['warnings'].append(f'{r3.sweep} sweep: negative tau makes the assumed delta=tau drag breakdown provisional for a planar wing')
                    slope_se=np.pi*ar*np.hypot(r3.slope_se_per_rad/r3.slope_per_rad**2,
                                              r2.slope_se_per_rad/r2.slope_per_rad**2)
                    estimates.append({'sweep':r3.sweep,'aspect_ratio':ar,'method_2d':r2.method,
                                      'tau_slope_fit_se':slope_se,'planar_drag_model_valid':physical,
                                      'elliptic_slope_per_rad':finite_wing_slopes(r2.slope_per_rad,ar)['lifting_line'],
                                      **values})
                    if tau<=-1:
                        continue
                    g=f[(f.model=='3d')&(f.method=='balance')&(f.sweep==r3.sweep)].copy()
                    g['cdi_estimate']=(1+tau)*g.cl**2/(np.pi*ar)
                    g['cd_remainder_estimate']=g.cd-g.cdi_estimate
                    g['drag_breakdown_provisional']=not physical
                    induced.append(g)
                if estimates:
                    eff=estimates; table(pd.DataFrame(estimates),'wing_efficiency',stage)
                if induced:
                    induced=pd.concat(induced); table(induced,'induced_drag',stage)
                    axis_label='Drag coefficient [-]'
                    if induced.drag_breakdown_provisional.any():
                        axis_label+=' (estimated components provisional)'
                    curve(induced,'alpha_deg',['cd','cdi_estimate','cd_remainder_estimate'],'alpha [deg]',axis_label,'induced_drag',stage)
                else:
                    induced=None
    elif len(f): status['warnings'].append('Choose a pre-stall linear_fit_alpha_deg interval to estimate slopes and tau')
    aspect=wing_aspect_ratio(cfg,status)
    polarfits=[]
    if len(f) and interval is not None and aspect:
        for sweep,g in f[(f.model=='3d')&(f.method=='balance')].groupby('sweep'):
            g=g[g.alpha_deg.between(*interval)]
            if g.cl.nunique()>=3:
                polarfits.append({'sweep':sweep,'aspect_ratio':aspect,**drag_polar_fit(g.cl,g.cd,aspect)})
        if polarfits: table(pd.DataFrame(polarfits),'drag_polar_fit',stage)
    numerical=data['numerical_polar']; comparisons=[]
    if len(numerical):
        if not set(numerical.model)<= {'2d','3d'}: raise ValueError('Numerical model must be 2d or 3d')
        if numerical[['reynolds','alpha_deg','cl','cd']].isna().any().any():
            raise ValueError('Numerical polar requires Reynolds number, alpha, Cl and Cd')
        if (numerical.reynolds<=0).any(): raise ValueError('Numerical Reynolds number must be positive')
        table(numerical,'numerical_polars',stage)
        for index,((solver,model,regime,re),g) in enumerate(numerical.groupby(['solver','model','regime','reynolds'])):
            if g.alpha_deg.duplicated().any():
                raise ValueError('Duplicate numerical angles within solver/model/regime/Re')
            curves=f[f.model==model].copy() if len(f) else pd.DataFrame()
            if len(curves):
                rmap={r['run_id']:r['reynolds'] for r in refs}
                curves=curves[curves.run_id.map(rmap).apply(lambda v:abs(v/re-1)<=.05)]
            for y in ('cl','cd','cm_c4','cdi'):
                if g[y].isna().all(): continue
                fig,ax=plt.subplots(figsize=(6.4,4.2)); gg=g.sort_values('alpha_deg')
                ax.plot(gg.alpha_deg,gg[y],'-',label=f'{solver} {regime}, Re={re:g}')
                if len(curves) and y in curves:
                    for (method,sweep),t in curves.dropna(subset=[y]).groupby(['method','sweep']):
                        ax.plot(t.alpha_deg,t[y],'o',label=f'{method} / {sweep}')
                if y=='cdi' and model=='3d' and induced is not None and len(curves):
                    for sweep,t in induced[induced.run_id.isin(curves.run_id)].groupby('sweep'):
                        label=f'Tunnel estimate, {sweep}'
                        if t.drag_breakdown_provisional.any():
                            label+=' (provisional)'
                        ax.plot(t.alpha_deg,t.cdi_estimate,'o',label=label)
                ax.set(xlabel='alpha [deg]',ylabel=f'{y} [-]',title=f'{model}: numerical comparison')
                ax.legend(fontsize=7); ax.grid(alpha=.25)
                save_plot(fig,f'numerical_{index:03}_{y}',stage)
            if len(curves):
                for _,r in curves.iterrows():
                    exact=g[abs(g.alpha_deg-r.alpha_deg)<1e-5]
                    if len(exact):
                        n=exact.iloc[0]; comparisons.append({'run_id':r.run_id,'solver':solver,'model':model,
                            'regime':regime,'reynolds':re,'method':r.method,'sweep':r.sweep,
                            **{f'delta_{y}':r[y]-n[y] for y in ('cl','cd','cm_c4')}})
        if comparisons:
            table(pd.DataFrame(comparisons),'numerical_differences',stage)
    overlay_3d(f,data['numerical_polar'],fits,induced if eff else None,polarfits,aspect,interval,stage)
    obs=data['observations']
    if len(obs):
        ob=obs.merge(runs[['run_id','alpha_deg','model','sweep']],on='run_id')
        table(ob,'transition_separation',stage)
        for (model,side),g in ob.groupby(['model','surface']):
            curve(g,'alpha_deg',['transition_x_c','separation_x_c'],'alpha [deg]','x/c [-]',f'flow_locations_{model}_{side}',stage)
    if not all(v is not None for v in cfg['reference_standard_uncertainty'].values()):
        status['warnings'].append('Instrument uncertainties not supplied; only available repeat scatter is exported')
    status['steps']={
        'reference':bool(refs),'surface':bool(cps),'wake':bool(wakes),
        'balance':bool(len(data['balance'])),'corrections':bool(corrections),
        'lift_slopes':bool(fits),'efficiency':bool(eff),
        'numerical_polar':bool(len(numerical)),'numerical_cp':bool(len(data['numerical_cp'])),
        'observations':bool(len(obs))}
    status['state']='processed' if len(runs) else 'waiting'
    status['files']=sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file())
    manifest={'scripts/config':cfg,'inputs':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.glob('*.csv')},
              'generated_at':status['generated_at'],'numpy_version':np.__version__,'pandas_version':pd.__version__}
    (stage/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (stage/'status.json').write_text(json.dumps(status,indent=2),encoding='utf-8')
    return status


def wing_aspect_ratio(cfg, status):
    """Full (mirrored) wing aspect ratio from geometry.span_m and geometry.area_m2."""
    span,area=cfg['geometry']['span_m'],cfg['geometry']['area_m2']
    if span is None or area is None or min(span,area)<=0:
        return None
    ar=span**2/area
    if ar<3.5:
        status['warnings'].append(f'Aspect ratio {ar:.2f} is low: geometry.span_m and area_m2 must describe the '
                                  'full mirrored wing (reflection plate), not the half model')
    return ar


def overlay_3d(f, numerical, fits, induced, polarfits, aspect, interval, out):
    """Combined report figures: 3D experiment vs 2D experiment vs all 3D solvers vs theory."""
    exp3=f[(f.model=='3d')&(f.method=='balance')] if len(f) else pd.DataFrame()
    if not len(exp3):
        return
    exp2=f[f.model=='2d'] if len(f) else pd.DataFrame()
    if len(exp2):
        exp2=exp2[exp2.method==('surface_wake' if (exp2.method=='surface_wake').any() else 'surface')]
    num3=numerical[numerical.model=='3d'] if len(numerical) else pd.DataFrame()
    styles=['-','--','-.',':']

    def experiments(ax,x,y):
        for sweep,g in exp3.groupby('sweep'):
            g=g.dropna(subset=[x,y])
            if g.empty: continue
            g=g.sort_values('alpha_deg'); ax.plot(g[x],g[y],'o',mfc='none',ms=5,label=f'3D experiment ({sweep})')
        for sweep,g in exp2.groupby('sweep') if len(exp2) else []:
            g=g.dropna(subset=[x,y])
            if g.empty: continue
            g=g.sort_values('alpha_deg')
            ax.plot(g[x],g[y],'s',mfc='none',ms=4,label=f'2D experiment, {g.method.iloc[0]} ({sweep})')

    def solvers(ax,x,y):
        if not len(num3): return
        for i,((solver,regime,re),g) in enumerate(num3.groupby(['solver','regime','reynolds'])):
            g=g.sort_values('alpha_deg')
            if g[y].notna().any() and g[x].notna().any():
                ax.plot(g[x],g[y],styles[i%4],lw=1.3,label=f'{solver} {regime}, Re={re:.3g}')

    def finish(ax,xl,yl,name):
        ax.set(xlabel=xl,ylabel=yl); ax.grid(alpha=.25)
        if ax.get_legend_handles_labels()[0]:
            ax.legend(fontsize=7)
            save_plot(ax.figure,name,out)
        else:
            plt.close(ax.figure)

    fig,ax=plt.subplots(figsize=(6.4,4.6)); experiments(ax,'alpha_deg','cl'); solvers(ax,'alpha_deg','cl')
    wing_fit_sweeps = {r['sweep'] for r in fits if r['model']=='3d' and r['method']=='balance'}
    twod = [r for r in fits if r['model']=='2d' and r['sweep'] in wing_fit_sweeps]
    if twod and aspect:
        pref=[r for r in twod if r['method']=='surface_wake'] or twod
        r2=pref[0]; slopes=finite_wing_slopes(r2['slope_per_rad'],aspect)
        aa=np.linspace(interval[0]-2,interval[1]+4,30)
        for (key,lab),ls in zip([('lifting_line','Lifting line, elliptic'),('helmbold','Helmbold')],['--',':']):
            ax.plot(aa,slopes[key]*np.deg2rad(aa-r2['zero_lift_alpha_deg']),ls,color='grey',lw=1,
                    label=f"{lab} ({r2['sweep']} sweep, $a$={slopes[key]:.2f}/rad)")
    finish(ax,r'$\alpha$ [deg]',r'$C_L$ [-]','overlay_3d_cl_alpha')

    fig,ax=plt.subplots(figsize=(6.4,4.6)); experiments(ax,'cd','cl')
    if len(num3): solvers(ax,'cd','cl')
    finish(ax,r'$C_D$ [-]',r'$C_L$ [-]','overlay_3d_drag_polar')

    fig,ax=plt.subplots(figsize=(6.4,4.6)); experiments(ax,'alpha_deg','cm_c4'); solvers(ax,'alpha_deg','cm_c4')
    finish(ax,r'$\alpha$ [deg]',r'$C_{m,c/4}$ [-]','overlay_3d_cm_alpha')

    if induced is not None or len(num3):
        fig,ax=plt.subplots(figsize=(6.4,4.6))
        if induced is not None:
            for sweep,g in induced.groupby('sweep'):
                g=g.sort_values('cl')
                suffix=', provisional' if g.drag_breakdown_provisional.any() else ''
                ax.plot(g.cl,g.cdi_estimate,'o',mfc='none',ms=5,
                        label=rf'Tunnel estimate, $\delta=\tau$ ({sweep}{suffix})')
        solvers(ax,'cl','cdi')
        finish(ax,r'$C_L$ [-]',r'$C_{D_i}$ [-]','overlay_3d_cdi_cl')

    if polarfits:
        fig,ax=plt.subplots(figsize=(6.4,4.6))
        for pf in polarfits:
            g=exp3[exp3.sweep==pf['sweep']]
            ax.plot(g.cl**2,g.cd,'o',mfc='none',ms=5,label=f"3D experiment ({pf['sweep']})")
            fitted_lift_squared=g.loc[g.alpha_deg.between(*interval),'cl']**2
            xx=np.linspace(fitted_lift_squared.min(),fitted_lift_squared.max(),30)
            ax.plot(xx,pf['cd0']+pf['k']*xx,'-',lw=1,
                    label=rf"fit in {interval[0]:g}..{interval[1]:g} deg: $C_{{D_0}}$={pf['cd0']:.4f}, $e$={pf['e_polar']:.2f}")
        finish(ax,r'$C_L^2$ [-]',r'$C_D$ [-]','drag_polar_fit_3d')

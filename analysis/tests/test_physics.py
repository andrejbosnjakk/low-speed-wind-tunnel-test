import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import unittest
import numpy as np
import pandas as pd
from windtunnel.physics import reference,surface_forces,wake_drag,correction,fit_lift,efficiency

class PhysicsTests(unittest.TestCase):
    def test_reference_known_values(self):
        r=reference(20,101325,280,101500,.1,[.211804,1.928442,.0001879374])
        self.assertAlmostEqual(r['rho_kg_m3'],1.204118,places=5)
        self.assertAlmostEqual(r['mu_pa_s'],1.813e-5,delta=1e-8)
        self.assertAlmostEqual(r['q_pa'],554.90985616,places=7)
        self.assertAlmostEqual(r['u_inf_m_s']**2,2*r['q_pa']/r['rho_kg_m3'])
        self.assertAlmostEqual(r['p_inf_pa'],101500-r['q_pa'])

    def diamond(self,cpupper=-1,cplower=1):
        return pd.DataFrame({'surface':['upper']*3+['lower']*3,'x_c':[0,.5,1]*2,
            'z_c':[0,.1,0,0,-.1,0],'p_pa':[1000+100*cpupper]*3+[1000+100*cplower]*3})

    def test_pressure_force_moment_and_cp_signs(self):
        r=surface_forces(self.diamond(),1000,100,0)
        self.assertAlmostEqual(r['cl'],2)
        self.assertAlmostEqual(r['ca'],0)
        self.assertAlmostEqual(r['cm_c4'],-.5)
        self.assertAlmostEqual(r['x_cp_c'],.5)

    def test_uniform_pressure_gives_zero_force_and_moment(self):
        r=surface_forces(self.diamond(3,3),1000,100,17)
        for key in ['cl','cd','cm_c4']: self.assertAlmostEqual(r[key],0)
        self.assertTrue(np.isnan(r['x_cp_c']))

    def test_geometry_order_independent(self):
        s=self.diamond().sample(frac=1,random_state=4)
        self.assertAlmostEqual(surface_forces(s,1000,100,0)['cl'],2)

    def test_missing_endpoint_rejected(self):
        with self.assertRaises(ValueError): surface_forces(self.diamond().iloc[1:],1000,100,0)

    def test_wake_static_pressure_contribution(self):
        # Uniform U=8, Uinf=10, rho=1, width=.2: Dmean=3.2, Dstatic=.4 N/m.
        s=pd.DataFrame({'y_m':[-.1,0,.1],'pt_pa':[1030]*3,'ps_pa':[998]*3})
        r,u=wake_drag(s,1,10,1000,50,1)
        np.testing.assert_allclose(u,8)
        self.assertAlmostEqual(r['drag_n_per_m'],3.6)
        self.assertAlmostEqual(r['cd_wake'],.072)
        self.assertAlmostEqual(r['cd_static'],.008)

    def test_negative_wake_dynamic_pressure_rejected(self):
        s=pd.DataFrame({'y_m':[-1,0,1],'pt_pa':[1]*3,'ps_pa':[2]*3})
        with self.assertRaises(ValueError): wake_drag(s,1,10,1000,50,1)

    def test_tau_uses_radians_and_not_inverse_e(self):
        a0=2*np.pi; ar=4; expected_tau=.2
        a=a0/(1+a0/(np.pi*ar)*(1+expected_tau))
        fit=fit_lift(np.array([-4,0,4,8]),a*np.deg2rad(np.array([-4,0,4,8])+2))
        self.assertAlmostEqual(fit['slope_per_rad'],a)
        self.assertAlmostEqual(fit['zero_lift_alpha_deg'],-2)
        result=efficiency(a0,a,ar)
        self.assertAlmostEqual(result['tau'],expected_tau)
        self.assertAlmostEqual(result['e'],1/1.2)

    def test_corrections_are_gated(self):
        with self.assertRaises(ValueError): correction(1,.02,0,.1,.6,{'verified':False,'sigma':None})

    def test_negative_ambient_rejected(self):
        with self.assertRaises(ValueError): reference(-274,101325,280,101500,.1,[0,2])

if __name__=='__main__': unittest.main()

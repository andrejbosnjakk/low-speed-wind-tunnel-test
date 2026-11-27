import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import unittest
import tempfile
import numpy as np
import pandas as pd
from windtunnel.physics import balance_coefficients, finite_wing_slopes, drag_polar_fit, efficiency
from windtunnel.importers import parse_table, parse_avl, import_polar, read_xflr5_cp_graph


class BalanceTests(unittest.TestCase):
    q, S, c = 300., .066146, .16

    def test_wind_axes_at_c4_is_plain_division(self):
        r=balance_coefficients(10,1,-.1,5,self.q,self.S,self.c,'wind',.25)
        self.assertAlmostEqual(r['cl'],10/(self.q*self.S))
        self.assertAlmostEqual(r['cd'],1/(self.q*self.S))
        self.assertAlmostEqual(r['cm_c4'],-.1/(self.q*self.S*self.c))

    def test_moment_transfer_from_leading_edge(self):
        # Cm_c4 = Cm_LE + Cn/4 (classic thin-airfoil relation)
        r=balance_coefficients(10,1,-.2,6,self.q,self.S,self.c,'wind',0.0)
        cm_le=-.2/(self.q*self.S*self.c)
        self.assertAlmostEqual(r['cm_c4'],cm_le+r['cn']/4)

    def test_body_and_wind_axes_agree(self):
        a=8; L,D=12.,.9; ar=np.deg2rad(a)
        N,A=L*np.cos(ar)+D*np.sin(ar),D*np.cos(ar)-L*np.sin(ar)
        w=balance_coefficients(L,D,.05,a,self.q,self.S,self.c,'wind',.4)
        b=balance_coefficients(N,A,.05,a,self.q,self.S,self.c,'body',.4)
        for k in ('cl','cd','cm_c4','cn','ca'):
            self.assertAlmostEqual(w[k],b[k])

    def test_missing_reference_rejected(self):
        with self.assertRaisesRegex(ValueError,'moment_reference_x_c'):
            balance_coefficients(1,1,1,0,1,1,1,'wind',None)
        with self.assertRaisesRegex(ValueError,'axes'):
            balance_coefficients(1,1,1,0,1,1,1,None,.25)

    def test_unmeasured_moment_keeps_lift_and_drag(self):
        r=balance_coefficients(10,1,np.nan,4,self.q,self.S,self.c,'wind',None)
        self.assertAlmostEqual(r['cl'],10/(self.q*self.S))
        self.assertAlmostEqual(r['cd'],1/(self.q*self.S))
        self.assertTrue(np.isnan(r['cm_c4']))

    def test_theory_slopes_and_tau_consistency(self):
        a0,AR=6.0,5.26
        s=finite_wing_slopes(a0,AR)
        self.assertAlmostEqual(efficiency(a0,s['lifting_line'],AR)['tau'],0)
        self.assertLess(s['helmbold'],s['lifting_line'])

    def test_drag_polar_fit_recovers_e(self):
        cl=np.linspace(0,.8,9); AR=5.26
        r=drag_polar_fit(cl,.012+cl**2/(np.pi*AR*.85),AR)
        self.assertAlmostEqual(r['cd0'],.012); self.assertAlmostEqual(r['e_polar'],.85)


XFLR5_WING = """xflr5 v6.02

Wing name :        SD6060 wing
Wing polar name :  T1-22.0 m/s-LLT
Freestream speed : 22.000 m/s

  alpha      Beta       CL          CDi        CDv        CD         CY         Cl         Cm         Cn        Cni       QInf        XCP
 -------  -------  ---------  ---------  ---------  ---------  ---------  ---------  ---------  ---------  ---------  ---------  ---------
  0.000    0.000   0.080000   0.000400   0.011000   0.011400   0.000000   0.000000  -0.020000   0.000000   0.000000  22.000000   0.250000
  4.000    0.000   0.390000   0.010000   0.012000   0.022000   0.000000   0.001000  -0.021000   0.000000   0.000000  22.000000   0.250000
"""

XFOIL_PACC = """       XFOIL         Version 6.99

 Calculated polar for: sd6060

 xtrf =   1.000 (top)        1.000 (bottom)
 Mach =   0.000     Re =     0.250 e 6     Ncrit =   9.000

  alpha    CL        CD       CDp       CM     Top_Xtr  Bot_Xtr
 ------ -------- --------- --------- -------- -------- --------
  2.000   0.4500   0.01100   0.00400  -0.0700   0.6000   0.9000
"""

AVL_FT = """ ---------------------------------------------------------------
 Vortex Lattice Output -- Total Forces
  Alpha =   4.00000     pb/2V =  -0.00000     p'b/2V =  -0.00000
  CLtot =   0.38000
  CDtot =   0.00900
  CDvis =   0.00000     CDind =   0.0090000
  Cltot =   0.00000     Cmtot =  -0.02500
 ---------------------------------------------------------------
  Alpha =   8.00000     pb/2V =  -0.00000     p'b/2V =  -0.00000
  CLtot =   0.75000
  CDtot =   0.03500
  CDvis =   0.00000     CDind =   0.0350000
  Cltot =   0.00000     Cmtot =  -0.03000
"""


class ImportTests(unittest.TestCase):
    def write(self,d,name,text):
        p=Path(d)/name; p.write_text(text); return p

    def test_xflr5_wing_uses_lift_not_roll(self):
        with tempfile.TemporaryDirectory() as d:
            rows=parse_table(self.write(d,'w.txt',XFLR5_WING))
            self.assertEqual(len(rows),2)
            self.assertAlmostEqual(rows[1]['cl'],.39); self.assertAlmostEqual(rows[1]['cdi'],.01)
            self.assertAlmostEqual(rows[1]['cd'],.022); self.assertAlmostEqual(rows[1]['cm_c4'],-.021)

    def test_xfoil_polar(self):
        with tempfile.TemporaryDirectory() as d:
            r=parse_table(self.write(d,'p.txt',XFOIL_PACC))[0]
            self.assertAlmostEqual(r['cm_c4'],-.07); self.assertIsNone(r['cdi'])

    def test_empty_moment_does_not_shift_induced_drag(self):
        with tempfile.TemporaryDirectory() as d:
            source=self.write(d,'wing.csv','alpha,CL,CD,Cm,CDi\n4,.4,.02,,.01\n')
            target=Path(d)/'numerical_polar.csv'
            args=(source,'table','XFLR5-LLT','3d','viscous',170000,target)
            import_polar(*args)
            row=pd.read_csv(target).iloc[0]
            self.assertAlmostEqual(row.cdi,.01)
            self.assertTrue(pd.isna(row.cm_c4))
            with self.assertRaisesRegex(ValueError,'already contains'):
                import_polar(*args)

    def test_cp_graph_uses_header_and_separates_branches(self):
        with tempfile.TemporaryDirectory() as d:
            source=self.write(d,'Cp_Re0.213.csv',
                'X,sd6060-Re= 1.7e+05-Alpha= 4.00-NCrit=9,,,\n'
                '1,.15\n.5,-.6\n0,.03\n.5,.3\n1,.15\n')
            rows=read_xflr5_cp_graph(source)
            self.assertEqual(len(rows),6)
            self.assertEqual(rows[1],('XFLR5','viscous',170000,4,'upper',.5,-.6))
            self.assertEqual(rows[4],('XFLR5','viscous',170000,4,'lower',.5,.3))

    def test_avl_blocks_and_csv_append(self):
        with tempfile.TemporaryDirectory() as d:
            rows=parse_avl(self.write(d,'ft.txt',AVL_FT))
            self.assertEqual([r['alpha'] for r in rows],[4,8])
            self.assertAlmostEqual(rows[1]['cm_c4'],-.03)
            target=Path(d)/'raw/numerical_polar.csv'
            import_polar(Path(d)/'ft.txt','avl','AVL','3d','inviscid',2.3e5,target)
            import_polar(self.write(d,'w.txt',XFLR5_WING),'table','XFLR5-LLT','3d','viscous',2.3e5,target)
            df=pd.read_csv(target)
            self.assertEqual(len(df),4); self.assertEqual(list(df.solver),['AVL','AVL','XFLR5-LLT','XFLR5-LLT'])


if __name__=='__main__': unittest.main()

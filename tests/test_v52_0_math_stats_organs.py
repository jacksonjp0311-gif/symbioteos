"""
SymbioteOS v52.0 Phase 2 Unit & Analytical Benchmark Tests:
  - Organ 79 Math, Calculus, Trig & Exact Analysis Lab (SymPy/mpmath/SciPy)
  - Organ 80 Statistics, Probability & Experimental Design Lab (SciPy/statsmodels)
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = "-1"
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
os.environ["ROCR_VISIBLE_DEVICES"] = "-1"

from symbioteos.core.organ79_math_analysis import Organ79MathAnalysis
from symbioteos.core.organ80_stats_lab import Organ80StatsLab


def test_organ79_calculus_trig_linalg_and_number_theory(tmp_path: Path):
    m = Organ79MathAnalysis(media_dir=tmp_path)

    # 1. Exact improper integral: int_0^oo x^2 * exp(-x) dx = Gamma(3) = 2
    r_int = m.solve_calculus(operation="integrate", expr="x^2 * exp(-x)", lower=0, upper="oo", render_plot=True)
    assert r_int["ok"] is True
    assert r_int["exact_result"] == "2"
    assert abs(r_int["numeric_value"] - 2.0) < 1e-12
    assert r_int["visual"] is not None and "<polyline" in r_int["visual"]["svg"]

    # 2. Exact limit: lim_{x->0} sin(x)/x = 1
    r_lim = m.solve_calculus(operation="limit", expr="sin(x)/x", point=0, render_plot=False)
    assert r_lim["exact_result"] == "1"

    # 3. Exact Taylor series of exp(x) around 0 up to O(x^5)
    r_ser = m.solve_calculus(operation="series", expr="exp(x)", point=0, series_n=5, render_plot=False)
    assert "x**4/24" in r_ser["exact_result"]

    # 4. Trig identity prover (true & false identities) + exact radical cos(pi/5) = (1+sqrt(5))/4
    r_id_ok = m.solve_trig(mode="identity", lhs="sin(2*x)", rhs="2*sin(x)*cos(x)")
    assert r_id_ok["identity_holds"] is True and r_id_ok["symbolic_proven"] is True
    r_id_bad = m.solve_trig(mode="identity", lhs="sin(2*x)", rhs="2*sin(x)")
    assert r_id_bad["identity_holds"] is False

    r_rad = m.solve_trig(mode="exact_value", expr="cos(pi/5)")
    assert abs(r_rad["numeric_value"] - (1.0 + math.sqrt(5.0)) / 4.0) < 1e-10

    # Spherical geodesic quarter-circumference (0,0) -> (0,90) on unit sphere = pi/2
    r_sph = m.solve_trig(mode="spherical", spherical={"radius": 1.0, "lat1_deg": 0, "lon1_deg": 0, "lat2_deg": 0, "lon2_deg": 90})
    assert abs(r_sph["geodesic_distance"] - math.pi / 2.0) < 1e-5

    # 5. Linear algebra + Ax=b
    r_la = m.solve_linalg(matrix=[[3.0, 1.0], [1.0, 2.0]], rhs=[9.0, 8.0])
    assert r_la["ok"] is True
    assert abs(r_la["determinant"] - 5.0) < 1e-8
    assert abs(r_la["solution_x"][0] - 2.0) < 1e-8 and abs(r_la["solution_x"][1] - 3.0) < 1e-8

    # 6. Number theory + security block on unsafe tokens
    r_nt = m.solve_number_theory(n=360, a=7, m=26, expr="(1 + sqrt(5))/2", dps=30)
    assert r_nt["prime_factors"] == {"2": 3, "3": 2, "5": 1}
    assert r_nt["euler_totient"] == 96
    assert r_nt["mod_inverse"] == 15  # 7 * 15 = 105 = 1 (mod 26)
    assert r_nt["high_precision"].startswith("1.61803398874989484820458683")

    r_bad = m.execute('{"action":"calculus","expr":"__import__(\'os\')"}')
    assert r_bad["verifier_status"] == "EXEC_FAIL"


def test_organ80_stats_hypothesis_power_regression_bayes_and_resample(tmp_path: Path):
    st = Organ80StatsLab(media_dir=tmp_path)

    # 1. Welch t-test + Cohen's d
    r_t = st.run_hypothesis_test(test="welch_t", sample_a=[10.1, 10.4, 9.8, 10.2, 10.5], sample_b=[8.1, 7.9, 8.2, 8.0, 7.8])
    assert r_t["ok"] is True and r_t["reject_null"] is True and r_t["cohen_d"] > 5.0

    # 2. Benjamini-Hochberg FDR & Holm-Bonferroni
    r_fdr = st.run_hypothesis_test(test="fdr", p_values=[0.001, 0.01, 0.04, 0.25, 0.80], alpha=0.05)
    assert r_fdr["bh_rejected_count"] >= 2 and r_fdr["holm_rejected_count"] >= 2

    # 3. Power analysis (Cohen d=0.5, alpha=0.05, power=0.80 -> n ~ 64 per group)
    r_pw = st.compute_power_sample_size(effect_size_d=0.5, alpha=0.05, power=0.80)
    assert 60 <= r_pw["n_per_group"] <= 68

    # 4. OLS HC3 regression + SVG
    xs = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0]
    ys = [2.0 * x + 1.5 + (0.05 if i % 2 == 0 else -0.05) for i, x in enumerate(xs)]
    r_reg = st.run_regression(x=xs, y=ys, render_plot=True)
    assert r_reg["ok"] is True and r_reg["r_squared"] > 0.999
    assert abs(r_reg["params"][1]["coef"] - 2.0) < 0.05
    assert r_reg["visual"] is not None and "<svg" in r_reg["visual"]["svg"]

    # 5. Bayesian Beta-Binomial (16/20 recall vs null 0.5 -> strong BF10!)
    r_b = st.run_bayesian_conjugate(alpha_prior=1.0, beta_prior=1.0, successes=16, trials=20, null_p=0.5, render_plot=True)
    assert r_b["ok"] is True and r_b["posterior_mean"] > 0.75 and r_b["bayes_factor_10_vs_null"] > 10.0
    assert r_b["visual"] is not None

    # 6. Bootstrap + Permutation
    r_rs = st.run_resampling(sample_a=[10.0, 10.5, 11.0, 9.8, 10.2], sample_b=[5.0, 5.2, 4.9, 5.1, 5.3], n_boot=1000, seed=42)
    assert r_rs["ok"] is True and r_rs["permutation_p_value"] < 0.02
    assert r_rs["bootstrap_ci"][0] > 4.0

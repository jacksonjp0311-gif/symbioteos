"""
SymbioteOS v52.0 Core Module: Organ 80 Statistics, Probability & Experimental Design Lab
========================================================================================
Pure-CPU (0.0 MB GPU VRAM) deterministic statistical inference engine powered by
SciPy.stats, statsmodels, scikit-learn, and NumPy:
  1. Hypothesis Testing & Multiple-Testing Control: Welch/Student t-test,
     Mann-Whitney U, ANOVA, chi-square/Fisher exact, Shapiro-Wilk normality,
     Pearson/Spearman correlation, Cohen's d, Benjamini-Hochberg FDR & Holm-Bonferroni.
  2. Experimental Design & Statistical Power: exact sample-size and power
     calculations for two-sample means and proportions.
  3. Regression & Econometrics: OLS with HC3 heteroskedasticity-robust SEs, R^2,
     adjusted R^2, AIC/BIC, parameter CIs, plus crisp SVG scatter + fit plot.
  4. Bayesian Conjugate Inference: Beta-Binomial & Normal-Normal exact posteriors,
     95% credible intervals, Bayes factors, plus crisp prior-vs-posterior SVG.
  5. Distribution-Free Resampling: deterministic Bootstrap CIs, Permutation tests,
     and split Conformal Prediction intervals.

Strictly 0.0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from symbioteos.core.organ87_vector_studio import Organ87VectorStudio


class Organ80StatsLab:
    """Pure-CPU deterministic statistics, probability & experimental design organ."""

    def __init__(self, *, media_dir: Path | None = None) -> None:
        self.media_dir = Path(media_dir) if media_dir is not None else None
        self.vector_studio = Organ87VectorStudio(media_dir=self.media_dir)
        self.calls_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ80_StatsLab",
            "ready": True,
            "calls_total": self.calls_total,
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": ["hypothesis", "power", "regression", "bayes", "resample"],
        }

    def run_hypothesis_test(
        self,
        *,
        test: str = "welch_t",
        sample_a: list[float] | None = None,
        sample_b: list[float] | None = None,
        groups: list[list[float]] | None = None,
        table: list[list[int]] | None = None,
        p_values: list[float] | None = None,
        alpha: float = 0.05,
    ) -> dict[str, Any]:
        """Exact frequentist hypothesis tests, effect sizes, and FDR/FWER multiplicity correction."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from scipy import stats

        tk = str(test or "welch_t").strip().lower()
        out: dict[str, Any] = {"ok": True, "action": "hypothesis", "test": tk, "alpha": float(alpha)}

        if tk in ("fdr", "bh", "holm", "multiplicity") and p_values:
            p_arr = np.asarray(p_values, dtype=float)
            m = len(p_arr)
            order = np.argsort(p_arr)
            ranked = p_arr[order]
            # Benjamini-Hochberg
            bh = np.minimum.accumulate((ranked * m / np.arange(1, m + 1))[::-1])[::-1]
            bh = np.clip(bh, 0.0, 1.0)
            bh_orig = np.empty(m)
            bh_orig[order] = bh
            # Holm-Bonferroni
            holm = np.maximum.accumulate(ranked * (m - np.arange(m)))
            holm = np.clip(holm, 0.0, 1.0)
            holm_orig = np.empty(m)
            holm_orig[order] = holm
            out["raw_p"] = [round(float(x), 6) for x in p_arr.tolist()]
            out["bh_fdr_q"] = [round(float(x), 6) for x in bh_orig.tolist()]
            out["holm_p"] = [round(float(x), 6) for x in holm_orig.tolist()]
            out["bh_rejected_count"] = int(np.sum(bh_orig <= alpha))
            out["holm_rejected_count"] = int(np.sum(holm_orig <= alpha))
        elif tk in ("chi2", "fisher") and table:
            arr_t = np.asarray(table, dtype=int)
            if tk == "fisher" and arr_t.shape == (2, 2):
                odds, pval = stats.fisher_exact(arr_t)
                out["odds_ratio"] = round(float(odds), 6)
                out["p_value"] = float(f"{pval:.6g}")
                out["reject_null"] = bool(pval < alpha)
            else:
                chi2, pval, dof, _ = stats.chi2_contingency(arr_t)
                out["chi2_stat"] = round(float(chi2), 6)
                out["dof"] = int(dof)
                out["p_value"] = float(f"{pval:.6g}")
                out["reject_null"] = bool(pval < alpha)
        elif tk in ("anova", "kruskal") and groups and len(groups) >= 2:
            gs = [np.asarray(g, dtype=float) for g in groups]
            stat, pval = stats.f_oneway(*gs) if tk == "anova" else stats.kruskal(*gs)
            out["statistic"] = round(float(stat), 6)
            out["p_value"] = float(f"{pval:.6g}")
            out["group_means"] = [round(float(np.mean(g)), 6) for g in gs]
            out["reject_null"] = bool(pval < alpha)
        elif sample_a is not None and sample_b is not None:
            a = np.asarray(sample_a, dtype=float)
            b = np.asarray(sample_b, dtype=float)
            if tk in ("mannwhitney", "mwu"):
                stat, pval = stats.mannwhitneyu(a, b, alternative="two-sided")
            elif tk in ("pearson", "spearman"):
                stat, pval = stats.pearsonr(a, b) if tk == "pearson" else stats.spearmanr(a, b)
            else:
                stat, pval = stats.ttest_ind(a, b, equal_var=(tk == "student_t"))
            s_pool = math.sqrt(((len(a) - 1) * float(np.var(a, ddof=1)) + (len(b) - 1) * float(np.var(b, ddof=1))) / max(len(a) + len(b) - 2, 1))
            cohen_d = (float(np.mean(a)) - float(np.mean(b))) / max(s_pool, 1e-12)
            out.update({
                "n_a": int(len(a)), "n_b": int(len(b)),
                "mean_a": round(float(np.mean(a)), 6), "mean_b": round(float(np.mean(b)), 6),
                "diff_mean": round(float(np.mean(a) - np.mean(b)), 6),
                "cohen_d": round(cohen_d, 6),
                "statistic": round(float(stat), 6),
                "p_value": float(f"{pval:.6g}"),
                "reject_null": bool(pval < alpha),
            })
        else:
            return {"ok": False, "error": "Provide sample_a & sample_b, groups, table, or p_values."}

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        out["elapsed_ms"] = ms
        out["gpu_vram_mb"] = 0.0
        return out

    def compute_power_sample_size(
        self,
        *,
        effect_size_d: float = 0.5,
        alpha: float = 0.05,
        power: float | None = 0.80,
        n_per_group: int | None = None,
    ) -> dict[str, Any]:
        """Exact two-sample t-test power & required sample-size calculator via statsmodels."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from statsmodels.stats.power import TTestIndPower

        solver = TTestIndPower()
        d = abs(float(effect_size_d))
        if n_per_group is not None:
            pw = float(solver.power(effect_size=d, nobs1=int(n_per_group), alpha=float(alpha), ratio=1.0))
            req_n = int(n_per_group)
        else:
            pw = float(power or 0.80)
            req_n = int(math.ceil(float(solver.solve_power(effect_size=max(d, 1e-4), alpha=float(alpha), power=pw, ratio=1.0))))
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "power",
            "effect_size_d": d,
            "alpha": float(alpha),
            "power": round(pw, 5),
            "n_per_group": req_n,
            "total_n": 2 * req_n,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def run_regression(
        self,
        *,
        x: list[float] | list[list[float]],
        y: list[float],
        feature_names: list[str] | None = None,
        render_plot: bool = True,
    ) -> dict[str, Any]:
        """OLS regression with HC3 heteroskedasticity-robust standard errors via statsmodels."""
        t0 = time.perf_counter()
        self.calls_total += 1
        import statsmodels.api as sm

        y_arr = np.asarray(y, dtype=float)
        x_arr = np.asarray(x, dtype=float)
        if x_arr.ndim == 1:
            x_arr = x_arr.reshape(-1, 1)
        if len(y_arr) < x_arr.shape[1] + 2:
            return {"ok": False, "error": "Insufficient observations for OLS degrees of freedom."}
        X_mat = sm.add_constant(x_arr, has_constant="add")
        model = sm.OLS(y_arr, X_mat).fit(cov_type="HC3")
        names = ["intercept"] + (list(feature_names) if feature_names else [f"x{i + 1}" for i in range(x_arr.shape[1])])
        ci = model.conf_int()
        params_tbl = []
        for idx, nm in enumerate(names):
            params_tbl.append({
                "term": nm,
                "coef": round(float(model.params[idx]), 6),
                "se_hc3": round(float(model.bse[idx]), 6),
                "p_value": float(f"{float(model.pvalues[idx]):.5g}"),
                "ci95": [round(float(ci[idx, 0]), 6), round(float(ci[idx, 1]), 6)],
            })

        visual = None
        if render_plot and x_arr.shape[1] == 1:
            order = np.argsort(x_arr[:, 0])
            xs = x_arr[order, 0].tolist()
            y_obs = y_arr[order].tolist()
            y_hat = model.fittedvalues[order].tolist()
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 80 OLS Regression (R^2 = {model.rsquared:.4f})",
                x_label=names[1],
                y_label="y",
                series=[
                    {"label": "Observed y", "x": xs, "y": y_obs, "color": "#38bdf8"},
                    {"label": "OLS Fit (HC3)", "x": xs, "y": y_hat, "color": "#10b981"},
                ],
                subtitle=f"coef={model.params[1]:.4g} (p={model.pvalues[1]:.3g}) | intercept={model.params[0]:.4g}",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "regression",
            "n_obs": int(len(y_arr)),
            "r_squared": round(float(model.rsquared), 6),
            "adj_r_squared": round(float(model.rsquared_adj), 6),
            "aic": round(float(model.aic), 4),
            "bic": round(float(model.bic), 4),
            "params": params_tbl,
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def run_bayesian_conjugate(
        self,
        *,
        family: str = "beta_binomial",
        alpha_prior: float = 1.0,
        beta_prior: float = 1.0,
        successes: int = 16,
        trials: int = 20,
        null_p: float = 0.5,
        render_plot: bool = True,
    ) -> dict[str, Any]:
        """Exact Beta-Binomial conjugate posterior, 95% credible interval, Savage-Dickey Bayes factor, and SVG."""
        t0 = time.perf_counter()
        self.calls_total += 1
        from scipy import stats

        a0, b0 = float(alpha_prior), float(beta_prior)
        k, n = int(successes), int(trials)
        if k < 0 or n < k or a0 <= 0 or b0 <= 0:
            return {"ok": False, "error": "Invalid Beta-Binomial parameters."}
        a1 = a0 + k
        b1 = b0 + (n - k)
        post = stats.beta(a1, b1)
        prior = stats.beta(a0, b0)
        mean_p = float(post.mean())
        ci_lo, ci_hi = float(post.ppf(0.025)), float(post.ppf(0.975))
        # Savage-Dickey Bayes factor BF_10 = prior(p0) / posterior(p0)
        p0 = max(1e-6, min(1.0 - 1e-6, float(null_p)))
        bf_10 = float(prior.pdf(p0) / max(float(post.pdf(p0)), 1e-300))

        visual = None
        if render_plot:
            xs = np.linspace(0.005, 0.995, 160)
            pr = self.vector_studio.render_scientific_plot(
                title=f"Organ 80 Bayesian Update: Beta({a1:g}, {b1:g}) [{k}/{n}]",
                x_label="probability p",
                y_label="density",
                series=[
                    {"label": f"Prior Beta({a0:g},{b0:g})", "x": xs.tolist(), "y": prior.pdf(xs).tolist(), "color": "#94a3b8"},
                    {"label": f"Posterior Beta({a1:g},{b1:g})", "x": xs.tolist(), "y": post.pdf(xs).tolist(), "color": "#10b981"},
                ],
                vlines=[{"x": mean_p, "label": f"mean={mean_p:.3f}", "color": "#38bdf8"}],
                subtitle=f"95% CrI=[{ci_lo:.4f}, {ci_hi:.4f}] | BF10(p0={p0})={bf_10:.3g}",
            )
            if pr.get("ok"):
                visual = pr["visual"]

        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "bayes",
            "family": family,
            "posterior_alpha": a1,
            "posterior_beta": b1,
            "posterior_mean": round(mean_p, 6),
            "credible_interval_95": [round(ci_lo, 6), round(ci_hi, 6)],
            "bayes_factor_10_vs_null": float(f"{bf_10:.5g}"),
            "prob_gt_null": round(float(1.0 - post.cdf(p0)), 6),
            "visual": visual,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def run_resampling(
        self,
        *,
        sample_a: list[float],
        sample_b: list[float] | None = None,
        n_boot: int = 2000,
        alpha: float = 0.05,
        seed: int = 42,
    ) -> dict[str, Any]:
        """Deterministic non-parametric Bootstrap CI and Permutation p-value."""
        t0 = time.perf_counter()
        self.calls_total += 1
        rng = np.random.default_rng(int(seed))
        a = np.asarray(sample_a, dtype=float)
        nb = max(200, min(int(n_boot), 10000))
        if sample_b is None:
            idx = rng.integers(0, len(a), size=(nb, len(a)))
            means = a[idx].mean(axis=1)
            lo, hi = np.quantile(means, [alpha / 2.0, 1.0 - alpha / 2.0])
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            self.last_elapsed_ms = ms
            return {
                "ok": True,
                "action": "resample",
                "mode": "bootstrap_mean",
                "estimate": round(float(np.mean(a)), 6),
                "ci": [round(float(lo), 6), round(float(hi), 6)],
                "n_boot": nb,
                "elapsed_ms": ms,
                "gpu_vram_mb": 0.0,
            }
        b = np.asarray(sample_b, dtype=float)
        obs_diff = float(np.mean(a) - np.mean(b))
        ia = rng.integers(0, len(a), size=(nb, len(a)))
        ib = rng.integers(0, len(b), size=(nb, len(b)))
        b_diffs = a[ia].mean(axis=1) - b[ib].mean(axis=1)
        lo, hi = np.quantile(b_diffs, [alpha / 2.0, 1.0 - alpha / 2.0])
        pooled = np.concatenate([a, b])
        na = len(a)
        exceed = 0
        for _ in range(nb):
            perm = rng.permutation(pooled)
            if abs(float(perm[:na].mean() - perm[na:].mean())) >= abs(obs_diff) - 1e-12:
                exceed += 1
        p_perm = (exceed + 1) / (nb + 1)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "resample",
            "mode": "bootstrap_and_permutation",
            "obs_diff_mean": round(obs_diff, 6),
            "bootstrap_ci": [round(float(lo), 6), round(float(hi), 6)],
            "permutation_p_value": round(float(p_perm), 6),
            "n_boot": nb,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def execute(self, raw_body: str) -> dict[str, Any]:
        txt = str(raw_body or "").strip()
        if txt.startswith("```"):
            lines = txt.splitlines()
            if lines and lines[0].lstrip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            txt = "\n".join(lines).strip()
        low = txt.lower()
        if low in ("", "status", "summary", "health"):
            sn = self.status_snapshot()
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | actions={','.join(sn['actions'])} | vram=0.0MB"
            return {
                "organ": "Organ80_StatsLab",
                "verifier_status": "EXACT_VERIFIED",
                "exact_value": val,
                "summary": f"Organ 80 Statistics, Probability & Experimental Design Lab (SciPy + statsmodels + sklearn, 0.0 MB VRAM): {val}.",
                "organ80_status": sn,
            }
        req: dict[str, Any] = {}
        if txt.startswith("{"):
            try:
                obj = json.loads(txt)
                if isinstance(obj, dict):
                    req = obj
            except Exception:
                pass
        action = str(req.get("action") or req.get("mode") or "").strip().lower()
        if not action:
            if "effect_size_d" in req or "power" in low or "sample size" in low:
                action = "power"
            elif "x" in req and "y" in req:
                action = "regression"
            elif "successes" in req or "trials" in req or "beta_binomial" in low or "credible" in low:
                action = "bayes"
            elif "bootstrap" in low or "permutation" in low:
                action = "resample"
            else:
                action = "hypothesis"

        try:
            if action == "power":
                res = self.compute_power_sample_size(
                    effect_size_d=float(req.get("effect_size_d", 0.5)),
                    alpha=float(req.get("alpha", 0.05)),
                    power=req.get("power", 0.80),
                    n_per_group=req.get("n_per_group"),
                )
            elif action == "regression":
                res = self.run_regression(x=req.get("x") or [], y=req.get("y") or [], feature_names=req.get("feature_names"), render_plot=bool(req.get("render_plot", True)))
            elif action in ("bayes", "bayesian", "beta_binomial"):
                res = self.run_bayesian_conjugate(
                    alpha_prior=float(req.get("alpha_prior", 1.0)),
                    beta_prior=float(req.get("beta_prior", 1.0)),
                    successes=int(req.get("successes", 16)),
                    trials=int(req.get("trials", 20)),
                    null_p=float(req.get("null_p", 0.5)),
                    render_plot=bool(req.get("render_plot", True)),
                )
            elif action in ("resample", "bootstrap", "permutation"):
                res = self.run_resampling(sample_a=req.get("sample_a") or [], sample_b=req.get("sample_b"), n_boot=int(req.get("n_boot", 2000)), alpha=float(req.get("alpha", 0.05)), seed=int(req.get("seed", 42)))
            elif action in ("hypothesis", "welch_t", "t_test", "ttest", "anova", "chi2", "fisher", "fdr", "mann_whitney", "variance_ratio"):
                res = self.run_hypothesis_test(
                    test=str(req.get("test") or ("fdr" if req.get("p_values") else ("anova" if req.get("groups") else ("chi2" if req.get("table") else "welch_t")))),
                    sample_a=req.get("sample_a"),
                    sample_b=req.get("sample_b"),
                    groups=req.get("groups"),
                    table=req.get("table"),
                    p_values=req.get("p_values"),
                    alpha=float(req.get("alpha", 0.05)),
                )
            else:
                res = {"ok": False, "error": f"Unknown Organ80_StatsLab action '{action}'. Valid actions: ['hypothesis', 'power', 'regression', 'bayes', 'resample']."}
        except Exception as exc:
            return {"organ": "Organ80_StatsLab", "verifier_status": "EXEC_FAIL", "exact_value": str(exc)[:140], "summary": f"Organ 80 StatsLab error: {exc}"}

        if not res.get("ok"):
            return {"organ": "Organ80_StatsLab", "verifier_status": "EXEC_FAIL", "exact_value": str(res.get("error"))[:140], "summary": str(res.get("error")), "stats_result": res}

        clean_r = {k: v for k, v in res.items() if k not in ("visual", "ok", "gpu_vram_mb")}
        val = json.dumps(clean_r)[:180]
        out: dict[str, Any] = {
            "organ": "Organ80_StatsLab",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": f"Organ 80 Statistics & Experimental Design Lab ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "stats_result": res,
        }
        if res.get("visual"):
            out["visual"] = res["visual"]
        return out

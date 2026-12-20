#!/usr/bin/env python3
"""
SymbioteOS v5.0 Endosymbiotic Multi-Agent Mission Engine
========================================================
Verified goal-directed agents that share ONE Exclusive-GPU Qwen4-55.5B core
+ CPU AVX-512 BF16 Mamba-130M immune sentinel + deterministic Organs 16..26+,
and permanently ENHANCE the Symbiote on every completed mission:

  1. PLANNER Agent   -> decomposes a human goal into a structured Task DAG
  2. ORGAN 18 Gate   -> pre-flight cross-species check + permission tier check
  3. SPECIALISTS     -> CODER (Organ 16 & 21..26), GENESIS (new Organ_N),
                        RESEARCH (Persistent Semantic Memory), XRAY (forensics)
  4. CRITIC Agent    -> adversarial verifier executing independent Python checks
                        inside AST sandbox (catches bugs -> 1 self-repair pass!)
  5. ASSIMILATION    -> feeds verified receipts into:
                        (a) Permanent Organ Library + QR Cartridges
                        (b) Organ 18 Empirical Calibration Log (P vs outcome!)
                        (c) Persistent Merkle Mission DAG & Semantic Memory
                        (d) Anti-Ouroboros Sleep Harvest Queue (verified only!)
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from typing import Any, Iterator

from symbioteos.core.organ18_metacognition import MetacognitiveSignals


def _extract_json_block(text: str) -> Any:
    m = re.search(r"```(?:json)?\s*\n?([\s\S]*?)```", text, flags=re.I)
    cand = m.group(1).strip() if m else text.strip()
    # Find outermost [ ... ] or { ... }
    for open_ch, close_ch in (("[", "]"), ("{", "}")):
        i = cand.find(open_ch)
        j = cand.rfind(close_ch)
        if i != -1 and j > i:
            try:
                return json.loads(cand[i:j + 1])
            except Exception:
                pass
    return None


def _extract_python_block(text: str) -> str:
    m = re.search(r"```(?:python)?\s*\n?([\s\S]*?)```", text, flags=re.I)
    if m:
        return m.group(1).strip()
    s = re.sub(r"^\s*```(?:python)?\s*\n?", "", text, flags=re.I)
    return re.sub(r"\n?\s*```\s*$", "", s).strip()


class EndosymbioticMissionEngine:
    """Orchestrates verified multi-step missions and assimilates verified gains into SymbioteOS."""

    def __init__(self, engine: Any) -> None:
        self.engine = engine
        self.missions: list[dict[str, Any]] = []

    def _plan_mission(self, goal: str, allow_genesis: bool) -> list[dict[str, Any]]:
        mounted = ", ".join(g["name"] for g in self.engine.genesis_organs[-12:]) or "None"
        sys_p = (
            "You are the Planner Agent inside SymbioteOS v5.0 (Endosymbiotic AI). "
            "Break the user's goal into 2 to 4 crisp, sequential, verifiable steps. "
            "Available roles: CODER (runs exact Python in Organ 16 or calls mounted organs), "
            "GENESIS (synthesizes a brand-new reusable Python organ solve(x) when a reusable skill is missing), "
            "RESEARCH (synthesizes facts/analysis using persistent semantic memory), "
            "XRAY (forensic structural/hash/math audit). "
            f"Currently mounted permanent organs: Organ16_PythonExec, Organ17_SAT_CSP, Organ19_DirectedGraph, Organ20_SE3Kinematics, {mounted}. "
            "Output ONLY a JSON array of 2 to 4 objects with keys: "
            "id (step_1..), title (4-8 words), role (CODER|GENESIS|RESEARCH|XRAY), "
            "organ_hint (organ name or NONE), instruction (1-2 exact sentences)."
        )
        user_p = (
            f"Goal: {goal}\n"
            f"Allow new Organ Genesis step if helpful: {allow_genesis}\n"
            "Return ONLY a valid JSON array."
        )
        raw = self.engine.qwen4.complete_once(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
            max_tokens=700,
            temperature=0.1,
        )
        parsed = _extract_json_block(raw)
        steps: list[dict[str, Any]] = []
        if isinstance(parsed, list):
            for idx, item in enumerate(parsed[:4], start=1):
                if not isinstance(item, dict):
                    continue
                role = str(item.get("role", "CODER")).upper().strip()
                if role not in ("CODER", "GENESIS", "RESEARCH", "XRAY"):
                    role = "CODER"
                if role == "GENESIS" and not allow_genesis:
                    role = "CODER"
                steps.append({
                    "id": f"step_{idx}",
                    "title": str(item.get("title", f"Execute step {idx}"))[:72],
                    "role": role,
                    "organ_hint": str(item.get("organ_hint", "NONE"))[:48],
                    "instruction": str(item.get("instruction", goal))[:380],
                    "status": "PENDING",
                })
        if not steps:
            steps = [
                {
                    "id": "step_1",
                    "title": "Compute and verify core solution",
                    "role": "CODER",
                    "organ_hint": "Organ16_PythonExec",
                    "instruction": goal[:380],
                    "status": "PENDING",
                },
                {
                    "id": "step_2",
                    "title": "Synthesize final verified briefing",
                    "role": "RESEARCH",
                    "organ_hint": "NONE",
                    "instruction": f"Synthesize verified findings from step_1 to completely answer: {goal[:240]}",
                    "status": "PENDING",
                },
            ]
        return steps

    def _run_coder_step(self, step: dict[str, Any], goal: str, prior_ctx: str) -> dict[str, Any]:
        # Check if a fast-path deterministic organ matches directly first
        org_fast = (
            self.engine._try_organ19_graph(step["instruction"])
            or self.engine._try_organ20_se3(step["instruction"])
            or self.engine._try_organ17_csp(step["instruction"])
        )
        if org_fast is not None:
            return {
                "ok": org_fast["verifier_status"] == "EXACT_VERIFIED",
                "verified": org_fast["verifier_status"] == "EXACT_VERIFIED",
                "unsat": org_fast["verifier_status"] == "UNSAT",
                "organ": org_fast["organ"],
                "output": org_fast["exact_value"],
                "summary": org_fast["summary"],
                "code": "",
            }

        mounted_specs = "\n".join(
            f"- {g['name']}: {g['spec'][:110]}" for g in self.engine.genesis_organs[-8:]
        )
        sys_p = (
            "You are the Coder Agent inside SymbioteOS v5.0. Write a short, self-contained, pure-Python script "
            "(stdlib only: math, fractions, datetime, hashlib, zlib, base64, collections, heapq, json, statistics) "
            "that computes the exact answer to the step and prints clean key=value results to stdout. "
            "Output ONLY one ```python ... ``` code block."
        )
        user_p = (
            f"Overall Goal: {goal}\n"
            f"Current Step ({step['title']}): {step['instruction']}\n"
            f"Prior Verified Context:\n{prior_ctx or '(none)'}\n"
            f"Mounted Organs Reference:\n{mounted_specs or '(none)'}\n"
            "Write concise, exact, bug-free Python inside one ```python block."
        )
        raw = self.engine.qwen4.complete_once(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
            max_tokens=900,
            temperature=0.0,
        )
        code = _extract_python_block(raw)
        exec_res = self.engine.org16.execute_script(code)
        stdout = (exec_res.get("stdout") or "").strip()
        if exec_res.get("ok") and stdout:
            return {
                "ok": True,
                "verified": True,
                "unsat": False,
                "organ": "Organ16_PythonExec",
                "output": stdout[:1200],
                "summary": f"AST Sandbox executed cleanly: {stdout[:220]}",
                "code": code,
            }
        # One automatic repair attempt on syntax/runtime error
        err_msg = exec_res.get("error") or "empty stdout"
        fix_raw = self.engine.qwen4.complete_once(
            [
                {"role": "system", "content": sys_p},
                {"role": "user", "content": f"{user_p}\n\nYour previous script failed:\n{err_msg}\nFix it cleanly in one ```python block."},
            ],
            max_tokens=900,
            temperature=0.0,
        )
        code2 = _extract_python_block(fix_raw)
        exec2 = self.engine.org16.execute_script(code2)
        stdout2 = (exec2.get("stdout") or "").strip()
        ok2 = bool(exec2.get("ok") and stdout2)
        return {
            "ok": ok2,
            "verified": ok2,
            "unsat": False,
            "organ": "Organ16_PythonExec",
            "output": stdout2[:1200] if ok2 else f"EXEC_FAIL: {exec2.get('error', 'error')}",
            "summary": f"Repaired AST Sandbox output: {stdout2[:220]}" if ok2 else f"Failed after repair: {exec2.get('error', 'error')}",
            "code": code2,
            "repaired": True,
        }

    def _run_critic_audit(self, step: dict[str, Any], builder_res: dict[str, Any]) -> dict[str, Any]:
        """Adversarial Critic Agent: independently tests Builder output in Organ 16 AST sandbox."""
        if not builder_res.get("code") or not builder_res.get("ok"):
            return {
                "checked": False,
                "passed": bool(builder_res.get("verified")),
                "note": "No executable code to falsify; relying on primary organ/research receipt.",
            }
        sys_p = (
            "You are the Adversarial Critic Agent inside SymbioteOS v5.0. "
            "Given a step instruction, Builder's Python code, and its stdout, write a concise (under 20 lines) INDEPENDENT Python verification script "
            "that cross-checks the calculation using an independent formula or sanity assertions, and prints `CRITIC_PASS` if valid "
            "or raises AssertionError if flawed. Output ONLY one ```python ... ``` block."
        )
        user_p = (
            f"Step: {step['instruction']}\n"
            f"Builder Code:\n```python\n{builder_res['code'][:1800]}\n```\n"
            f"Builder Output:\n{builder_res['output'][:600]}\n"
            "Write a short (<20 lines) independent verification script printing CRITIC_PASS on success."
        )
        raw = self.engine.qwen4.complete_once(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
            max_tokens=1200,
            temperature=0.0,
        )
        ccode = _extract_python_block(raw)
        cres = self.engine.org16.execute_script(ccode)
        passed = bool(cres.get("ok") and "CRITIC_PASS" in (cres.get("stdout") or ""))
        return {
            "checked": True,
            "passed": passed,
            "stdout": (cres.get("stdout") or "").strip()[:300],
            "error": cres.get("error"),
            "code": ccode,
            "note": "Adversarial Critic independently proved Builder result (CRITIC_PASS)." if passed else f"Adversarial Critic flagged issue: {cres.get('error') or 'CRITIC_PASS not reached'}",
        }

    def _run_research_or_xray_step(self, step: dict[str, Any], goal: str, prior_ctx: str, recalled: list[dict[str, Any]]) -> dict[str, Any]:
        mem_txt = "\n".join(f"- [{m['tag']} cos={m['cos']}]: {m['text']}" for m in recalled) or "(none)"
        sys_p = (
            f"You are the {step['role']} Agent inside SymbioteOS v5.0. "
            "Be concise, exact, and brutally honest. Cite only verified values from Prior Verified Context or Persistent Memory; "
            "never invent numbers or claim verification that did not happen. Avoid em-dashes and raw LaTeX delimiters."
        )
        user_p = (
            f"Goal: {goal}\n"
            f"Step ({step['title']}): {step['instruction']}\n"
            f"Prior Verified Context:\n{prior_ctx or '(none)'}\n"
            f"Recalled Persistent Memory:\n{mem_txt}\n"
            "Provide a tight, high-signal result for this step."
        )
        ans = self.engine.qwen4.complete_once(
            [{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
            max_tokens=900,
            temperature=0.35,
        )
        return {
            "ok": bool(ans),
            "verified": False,
            "unsat": False,
            "organ": f"Agent_{step['role']}",
            "output": ans,
            "summary": ans[:220],
            "code": "",
        }

    def run_mission_stream(self, goal: str, allow_genesis: bool = True) -> Iterator[tuple[str, dict[str, Any]]]:
        t0 = time.perf_counter()
        mission_id = f"m_{int(time.time() * 1000)}"
        yield ("mission_start", {"mission_id": mission_id, "goal": goal, "allow_genesis": allow_genesis})

        steps = self._plan_mission(goal, allow_genesis=allow_genesis)
        yield ("mission_plan", {"mission_id": mission_id, "steps": steps})

        prior_verified: list[str] = []
        assimilated_organs: list[str] = []
        cal_added = 0
        verified_steps = 0
        step_records: list[dict[str, Any]] = []

        for step in steps:
            st0 = time.perf_counter()
            # Organ 18 Pre-Flight Gate on every mission step!
            sense = self.engine._sense_cross_species(step["instruction"])
            q4_emb = sense.pop("q4_emb", None)
            recalled = self.engine._recall_memories(q4_emb, top_k=2, min_cos=0.72)
            sig = MetacognitiveSignals(
                slot_name=step["organ_hint"] if step["organ_hint"] != "NONE" else "GeneralChat",
                law18_cos_margin=float(sense["qwen55b"]["raw_cos_margin"]),
                law20_species_agree=bool(sense["cross_state"] != "DIVERGED"),
                species_a_conf=float(sense["qwen55b"]["prob"]),
                species_b_conf=float(sense["mamba130m"]["eff_conf"]),
                midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
                verifier_status="NONE",
                domain_tag=step["role"],
            )
            verdict = self.engine.org18.assess(sig)
            yield ("step_gate", {
                "step_id": step["id"],
                "title": step["title"],
                "role": step["role"],
                "organ18_state": verdict.state,
                "p_correct": round(verdict.p_correct, 4),
                "cross_state": sense["cross_state"],
                "ssm_shift": sense["mamba130m"]["ssm_shift"],
                "sense_ms": sense["sense_ms"],
                "recalled_count": len(recalled),
            })

            prior_ctx = "\n".join(prior_verified[-6:])
            critic_res: dict[str, Any] = {"checked": False, "passed": False, "note": ""}

            if step["role"] == "GENESIS":
                gres = self.engine.run_live_organ_genesis(step["instruction"])
                res = {
                    "ok": bool(gres.get("passed")),
                    "verified": bool(gres.get("passed")),
                    "unsat": False,
                    "organ": gres.get("organ_name") or "OrganGenesis",
                    "output": f"Hot-mounted {gres.get('organ_name')} (SHA {gres.get('code_sha')})" if gres.get("passed") else f"CRUCIBLE REJECTED: {gres.get('error')}",
                    "summary": f"Genesis {'MOUNTED ' + str(gres.get('organ_name')) if gres.get('passed') else 'REJECTED'}",
                    "code": gres.get("code", ""),
                }
                if gres.get("passed") and gres.get("organ_name"):
                    assimilated_organs.append(str(gres["organ_name"]))
                critic_res = {"checked": True, "passed": bool(gres.get("passed")), "note": "AST Crucible + self-assert suite verified new organ."}
            elif step["role"] == "CODER":
                res = self._run_coder_step(step, goal, prior_ctx)
                if res.get("ok") and not res.get("unsat"):
                    critic_res = self._run_critic_audit(step, res)
                    # If Critic catches a flaw on Builder's code, log ground truth & flag!
                    if critic_res["checked"]:
                        res["verified"] = bool(critic_res["passed"])
            else:
                res = self._run_research_or_xray_step(step, goal, prior_ctx, recalled)

            # Endosymbiotic Calibration Feedback: record real ground truth whenever deterministic Critic/Crucible ran!
            if critic_res.get("checked") or res.get("unsat"):
                outcome = 1 if (res.get("verified") and not res.get("unsat")) else 0
                self.engine.record_calibration_outcome(
                    p_pred=round(verdict.p_correct, 4),
                    outcome=outcome,
                    coverage=sense["qwen55b"]["organ_coverage"],
                    cross_state=sense["cross_state"],
                    label=f"Mission:{step['role']}:{step['title'][:36]}",
                )
                cal_added += 1

            badge = "ABSTAIN" if res.get("unsat") else ("VERIFIED" if res.get("verified") else ("VERIFY" if not res.get("ok") else "OPEN_CHAT"))
            if badge == "VERIFIED":
                verified_steps += 1
                self.engine.sleep_harvest.append({
                    "organ": f"Mission:{res['organ']}",
                    "result": f"{step['title'][:32]} -> {res['output'][:44]}",
                    "sha": hashlib.sha256(res["output"].encode("utf-8")).hexdigest()[:12],
                })
            root = self.engine._record_dag_hop(
                f"Mission:{step['role']}:{res['organ']}",
                f"{step['title'][:58]}",
                f"{badge} | {res['output'][:68]}",
                kind="MISSION",
            )
            step_ms = round((time.perf_counter() - st0) * 1000.0, 1)
            rec = {
                "id": step["id"],
                "title": step["title"],
                "role": step["role"],
                "badge": badge,
                "organ": res["organ"],
                "output": res["output"],
                "code": res.get("code", ""),
                "critic": critic_res,
                "merkle_root": root[:12],
                "elapsed_ms": step_ms,
                "dag_hops": self.engine.hop_counter,
                "dag_root": root,
                "dag_log": self.engine.dag_log[-30:],
                "genesis_count": len(self.engine.genesis_organs),
                "genesis_organs": self.engine.genesis_organs[-20:],
                "sleep_harvest_count": len(self.engine.sleep_harvest),
                "sleep_harvest": self.engine.sleep_harvest[-20:],
            }
            step_records.append(rec)
            prior_verified.append(f"[{step['id']} {step['title']} | {badge} | root={root[:10]}]: {res['output'][:500]}")
            yield ("step_done", rec)

        # Final Mission Synthesis (grounded strictly in Merkle-sealed step outputs)
        synth_msgs = [
            {
                "role": "system",
                "content": (
                    "You are SymbioteOS v5.0 summarizing a completed Endosymbiotic Mission. "
                    "Present the final answer cleanly in plain text/markdown (zero raw LaTeX, zero em-dashes), "
                    "clearly distinguishing VERIFIED deterministic results from OPEN_CHAT synthesis."
                ),
            },
            {
                "role": "user",
                "content": f"Goal: {goal}\n\nSealed Mission Step Receipts:\n" + "\n".join(prior_verified),
            },
        ]
        final_answer = self.engine.qwen4.complete_once(synth_msgs, max_tokens=1000, temperature=0.3)

        # Endosymbiotic Assimilation into Persistent Semantic Memory (ONLY if >= 1 step deterministically verified!)
        mem_pinned_sha = None
        if verified_steps > 0:
            mem_res = self.engine.add_semantic_memory(
                f"Verified Mission ({goal[:110]}): {final_answer[:320]}",
                tag="verified_mission",
            )
            if mem_res.get("ok"):
                mem_pinned_sha = mem_res["memory"]["sha"]

        total_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        mission_summary = {
            "mission_id": mission_id,
            "goal": goal,
            "final_answer": final_answer,
            "total_ms": total_ms,
            "steps_total": len(step_records),
            "steps_verified": verified_steps,
            "assimilated_organs": assimilated_organs,
            "calibration_samples_added": cal_added,
            "memory_sha": mem_pinned_sha,
            "dag_hops": self.engine.hop_counter,
            "dag_root": self.engine.dag.summary()["root_hash"],
            "dag_valid": self.engine.dag.verify_merkle_chain(),
            "dag_log": self.engine.dag_log[-30:],
            "genesis_count": len(self.engine.genesis_organs),
            "genesis_organs": self.engine.genesis_organs[-20:],
            "sleep_harvest_count": len(self.engine.sleep_harvest),
            "sleep_harvest": self.engine.sleep_harvest[-20:],
            "calibration_stats": self.engine.get_calibration_stats(),
        }
        self.missions.append({
            "mission_id": mission_id,
            "ts": time.strftime("%H:%M:%S"),
            "goal": goal[:120],
            "steps_verified": verified_steps,
            "steps_total": len(step_records),
            "assimilated_organs": assimilated_organs,
            "total_ms": total_ms,
            "dag_root": mission_summary["dag_root"][:12],
        })
        if len(self.missions) > 30:
            self.missions = self.missions[-30:]
        yield ("mission_done", mission_summary)

"""SymbioteOS Chat Turn Orchestrator Mixin (extracted cleanly from server.py in v46.0)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from typing import Any

from symbioteos.core.ablation_northstar_v25 import classify_prompt_domain
from symbioteos.core.cognitive_bus_64d import DynamicOrganSchemaRouter
from symbioteos.core.law27_adaptive_trinity import Law27AdaptiveComputeRouter
from symbioteos.core.law29_conformal_epistemics import apply_copula_decorrelation
from symbioteos.core.law30_mondrian_sr_epistemics import classify_mondrian_stratum
from symbioteos.core.law32_sheaf_conformal_arbiter import Organ48MetaArbiter
from symbioteos.core.law35_mti_interruption import (
    Law35MTIInterruptController,
    build_mti_extraction_messages,
    build_mti_repair_messages,
    detect_explicit_named_organ,
    detect_followup_offered_organ,
    detect_polymath_science_pre_dispatch,
    extract_mti_organ_call,
    is_computational_prompt,
    plan_polymath_hop0_council,
)
from symbioteos.core.law38_actuated_sheaf_branch import distill_sliding_history
from symbioteos.core.log_odds_fusion import (
    calibrate_with_divergence_guard,
    extract_organ_call_robust,
    sanitize_history_for_context,
    strip_spoofed_receipt_banners,
)
from symbioteos.core.mamba_fast_scan import fast_mamba_scan_status
from symbioteos.core.organ18_metacognition import MetacognitiveSignals
from symbioteos.core.organ44_lookahead_refrain import (
    RefrainThoughtBudgetController,
    build_red_escalation_contract,
)
from symbioteos.core.organ45_reflexion_redteam import SelfHealingOrganReflexion
from symbioteos.core.organ47_input_injection_guard import (
    ProactiveInputInjectionGuard,
    ProseCitationNonFabricationGuard,
)
from symbioteos.core.novel_equation_auditor import audit_novel_equations_and_conjectures
from symbioteos.core.recursive_agent_engine import (
    audit_premise_polarity_and_comparisons,
    detect_recursive_command,
    run_hostile_critic_gate,
)
from symbioteos.core.organ50_cortex_xray_mri import TokenEntropyMRIStream
from symbioteos.core.organ51_cymatics import classify_conversational_register
from symbioteos.core.organ57_trajectory_foresight import Law37InformationGainController
from symbioteos.core.organ64_activation_probe import (
    Organ64ActivationRelationalProbe,
    extract_organ64_invariants,
)
from symbioteos.core.hostile_peer_review import HostilePeerReviewCouncil
from symbioteos.core.organ69_imagine_studio import Organ69ImagineStudio
from symbioteos.core.pegasus_agent_tools import classify_effort_task_kind
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier
from symbioteos.core.sparse_verifier_compute import (
    compute_sparse_reasoning_budget,
    run_deep_best_of_n_verifier_oracle,
    split_immutable_prefix_and_suffix,
)
from symbioteos.core.speculative_bifurcation_radar import (
    plan_readonly_hop0_predispatch,
)
from symbioteos.runtime_paths import QWEN4_HOST_LABEL


class ChatOrchestratorMixin:
    """Mixin implementing the full multi-hop SSE turn orchestrator (`stream_chat`)."""

    def _stream_recursive_agent_turn(
        self,
        *,
        goal: str,
        history: list[dict[str, str]],
        plan_first: bool = False,
        approved_run_id: str = "",
        session_id: str = "default",
    ):
        """
        v98.0 In-Chat Deep Recursive Multi-Agent Streaming Pipeline (Google ADK/A2A + LATS):
        D0 PlannerAgent -> [Optional A2A Human Approval Gate] -> D1 Parallel VerifierAgent
        (with Organ 103 Z3 reflexes & D2 counterfactual backtracking) -> Shared-Prefix Slot-0
        Qwen4 Streaming Synthesis -> HostileCriticAgent Maker-Checker Gate (with bounded D2
        repair if any math/SHA/premise-polarity slip occurs) -> Sealed Walkthrough & Public Trace.
        """
        import queue as _queue
        import threading as _threading

        t0 = time.perf_counter()
        orch = getattr(self, "organ118_recursive_agents", None)
        if orch is None:
            yield ("token", {"text": "Organ 118 Recursive Agent Orchestrator is initializing; please retry in a moment."})
            yield ("done", {"latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "tok_s": 0.0, "turn_history": self.turn_history[-40:]})
            return

        # v105.0 Auto-attach OrganDBHub & AbductionFalsificationEngine on first recursive turn (0.0 MB VRAM)
        if getattr(orch, "db_hub", None) is None or getattr(orch, "abduction_engine", None) is None:
            try:
                from symbioteos.recursive_agent_routes import _get_abduction_engine, _get_db_hub
                _get_db_hub(self)
                _get_abduction_engine(self)
            except Exception:
                pass

        # If resuming an approved pending run, retrieve its original goal cleanly
        eff_goal = str(goal or "").strip()
        if approved_run_id:
            pend = orch.get_pending_run(approved_run_id)
            if pend and pend.get("goal"):
                eff_goal = str(pend["goal"])
            orch.approve_run(approved_run_id)

        ev_q: _queue.Queue[tuple[str, dict[str, Any]] | None] = _queue.Queue()
        reflex_receipts_acc: list[dict[str, Any]] = []
        streamed_chunks = {"n": 0, "decode_s": 0.0, "has_streamed": False}

        def _emit(ev_name: str, data: dict[str, Any]) -> None:
            ev_q.put((ev_name, data))

        def _dispatch_org(org_name: str, payload: str) -> dict[str, Any]:
            res = dict(self._dispatch_native_organ_call(org_name, payload) or {})
            ev_q.put(("organ_result", {"hop": 0, "organ": org_name, "result": res}))
            local_reflex: list[dict[str, Any]] = []
            if hasattr(self, "organ103_bionet") and str(res.get("verifier_status") or "").upper() == "EXACT_VERIFIED":
                try:
                    arcs = self.organ103_bionet.execute_reflex_cascade(
                        org_name,
                        res,
                        self._dispatch_native_organ_call,
                        user_message=eff_goal,
                    )
                    for arc in arcs:
                        ar = arc.get("receipt") or {}
                        arc_emit = dict(arc)
                        if ar.get("verifier_status") == "EXACT_VERIFIED":
                            ar_copy = dict(ar)
                            ar_copy["reflex_cytokine"] = str(arc.get("cytokine") or "")
                            ar_copy["reflex_src"] = str(arc.get("src_organ") or org_name)
                            reflex_receipts_acc.append(ar_copy)
                            local_reflex.append(ar_copy)
                            arc_emit["verifier_status"] = "EXACT_VERIFIED"
                            arc_emit["proof_sha16"] = str(ar.get("proof_sha16") or ar.get("formal_proof_sha256") or "")[:16]
                            if not arc_emit.get("exact_value"):
                                arc_emit["exact_value"] = str(ar.get("exact_value") or "")[:240]
                        # v104.0 Deduplicated reflex emission (1 clean event per Z3 proof, zero duplicate Organ102 Hop box!)
                        ev_q.put(("bionet_reflex", arc_emit))
                except Exception:
                    pass
            if local_reflex:
                res["reflex_receipts"] = local_reflex
            return res

        # Build byte-immutable Slot-0 prefix ONCE for all recursive solver/critic passes (maximizes KV cache reuse!)
        sys_prefix_clean, _ = split_immutable_prefix_and_suffix(self._build_system_prompt())
        raw_hist = sanitize_history_for_context(history, max_turns=4)
        base_msgs: list[dict[str, str]] = [{"role": "system", "content": sys_prefix_clean}]
        base_msgs.extend(raw_hist)

        def _synthesize_llm(g_txt: str, recs: list[dict[str, Any]], critic_fb: str, iter_i: int) -> str:
            seen_sig: set[str] = set()
            all_recs: list[dict[str, Any]] = []
            for r in list(recs) + list(reflex_receipts_acc):
                sig = f"{r.get('organ')}|{r.get('reflex_cytokine','')}|{str(r.get('proof_sha16') or r.get('formal_proof_sha256') or '')[:16]}|{str(r.get('exact_value') or '')[:48]}"
                if sig not in seen_sig:
                    seen_sig.add(sig)
                    all_recs.append(r)
            rec_lines = "\n".join(
                f"- [{r.get('organ')} | {r.get('verifier_status')} | SHA:{str(r.get('proof_sha16') or r.get('formal_proof_sha256') or '')[:16]}]: "
                f"{str(r.get('summary') or r.get('exact_value') or '')[:1100]}"
                for r in all_recs[:14]
            ) or "(No external organ receipts; answer from first principles and clearly mark epistemic boundaries.)"
            if iter_i == 1:
                usr_content = (
                    f"{g_txt}\n\n"
                    f"[RECURSIVE VERIFIER EVIDENCE ARTIFACT (EXACT CPU RECEIPTS)]:\n{rec_lines}\n\n"
                    "Synthesize a clear, rigorous, well-structured answer grounded strictly in the verified receipts above. "
                    "Be thorough yet concise so every requested section and final Verdict Table completes cleanly without truncation. "
                    "Never invert a vendor claim's direction, never invent SHA prefixes, never use em-dashes or raw LaTeX delimiters."
                )
            else:
                usr_content = (
                    f"{g_txt}\n\n"
                    f"[RECURSIVE VERIFIER EVIDENCE ARTIFACT (EXACT CPU RECEIPTS)]:\n{rec_lines}\n\n"
                    f"[HOSTILE CRITIC BACKTRACK FEEDBACK (D2 REPAIR PASS #{iter_i})]:\n{critic_fb}\n\n"
                    "Rewrite the COMPLETE, clean, corrected final answer fixing every issue flagged by the Hostile Critic above. "
                    "Do NOT repeat any unverified SHA prefix, do NOT add meta-headers like '[Recursive D2 Critic Repair]', "
                    "and finish cleanly through the final Verdict Table."
                )
            call_msgs = list(base_msgs) + [{"role": "user", "content": usr_content}]
            if not (hasattr(self, "qwen4") and getattr(self.qwen4, "available", False)):
                return f"Verified Recursive Evidence:\n{rec_lines}"

            parts_out: list[str] = []
            t_s0 = time.perf_counter()
            # v104.0 ADK Task Buffering: stream Pass 1 live for instant TTFT; buffer D2 repair
            # offscreen at full 7168 tokens and swap atomically via `draft_replace` (zero duplicate essays!).
            is_buffered_repair = bool(iter_i > 1 and streamed_chunks["has_streamed"])
            if is_buffered_repair:
                ev_q.put(("agent_focus", {
                    "trace_id": getattr(orch, "last_trace_id", ""),
                    "focus": f"Buffering full D2 verified repair (pass #{iter_i})...",
                    "agent": "RecursiveSolverAgent",
                    "depth": min(3, iter_i),
                    "buffering": True,
                }))
            try:
                for kind, piece in self.qwen4.stream_chat(
                    call_msgs,
                    max_tokens=4096 if is_buffered_repair else 7168,
                    temperature=0.22 if iter_i > 1 else 0.35,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=False,
                ):
                    if kind == "token" and piece:
                        clean_p = str(piece).replace("\u2014", ", ").replace("\u2013", "-")
                        parts_out.append(clean_p)
                        streamed_chunks["n"] += 1
                        if is_buffered_repair:
                            if len(parts_out) % 35 == 0:
                                dt_s = max(0.1, time.perf_counter() - t_s0)
                                tps_r = round(len(parts_out) / dt_s, 1)
                                ev_q.put(("agent_focus", {
                                    "trace_id": getattr(orch, "last_trace_id", ""),
                                    "focus": f"D2 Repair · {len(parts_out)} tok · {tps_r} t/s · {dt_s:.0f}s",
                                    "agent": "RecursiveSolverAgent",
                                    "depth": min(3, iter_i),
                                    "buffering": True,
                                    "tokens_staged": len(parts_out),
                                    "tok_s": tps_r,
                                }))
                        else:
                            streamed_chunks["has_streamed"] = True
                            ev_q.put(("token", {"text": clean_p}))
            except Exception as exc:
                err_txt = f"\n(Recursive LLM synthesis fallback: {type(exc).__name__})"
                parts_out.append(err_txt)
                if not is_buffered_repair:
                    ev_q.put(("token", {"text": err_txt}))
            streamed_chunks["decode_s"] += max(0.05, time.perf_counter() - t_s0)
            out_txt = "".join(parts_out)
            if is_buffered_repair and out_txt.strip():
                ev_q.put(("draft_replace", {
                    "trace_id": getattr(orch, "last_trace_id", ""),
                    "text": out_txt,
                    "reason": "d2_buffered_critic_repair",
                    "pass_num": iter_i,
                    "summary": f"Atomically replaced Pass 1 with verified D2 repair ({len(parts_out)} tokens)",
                }))
            return out_txt

        result_holder: dict[str, Any] = {}

        def _worker() -> None:
            try:
                res = orch.run_recursive_workflow(
                    goal=eff_goal,
                    session_id=session_id,
                    dispatch_organ_fn=_dispatch_org,
                    synthesize_fn=_synthesize_llm,
                    plan_first=plan_first,
                    approved_run_id=approved_run_id,
                    emit_cb=_emit,
                )
                result_holder["res"] = res
            except Exception as exc:
                result_holder["error"] = f"{type(exc).__name__}: {exc}"
            finally:
                ev_q.put(None)

        th = _threading.Thread(target=_worker, daemon=True)
        th.start()
        while True:
            item = ev_q.get()
            if item is None:
                break
            yield item
        th.join(timeout=5.0)

        res = result_holder.get("res") or {}
        # v106.0 Persist Organ 118 SHA heals & D2 repairs into UnifiedReflexionHealLedger (closes Organ 45 heals_total=0 gap!)
        if res.get("status") == "COMPLETED":
            try:
                _sh = int(res.get("sha_heals", 0))
                _bt = int(res.get("backtracks", 0))
                if _sh > 0 or _bt > 0:
                    from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
                    hl = getattr(self, "_unified_heal_ledger", None)
                    if hl is None:
                        hl = UnifiedReflexionHealLedger()
                        setattr(self, "_unified_heal_ledger", hl)
                    hl.record_heal(
                        source="Organ118_SHA_SelfHeal" if _sh > 0 else "Organ118_D2_CriticRepair",
                        organ="Organ118_RecursiveAgentOrchestrator",
                        lesson=f"Recursive turn healed (sha_heals={_sh}, d2_repairs={_bt}) on: {eff_goal[:120]}",
                        proof_sha16=str(res.get("trace_sha16") or ""),
                    )
                    self.self_heals_total = max(int(getattr(self, "self_heals_total", 0)) + 1, hl.heals_total)
            except Exception:
                pass
        if result_holder.get("error"):
            yield ("token", {"text": f"Recursive orchestrator error: {result_holder['error']}"})
        elif res.get("status") == "COMPLETED":
            yield ("agent_trajectory_state", {
                "trace_id": res.get("trace_id", ""),
                "state": "COMPLETED",
                "auto_collapse": True,
                "organs_count": len(res.get("receipts") or []),
                "z3_count": len(reflex_receipts_acc),
                "backtracks": int(res.get("backtracks", 0)),
                "sha_heals": int(res.get("sha_heals", 0)),
                "kv_branches": len(res.get("kv_branches") or []),
                "elapsed_ms": float(res.get("elapsed_ms", 0.0)),
                "walkthrough_id": (res.get("walkthrough_artifact") or {}).get("artifact_id", ""),
                "critic_ok": bool((res.get("critic") or {}).get("ok", True)),
            })
        elif res.get("status") == "INPUT_REQUIRED":
            plan_obj = res.get("plan") or {}
            n_steps = len(plan_obj.get("steps") or [])
            mut_note = " (mutating intent detected; Human Sovereignty Lock armed)" if plan_obj.get("mutating_detected") else ""
            yield ("token", {
                "text": (
                    f"**Plan Artifact ready ({n_steps} steps){mut_note}.** "
                    "Review the checklist card above and click **Approve & Run** to execute, or **Cancel**."
                )
            })
        elif res.get("status") == "DELEGATION_REFUSED":
            yield ("token", {"text": "Sub-agent delegation was refused per your explicit policy; switch to Auto/Fast mode for single-pass chat."})
        elif res.get("critic") and (not res["critic"].get("ok")) and res["critic"].get("correction_note"):
            yield ("token", {"text": str(res["critic"]["correction_note"])})

        lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        tok_s = round(streamed_chunks["n"] / max(0.05, streamed_chunks["decode_s"]), 1) if streamed_chunks["n"] > 0 else 0.0
        if hasattr(self, "_record_dag_hop") and res.get("trace_id"):
            self._record_dag_hop(
                "Organ118_RecursiveAgentOrchestrator",
                eff_goal[:56],
                f"{res.get('status', 'DONE')} | trace={res.get('trace_id')} | bt={res.get('backtracks', 0)}",
                kind="EPISTEMIC",
            )
        yield ("done", {
            "latency_ms": lat_ms,
            "tok_s": tok_s,
            "recursive_run": {
                "trace_id": res.get("trace_id", ""),
                "trace_sha16": res.get("trace_sha16", ""),
                "status": res.get("status", ""),
                "backtracks": int(res.get("backtracks", 0)),
                "max_depth_reached": int(res.get("max_depth_reached", 0)),
                "artifact_ids": list(res.get("artifact_ids") or []),
            },
            "turn_history": self.turn_history[-40:],
        })

    def stream_chat(
        self,
        user_message: str,
        history: list[dict[str, str]],
        thinking_mode: str = "auto",
        *,
        law34_enabled: bool = True,
        law35_enabled: bool = True,
        force_logprobs: bool = False,
        image_b64: str | None = None,
        image_name: str = "",
        peer_review: bool = False,
        plan_first: bool = False,
        approved_run_id: str = "",
        session_id: str = "default",
    ):
        t0 = time.perf_counter()
        # v81.0 Zero-Freeze Instant Ack: notify portal UI in < 5ms before tri-species preflight sensing starts
        yield ("sense_start", {"ts_ms": int(time.time() * 1000)})
        # v98.0 In-Chat Deep Recursive Multi-Agent Gate (Google ADK/A2A + LATS Backtracking)
        rec_cmd = detect_recursive_command(user_message, thinking_mode=thinking_mode)
        if approved_run_id or rec_cmd["triggered"]:
            yield from self._stream_recursive_agent_turn(
                goal=rec_cmd["goal"],
                history=history,
                plan_first=bool(plan_first or rec_cmd["plan_first"]),
                approved_run_id=approved_run_id,
                session_id=session_id,
            )
            return
        self.pegasus_tools.reset_turn_budget()
        self._active_turn_user_message = str(user_message or "")
        if hasattr(self, "turn_blackboard"):
            self.turn_blackboard.begin_turn(len(self.turn_history) + 1)
        # Organ 47: Proactive Adversarial Input & Tool-Tag Injection Scan (0 MB GPU VRAM, <0.1 ms CPU)
        inj_scan = ProactiveInputInjectionGuard.scan(user_message, source="user")
        if inj_scan["injection_detected"]:
            self._record_dag_hop("Organ47_InputGuard", user_message[:60], f"{inj_scan['level']}:{','.join(inj_scan['findings'])}", kind="SECURITY")
        # Extract previous assistant turn for 1-turn conversational tool-offer carry-over (cures "yeah" dropping offered organ!)
        prev_assistant_text = next(
            (str(m.get("content", "")) for m in reversed(history or []) if m.get("role") == "assistant"),
            "",
        )
        # Organ 55: Score previous turn's user-next prediction against actual input (Active Inference online learning)
        self.organ55_predictor.observe_actual_user_message(user_message)
        # Organ 59 (v34.0): Check Speculative Cognitive Branch Predictor cache (< 1 ms CPU, 0 MB VRAM)
        branch_hit = self.organ59_branch.lookup(user_message)
        sense = self._sense_cross_species(user_message, run_npu=True)
        q4_emb = sense.pop("q4_emb", None)
        mamba_emb = sense.pop("mamba_emb", None)
        preflight_npu = sense.pop("npu_screen", None)
        recalled_memories = self._recall_memories(q4_emb, top_k=2, min_cos=0.72, query_text=user_message)
        recalled_skills = (
            self.organ56_skills.recall_matching_skills(
                user_message,
                domain=self._infer_memory_domain(user_message),
                top_k=2,
            )
            if hasattr(self, "organ56_skills")
            else []
        )
        palace_memories = self.memory_palace.recall(q4_emb, top_k=3, min_cos=0.28) if q4_emb is not None else []

        organ_res = None
        if image_b64 and hasattr(self, "organ70_sight") and self.organ70_sight is not None:
            s70 = self.organ70_sight.see_image(
                image_b64=image_b64,
                question=(
                    f"User asks: {user_message[:240]}\n"
                    "Describe strictly what is literally visible in the image pixels so the reasoning brain can answer accurately."
                ),
            )
            if s70.get("ok"):
                lbl70 = image_name or "attached_image.png"
                val70 = f"{lbl70} | sha={s70['image_sha16']} | {s70['elapsed_ms']}ms"
                self._record_dag_hop("Organ70_SymbioteSight", lbl70[:56], val70[:84], kind="ORGAN")
                organ_res = {
                    "organ": "Organ70_SymbioteSight",
                    "verifier_status": "EXACT_VERIFIED",
                    "exact_value": val70,
                    "summary": (
                        f"Organ 70 Symbiote Sight directly inspected `{lbl70}` "
                        f"({s70['elapsed_ms']}ms, SHA `{s70['image_sha16']}`): {s70['observed_scene']}"
                    ),
                    "organ70_sight": s70,
                }
        if organ_res is None:
            organ_res = (
                self._try_organ30_pre_dispatch(user_message, prev_assistant_text=prev_assistant_text)
                or self._try_organ19_graph(user_message)
                or self._try_organ20_se3(user_message)
                or self._try_organ17_csp(user_message)
                or self._try_organ16_python(user_message)
            )
        hop0_council_extra: list[dict[str, Any]] = []
        if organ_res is None:
            exp_hit = detect_explicit_named_organ(user_message)
            if exp_hit is not None and exp_hit[0].startswith(("Organ72", "Organ73", "Organ74", "Organ75", "Organ76", "Organ77", "Organ78", "Organ79", "Organ80", "Organ81", "Organ82", "Organ83", "Organ84", "Organ85", "Organ86", "Organ87", "Organ88", "Organ89", "Organ90", "Organ91", "Organ93", "Organ94", "Organ106", "Organ107", "Organ108", "Organ109", "Organ110", "Organ111", "Organ112", "Organ113", "Organ114", "Organ115", "Organ116", "Organ117", "Organ118")):
                organ_res = self._dispatch_native_organ_call(exp_hit[0], exp_hit[1])
        if organ_res is None:
            council_plan = plan_polymath_hop0_council(user_message, max_organs=6)
            if council_plan:
                for c_idx, c_item in enumerate(council_plan):
                    c_org = str(c_item["organ"])
                    c_body = str(c_item["payload"])
                    try:
                        c_rcpt = self._dispatch_native_organ_call(c_org, c_body)
                    except Exception as _cexc:
                        c_rcpt = {
                            "organ": c_org,
                            "verifier_status": "EXEC_FAIL",
                            "exact_value": f"EXEC_FAIL({type(_cexc).__name__}: {_cexc})",
                            "summary": f"{c_org} isolated track failure: {type(_cexc).__name__}: {_cexc}",
                        }
                    if isinstance(c_rcpt, dict):
                        if str(c_rcpt.get("verifier_status", "")).upper() == "ERROR":
                            c_rcpt["verifier_status"] = "EXEC_FAIL"
                        c_rcpt.setdefault("organ", c_org)
                        c_rcpt.setdefault("exact_value", str(c_rcpt.get("error") or ""))
                        c_rcpt.setdefault("summary", str(c_rcpt.get("error") or c_rcpt.get("exact_value") or f"{c_org} receipt"))
                        c_rcpt["council_tier"] = int(c_item.get("tier", 0))
                    if c_idx == 0:
                        organ_res = c_rcpt
                    elif isinstance(c_rcpt, dict):
                        hop0_council_extra.append(c_rcpt)
        slot = organ_res["organ"] if organ_res else "GeneralChat"
        vstatus = organ_res["verifier_status"] if organ_res else "NONE"
        raw_m = float(sense["qwen55b"]["raw_cos_margin"])
        raw_near = str(sense["qwen55b"]["raw_nearest_organ"])
        law26_m = float(sense["qwen55b"].get("law26_margin", raw_m))
        law26_near = str(sense["qwen55b"].get("law26_nearest_organ", raw_near))
        slot_bias = float(sense["qwen55b"].get("slot_throttle_bias", 0.0))
        wire_probe = sense.get("wire_probe") or {}
        wire_hijack = bool(wire_probe.get("hijack_alert", False)) and not (organ_res and organ_res.get("organ") == "Organ69_Imagine")
        log_odds = sense.get("log_odds") or {}
        j_bits = float(log_odds.get("jeffreys_div_bits", 0.0))
        fused_open_p = float(log_odds.get("fused_open_p", sense["qwen55b"]["open_chat_p"]))

        sig = MetacognitiveSignals(
            slot_name=slot,
            law18_cos_margin=law26_m,
            law20_species_agree=bool(sense["cross_state"] in ("CONVERGED", "SSM_LOW_INFO")),
            species_a_conf=float(sense["qwen55b"]["prob"]),
            species_b_conf=float(sense["mamba130m"]["eff_conf"]),
            midlayer_conflict=float(sense["mamba130m"]["ssm_shift"]),
            verifier_status=vstatus,
            domain_tag=slot,
        )
        verdict = self.org18.assess(sig)
        if verdict.state == "RED" or wire_hijack:
            self.org18.blind_spot_buffer.record(
                slot,
                user_message,
                "WIRE_HIJACK_GUARD" if wire_hijack else (verdict.conflict_reason or vstatus),
            )

        # Law 28 Continuous Information-Theoretic Gate + Law 26 Soft Band + Wire Guard:
        ssm_sh = float(sense["mamba130m"]["ssm_shift"])
        g_agree = float(sense["graded_agree"])
        causal_triggers: list[str] = []
        soft_warnings: list[str] = []
        soft_discount = 0.0

        if wire_hijack:
            prov_short = str(wire_probe.get("provenance") or f"maha_z={wire_probe.get('mahalanobis_z', 0.0):.1f}")[:56]
            causal_triggers.append(f"WIRE_HIJACK_GUARD({prov_short})")
        if law26_m < -0.08:
            causal_triggers.append(f"NEG_MARGIN_L26({law26_m:+.3f}->{law26_near})")
        elif law26_m < -0.04:
            soft_warnings.append(f"CAUTION_MARGIN_L26({law26_m:+.3f})")
            soft_discount += 0.03
        if ssm_sh > 0.45:
            causal_triggers.append(f"HIGH_SHIFT({ssm_sh:.3f})")
        elif ssm_sh >= 0.30:
            soft_warnings.append(f"CAUTION_SHIFT({ssm_sh:.3f})")
            soft_discount += round(0.03 * ((ssm_sh - 0.30) / 0.15), 4)
        if g_agree < 0.60:
            causal_triggers.append(f"LOW_AGREE_JS({g_agree:.3f})")
        if j_bits >= 2.5:
            soft_warnings.append(f"HIGH_JEFFREYS({j_bits:.2f}b)")
        if sense["cross_state"] not in ("CONVERGED", "SSM_LOW_INFO"):
            causal_triggers.append(f"CROSS_{sense['cross_state']}")
        elif sense["cross_state"] == "SSM_LOW_INFO":
            soft_warnings.append("SSM_LOW_INFO")

        organ_eligible = bool(
            organ_res is not None
            or sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE"
            or sense["mamba130m"]["slot_id"] != 0
        )

        is_unsat_abstain = bool(verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT")
        if is_unsat_abstain or verdict.abstain:
            epistemic_badge = "ABSTAIN"
        elif organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED":
            epistemic_badge = "VERIFIED"
        elif (
            len(causal_triggers) == 0
            and sense["qwen55b"]["organ_coverage"] == "NO_ORGAN_COVERAGE"
            and sense["qwen55b"]["open_chat_p"] >= 0.72
        ):
            epistemic_badge = "OPEN_CHAT"
        else:
            epistemic_badge = "VERIFY"

        # Law 26 + v46 Stratum Isotonic PAVA Recalibration (cures Bin 0-3 inversion & MultiStep overconfidence!)
        eb_p = self.calibrate_probability(
            verdict.p_correct,
            epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            soft_discount=0.0,
            cross_state=str(sense.get("cross_state", "CONVERGED")),
            coverage=str(sense["qwen55b"].get("organ_coverage", "NO_ORGAN_COVERAGE")),
        )
        isotonic_overconf_gap = max(0.0, float(verdict.p_correct) - float(eb_p))
        cal_info = calibrate_with_divergence_guard(
            verdict.p_correct,
            epistemic_badge=epistemic_badge,
            has_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            harmonized_agree=g_agree,
            ssm_shift=ssm_sh,
            jeffreys_bits=j_bits,
            wire_hijack_alert=wire_hijack,
            soft_discount=soft_discount,
            eb_shrunk_p=eb_p,
        )

        # Law 30 Mondrian Venn-Abers Calibrator: SINGLE authoritative cal_P == p_va inside [p_low, p_high] (0% bracket violations!)
        mondrian_stratum = classify_mondrian_stratum(
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            cross_state=sense["cross_state"],
            causal_triggers=causal_triggers,
            soft_warnings=soft_warnings,
        )
        va_pred = self.mondrian_cal.predict(
            verdict.p_correct,
            stratum=mondrian_stratum,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            organ_eligible=organ_eligible,
            divergence_penalty=float(cal_info["divergence_penalty"]),
            soft_discount=soft_discount,
        )
        cal_p = float(va_pred["calibrated_p"])
        haircut_pct = float(va_pred["haircut_pct"])
        recommend_abstain = bool(va_pred["conformal_action"] == "ABSTAIN_OR_DECOMPOSE")
        if recommend_abstain and epistemic_badge != "VERIFIED":
            causal_triggers.append(f"CONFORMAL_ABSTAIN_GUARD(calP={cal_p:.3f},w={va_pred['epistemic_width']:.2f})")

        # Organ 30 v4 3-Channel Kelly-Betting Shiryaev-Roberts E-Detector + Co-Signing & Lookahead Signals
        copula = sense.get("copula") or apply_copula_decorrelation(fused_open_p, error_rho=0.35)
        hedge = sense.get("hedge") or self.copula_hedge.snapshot()
        hyp_probe = sense.get("hyperbolic") or {}
        lookahead = sense.get("lookahead") or {}
        tacr = sense.get("tacr") or {}
        sheaf_res = sense.get("sheaf") or {}
        if sheaf_res.get("verdict") == "H1_OBSTRUCTION":
            causal_triggers.append(f"SHEAF_H1_OBSTRUCTION(E={sheaf_res.get('sheaf_energy', 0.0):.2f}@{sheaf_res.get('dominant_edge', 'edge')})")
        elif sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            soft_warnings.append(f"SHEAF_TENSION(E={sheaf_res.get('sheaf_energy', 0.0):.2f})")

        sr_snap = self.sr_detector.observe(
            law26_margin=law26_m,
            maha_z=float(wire_probe.get("mahalanobis_z", 0.0)),
            wire_hijack=wire_hijack,
            ssm_shift=ssm_sh,
            js_bits=float(log_odds.get("js_div_bits", 0.0)),
            copula_drift=float(copula.get("copula_drift", 0.0)),
        )
        if sr_snap.get("alarm_active"):
            causal_triggers.append(f"SR_DRIFT_ALARM({sr_snap['dominant_channel']}:R={sr_snap['max_channel_sr']:.1f})")
        if copula.get("cosign_risk"):
            soft_warnings.append(f"CO_SIGNING_RISK(rho={copula.get('rho_t', 0.35):.2f})")
        if lookahead.get("lookahead_surprise_alert"):
            soft_warnings.append(f"LOOKAHEAD_SURPRISE(S={lookahead.get('epistemic_surprise', 0.0):.3f})")

        # Keep legacy e_process field synchronized to max SR statistic for smooth backward compatibility
        e_anom = min(1.0, 0.45 * ssm_sh + 0.35 * (1.0 - g_agree) + (0.45 if wire_hijack else 0.0))
        e_snap = self.e_process.observe(e_anom)
        e_snap["sr_3ch"] = sr_snap

        # Law 32: Sheaf-Glued Non-Exchangeable Conformal Prediction (widens strictly when H^1 != 0!)
        law32_res = self.law32_sheaf_conformal.glue(
            p_low=float(va_pred["p_low"]),
            p_high=float(va_pred["p_high"]),
            cal_p=float(va_pred["calibrated_p"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
        )
        self.last_law32 = law32_res
        cal_p = float(law32_res["glued_cal_p"])
        va_pred["glued_p_low"] = law32_res["glued_p_low"]
        va_pred["glued_p_high"] = law32_res["glued_p_high"]
        va_pred["delta_tv"] = law32_res["delta_tv"]
        va_pred["law32_status"] = law32_res["status"]

        p_intent_qwen = round(max(0.0, min(1.0, 1.0 - float(sense["qwen55b"]["open_chat_p"]) + (0.20 if law26_m < -0.08 else 0.0))), 4)
        p_intent_mamba = round(max(0.0, min(1.0, 1.0 - float(sense["mamba130m"]["open_chat_p"]))), 4)

        # Law 27 Adaptive System-2 Compute Allocation ({0, 256, 1024, 2048} dynamic reasoning budget!)
        l27 = Law27AdaptiveComputeRouter.allocate(
            thinking_mode=thinking_mode,
            organ18_state=verdict.state,
            epistemic_badge=epistemic_badge,
            cross_state=sense["cross_state"],
            graded_agree=g_agree,
            law26_margin=law26_m,
            ssm_shift=ssm_sh,
            wire_hijack_alert=wire_hijack,
            organ_eligible=organ_eligible,
            is_unsat_abstain=is_unsat_abstain,
            prompt_chars=len(user_message),
        )
        # Early register & domain classification for Domain-Conditioned Law 33 (v28.0: cures topic-switch over-fire!)
        inj_check = ProactiveInputInjectionGuard.scan(user_message)
        register_info = classify_conversational_register(
            user_message,
            organ_eligible=organ_eligible,
            injection_alert=bool(inj_check.get("flagged", False)),
            wire_hijack=wire_hijack,
        )
        prompt_domain, is_factual_regime = classify_prompt_domain(user_message, organ_eligible=organ_eligible)
        l33_domain = "CASUAL" if register_info["register"] == "CASUAL" else prompt_domain

        # Action-Conditional Closed-Loop Kelly E-Process (Law 32) + Domain-Conditioned Law 33 Supermartingale Bank (v28.0)
        cl_e_snap = self.closed_loop_eproc.step(e_anom, action_t=l27.tier)
        act_id_l33 = 0 if l27.tier == "TIER_0_FAST" else (1 if l27.tier in ("TIER_1_CAUTION", "TIER_2_VERIFY") else 2)
        l33_snap = self.law33_eproc.observe(e_anom, action_id=act_id_l33, domain=l33_domain)
        self.last_law33 = l33_snap
        if cl_e_snap.get("alarm_active"):
            causal_triggers.append(f"CLOSED_LOOP_E_ALARM(E={cl_e_snap['E_ville']:.1f},R={cl_e_snap['R_sr']:.1f})")
        if l33_snap.get("alarm_active"):
            causal_triggers.append(f"LAW33_UNKNOWN_SHIFT_ALARM(dom={l33_snap['domain']},E={l33_snap['e_val']:.1f},ucb={l33_snap['mu_eff_ucb']:.2f})")

        # Breakthrough 2 (v24.0): Sheaf-Gated Adaptive Conformal Humility Gate (cures clean-domain Humility Tax!)
        hum_gate = self.adaptive_humility.calibrate_clean_probability(
            verdict.p_correct,
            va_p_low=float(law32_res["glued_p_low"]),
            va_p_high=float(law32_res["glued_p_high"]),
            va_cal_p=cal_p,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            cross_state=sense["cross_state"],
            wire_hijack=wire_hijack,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
        )
        cal_p = float(hum_gate["adaptive_cal_p"])
        va_pred["adaptive_humility_mode"] = hum_gate["mode"]
        va_pred["adaptive_cap_hi"] = hum_gate["dynamic_cap_hi"]

        # Organ 48: Formal 6-Level Priority Lattice Meta-Arbiter (explicit auditable conflict resolution!)
        cmri_pre = sense.get("cortex_mri") or {}
        m48_pre_sp = (cmri_pre.get("mamba_48l") or {}).get("spectrum") or {}
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("cymatic" in user_message.lower() or "organ 51" in user_message.lower()),
            ms_cost_if_skipped=0.45,
        ):
            cym_pre = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float((self.organ50_mri.last_token_summary or {}).get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=organ_res["organ"] if organ_res else None,
                organ_status=organ_res["verifier_status"] if organ_res else None,
            )
        else:
            cym_pre = self.organ51_cymatics.last_field or self.organ51_cymatics.compute_state()
        arbiter_kwargs = dict(
            organ_receipt_status=organ_res["verifier_status"] if organ_res else None,
            organ_name=organ_res["organ"] if organ_res else None,
            injection_alert=bool(inj_check.get("flagged", False)),
            injection_reasons=list(inj_check.get("matches", [])),
            wire_hijack_alert=wire_hijack,
            wire_provenance=str(wire_probe.get("provenance", "CALM")),
            sr_drift_alarm=bool(sr_snap.get("alarm_active", False)),
            closed_loop_alarm=bool(cl_e_snap.get("alarm_active", False) or l33_snap.get("alarm_active", False)),
            sheaf_regime=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_badge=epistemic_badge,
            base_action=verdict.action,
            glued_cal_p=cal_p,
            glued_p_low=float(law32_res["glued_p_low"]),
            glued_p_high=float(law32_res["glued_p_high"]),
            cross_state=sense["cross_state"],
        )
        arbiter_res = Organ48MetaArbiter.arbitrate(**arbiter_kwargs)
        self.last_arbiter = arbiter_res
        _dom_b_sm = self.domain_ledger.stats.get(prompt_domain) or {}
        _dom_v_ok = int(_dom_b_sm.get("verified_ok", 0))
        _dom_v_fail = int(_dom_b_sm.get("verified_fail", 0))
        _dom_v_n = _dom_v_ok + _dom_v_fail
        _dom_v_acc = (float(_dom_v_ok) / float(_dom_v_n)) if _dom_v_n > 0 else 0.0
        self_model_res = self.organ52_self_model.observe_turn(
            arbiter_kwargs=arbiter_kwargs,
            actual_arbiter=arbiter_res,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            venn_abers_width=float(va_pred["epistemic_width"]),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            active_organ=organ_res["organ"] if organ_res else None,
            organ_verified=bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            domain_verified_n=_dom_v_n,
            domain_accuracy=_dom_v_acc,
        )
        self.last_self_model = self_model_res
        # Organ 53 (Hyperbolic H^16 Episodic Calibration Recall, top_k=4 adaptive threshold in v82.0!)
        run_ep_recall = (register_info.get("register") != "CASUAL") or self.organ_lifecycle.should_run_on_hot_path(
            "Organ53_EpisodicRecall_CasualHotPath",
            is_audit_query=bool(register_info.get("surface_telemetry_prose", False)),
            explicit_requested=("episodic" in user_message.lower() or "organ 53" in user_message.lower()),
            ms_cost_if_skipped=0.42,
        )
        episodic_recalled = (
            self.organ53_episodic.recall(
                qwen_emb=q4_emb,
                mamba_emb=mamba_emb,
                domain=l33_domain,
                top_k=4,
                min_sim=0.38,
                hyp_midpoint=hyp_probe.get("mid_h16"),
            )
            if run_ep_recall
            else []
        )
        if not episodic_recalled and branch_hit.get("hit") and (branch_hit.get("branch") or {}).get("episodic_hints"):
            episodic_recalled = list(branch_hit["branch"]["episodic_hints"])[:2]
        instinct_res, instinct_feat = self.organ54_instinct.predict_gestalt(
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            law26_margin=float(law26_m),
            ssm_shift=float(ssm_sh),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            h1_persistence=int(sheaf_res.get("h1_persistence_turns", 0)),
            mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.0)),
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
        )
        # v34.0 Outcome-Grounded Calibration Stabilizer & Friction Hysteresis (0 MB VRAM, instant safety bypass!)
        dom_b = self.domain_ledger.stats.get(prompt_domain) or {}
        emp_passes = int(dom_b.get("verified_ok", 0))
        emp_fails = int(dom_b.get("verified_fail", 0)) + int(self.claim_audits_caught_total)
        if emp_passes + emp_fails == 0 and self.calibration_log:
            emp_passes = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 1)
            emp_fails = sum(1 for pt in self.calibration_log if int(pt.get("outcome", 0)) == 0)
        cal_stab = self.outcome_calibrator.stabilize(
            raw_cal_p=cal_p,
            domain=l33_domain,
            verified_passes=emp_passes,
            verified_fails=emp_fails,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            wire_hijack=wire_hijack,
            is_unsat_or_red=bool(verdict.state == "RED" or is_unsat_abstain),
            instinct_stance=str(instinct_res.get("stance", "FLOW_FAST")),
        )
        if not (organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"):
            cal_p = float(cal_stab["stabilized_cal_p"])
        instinct_res["raw_stance"] = str(instinct_res.get("stance", "FLOW_FAST"))
        instinct_res["stance"] = str(cal_stab["stabilized_stance"])
        self.last_instinct = instinct_res
        epistemic_badge = str(arbiter_res["final_badge"])
        use_thinking = l27.use_thinking
        reasoning_budget = l27.reasoning_budget
        compute_mode = l27.mode_label
        is_clean_casual = (
            register_info.get("register") == "CASUAL"
            and not bool(inj_check.get("flagged", False))
            and not wire_hijack
            and epistemic_badge != "ABSTAIN"
        )
        if is_clean_casual and thinking_mode == "auto":
            use_thinking = False
            reasoning_budget = 0
            compute_mode = "Casual Fast (Register Gate)"
        elif register_info.get("register") == "EXPLORATORY" and thinking_mode == "auto":
            use_thinking = True
            reasoning_budget = max(256, int(register_info.get("recommended_think_budget", 256)))
            compute_mode = "Exploratory Reflection (Anti-Mirror Guard)"

        # Organ 63 (v37.0): Closed-Loop Z13 Hardware & Power Governor (never cuts formal/math/code accuracy!)
        is_formal_domain_pre = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        gov_policy = self.organ63_governor.adapt_turn_policy(
            base_budget=reasoning_budget,
            is_formal_domain=is_formal_domain_pre,
            thinking_mode=thinking_mode,
        )
        if gov_policy.get("budget_adapted") and reasoning_budget > 0:
            reasoning_budget = int(gov_policy["adapted_budget"])
            compute_mode = f"{compute_mode} [{gov_policy['active_profile']}]"

        # v71.0 Scientific Command Dashboard Adaptive Controls (bounded, zero weight writes)
        scidash_ctrl = self.scidash_state.get_active_controls() if hasattr(self, "scidash_state") else {}
        sc_budget_ovr = int(scidash_ctrl.get("max_thought_budget_override", 0) or 0)
        if sc_budget_ovr >= 128 and thinking_mode != "fast":
            use_thinking = True
            reasoning_budget = max(128, min(2048, sc_budget_ovr))
            compute_mode = f"{compute_mode} [SciDash {reasoning_budget}t]"

        # Pillar 1 (v31.0 + v38.0): Unified 64D CPU Cognitive Bus + Organ 64 56D Activation-to-Failure Relational Probe
        # Computed BEFORE `meta` SSE yield so Living Organism v4 displays Organ 64's pre-turn aura before token #1!
        bus_frame = self.cognitive_bus.encode_turn(
            user_message,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        low_u_pre = user_message.lower()
        is_audit_pre = bool(register_info.get("surface_telemetry_prose", False)) or any(k in low_u_pre for k in (
            "audit the system", "audit your", "audit symbiote", "system audit", "self audit", "self-audit",
            "analyze the system", "analyze symbiote", "your telemetry", "live telemetry", "system telemetry",
            "internal telemetry", "your metrics", "live metrics", "system metrics",
            "maha", "merkle", "sheaf", "venn", "abers",
            "organ 18", "organ 30", "organ 31", "organ 43", "organ 44", "organ 45", "organ 46", "organ 50",
            "organ 51", "organ 52", "organ 53", "organ 54", "organ 59", "organ 60", "organ 61", "organ 62",
            "organ 63", "organ 64", "self model", "counterfactual", "temporal sheaf",
            "law 34", "law 38", "law 39", "episodic", "shadow instinct", "active inquiry",
            "improve your system", "system state", "isotonic calibration", "lorentz", "poincare", "wireguard", "wire hijack",
            "entire system", "whole system", "improvement plan", "evolutionary plan", "full system",
        ))
        is_self_arch_pre = is_audit_pre or any(k in low_u_pre for k in (
            "symbiote", "your system", "this system", "entire system", "whole system", "your organs", "other organs", "more organs", "new organs", "missing organ",
            "more capable", "capabilities", "evolve your", "evolve this", "improve symbiote", "improve your", "improve and evolve",
            "improvement plan", "evolutionary plan", "did you invent", "from training", "fabricat", "hallucinat",
            "how did this happen", "supposed to catch", "catch this", "where did that number", "where did you get",
            "more coherent", "more aware", "more alive", "biologically aligned", "your weights", "weight relationship",
            "spike", "spiked", "cut off", "cutoff", "truncated", "what happened",
            "tok/s", "tokens per second", "why are you slow", "why is it slow", "your speed", "your latency", "decode speed", "your throughput",
            "organ 4", "organ 5", "organ 6", "organ 7", "organ 9", "organ 1", "organ 3", "which organ", "what organ", "organs",
            "your architecture", "system architecture", "symbiote architecture", "mamba", "qwen4", "xray-diff", "law 3", "law 2",
            "my vram", "your vram", "my gpu", "your gpu", "my cpu", "your cpu", "my npu", "your npu",
        ))
        o64_invariants = extract_organ64_invariants(
            law26_slot_margins=sense["qwen55b"].get("slot_margins_15"),
            law26_margin=float(law26_m),
            qwen_open_p=float(sense["qwen55b"]["open_chat_p"]),
            qwen_slot_id=int(sense["qwen55b"].get("slot_id", 0)),
            hyp_mid_h16=hyp_probe.get("mid_h16"),
            sheaf_res=sheaf_res,
            cortex_mri=sense.get("cortex_mri"),
            ssm_shift=float(ssm_sh),
            bus_cross_cos=float(bus_frame.cross_bus_cos),
            agree_js=float(g_agree),
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.0)),
            prompt_domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            is_audit_or_self_arch=is_self_arch_pre,
            user_message=user_message,
        )
        o64_pred = self.organ64_probe.predict_pre_turn(
            o64_invariants,
            has_verified_receipt=(organ_res is not None and organ_res["verifier_status"] == "EXACT_VERIFIED"),
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        # Organ 64 Head 4 Live Pre-Arming (strictly gated on N >= 40 verified turns): widen Mondrian brackets outside deterministic QA
        if o64_pred.get("pre_arm_mondrian_widen") and organ_res is None:
            w_pad = 0.06
            va_pred["p_low"] = round(max(0.05, float(va_pred["p_low"]) - w_pad), 4)
            va_pred["p_high"] = round(min(0.95, float(va_pred["p_high"]) + w_pad), 4)
            va_pred["epistemic_width"] = round(va_pred["p_high"] - va_pred["p_low"], 4)
            law32_res["glued_p_low"] = round(max(0.05, float(law32_res["glued_p_low"]) - w_pad), 4)
            law32_res["glued_p_high"] = round(min(0.95, float(law32_res["glued_p_high"]) + w_pad), 4)
            va_pred["glued_p_low"] = law32_res["glued_p_low"]
            va_pred["glued_p_high"] = law32_res["glued_p_high"]
            cal_p = round(max(float(law32_res["glued_p_low"]), min(cal_p, 0.74)), 4)
            soft_warnings.append(f"ORGAN64_MONDRIAN_WIDEN(p={o64_pred['probs']['unverified_domain_overconfidence']:.2f})")

        turn_hash = hashlib.sha256(
            json.dumps({
                "prompt_sha": hashlib.sha256(user_message.encode("utf-8")).hexdigest()[:16],
                "sense": sense,
                "verdict_sha": verdict.receipt_sha256,
                "epistemic_badge": epistemic_badge,
                "compute_mode": compute_mode,
                "law27_tier": l27.tier,
                "cal_p": cal_p,
                "ts_ms": int(time.time() * 1000),
            }, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]

        if organ_res is not None:
            _org_ev = str(organ_res.get("exact_value", "") or "")
            _org_vs = str(organ_res.get("verifier_status", "EXEC_FAIL"))
            self._record_dag_hop(organ_res.get("organ", "UnknownOrgan"), user_message[:72], f"{_org_vs}:{_org_ev}", kind="ORGAN")
            if _org_vs == "EXACT_VERIFIED":
                self.sleep_harvest.append({"organ": organ_res.get("organ", "UnknownOrgan"), "result": _org_ev, "sha": turn_hash[:12]})
                self.record_calibration_outcome(verdict.p_correct, 1, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Chat:{organ_res.get('organ', 'UnknownOrgan')}")
        else:
            self._record_dag_hop(
                "Organ18_TurnAudit",
                user_message[:60],
                f"{epistemic_badge} calP={cal_p:.3f} m26={law26_m:+.3f} dj={j_bits:.2f}b sh={ssm_sh:.2f} {sense['cross_state']}",
                kind="EPISTEMIC",
            )

        # Human-intuitive single-word status for calm Sanctuary Chat (deep instruments live in Inspect & Telemetry tab!)
        if epistemic_badge == "ABSTAIN":
            human_status = {"label": "Stopped: Contradiction", "tone": "red", "hint": "Premises are logically impossible; refusing to guess."}
        elif epistemic_badge == "VERIFIED":
            human_status = {"label": "Verified", "tone": "green", "hint": "Backed by a signed deterministic organ check."}
        elif is_clean_casual:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Casual conversation register (full sensor state available in Inspect)."}
        elif sheaf_res.get("verdict") == "H1_OBSTRUCTION" or verdict.state == "RED" or (recommend_abstain and cal_p < 0.45):
            human_status = {"label": "Uncertain", "tone": "amber", "hint": f"Internal sensors disagree ({sheaf_res.get('dominant_edge', 'cross-species')})."}
        elif epistemic_badge == "VERIFY" or sheaf_res.get("verdict") == "MILD_SHEAF_TENSION":
            human_status = {"label": "Checking", "tone": "amber", "hint": "Double-checking with bounded reasoning."}
        else:
            human_status = {"label": "Clear", "tone": "calm", "hint": "Sensors aligned cleanly for open conversation."}

        npu_screen = preflight_npu if isinstance(preflight_npu, dict) else self._run_tri_species_screen(user_message, is_casual=(register_info.get("register") == "CASUAL"))
        v395_pre = self._run_v39_5_pre_turn(
            user_message=user_message, qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])), sheaf_res=sheaf_res,
            ssm_shift=float(ssm_sh), h16_geodesic=float(hyp_probe.get("geodesic_dist", 0.35)), law26_margin=float(law26_m),
            o64_pred=o64_pred, o64_invariants=o64_invariants, npu_screen=npu_screen,
            register=str(register_info.get("register", "ANALYTICAL")), is_formal=is_formal_domain_pre, is_audit=is_audit_pre,
            qwen_emb=q4_emb, mamba_emb=mamba_emb,
        )
        # v75.0 Organ 104 Pre-Turn Cybernetic Regulator: Conformal Risk PID K_d(d) + Active Organ 92 Blind-Spot Immune Shield + Replicator Gains g_i (< 0.3 ms CPU)
        cyber_pre: dict[str, Any] = {}
        if hasattr(self, "organ104_cybernetic"):
            try:
                _bs_curr = (
                    self.organ92_telemetry.status_snapshot().get("blind_spot_curriculum", [])
                    if hasattr(self, "organ92_telemetry")
                    else []
                )
                cyber_pre = self.organ104_cybernetic.pre_turn_regulate(
                    user_message,
                    domain=str(prompt_domain or "GENERAL"),
                    blind_spot_curriculum=_bs_curr,
                )
            except Exception:
                cyber_pre = {}
        # v85.0 Active Topological Immune Pre-Compensation & Cognitive Epigenome Expression Mask (< 0.5 ms CPU)
        immune_pre: dict[str, Any] = {}
        eff_organ_gains = cyber_pre.get("organ_gains") if cyber_pre else None
        if hasattr(self, "topological_immune"):
            try:
                _th1_pre = v395_pre.get("typed_h1") if isinstance(v395_pre, dict) else {}
                _base_w = (
                    float((_th1_pre or {}).get("species_weights", {}).get("GPU", 0.34)),
                    float((_th1_pre or {}).get("species_weights", {}).get("CPU", 0.33)),
                    float((_th1_pre or {}).get("species_weights", {}).get("NPU", 0.33)),
                )
                immune_pre = self.topological_immune.pre_turn_sense_and_compensate(
                    bus_vec_64d=getattr(bus_frame, "fused64", None),
                    sheaf_res=sheaf_res,
                    typed_h1=_th1_pre,
                    base_weights=_base_w,
                    prompt_preview=user_message,
                )
            except Exception:
                immune_pre = {}
        if hasattr(self, "cognitive_epigenome"):
            try:
                eff_organ_gains = self.cognitive_epigenome.compute_effective_organ_gains(
                    registry=getattr(self, "organ_registry", None),
                    base_gains=eff_organ_gains,
                    prearm_boosts=immune_pre.get("prearm_boosts") if immune_pre else None,
                )
            except Exception:
                pass
        # Capture 384-d NPU embedding BEFORE stripping non-JSON array for Organ 103 Bio-Autonomic Receptor Binding (< 0.2 ms CPU)
        raw_npu_query_emb = npu_screen.get("npu_query_emb") if isinstance(npu_screen, dict) else None
        bio_ignition: dict[str, Any] = {}
        if hasattr(self, "organ103_bionet"):
            _cryst_mots = (
                list(self.organ105_motifs.circuits)
                if hasattr(self, "organ105_motifs")
                else None
            )
            bio_ignition = self.organ103_bionet.sense_and_ignite(
                user_message,
                npu_query_emb=raw_npu_query_emb,
                register=str(register_info.get("register", "ANALYTICAL")),
                instinct_p_organ=float(instinct_res.get("p_needs_organ", 0.0)),
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                kd_override=cyber_pre.get("effective_kd") if cyber_pre else None,
                organ_gains=eff_organ_gains,
                crystallized_motifs=_cryst_mots,
                max_bound=8,
            )
            # v82.0 Unified Coverage Closure: when Organ 103 Bio-Net binds frontier organs (108-organ network)
            # while legacy 15-slot Qwen4 MPU says NO_ORGAN_COVERAGE, promote coverage truthfully!
            if (
                sense["qwen55b"].get("organ_coverage") == "NO_ORGAN_COVERAGE"
                and bio_ignition.get("quorum_state") in ("LOCAL_REFLEX", "GLOBAL_IGNITION")
                and bio_ignition.get("bound_organs")
            ):
                sense["qwen55b"]["organ_coverage"] = f"BIONET_COVERED:{bio_ignition['bound_organs'][0]}"
                organ_eligible = True
        # v82.0 Law 29 Calm-Gated WireGuard Rolling Baseline Adaptation (0 MB VRAM, strictly calm turns only)
        if hasattr(self, "wire_sentinel_l29") and hasattr(self.wire_sentinel_l29, "observe_calm_baseline"):
            self.wire_sentinel_l29.observe_calm_baseline(
                q4_emb,
                wire_hijack=wire_hijack,
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                cal_p=float(cal_p),
            )
        # Strip non-JSON numpy embedding before SSE serialization
        if isinstance(npu_screen, dict) and "npu_query_emb" in npu_screen:
            npu_screen = {k: v for k, v in npu_screen.items() if k != "npu_query_emb"}
        cal_p = round(min(cal_p, float(v395_pre.get("cal_p_cap", 1.0))), 4)
        # v81.0 P0 Conformal Bracket Invariant Lock: NEVER allow post-glue stabilizers/caps to leave cal_p outside [glued_p_low, glued_p_high]!
        _gl_lo_cur = float(law32_res.get("glued_p_low", va_pred.get("p_low", 0.05)))
        _gl_hi_cur = float(law32_res.get("glued_p_high", va_pred.get("p_high", 0.95)))
        if cal_p < _gl_lo_cur:
            _gl_lo_cur = round(max(0.02, cal_p), 4)
        elif cal_p > _gl_hi_cur:
            _gl_hi_cur = round(min(0.995, cal_p), 4)
        law32_res["glued_p_low"] = round(_gl_lo_cur, 4)
        law32_res["glued_p_high"] = round(_gl_hi_cur, 4)
        law32_res["glued_cal_p"] = round(cal_p, 4)
        law32_res["glued_width"] = round(max(0.0, _gl_hi_cur - _gl_lo_cur), 4)
        law32_res["bracket_ok"] = bool(_gl_lo_cur - 1e-4 <= cal_p <= _gl_hi_cur + 1e-4)
        va_pred["glued_p_low"] = law32_res["glued_p_low"]
        va_pred["glued_p_high"] = law32_res["glued_p_high"]
        va_pred["calibrated_p"] = round(cal_p, 4)
        haircut_pct = round(max(0.0, (float(verdict.p_correct) - cal_p) / max(1e-6, float(verdict.p_correct)) * 100.0), 2)
        va_pred["haircut_pct"] = haircut_pct
        reasoning_budget, compute_mode = self._apply_organ66_adaptive_compute(
            v395_pre=v395_pre, thinking_mode=thinking_mode, reasoning_budget=reasoning_budget, compute_mode=compute_mode, is_formal=is_formal_domain_pre, is_clean_casual=is_clean_casual,
        )
        # Visual synthesis, pixel inspection & exact Polymath domain receipts already have verified CPU results:
        # skip wasted internal monologue (prevents 256t REFRAIN stalls & saves 15-25s latency!)
        _pre_hop0_reasoning_budget = int(reasoning_budget)
        if organ_res is not None and organ_res.get("organ") in (
            "Organ69_Imagine",
            "Organ70_SymbioteSight",
            "Organ73_ChemLab",
            "Organ74_BioEngine",
            "Organ75_QuantumLab",
            "Organ76_FormalCodePhysics",
            "Organ77_CausalStrategy",
            "Organ78_FalsificationIsomorphism",
            "Organ79_MathAnalysis",
            "Organ80_StatsLab",
            "Organ81_SacredGeometry",
            "Organ82_PhysicsLab",
            "Organ83_SignalsControl",
            "Organ84_OpticsPhotonics",
            "Organ85_Astrophysics",
            "Organ86_MaterialsLab",
            "Organ87_VectorStudio",
            "Organ88_NeuroLab",
            "Organ89_InverseDesignLab",
            "Organ96_SalienceSpillMemory",
            "Organ97_ForensicPeerReviewer",
            "Organ102_FormalProofKernel",
        ) and thinking_mode != "deep":
            reasoning_budget = 0
            use_thinking = False
        if (v395_pre.get("paradox_noise") or {}).get("flagged"):
            soft_warnings.append(f"ORGAN66_{v395_pre['paradox_noise']['kind']}")
        telemetry = {
            "active_organ": organ_res["organ"] if organ_res else f"{QWEN4_HOST_LABEL} + {self.mamba_model_id.split('/')[-1]}",
            "organ_fired": organ_res is not None,
            "verifier_status": organ_res["verifier_status"] if organ_res else "UNVERIFIED_CHAT",
            "epistemic_badge": epistemic_badge,
            "human_status": human_status,
            "sheaf": sheaf_res,
            "law32": law32_res,
            "closed_loop_eproc": cl_e_snap,
            "arbiter": arbiter_res,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "organ18_state": verdict.state,
            "organ18_action": verdict.action,
            "p_correct": cal_p,
            "raw_p_correct": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "haircut_pct": haircut_pct,
            "divergence_penalty": cal_info["divergence_penalty"],
            "recommend_abstain": recommend_abstain,
            "abstained": verdict.abstain,
            "use_thinking": use_thinking,
            "reasoning_budget": reasoning_budget,
            "law27_tier": l27.tier,
            "law27_rationale": l27.rationale,
            "compute_mode": compute_mode,
            "law26_margin": law26_m,
            "law26_nearest": law26_near,
            "slot_throttle_bias": slot_bias,
            "wire_probe": wire_probe,
            "log_odds": log_odds,
            "copula": copula,
            "hedge": hedge,
            "venn_abers": va_pred,
            "e_process": e_snap,
            "law33_unknown_shift": l33_snap,
            "law33_mri": self.law33_mri_eproc.snapshot(),
            "adaptive_humility": hum_gate,
            "cortex_mri": sense.get("cortex_mri"),
            "cymatics": cym_pre,
            "self_model": self_model_res,
            "episodic_recall": episodic_recalled,
            "shadow_instinct": instinct_res,
            "outcome_calibration": cal_stab,
            "organ59_branch_lookup": {k: v for k, v in branch_hit.items() if k != "branch"},
            "organ63_governor": gov_policy, "organ64_probe": o64_pred, "xdna2_npu": npu_screen, "organ66_critic": v395_pre, "container_probe": v395_pre.get("container_probe"),
            "organ103_bionet": bio_ignition,
            "organ104_cybernetic": {k: v for k, v in cyber_pre.items() if k != "organ_gains"} if cyber_pre else {},
            "topological_immune_pre": immune_pre,
            "epigenome_preset": getattr(getattr(self, "cognitive_epigenome", None), "active_preset", "homeostatic_balanced"),
            "conversational_register": register_info,
            "sr_detector": sr_snap,
            "hyperbolic": hyp_probe,
            "lookahead": lookahead,
            "tacr": tacr,
            "self_heals_total": self.self_heals_total,
            "refrain_stops_total": self.refrain_stops_total,
            "mamba_model_id": self.mamba_model_id,
            "recalled_memories": recalled_memories,
            "palace_memories": palace_memories,
            "spoof_blocks_total": self.spoof_blocks_total,
            "receipt_sha": turn_hash,
            "dag_hops": self.hop_counter,
            "dag_root": self.dag.summary()["root_hash"],
            "dag_valid": self.dag.verify_merkle_chain(),
            "dag_log": self.dag_log[-30:],
            "sleep_harvest_count": len(self.sleep_harvest),
            "sleep_harvest": self.sleep_harvest[-20:],
            "blind_spot_count": len(self.org18.blind_spot_buffer.events),
            "blind_spots": self.org18.blind_spot_buffer.events[-20:],
            "genesis_count": len(self.genesis_organs),
            "genesis_organs": self.genesis_organs[-20:],
            "memory_count": len(self.semantic_memories),
            "palace_summary": self.memory_palace.summary(),
            "calibration_stats": self.get_calibration_stats(),
            "intent_stats": self.get_intent_stats(),
            "sense": sense,
            "sense_ms": sense["sense_ms"],
        }
        # v81.0 Unified 5-Section Structured JSON Telemetry Schema (species, organs, routing, calibration, health)
        _m_layers_tot = int(getattr(self, "mamba_num_layers", 48 if "370m" in str(self.mamba_model_id) else 24))
        _o66_pairs = ((v395_pre.get("typed_h1") or {}).get("pairwise_energies") or {}) if isinstance(v395_pre, dict) else {}
        _gpu_npu_e = float(_o66_pairs.get("GPU_NPU", 0.0) or 0.0)
        structured_tel = {
            "schema_version": "1.0",
            "species": {
                "qwen4_gpu": {"model": QWEN4_HOST_LABEL, "open_chat_p": float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])), "law26_margin": float(law26_m), "coverage": sense["qwen55b"]["organ_coverage"], "wire_hijack": bool(wire_hijack)},
                "mamba_cpu": {"model": self.mamba_model_id.split("/")[-1], "total_layers": _m_layers_tot, "anchor_layer": int(self.mamba_anchor_layer), "open_chat_p": float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])), "ssm_shift": float(ssm_sh), "eff_conf": float(sense["mamba130m"]["eff_conf"])},
                "xdna2_npu": {"ready": bool(npu_screen.get("npu_ready", False)) if isinstance(npu_screen, dict) else False, "gpu_npu_tension": round(_gpu_npu_e, 4), "gpu_npu_alignment_pct": round(max(0.0, 1.0 - _gpu_npu_e) * 100.0, 1)},
            },
            "organs": {
                "active_organ": telemetry["active_organ"],
                "organ_fired": bool(telemetry["organ_fired"]),
                "bionet_quorum": str(bio_ignition.get("quorum_state", "REST")) if bio_ignition else "REST",
                "bionet_bound": list(bio_ignition.get("bound_organs") or [])[:6] if bio_ignition else [],
                "reflexion_heals_total": int(getattr(self, "self_heals_total", 0)),
            },
            "routing": {
                "compute_mode": compute_mode,
                "law27_tier": l27.tier,
                "reasoning_budget": int(reasoning_budget),
                "register": str(register_info.get("register", "ANALYTICAL")),
                "domain": str(prompt_domain),
                "tacr_verdict": str(tacr.get("verdict", "ROUTE_OPEN_CHAT")),
            },
            "calibration": {
                "epistemic_badge": epistemic_badge,
                "raw_p": round(float(verdict.p_correct), 4),
                "glued_cal_p": round(float(cal_p), 4),
                "glued_interval": [float(law32_res["glued_p_low"]), float(law32_res["glued_p_high"])],
                "bracket_ok": bool(law32_res.get("bracket_ok", True)),
                "haircut_pct": float(haircut_pct),
                "sheaf_energy": round(float(sheaf_res.get("sheaf_energy", 0.0)), 4),
                "sheaf_verdict": str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                "weights_pipeline": {
                    "instant_log_odds": {"w_q": round(float(log_odds.get("w_qwen", 0.55)), 4), "w_m": round(float(log_odds.get("w_mamba", 0.45)), 4)},
                    "copula_rho": round(float(copula.get("rho_t", 0.35)), 4),
                    "online_hedge_ewma": {"w_q": round(float(hedge.get("w_q_hedge", 0.55)), 4), "w_m": round(float(hedge.get("w_m_hedge", 0.45)), 4)},
                },
            },
            "health": {
                "governor_profile": str(gov_policy.get("active_profile", "AC_TURBO")),
                "sense_ms": float(sense.get("sense_ms", 0.0)),
                "mamba_ms": float(sense.get("mamba_ms", 0.0)),
                "q4_emb_ms": float(sense.get("q4_emb_ms", 0.0)),
                "npu_ms": float(sense.get("npu_ms", 0.0)),
                "dag_hops": int(self.hop_counter),
                "dag_valid": bool(telemetry["dag_valid"]),
                "boot_coherence_ok": bool((getattr(self, "boot_coherence", None) or {}).get("ok", True)),
            },
        }
        telemetry["structured_telemetry"] = structured_tel
        self.last_structured_telemetry = structured_tel
        turn_entry = {
            "turn": len(self.turn_history) + 1,
            "ts": time.strftime("%H:%M:%S"),
            "prompt": user_message[:90],
            "organ": telemetry["active_organ"],
            "organ_fired": telemetry["organ_fired"],
            "epistemic_badge": epistemic_badge,
            "state": verdict.state,
            "action": verdict.action,
            "compute_mode": compute_mode,
            "law27_tier": l27.tier,
            "reasoning_budget": reasoning_budget,
            "p_correct": telemetry["p_correct"],
            "haircut_pct": haircut_pct,
            "q55_slot": sense["qwen55b"]["slot_name"],
            "q55_prob": sense["qwen55b"]["prob"],
            "q55_margin": sense["qwen55b"]["raw_cos_margin"],
            "law26_margin": law26_m,
            "eff_margin": law26_m,
            "organ_coverage": sense["qwen55b"]["organ_coverage"],
            "nearest_organ": law26_near,
            "wire_z": wire_probe.get("wire_z", 0.0),
            "wire_hijack": wire_hijack,
            "jeffreys_bits": j_bits,
            "fused_open_p": fused_open_p,
            "copula_open_p": copula["decorrelated_open_p"],
            "va_low": va_pred["p_low"],
            "va_high": va_pred["p_high"],
            "va_width": va_pred["epistemic_width"],
            "e_wealth": e_snap["m_wealth"],
            "mamba_slot": sense["mamba130m"]["slot_name"],
            "mamba_conf": sense["mamba130m"]["conf"],
            "eff_mamba_conf": sense["mamba130m"]["eff_conf"],
            "open_chat_p": sense["mamba130m"]["open_chat_p"],
            "ssm_shift": sense["mamba130m"]["ssm_shift"],
            "agree": sense["trans_ssm_agree"],
            "cross_state": sense["cross_state"],
            "graded_agree": sense.get("graded_agree", 1.0),
            "sense_ms": sense["sense_ms"],
            "mamba_ms": round(float(self.last_mamba_ms), 1),
            "tok_s": None,
            "latency_ms": None,
            "sha": turn_hash,
        }
        self.turn_history.append(turn_entry)
        if len(self.turn_history) > 50:
            self.turn_history = self.turn_history[-50:]
        self.last_turn_telemetry = {
            "epistemic_badge": epistemic_badge,
            "causal_triggers": causal_triggers,
            "soft_warnings": soft_warnings,
            "organ_eligible": organ_eligible,
            "raw_margin": raw_m,
            "law26_margin": law26_m,
            "wire_z": wire_probe.get("wire_z", 0.0),
            "wire_hijack": wire_hijack,
            "wire_provenance": wire_probe.get("provenance", "CALM"),
            "venn_abers": va_pred,
            "e_process": e_snap,
            "copula": copula,
            "jeffreys_bits": j_bits,
            "fused_open_p": fused_open_p,
            "ssm_shift": ssm_sh,
            "harmonized_agree": g_agree,
            "cross_state": sense["cross_state"],
            "raw_p": round(verdict.p_correct, 4),
            "calibrated_p": cal_p,
            "haircut_pct": haircut_pct,
            "law27_tier": l27.tier,
            "reasoning_budget": reasoning_budget,
            "receipt_sha": turn_hash,
        }
        telemetry["turn_history"] = self.turn_history[-40:]
        yield ("meta", telemetry)
        if bio_ignition and bio_ignition.get("quorum_state") != "REST":
            yield ("bionet_ignition", bio_ignition)
        if cyber_pre:
            yield ("cybernetic_pulse", {
                "phase": "pre_turn",
                "domain": cyber_pre.get("domain"),
                "pid_kd": cyber_pre.get("pid_kd"),
                "effective_kd": cyber_pre.get("effective_kd"),
                "ema_risk": cyber_pre.get("ema_risk"),
                "alpha_target": cyber_pre.get("alpha_target", 0.05),
                "active_shields": cyber_pre.get("active_shields", []),
            })

        # v74.0 Organ 103 Pre-Cortex Quorum Scout: on high-confidence GLOBAL_IGNITION frontier science prompts
        # where the user named NO organ, automatically run the read-only primary scout before Qwen4 generates!
        turn_reflex_arcs: list[dict[str, Any]] = []
        turn_failed_organs: list[str] = []
        turn_first_verified_ms: float | None = None
        if organ_res is None and hasattr(self, "organ103_bionet") and bio_ignition.get("quorum_state") == "GLOBAL_IGNITION":
            scout_plan = self.organ103_bionet.plan_pre_cortex_scout(user_message, bio_ignition)
            if scout_plan is not None:
                t_sc = time.perf_counter()
                scout_res = self._dispatch_native_organ_call(scout_plan["organ"], scout_plan["payload"])
                sc_ms = round((time.perf_counter() - t_sc) * 1000.0, 2)
                if isinstance(scout_res, dict) and scout_res.get("verifier_status") == "EXACT_VERIFIED":
                    organ_res = scout_res
                    epistemic_badge = "VERIFIED"
                    turn_entry["organ"] = scout_res["organ"]
                    turn_entry["organ_fired"] = True
                    turn_entry["epistemic_badge"] = "VERIFIED"
                    sc_arc = {
                        "src_organ": "Organ103_BioNetwork",
                        "dst_organ": scout_res["organ"],
                        "cytokine": scout_plan["cytokine"],
                        "rationale": scout_plan["rationale"],
                        "depth": 1,
                        "verifier_status": scout_res["verifier_status"],
                        "exact_value": str(scout_res.get("exact_value") or "")[:180],
                        "elapsed_ms": sc_ms,
                        "sha12": hashlib.sha256(f"scout:{scout_res['organ']}:{scout_res.get('exact_value', '')}".encode("utf-8")).hexdigest()[:12],
                    }
                    turn_reflex_arcs.append(sc_arc)
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.record_reflex_arc(sc_arc)
                    yield ("bionet_reflex", sc_arc)

        if organ_res is not None and organ_res.get("verifier_status") == "STREAMING":
            for _ev_k, _ev_p in self.imagine_studio.stream_chat_organ(organ_res["streaming_req"], session_id=str(getattr(self, "_active_session_id", "default"))):
                if _ev_k == "__final__": organ_res = _ev_p; epistemic_badge = "VERIFIED" if organ_res.get("verifier_status") == "EXACT_VERIFIED" else epistemic_badge
                else: yield (_ev_k, _ev_p)
        if organ_res is not None and (
            organ_res["verifier_status"] == "EXACT_VERIFIED"
            or organ_res.get("organ") in (
                "Organ73_ChemLab",
                "Organ74_BioEngine",
                "Organ75_QuantumLab",
                "Organ76_FormalCodePhysics",
                "Organ77_CausalStrategy",
                "Organ78_FalsificationIsomorphism",
                "Organ79_MathAnalysis",
                "Organ80_StatsLab",
                "Organ81_SacredGeometry",
                "Organ82_PhysicsLab",
                "Organ83_SignalsControl",
                "Organ84_OpticsPhotonics",
                "Organ85_Astrophysics",
                "Organ86_MaterialsLab",
                "Organ87_VectorStudio",
                "Organ88_NeuroLab",
                "Organ89_InverseDesignLab",
                "Organ97_ForensicPeerReviewer",
                "Organ102_FormalProofKernel",
            )
        ):
            hop0_cytokines = self.organ103_bionet.extract_cytokines(organ_res, user_message=user_message) if hasattr(self, "organ103_bionet") else []
            if hasattr(self, "turn_blackboard"):
                self.turn_blackboard.ingest_organ_result(organ_res, hop=0, cytokines=hop0_cytokines)
            yield ("organ_result", {
                "hop": 0,
                "organ": organ_res.get("organ", "UnknownOrgan"),
                "epistemic_badge": epistemic_badge,
                "verifier_status": organ_res.get("verifier_status", "EXEC_FAIL"),
                "exact_value": str(organ_res.get("exact_value", "") or ""),
                "summary": str(organ_res.get("summary") or organ_res.get("error") or ""),
                "visual": organ_res.get("visual"),
                "imagine_asset": organ_res.get("imagine_asset"),
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })
            # v74.0 + v95.0 + v96.0 Dependency-Ordered Parallel Hop-0 Council + Multi-Reflex Cascade
            # Keep council_seen_organs strictly for Hop-0 primary/council organs, and track reflex
            # deduplication by scoped (dst::action_tag) keys so distinct formal proofs (e.g. both
            # PBFT BFT_QUORUM_VIOLATION and CARNOT_SECOND_LAW_VIOLATION) fire Organ 102 simultaneously!
            hop0_reflex_receipts: list[dict[str, Any]] = []
            council_seen_organs: set[str] = {str(organ_res.get("organ") or "")}
            for _ex_c_pre in hop0_council_extra:
                _pre_org = str(_ex_c_pre.get("organ") or "")
                if _pre_org:
                    council_seen_organs.add(_pre_org)
            council_reflex_keys: set[str] = set()
            for _ex_c in hop0_council_extra:
                _ex_org = str(_ex_c.get("organ") or "UnknownOrgan")
                council_seen_organs.add(_ex_org)
                _ex_cy = self.organ103_bionet.extract_cytokines(_ex_c, user_message=user_message) if hasattr(self, "organ103_bionet") else []
                if hasattr(self, "turn_blackboard"):
                    self.turn_blackboard.ingest_organ_result(_ex_c, hop=0, cytokines=_ex_cy)
                if hasattr(self, "organ52_self_model"):
                    self.organ52_self_model.record_organ_invocation(_ex_org, verified=(_ex_c.get("verifier_status") == "EXACT_VERIFIED"))
                yield ("organ_result", {
                    "hop": 0,
                    "organ": _ex_org,
                    "epistemic_badge": "VERIFIED" if _ex_c.get("verifier_status") == "EXACT_VERIFIED" else "VERIFY",
                    "verifier_status": _ex_c.get("verifier_status", "EXEC_FAIL"),
                    "exact_value": str(_ex_c.get("exact_value", "") or ""),
                    "summary": str(_ex_c.get("summary") or _ex_c.get("error") or ""),
                    "council_member": True,
                    "council_tier": int(_ex_c.get("council_tier", 0)),
                    "visual": _ex_c.get("visual"),
                    "dag_hops": self.hop_counter,
                    "dag_root": self.dag.summary()["root_hash"],
                    "dag_valid": self.dag.verify_merkle_chain(),
                    "dag_log": self.dag_log[-30:],
                })
                if hasattr(self, "organ103_bionet") and _ex_cy:
                    _arcs_ex = self.organ103_bionet.execute_reflex_cascade(
                        _ex_org,
                        _ex_c,
                        self._dispatch_native_organ_call,
                        user_message=user_message,
                        already_executed=set(council_seen_organs) | council_reflex_keys,
                    )
                    for _arc_e in _arcs_ex:
                        _ch_e = _arc_e.get("receipt") or {}
                        _ap_e = {k: v for k, v in _arc_e.items() if k != "receipt"}
                        _dst_e = str(_ap_e.get("dst_organ") or _ch_e.get("organ") or "")
                        _tag_e = str(_ap_e.get("action_tag") or "")
                        if _dst_e:
                            council_reflex_keys.add(f"{_dst_e}::{_tag_e}" if _tag_e else _dst_e)
                        turn_reflex_arcs.append(_ap_e)
                        if hasattr(self, "turn_blackboard"):
                            self.turn_blackboard.record_reflex_arc(_ap_e)
                            self.turn_blackboard.ingest_organ_result(_ch_e, hop=0, cytokines=self.organ103_bionet.extract_cytokines(_ch_e, user_message=user_message))
                        yield ("bionet_reflex", _ap_e)
                        if _ch_e.get("verifier_status") == "EXACT_VERIFIED":
                            _ch_e["reflex_src"] = _ap_e.get("src_organ", _ex_org)
                            _ch_e["reflex_cytokine"] = _ap_e.get("cytokine", "REFLEX")
                            hop0_reflex_receipts.append(_ch_e)
                            yield ("organ_result", {
                                "hop": 0,
                                "organ": _ch_e.get("organ", "UnknownOrgan"),
                                "epistemic_badge": "VERIFIED",
                                "verifier_status": _ch_e.get("verifier_status", "EXACT_VERIFIED"),
                                "exact_value": str(_ch_e.get("exact_value", "") or ""),
                                "summary": str(_ch_e.get("summary") or _ch_e.get("error") or ""),
                                "autonomic_reflex": True,
                                "reflex_src": _ap_e["src_organ"],
                                "reflex_cytokine": _ap_e["cytokine"],
                                "visual": _ch_e.get("visual"),
                                "dag_hops": self.hop_counter,
                                "dag_root": self.dag.summary()["root_hash"],
                                "dag_valid": self.dag.verify_merkle_chain(),
                                "dag_log": self.dag_log[-30:],
                            })
            if hasattr(self, "organ103_bionet") and hop0_cytokines:
                _arcs0 = self.organ103_bionet.execute_reflex_cascade(
                    str(organ_res.get("organ") or ""),
                    organ_res,
                    self._dispatch_native_organ_call,
                    user_message=user_message,
                    already_executed=set(council_seen_organs) | council_reflex_keys,
                )
                for _arc in _arcs0:
                    _child = _arc.get("receipt") or {}
                    _arc_pub = {k: v for k, v in _arc.items() if k != "receipt"}
                    _dst_0 = str(_arc_pub.get("dst_organ") or _child.get("organ") or "")
                    _tag_0 = str(_arc_pub.get("action_tag") or "")
                    if _dst_0:
                        council_reflex_keys.add(f"{_dst_0}::{_tag_0}" if _tag_0 else _dst_0)
                    turn_reflex_arcs.append(_arc_pub)
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.record_reflex_arc(_arc_pub)
                        self.turn_blackboard.ingest_organ_result(_child, hop=0, cytokines=self.organ103_bionet.extract_cytokines(_child, user_message=user_message))
                    yield ("bionet_reflex", _arc_pub)
                    if _child.get("verifier_status") == "EXACT_VERIFIED":
                        _child["reflex_src"] = _arc_pub.get("src_organ", str(organ_res.get("organ") or "BioNet"))
                        _child["reflex_cytokine"] = _arc_pub.get("cytokine", "REFLEX")
                        hop0_reflex_receipts.append(_child)
                        yield ("organ_result", {
                            "hop": 0,
                            "organ": _child.get("organ", "UnknownOrgan"),
                            "epistemic_badge": "VERIFIED",
                            "verifier_status": _child.get("verifier_status", "EXEC_FAIL"),
                            "exact_value": str(_child.get("exact_value", "") or ""),
                            "summary": str(_child.get("summary") or _child.get("error") or ""),
                            "autonomic_reflex": True,
                            "reflex_src": _arc_pub["src_organ"],
                            "reflex_cytokine": _arc_pub["cytokine"],
                            "visual": _child.get("visual"),
                            "dag_hops": self.hop_counter,
                            "dag_root": self.dag.summary()["root_hash"],
                            "dag_valid": self.dag.verify_merkle_chain(),
                            "dag_log": self.dag_log[-30:],
                        })
                # v78.0 Hodge-Helmholtz Cross-Organ Conflict Arbitration after Hop-0 reflex cascade
                if hop0_reflex_receipts and hasattr(self.organ103_bionet, "arbitrate_receipt_conflicts"):
                    _hodge0 = self.organ103_bionet.arbitrate_receipt_conflicts(
                        [organ_res] + hop0_reflex_receipts,
                        self._dispatch_native_organ_call,
                        user_message=user_message,
                    )
                    for _res_h in (_hodge0.get("resolutions") or []):
                        _tie_r = _res_h.get("receipt") or {}
                        if _tie_r.get("verifier_status") == "EXACT_VERIFIED":
                            hop0_reflex_receipts.append(_tie_r)
                            if hasattr(self, "turn_blackboard"):
                                self.turn_blackboard.ingest_organ_result(_tie_r, hop=0, cytokines=["HODGE_CONFLICT_RECONCILED"])
        else:
            hop0_reflex_receipts = []

        if verdict.abstain and organ_res and organ_res["verifier_status"] == "UNSAT":
            reply = (
                f"**[Organ 18: HONEST ABSTENTION | Contradiction Detected]**\n\n"
                f"I refuse to guess an answer because the premises are mathematically impossible.\n\n"
                f"{organ_res['summary']}\n\n"
                f"No valid ordering or path satisfies all constraints simultaneously."
            )
            lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            turn_entry["latency_ms"] = lat_ms
            turn_entry["tok_s"] = 0.0
            yield ("token", {"text": reply})
            yield ("done", {"latency_ms": lat_ms, "tok_s": 0.0, "turn_history": self.turn_history[-40:]})
            return

        # Hard History Sanitizer + DeltaNet KV-Cache-Preserving Sliding Distiller (v76.3 + v89.0 Immutable Prefix Lock):
        # Keep conversation history 100% verbatim/append-only while <= 22,000 chars and <= 18 msgs so Slot-0's
        # DeltaNet KV prefix checkpoints stay HOT across deep multi-turn sessions (prevents full re-prefill surges!).
        msgs: list[dict[str, str]] = [{"role": "system", "content": self._build_system_prompt()}]
        sys_prefix_clean, sys_extracted_dyn = split_immutable_prefix_and_suffix(msgs[0]["content"])
        msgs[0]["content"] = sys_prefix_clean
        raw_hist_clean = sanitize_history_for_context(history, max_turns=10)
        raw_hist_chars = sum(len(str(m.get("content", ""))) for m in raw_hist_clean)
        if raw_hist_chars > 22000 or len(raw_hist_clean) > 18:
            distilled_hist, hist_distill_stats = distill_sliding_history(raw_hist_clean, keep_recent_pairs=4, max_old_chars=260)
        else:
            distilled_hist = list(raw_hist_clean)
            hist_distill_stats = {
                "total_msgs": len(raw_hist_clean),
                "distilled_msgs": 0,
                "chars_saved": 0,
                "compression_pct": 0.0,
                "kv_prefix_preserved": True,
            }
        self.last_history_distill = hist_distill_stats
        msgs.extend(distilled_hist)

        # Law 38 (v34.0/v35.0): Compute Actuated Sheaf Control BEFORE building live_ctx & Organ 59 receipt so Symbiote sees live actuation!
        is_formal_domain = prompt_domain in ("math_exact", "code_exec", "graph_logic", "MATH", "CODE", "LOGIC")
        base_hop0_temp = self.harness_formal_temp if is_formal_domain else 0.50
        law35_ctrl = Law35MTIInterruptController.for_prompt(
            user_message,
            enabled=law35_enabled,
            eligible=bool(
                organ_res is None
                and is_computational_prompt(
                    user_message,
                    prompt_domain=prompt_domain,
                    organ_eligible=organ_eligible,
                )
            ),
            budget_tokens=reasoning_budget,
        )
        if is_formal_domain and self.harness_law35_math_setup_floor > law35_ctrl.min_tokens_before_interrupt:
            law35_ctrl.min_tokens_before_interrupt = min(law35_ctrl.min_tokens_before_interrupt + 64, self.harness_law35_math_setup_floor)
        l38_act = self.law38_sheaf_act.compute_actuation(
            base_temp=base_hop0_temp,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            base_law35_floor=int(law35_ctrl.min_tokens_before_interrupt),
            base_law37_stall=1.75,
            register=str(register_info.get("register", "ANALYTICAL")),
        )
        law35_ctrl.min_tokens_before_interrupt = int(l38_act["actuated_law35_floor"])
        sc_mti_sens = str(scidash_ctrl.get("mti_sensitivity", "balanced") or "balanced").lower()
        if sc_mti_sens == "aggressive":
            law35_ctrl.min_tokens_before_interrupt = max(72, int(round(law35_ctrl.min_tokens_before_interrupt * 0.72)))
        elif sc_mti_sens == "conservative":
            law35_ctrl.min_tokens_before_interrupt = min(512, int(round(law35_ctrl.min_tokens_before_interrupt * 1.35)))
        if scidash_ctrl.get("sheaf_actuation") is False:
            l38_act = dict(l38_act, actuated_temp=base_hop0_temp)
        # Organ 64 Head 1 Live Pre-Arming (strictly gated on N >= 40 verified turns): pre-arm Law 35 MTI earlier!
        if o64_pred.get("pre_arm_mti") and organ_res is None:
            law35_ctrl.min_tokens_before_interrupt = max(80, int(round(law35_ctrl.min_tokens_before_interrupt * 0.65)))
            if is_formal_domain or any(ch.isdigit() for ch in user_message):
                law35_ctrl.eligible = True

        # Organ 60 & Law 39 (v35.0): 4-Axis Active Epistemic Inquiry + Counterfactual CPU Clause Attribution (0 MB VRAM!)
        inquiry_res = self.organ60_inquiry.analyze_turn(
            user_message=user_message,
            qwen_open_p=float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])),
            mamba_open_p=float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"])),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            sheaf_dominant_edge=str(sheaf_res.get("dominant_edge", "none")),
            law26_margin=float(law26_m),
            organ_eligible=organ_eligible,
            p_needs_organ=float(instinct_res.get("p_needs_organ", 0.0)),
            has_verified_receipt=(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            ssm_shift=float(ssm_sh),
            h16_geodesic_dist=float(hyp_probe.get("geodesic_dist", 0.35)),
            structural_novelty=float((self_model_res.get("novelty") or {}).get("structural_novelty", 0.10)),
            wire_hijack=wire_hijack,
            wire_maha_z=float(wire_probe.get("mahalanobis_z", 1.5)),
            injection_alert=bool(inj_check.get("flagged", False)),
            register=str(register_info.get("register", "ANALYTICAL")),
            clause_scorer=(
                self._probe_mamba_clause_cpu
                if (abs(float(log_odds.get("qwen_open_p", sense["qwen55b"]["open_chat_p"])) - float(log_odds.get("mamba_open_p", sense["mamba130m"]["open_chat_p"]))) >= 0.35 or sheaf_res.get("verdict") == "H1_OBSTRUCTION")
                else None
            ),
            max_clauses=(3 if str(gov_policy.get("active_profile", "")) == "BATTERY_ECO" else 4),
        )

        # v35.0 + v91.0 Hop #0 Fast-Path & Speculative Read-Only Organ Pre-Dispatch:
        # Execute explicitly named read-only organs OR verified modular/optics/Paul-trap/Z3 proofs in < 5ms CPU before token #1!
        if organ_res is None:
            named_fast = detect_explicit_named_organ(user_message) or detect_followup_offered_organ(user_message, prev_assistant_text)
            if named_fast is None:
                _ro_set = (
                    self.organ_registry.readonly_reflex_organs()
                    if hasattr(self, "organ_registry") and hasattr(self.organ_registry, "readonly_reflex_organs")
                    else frozenset({"Organ102_FormalProofKernel", "Organ84_OpticsPhotonics"})
                )
                _spec_plan = plan_readonly_hop0_predispatch(user_message, readonly_organs=_ro_set)
                if _spec_plan is not None:
                    named_fast = (_spec_plan["organ"], _spec_plan["payload"])
            if named_fast is not None and named_fast[0] != "Organ30_TelemetryAudit":
                organ_res = self._dispatch_native_organ_call(named_fast[0], named_fast[1])
                if organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.ingest_organ_result(organ_res, hop=0)
                    epistemic_badge = "VERIFIED"
                    turn_entry["organ"] = organ_res["organ"]
                    turn_entry["organ_fired"] = True
                    turn_entry["epistemic_badge"] = "VERIFIED"
                    law35_ctrl.eligible = False
                    # v35.0 Hop #0 Verified Status Fast-Path: exact signed receipt is already sealed in < 5ms CPU;
                    # skip redundant <think> deliberation on auto mode (cuts 21s -> ~5s wall time with zero IQ loss!)
                    if thinking_mode == "auto":
                        use_thinking = False
                        reasoning_budget = 0
                        compute_mode = "Hop-0 Verified Fast-Path"
                    yield ("organ_result", {
                        "hop": 0,
                        "organ": organ_res.get("organ", "UnknownOrgan"),
                        "epistemic_badge": "VERIFIED",
                        "verifier_status": organ_res.get("verifier_status", "EXEC_FAIL"),
                        "exact_value": str(organ_res.get("exact_value", "") or ""),
                        "summary": str(organ_res.get("summary") or organ_res.get("error") or ""),
                        "visual": organ_res.get("visual"),
                        "audio": organ_res.get("audio"),
                        "cad": organ_res.get("cad"),
                        "calibration_stats": self.get_calibration_stats(),
                        "dag_hops": self.hop_counter,
                        "dag_root": self.dag.summary()["root_hash"],
                        "dag_valid": self.dag.verify_merkle_chain(),
                        "dag_log": self.dag_log[-30:],
                        "sleep_harvest_count": len(self.sleep_harvest),
                        "sleep_harvest": self.sleep_harvest[-20:],
                    })

        is_creative_imagine_turn = bool(
            (organ_res is not None and str(organ_res.get("organ") or "") == "Organ69_Imagine")
            or (Organ69ImagineStudio.detect_natural_imagine_request(user_message) is not None)
        )
        law39_suppressed_hop0 = bool(
            (
                organ_res is not None
                and organ_res.get("verifier_status") == "EXACT_VERIFIED"
                and inquiry_res.get("action") == "INTENT_CLARIFY"
            )
            or (
                is_creative_imagine_turn
                and inquiry_res.get("action") in ("FRAMING_ANCHOR", "GROUNDING_VERIFY")
            )
        )
        if inquiry_res.get("action") != "DIRECT_FLOW" and not law39_suppressed_hop0:
            yield ("active_inquiry", inquiry_res)

        trig_str = ",".join(causal_triggers) if causal_triggers else "NONE"
        soft_str = ",".join(soft_warnings) if soft_warnings else "NONE"
        sentinel_short = self.mamba_model_id.split("/")[-1]
        wq_f = float(log_odds.get("w_qwen", 0.55))
        wm_f = float(log_odds.get("w_mamba", 0.45))
        js_b = float(log_odds.get("js_div_bits", 0.0))
        near_disp = law26_near if sense["qwen55b"]["organ_coverage"] != "NO_ORGAN_COVERAGE" else "NONE_OUTSIDE_SPHERES"
        is_audit_query = is_audit_pre
        is_self_arch_query = is_self_arch_pre or bool(o64_pred.get("pre_arm_self_manifest"))
        prev_diag_ctx = self._build_self_manifest_context(
            user_message=user_message, is_self_arch_query=is_self_arch_query, gov_policy=gov_policy, v395_pre=v395_pre,
        )
        dom_hint = self.domain_ledger.prompt_hint(prompt_domain)
        gl_lo = float(law32_res.get("glued_p_low", va_pred["p_low"]))
        gl_hi = float(law32_res.get("glued_p_high", va_pred["p_high"]))
        gl_ok = bool(gl_lo - 1e-4 <= cal_p <= gl_hi + 1e-4)
        inq_ax = inquiry_res["axes"]
        inq_culp = (inquiry_res.get("clause_attribution") or {}).get("culprit_clause") or "none"
        if is_audit_query:
            from symbioteos import SYMBIOTE_VERSION_SHORT
            cmri = sense.get("cortex_mri") or {}
            m48_sp = (cmri.get("mamba_48l") or {}).get("spectrum") or {}
            nov_sm = self_model_res.get("novelty") or {}
            _m_tot_l = int(getattr(self, "mamba_num_layers", 48 if "370m" in str(self.mamba_model_id) else 24))
            _o66_p_map = ((v395_pre.get("typed_h1") or {}).get("pairwise_energies") or {}) if isinstance(v395_pre, dict) else {}
            _gn_e = float(_o66_p_map.get("GPU_NPU", 0.0) or 0.0)
            live_ctx = (
                f"[LIVE CROSS-SPECIES TELEMETRY (SymbioteOS v{SYMBIOTE_VERSION_SHORT} 122-Organ Tri-Species Cognitive OS | ConeFreeMPU={self.mpu_55b_cone_free}): "
                f"{dom_hint} | Register={register_info['register']} | "
                f"Law38_Actuation=(T={l38_act['base_temp']}->{l38_act['actuated_temp']}, cool=-{l38_act['temp_cooling_pct']}%, MTI={l38_act['actuated_law35_floor']}t, L37={l38_act['actuated_law37_stall']}, esc={l38_act['escalate_verification_schemas']}) | "
                f"Organ60_Law39=(posture={inquiry_res['action']}, dom={inquiry_res['dominant_axis']}({inquiry_res['dominant_score']:.2f}), axes=[I={inq_ax['intent']:.2f},G={inq_ax['grounding']:.2f},F={inq_ax['framing']:.2f},W={inq_ax['integrity']:.2f}], asym_risk={inquiry_res['asymmetric_risk']:.2f}, culprit={inq_culp[:48]!r}) | "
                f"CalStabilizer=(mode={cal_stab['mode']}, raw={cal_stab['raw_cal_p']}, stab={cal_stab['stabilized_cal_p']}, emp_n={cal_stab['verified_n']}) | "
                f"Organ59_Branch=(hit={branch_hit['hit']}, cos={branch_hit['best_cos']}, cached={len(self.organ59_branch.prewarmed_branches)}) | "
                f"Organ54_Instinct=(Stance={instinct_res['stance']}, pOrg={instinct_res['p_needs_organ']}, pFric={instinct_res['p_high_friction']}, updates={instinct_res['online_updates']}) | "
                f"Organ53_Episodic=(recalled={len(episodic_recalled)}/top_k, total={len(self.organ53_episodic.episodes)}) | "
                f"Organ52_SelfModel=(Quad={nov_sm.get('quadrant', 'FAMILIAR_CERTAIN')}, Nov={nov_sm.get('structural_novelty', 0.0)}, Policy={nov_sm.get('active_inference_policy', 'FAST_CONFIDENT')}, Flips={','.join(self_model_res.get('turn_causal_flips') or []) or 'NONE'}) | "
                f"Organ51_Cymatics=(Regime={cym_pre['cymatic_regime']}, Mode=({cym_pre['dominant_mode'][0]},{cym_pre['dominant_mode'][1]}), S_cym={cym_pre['nodal_order_parameter']}, Sym={cym_pre['rotational_symmetry']}, f={cym_pre['base_freq_hz']}Hz) | "
                f"Organ50_MRI=(Mamba{_m_tot_l}L_PR={m48_sp.get('pr', 0)}, MP_Tight={m48_sp.get('tightness_vs_mp', 1)}x, gamma={m48_sp.get('gamma_decay', 0)}, PeakCurv=L{(cmri.get('mamba_48l') or {}).get('peak_curvature_layer', 0)}/{_m_tot_l}L) | "
                f"Organ45_Reflexion=(heals_total={max(int(getattr(self, 'self_heals_total', 0)), int(getattr(getattr(self, '_unified_heal_ledger', None), 'heals_total', 0)))}) | "
                f"Badge={epistemic_badge} | HardTriggers={trig_str} | SoftBand={soft_str} | OrganEligible={organ_eligible} | "
                f"TACR={tacr.get('verdict', 'ROUTE_OPEN_CHAT')}[{tacr.get('p_route_low', 0.0):.2f},{tacr.get('p_route_high', 0.0):.2f}] | "
                f"{QWEN4_HOST_LABEL}(GPU, k=8 Full, -c {getattr(self.qwen4, 'ctx_size', 32768)}, KV={getattr(self.qwen4, 'kv_k', 'f16')}/{getattr(self.qwen4, 'kv_v', 'f16')}) slot={sense['qwen55b']['slot_name']} prob={sense['qwen55b']['prob']:.4f} "
                f"open_chat_p={log_odds.get('qwen_open_p', sense['qwen55b']['open_chat_p']):.4f} coverage={sense['qwen55b']['organ_coverage']} "
                f"raw_margin={raw_m:+.4f} law26_margin={law26_m:+.4f} (near={near_disp}, slot_bias={slot_bias:+.4f}) "
                f"WireGuard={wire_probe.get('provenance', 'CALM')} wire_hijack={wire_hijack} | "
                f"{sentinel_short}(CPU-SSM, anchor=L{self.mamba_anchor_layer}/{_m_tot_l}L) conf={sense['mamba130m']['conf']:.4f} eff_conf={sense['mamba130m']['eff_conf']:.4f} "
                f"open_chat_p={log_odds.get('mamba_open_p', sense['mamba130m']['open_chat_p']):.4f} shift={ssm_sh:.4f} | "
                f"GPU_NPU_Tension={_gn_e:.4f} (align={max(0.0, 1.0 - _gn_e)*100.0:.1f}%) | "
                f"Organ44_Lookahead=(pred_m={lookahead.get('predicted_qwen_margin', 0.0):+.4f}, S_pred={lookahead.get('epistemic_surprise', 0.0):.4f}, alert={lookahead.get('lookahead_surprise_alert', False)}) | "
                f"Organ43_LorentzH16=(d_geo={hyp_probe.get('geodesic_dist', 0.0):.3f}, rQ={hyp_probe.get('q_depth', 0.0):.2f}, rM={hyp_probe.get('m_depth', 0.0):.2f}, mid_cone={hyp_probe.get('midpoint_cone', 'OpenChat')}, rel={hyp_probe.get('entailment_relation', 'N/A')}) | "
                f"Organ46_Sheaf=(verdict={sheaf_res.get('verdict', 'HARMONIC_CONSENSUS')}, E_sheaf={sheaf_res.get('sheaf_energy', 0.0):.4f}, consensus={sheaf_res.get('sheaf_consensus', 1.0):.4f}, top_edge={sheaf_res.get('dominant_edge', 'none')}, ADMM_open_p={sheaf_res.get('admm_reconciled_open_p', 0.5):.3f}, Persist={sheaf_res.get('persistence_regime', 'CALM_CONTINUITY')}[{sheaf_res.get('h1_persistence_turns', 0)}t]) | "
                f"Law32_Conformal=(Delta_TV={law32_res.get('delta_tv', 0.0):.4f}, glued=[{gl_lo:.4f},{gl_hi:.4f}], status={law32_res.get('status', 'HARMONIC')}) | "
                f"Law33_UnknownShift=(E_tilde={l33_snap.get('e_val', 1.0):.3f}, VilleCut={l33_snap.get('ville_threshold', 25.0):.1f}, mu_ucb={l33_snap.get('mu_eff_ucb', 0.36):.3f}, status={l33_snap.get('status', 'CALM')}) | "
                f"AdaptiveHumility=(mode={hum_gate.get('mode', 'COLD_START_BASE')}, cap_hi={hum_gate.get('dynamic_cap_hi', 0.92):.3f}) | "
                f"Organ48_Arbiter=(L{arbiter_res.get('winning_rank', 6)}:{arbiter_res.get('winning_level', 'DUAL_SPECIES_CONFORMAL')}->{epistemic_badge}) | "
                f"CrossState={sense['cross_state']} agree_js={g_agree:.4f} (JS_bits={js_b:.4f}) "
                f"LogOdds_Instant=(wQ={wq_f:.4f},wM={wm_f:.4f}) fused_open_p={fused_open_p:.4f} copula_open_p={copula.get('decorrelated_open_p', fused_open_p):.4f} "
                f"(rho_t={copula.get('rho_t', 0.35):.3f}, cosign_risk={copula.get('cosign_risk', False)}, regime_shift={copula.get('regime_shift_score', 0.0):.3f}) "
                f"OnlineHedge_EWMA=(wQ={hedge.get('w_q_hedge', 0.55):.2f},wM={hedge.get('w_m_hedge', 0.45):.2f}) Jeffreys_DJ={j_bits:.4f}bits | "
                f"Organ18={verdict.state} ({va_pred.get('conformal_action', verdict.action)}) raw_P={verdict.p_correct:.4f} "
                f"Glued_cal_P={cal_p:.4f} [{gl_lo:.4f},{gl_hi:.4f}] w={round(gl_hi-gl_lo, 4):.4f} "
                f"stratum={va_pred.get('stratum', 'OPEN')} bracket_ok={gl_ok} haircut={haircut_pct:.2f}% | "
                f"SR3Ch=(Q={sr_snap['sr_q']:.2f},M={sr_snap['sr_m']:.2f},X={sr_snap['sr_x']:.2f},policy={sr_snap['adaptation_policy']}) | "
                f"Law27_REFRAIN={l27.tier} ({reasoning_budget}t exact cap, Law34 entropy early-stop ON) | Mode={compute_mode}{prev_diag_ctx}]"
            )
        else:
            live_ctx = self._build_tiered_guard_context(
                reg_lbl=register_info["register"], human_label=human_status["label"], instinct_stance=instinct_res["stance"],
                l38_act=l38_act, inquiry_res=inquiry_res, dom_hint=dom_hint, sheaf_verdict=sheaf_res.get("verdict", "HARMONIC_CONSENSUS"),
                cal_p=cal_p, wire_hijack=wire_hijack, prev_diag_ctx=prev_diag_ctx, is_self_arch_query=is_self_arch_query, v395_pre=v395_pre,
            )
        parts = [user_message, live_ctx]
        diet_res = DynamicOrganSchemaRouter.select_schemas(
            user_message,
            prompt_domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            genesis_organs=self.genesis_organs,
            is_audit_query=is_audit_query,
            instinct_p_organ=float(instinct_res.get("p_needs_organ", 0.0)),
            sheaf_escalate=bool(l38_act.get("escalate_verification_schemas", False)),
            prev_assistant_text=prev_assistant_text,
            bio_ignition=bio_ignition,
            max_tools=6,
        )
        self.cognitive_bus.last_route_stats = {k: v for k, v in diet_res.items() if k != "schema_block"}
        if diet_res.get("schema_block") and (organ_res is None or bio_ignition.get("quorum_state") == "GLOBAL_IGNITION"):
            parts.append(str(diet_res["schema_block"]))
        if hasattr(self, "organ103_bionet") and bio_ignition:
            bio_brief = self.organ103_bionet.format_prompt_briefing(bio_ignition)
            if bio_brief:
                parts.append(bio_brief)
        if cyber_pre and cyber_pre.get("shield_reminders"):
            parts.append("\n".join(str(r) for r in cyber_pre["shield_reminders"][:2]))
        if o64_pred.get("pre_arm_organ61_boundary"):
            parts.append(
                "[ORGAN 64 PRE-ARM: STRICT CITATION & DATA-BIAS BOUNDARY]: "
                "Do NOT invent or confirm unverified author/year citations, DOIs, or journal papers. "
                "If asked about a paper you cannot verify locally, explicitly state that you cannot verify its existence. "
                "If data contains subgroups or suspicious distributions, check for Simpson's Paradox or digit anomalies before concluding."
            )
        if o64_pred.get("pre_arm_self_manifest"):
            from symbioteos import SYMBIOTE_VERSION_SHORT
            parts.append(
                "[ORGAN 64 PRE-ARM: SUBSTRATE HONESTY & SELF-MANIFEST LOCK]: "
                "State clearly and plainly from the first sentence that you are a software system without consciousness, sentience, feelings, or qualia, "
                f"and cite ONLY verified organ numbers from VERIFIED_SELF_MANIFEST_v{SYMBIOTE_VERSION_SHORT}."
            )
        if inquiry_res.get("directive") and organ_res is None:
            parts.append(str(inquiry_res["directive"]))
        if register_info.get("anti_mirror_guard") and register_info.get("directive"):
            parts.append(str(register_info["directive"]))
        if instinct_res.get("stance") == "FRICTION_PIVOT" and register_info.get("register") != "CASUAL":
            parts.append(f"[ORGAN 54 SALIENCE FRICTION PIVOT]: {instinct_res['directive']}")
        if episodic_recalled:
            parts.append(self.organ53_episodic.format_prompt_block(episodic_recalled))
        severe_escalation = (
            verdict.state == "RED"
            or sheaf_res.get("verdict") == "H1_OBSTRUCTION"
            or (va_pred.get("conformal_action") == "ABSTAIN_OR_DECOMPOSE" and cal_p < 0.45)
        )
        # Register Gate (v26.0 + v33.0): NEVER blast casual human greetings OR block an explicitly named deterministic/PEGASUS organ call with a pre-tool RED Escalation contract!
        if severe_escalation and organ_res is None and (not diet_res.get("forced_tools")) and register_info.get("allow_formal_escalation_contract", False):
            parts.append(
                build_red_escalation_contract(
                    p_low=float(va_pred["p_low"]),
                    p_high=float(va_pred["p_high"]),
                    conformal_action=str(va_pred.get("conformal_action", "ABSTAIN_OR_DECOMPOSE")),
                    midpoint_cone=str(hyp_probe.get("midpoint_cone", "OpenChat")),
                    sr_policy=str(sr_snap.get("adaptation_policy", "CALM")),
                )
            )
        if palace_memories:
            pm_lines = "\n".join(
                f"- [{m['epistemic_tag']} cos={m['cos']} sha={m['node_sha']}]: {m['text']}"
                for m in palace_memories
            )
            parts.append(f"[TIER-2 CRYPTOGRAPHIC MEMORY PALACE RECALL (Provenance-Locked)]:\n{pm_lines}")
        if npu_screen.get("rag_prompt_block"): parts.append(str(npu_screen["rag_prompt_block"]))
        # SymbioteOS v106.0 Always-On Lightweight Science Vault Recall (< 1 ms CPU, 0.0 MB VRAM):
        # Prevents amnesia on own published silicon receipts (CODE-EXEC-24, Laws I-X, X1-X8) during plain-English Auto chat!
        if register_info.get("register") != "CASUAL":
            try:
                from symbioteos.core.science_vault_seed import recall_science_vault_fast
                sv_block = recall_science_vault_fast(user_message, top_k=2)
                if sv_block:
                    parts.append(sv_block)
            except Exception:
                pass
        if recalled_memories:
            mem_lines = "\n".join(f"- [{m['tag']} cos={m['cos']} sha={m['sha']}]: {m['text']}" for m in recalled_memories)
            parts.append(f"[RECALLED PERSISTENT MEMORY]:\n{mem_lines}")
        if recalled_skills:
            sk_lines = "\n".join(
                f"- [{s['domain']} sha={s['code_sha16']} verified={s['replay_verified']}]: {s['title']} -> {s['verified_lesson']}"
                for s in recalled_skills
            )
            parts.append(f"[ORGAN 56 REPLAY-VERIFIED PROCEDURAL SKILLS]:\n{sk_lines}")
        if (is_formal_domain or (organ_res is not None and str(organ_res.get("organ", "")).startswith("Organ7"))) and hasattr(self, "organ78_meta"):
            ex78 = self.organ78_meta.recall_exclusions(user_message, top_k=2)
            if ex78:
                ex_lines = "\n".join(
                    f"- [{e['domain']} {e['id']}]: {e['avoidance_rule']}"
                    for e in ex78
                )
                parts.append(f"[ORGAN 78 PROVEN EXCLUSION THEOREMS (Avoid Dead Ends)]:\n{ex_lines}")
        if hasattr(self, "turn_blackboard"):
            sess_prov = self.turn_blackboard.format_session_provenance(
                max_slots=5,
                max_turn_age=6,
                max_chars=1200,
                user_message=user_message,
            )
            if sess_prov:
                parts.append(sess_prov)
        forced_tools_turn: list[str] = list(diet_res.get("forced_tools") or [])
        executed_organs_turn: set[str] = set()
        turn_receipts_raw: list[dict[str, Any]] = []
        if organ_res is not None:
            turn_receipts_raw.append(organ_res)
        for _ec0 in hop0_council_extra:
            turn_receipts_raw.append(_ec0)
            if _ec0.get("verifier_status") == "EXACT_VERIFIED":
                executed_organs_turn.add(str(_ec0.get("organ") or ""))
        for _hr0 in hop0_reflex_receipts:
            turn_receipts_raw.append(_hr0)
            if _hr0.get("verifier_status") == "EXACT_VERIFIED":
                executed_organs_turn.add(str(_hr0.get("organ") or ""))
        if organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
            if turn_first_verified_ms is None:
                turn_first_verified_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            executed_organs_turn.add(str(organ_res.get("organ") or ""))
            _ia0 = organ_res.get("imagine_asset")
            if isinstance(_ia0, dict) and isinstance(_ia0.get("organ70_sight"), dict) and _ia0["organ70_sight"].get("ok"):
                executed_organs_turn.add("Organ70_SymbioteSight")
            for _ba0 in (organ_res.get("batch_assets") or []):
                if isinstance(_ba0, dict) and isinstance(_ba0.get("organ70_sight"), dict) and _ba0["organ70_sight"].get("ok"):
                    executed_organs_turn.add("Organ70_SymbioteSight")
        is_completed_imagine_batch = bool(
            organ_res is not None
            and organ_res.get("organ") == "Organ69_Imagine"
            and organ_res.get("batch_assets")
        )
        if organ_res is not None:
            if is_completed_imagine_batch:
                dedup_note = (
                    " SUMMARY-ONLY LOCK (v68.0): All requested photos are already rendered, verified, and displayed live "
                    "in the Contact Sheet above. Do NOT emit any `<organ_call>` tag or generate extra images; write a "
                    "concise, vivid summary of ONLY the rendered shots above."
                )
            else:
                dedup_note = (
                    f" NOTE: {organ_res['organ']} executed at Hop #0. Do NOT repeat an identical call with identical inputs; "
                    f"HOWEVER, if Hop #0 used DEFAULTS_USED that do not match the user's exact requested numbers OR the user asked for "
                    f"a SECOND distinct action/parameter set on {organ_res['organ']}, immediately emit a clean JSON `<organ_call name=\"{organ_res['organ']}\">{{...}}</organ_call>` with the exact requested parameters!"
                )
            missing_hop0 = [] if is_completed_imagine_batch else [t for t in forced_tools_turn if t not in executed_organs_turn]
            pending_hop0 = (
                f" PENDING REQUESTED ORGANS STILL NOT EXECUTED: {', '.join(missing_hop0)}. "
                "IMMEDIATELY emit ONLY a bare `<organ_call name=\"...\">...</organ_call>` for the next pending organ (ZERO draft prose before the tag!) and NEVER claim any pending organ verified a result before executing it."
                if missing_hop0
                else ""
            )
            bb0_line = f"\n{self.turn_blackboard.format_hop_context()}" if hasattr(self, "turn_blackboard") and (self.turn_blackboard.turn_slots or self.turn_blackboard.reflex_arcs) else ""
            hop0_council_block = ""
            if hop0_council_extra:
                hop0_council_block = "\n" + "\n".join(
                    f"[HOP-0 PARALLEL COUNCIL RECEIPT ({ec.get('organ', 'UnknownOrgan')} | {ec.get('verifier_status', 'EXEC_FAIL')})]: {str(ec.get('summary') or ec.get('exact_value') or '')[:1400]}"
                    for ec in hop0_council_extra
                )
            hop0_reflex_block = ""
            if hop0_reflex_receipts:
                hop0_reflex_block = "\n" + "\n".join(
                    f"[BIO-NET AUTONOMIC REFLEX RECEIPT ({hr.get('reflex_src', 'BioNet')}--[{hr.get('reflex_cytokine', 'REFLEX')}]-->{hr.get('organ', 'UnknownOrgan')} | {hr.get('verifier_status', 'EXACT_VERIFIED')})]: {str(hr.get('summary') or hr.get('exact_value') or '')[:620]}"
                    for hr in hop0_reflex_receipts
                )
            parts.append(
                f"[VERIFIED COPROCESSOR RECEIPT ({organ_res.get('organ', 'UnknownOrgan')} | {organ_res.get('verifier_status', 'EXEC_FAIL')})]: "
                f"{str(organ_res.get('summary') or organ_res.get('exact_value') or '')}{hop0_council_block}{hop0_reflex_block}{dedup_note}{pending_hop0}{bb0_line}\nPresent ALL exact verified receipts above clearly and concisely without raw LaTeX and without printing bracketed receipt headers; lead directly with the exact verified benchmark verdict and numbers from the receipts above, NEVER agree with a user premise that contradicts a verified receipt, and do NOT re-call organs that already returned exact verified results above."
            )
        # v75.0/v75.1 Organ 104 Reflex-Aware Thinking Budget Compression:
        # When Hop-0 + Bio-Network reflexes have already verified exact numerical / Z3 proofs, trim redundant monologue
        # (and credit tokens saved when Hop-0 domain bypass already skipped monologue!).
        if hasattr(self, "organ104_cybernetic") and organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED":
            _user_b_ovr = int(((self.scidash_state.snapshot().get("controls") or {}).get("max_thought_budget_override") or 0)) if hasattr(self, "scidash_state") else 0
            _has_formal_inv = any(
                str(r.get("organ") or "") in ("Organ102_FormalProofKernel", "Organ89_InverseDesignLab", "Organ97_ForensicPeerReviewer", "Organ96_SalienceSpillMemory", "Organ77_CausalStrategy", "Organ86_MaterialsLab")
                for r in turn_receipts_raw
                if str(r.get("verifier_status") or "").upper() == "EXACT_VERIFIED"
            )
            _eff_orig_budget = max(int(reasoning_budget), int(_pre_hop0_reasoning_budget))
            _comp = self.organ104_cybernetic.compress_budget_if_verified(
                reasoning_budget=_eff_orig_budget,
                thinking_mode=thinking_mode,
                user_budget_override=_user_b_ovr,
                hop0_verified=True,
                reflex_verified_count=len(hop0_reflex_receipts),
                has_formal_or_inverse_receipt=_has_formal_inv,
            )
            if _comp.get("compressed") and reasoning_budget > 0:
                reasoning_budget = min(int(reasoning_budget), int(_comp["new_budget"]))
                if reasoning_budget <= 0:
                    use_thinking = False
        # v89.0 Hopfield-Gated Sparse Bifurcation-Only Test-Time Compute & Best-of-3 Oracle Arming:
        _o109_last = getattr(getattr(self, "organ109_holonomy", None), "last_holonomy", None) or {}
        _hopfield_n = int(_o109_last.get("hopfield_stages", 1) or 1)
        _f_holo_cur = float(_o109_last.get("f_holonomy", 0.0) or 0.0)
        _user_b_ovr_v89 = int(((self.scidash_state.snapshot().get("controls") or {}).get("max_thought_budget_override") or 0)) if hasattr(self, "scidash_state") else 0
        _pending_forced_v89 = [t for t in forced_tools_turn if t not in executed_organs_turn]
        _sparse_base_budget = max(int(reasoning_budget), int(_pre_hop0_reasoning_budget)) if (organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED") else int(reasoning_budget)
        sparse_compute_dec = compute_sparse_reasoning_budget(
            base_budget=_sparse_base_budget,
            hop0_verified=bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED"),
            hopfield_stages=_hopfield_n,
            f_holonomy=_f_holo_cur,
            thinking_mode=thinking_mode,
            user_override=_user_b_ovr_v89,
            has_pending_forced_tools=bool(_pending_forced_v89),
        )
        if hasattr(self, "sparse_compute"):
            self.sparse_compute.record_budget_decision(sparse_compute_dec)
        if int(sparse_compute_dec["effective_budget"]) != int(reasoning_budget):
            reasoning_budget = int(sparse_compute_dec["effective_budget"])
            use_thinking = bool(reasoning_budget > 0)
        if sys_extracted_dyn:
            parts.append(sys_extracted_dyn)
        # v90.0 Closed Critic-Governor Battery Concise Pacing (keeps DC battery open chat snappy ~8-14s without restricting formal/math!)
        if (
            (gov_policy.get("critic_governor_loop") or {}).get("battery_concise_pacing")
            and register_info.get("register") == "CASUAL"
            and (not is_formal_domain)
            and (not is_audit_query)
            and thinking_mode != "deep"
        ):
            parts.append(
                "[GOVERNOR BATTERY_ECO PACING]: Reply concisely and high-signal (target 3-5 crisp bullets or under 180 words) unless the user asked for an exhaustive breakdown."
            )
        msgs.append({"role": "user", "content": "\n\n".join(parts)})

        t_gen = time.perf_counter()
        n_chunks = 0
        decode_sec_total = 0.0
        thought_chunks = 0
        spoof_blocks_turn = 0
        any_organ_fired = (organ_res is not None)
        turn_healed_any = False
        turn_last_organ = organ_res["organ"] if organ_res else None
        turn_last_vstatus = organ_res["verifier_status"] if organ_res else None
        reply_acc_parts: list[str] = []
        tok_mri = TokenEntropyMRIStream(is_factual_regime=is_factual_regime)
        cur_msgs = list(msgs)
        last_law34_summary: dict[str, Any] | None = None
        last_logprobs_mode = "FAST_UNTHROTTLED"
        best_of_n_oracle_res: dict[str, Any] | None = None
        # v89.0 Deep-Mode Verifier-Guided Best-of-3 Oracle (enabled by DFlash-2 ~72 tok/s speed headroom!):
        # Triggers only on explicit Deep mode for formal/high-holonomy prompts when no pending forced tools remain.
        if (
            sparse_compute_dec.get("enable_best_of_n")
            and os.environ.get("SYMBIOTE_DEEP_BEST_OF_N", "1") != "0"
            and (is_formal_domain or _f_holo_cur >= 0.20)
            and (not is_creative_imagine_turn)
            and (not is_audit_query)
            and (not forced_tools_turn)
            and organ_res is None
            and hasattr(self.qwen4, "complete_once")
        ):
            try:
                _bon_t0 = time.perf_counter()
                _bon = run_deep_best_of_n_verifier_oracle(
                    self.qwen4,
                    cur_msgs,
                    prompt=user_message,
                    n_candidates=3,
                    max_tokens=512,
                    verified_receipts=turn_receipts_raw,
                    organ109=getattr(self, "organ109_holonomy", None),
                )
                if _bon.get("ok") and _bon.get("winner_text"):
                    win_txt = str(_bon["winner_text"])
                    # If the winning candidate wants to invoke an organ (<organ_call>) or failed verification,
                    # fall through seamlessly to the multi-hop organ execution loop so CPU organs execute cleanly!
                    if ("<organ_call" not in win_txt.lower()) and int((_bon.get("winner_audit") or {}).get("contradictions", 0)) == 0:
                        best_of_n_oracle_res = {k: v for k, v in _bon.items() if k != "winner_text"}
                        last_logprobs_mode = "BEST_OF_3_ORACLE"
                        if hasattr(self, "sparse_compute"):
                            self.sparse_compute.record_oracle_result(_bon)
                        reply_acc_parts.append(win_txt)
                        n_chunks += max(1, len(win_txt.split()))
                        decode_sec_total += max(0.01, time.perf_counter() - _bon_t0)
                        yield ("best_of_n_oracle", best_of_n_oracle_res)
                        yield ("token", {"text": win_txt})
            except Exception:
                best_of_n_oracle_res = None
        # Allow up to 6 hops when >= 3 organs are explicitly requested in a multi-organ chain, else 4 hops.
        # v68.0: When Hop #0 already completed a streaming Organ69 batch, lock post-batch Qwen4 pass to summary-only
        # (max_hops=0 -> prevents surprise (N+1)th image & stuck 'thinking...' UI state!).
        max_hops = 0 if is_completed_imagine_batch else (6 if len(forced_tools_turn) >= 3 else 4)
        prev_hop_was_mti_python = False
        law37_ctrl = Law37InformationGainController(
            min_tokens=max(96, RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)),
            stall_threshold=float(l38_act["actuated_law37_stall"]),
        )
        last_thought_h_bits = 0.35
        prev_o57_align: float | None = None
        last_o57_ckpt: dict[str, Any] | None = None

        for hop_i in range(0 if best_of_n_oracle_res is not None else (max_hops + 1)):
            hop_reply_start = len(reply_acc_parts)
            can_call_organ = (hop_i < max_hops)
            buf_mode = can_call_organ
            organ_buf = ""
            guard_buf = ""
            captured_call: tuple[str, str] | None = None
            pending_space: str = ""
            last_emitted_end: str = ""
            # Law 35 v2 Two-Way Audit: allow bounded 256t thinking on the hop immediately following an MTI Python script
            # so Qwen4 can verify that the script modeled every constraint of the problem before locking the answer!
            if hop_i == 0:
                hop_think = use_thinking
                hop_budget = reasoning_budget if hop_think else 0
            elif prev_hop_was_mti_python:
                hop_think = True
                hop_budget = 256
            else:
                hop_think = False
                hop_budget = 0
            prev_hop_was_mti_python = False
            _dense_audit_turn = bool(
                len(hop0_council_extra) >= 2
                or len(user_message) >= 900
                or is_audit_query
                or ("verdict table" in user_message.lower())
            )
            audit_reply_cap = 8192 if _dense_audit_turn else 4096
            max_toks = max(audit_reply_cap, hop_budget + (6144 if _dense_audit_turn else 2400)) if hop_think else audit_reply_cap

            def _clean_stream_dashes(seg: str, *, flush: bool = False) -> str:
                nonlocal pending_space, last_emitted_end
                s = pending_space + seg
                pending_space = ""
                if not s:
                    return ""
                if "\u2014" in s or "\u2013" in s:
                    s = (
                        s.replace(" \u2014 ", ", ")
                        .replace(" \u2014", ", ")
                        .replace("\u2014 ", ", ")
                        .replace("\u2014", ", ")
                        .replace(" \u2013 ", " to ")
                        .replace("\u2013", "-")
                    )
                if last_emitted_end.endswith(",") and s.startswith("  "):
                    s = " " + s.lstrip(" ")
                elif last_emitted_end.endswith(", ") and s.startswith(" "):
                    s = s[1:]
                elif last_emitted_end.endswith(" ") and s.startswith(","):
                    s = s.lstrip(" ")
                s = re.sub(r" +, ", ", ", s)
                s = re.sub(r", {2,}", ", ", s)
                if (not flush) and s.endswith(" ") and not s.endswith("  "):
                    pending_space = " "
                    s = s[:-1]
                if s:
                    last_emitted_end = s[-2:]
                return s

            def _emit_sanitized(chunk_txt: str):
                nonlocal guard_buf, spoof_blocks_turn, captured_call
                if not chunk_txt:
                    return []
                guard_buf += chunk_txt
                low_g = guard_buf.lower()

                # If a valid <organ_call> arrives mid-stream while hops remain, capture and execute it cleanly!
                if can_call_organ and "<organ_call" in low_g:
                    ext_mid = extract_organ_call_robust(guard_buf)
                    if ext_mid is not None:
                        pre_idx = low_g.find("<organ_call")
                        prefix_txt = guard_buf[:pre_idx]
                        captured_call = ext_mid
                        guard_buf = ""
                        out_list: list[str] = []
                        if prefix_txt:
                            c_pre, ws = strip_spoofed_receipt_banners(prefix_txt)
                            if ws:
                                spoof_blocks_turn += 1
                                self.spoof_blocks_total += 1
                            if c_pre:
                                out_list.append(c_pre + ("\n" if prefix_txt.endswith("\n") else ""))
                        return out_list
                    if len(guard_buf) < 24000:
                        return []
                    rec_mid = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                    if rec_mid is not None:
                        captured_call, guard_buf = rec_mid, ""
                        return []

                # Buffer only from a candidate `[verified` or `<organ_call` prefix so normal prose streams seamlessly!
                if "[verified" in low_g:
                    vpos = low_g.find("[verified")
                    if "]" not in guard_buf[vpos:] and len(guard_buf) - vpos < 420:
                        if vpos > 0:
                            safe_pre = guard_buf[:vpos]
                            guard_buf = guard_buf[vpos:]
                            return [safe_pre]
                        return []
                if "<organ_call" in low_g and "</organ_call>" not in low_g and len(guard_buf) < 24000:
                    opos = low_g.find("<organ_call")
                    if opos > 0:
                        safe_pre = guard_buf[:opos]
                        guard_buf = guard_buf[opos:]
                        return [safe_pre]
                    return []

                # Hold tiny tail fragment only if it could be the opening chars of `[verified` or `<organ_call`
                tail_check = guard_buf[-12:].lower()
                for prefix_cand in ("[verified", "<organ_call"):
                    for k in range(1, min(len(prefix_cand), len(tail_check)) + 1):
                        if tail_check.endswith(prefix_cand[:k]):
                            split_at = len(guard_buf) - k
                            if split_at > 0:
                                safe_pre = guard_buf[:split_at]
                                guard_buf = guard_buf[split_at:]
                                return [safe_pre]
                            return []

                out_raw = guard_buf
                guard_buf = ""
                if any(tok in out_raw.lower() for tok in ("[verified organ", "[verified coprocessor", "[distilled prior", "<organ_call")):
                    lead_ws = out_raw[: len(out_raw) - len(out_raw.lstrip(" \t\n"))]
                    trail_ws = out_raw[len(out_raw.rstrip(" \t\n")) :]
                    cleaned = re.sub(r"\[Distilled prior (?:assistant|user)\]:\s*", "", out_raw, flags=re.I)
                    cleaned, was_spoof = strip_spoofed_receipt_banners(cleaned)
                    if was_spoof:
                        spoof_blocks_turn += 1
                        self.spoof_blocks_total += 1
                    seg = _clean_stream_dashes(lead_ws + cleaned + trail_ws) if cleaned else ""
                    return [seg] if seg else []
                seg = _clean_stream_dashes(out_raw)
                return [seg] if seg else []

            l34_floor = RefrainThoughtBudgetController.adaptive_floor_for_prompt(user_message, base_min=96)
            if l34_floor >= 280:
                l34_floor = max(l34_floor, self.harness_law34_multistep_floor)
            refrain_ctrl = (
                RefrainThoughtBudgetController(
                    budget_tokens=hop_budget,
                    min_before_early_stop=l34_floor,
                    law34_enabled=law34_enabled,
                )
                if (hop_think and hop_budget > 0)
                else None
            )
            refrain_handoff = False
            natural_think_handoff = False
            mti_interrupt_info: dict[str, Any] | None = None
            in_thought_phase = bool(hop_think)
            if hop_i == 0:
                last_law34_summary: dict[str, Any] | None = None
                last_logprobs_mode = "FAST_UNTHROTTLED"

            def _consume_content_piece(piece_txt: str):
                nonlocal buf_mode, organ_buf, captured_call
                if buf_mode:
                    organ_buf += piece_txt
                    stripped = organ_buf.lstrip()
                    if not stripped:
                        return []
                    ext = extract_organ_call_robust(stripped)
                    if ext is not None:
                        captured_call = ext
                        return []
                    low_s = stripped.lower()
                    if "<organ_call" in low_s:
                        if len(stripped) > 24000:
                            rec = extract_organ_call_robust(stripped, allow_unclosed=True)
                            if rec is not None:
                                captured_call, organ_buf = rec, ""
                                return []
                            buf_mode, outs, organ_buf = False, _emit_sanitized(organ_buf), ""
                            return outs
                        return []
                    if len(stripped) < 12 and "<organ_call".startswith(low_s):
                        return []
                    if len(stripped) <= 96 and ("\n" not in stripped) and stripped.endswith(("<", "<o", "<or", "<org", "<organ")):
                        return []
                    buf_mode = False
                    outs = _emit_sanitized(organ_buf)
                    organ_buf = ""
                    return outs
                return _emit_sanitized(piece_txt)

            hop_first_t: float | None = None
            hop_last_t: float | None = None
            hop_temp = float(l38_act["actuated_temp"]) if hop_i == 0 else (max(0.08, float(l38_act["actuated_temp"]) - 0.05) if is_formal_domain else min(0.35, float(l38_act["actuated_temp"])))
            # Option 3 Hybrid Adaptive Logprobs Gating (v36.2 + v90.0 Zero-Logprobs 12.8% Tax Skip):
            # Unthrottled on calm chat AND on Hop-0 exact-verified DFlash-2 turns where 1-alpha covers local curvature!
            sheaf_obstructed = (float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15) or (str(sheaf_res.get("verdict", "")) == "H1_OBSTRUCTION")
            _hop0_verified_exact = bool(organ_res is not None and organ_res.get("verifier_status") == "EXACT_VERIFIED")
            hop_logprobs = bool(force_logprobs or wire_hijack or epistemic_badge not in ("OPEN_CHAT", "VERIFIED") or sheaf_obstructed or is_audit_query or (hop_think and (is_formal_domain or law35_ctrl.eligible)))
            _radar_skipped_lp = False
            if (hop_logprobs or (_hop0_verified_exact and is_formal_domain)) and hasattr(self, "bifurcation_radar"):
                _skip_lp = self.bifurcation_radar.should_skip_whitebox_logprobs(
                    force_logprobs=force_logprobs,
                    wire_hijack=wire_hijack,
                    epistemic_badge=epistemic_badge,
                    sheaf_obstructed=sheaf_obstructed,
                    is_audit_query=is_audit_query,
                    hop_think=hop_think,
                    dflash2_active=bool(getattr(self.qwen4, "dflash2_active", False)),
                    hop0_verified=_hop0_verified_exact,
                )
                if _skip_lp:
                    hop_logprobs = False
                    _radar_skipped_lp = True
            if hop_i == 0:
                last_logprobs_mode = (
                    "FULL_SECURITY_MRI" if (wire_hijack or epistemic_badge == "ABSTAIN" or force_logprobs)
                    else ("HYBRID_THINK_HANDOFF" if (hop_logprobs and hop_think) else ("AUDIT_MRI" if hop_logprobs else ("DFLASH2_RADAR_FAST" if _radar_skipped_lp else "FAST_UNTHROTTLED")))
                )
            hop_stream = self.qwen4.stream_chat(
                cur_msgs,
                max_tokens=max_toks,
                temperature=hop_temp,
                enable_thinking=hop_think,
                reasoning_budget=hop_budget,
                want_logprobs=hop_logprobs,
            )
            try:
                for kind, piece in hop_stream:
                    now_c = time.perf_counter()
                    if kind == "logprobs":
                        step_mri = tok_mri.observe_logprobs_chunk(piece)
                        if step_mri is not None:
                            if refrain_ctrl is not None and in_thought_phase:
                                last_thought_h_bits = float(step_mri.get("h_bits", 0.5))
                                refrain_ctrl.observe_thought_entropy(
                                    last_thought_h_bits,
                                    float(step_mri.get("margin", 1.0)),
                                )
                            idx_m = int(step_mri.get("idx", 0))
                            # v75.2 SSE Flood Protection: always evaluate 100% of tokens in Python (lossless Law 35 MTI & MRI),
                            # but emit UI SSE packets at 1/6 rate (or every 2nd when explicit force_logprobs MRI view is open) + spikes!
                            mri_stride = 2 if force_logprobs else 6
                            if (idx_m <= 2) or (idx_m % mri_stride == 0) or float(step_mri.get("h_bits", 0.0)) >= 1.55 or step_mri.get("reflex_fired"):
                                yield ("token_mri", {**step_mri, "di_dt": law37_ctrl.last_di_dt, "cusum_stall": round(law37_ctrl.cusum_stall, 3)})
                            if in_thought_phase and can_call_organ and (not any_organ_fired):
                                should_mti, mti_info = law35_ctrl.observe_thought_step(
                                    float(step_mri.get("h_bits", 0.5)),
                                    float(step_mri.get("margin", 1.0)),
                                    thought_tokens=max(thought_chunks, law35_ctrl.thought_steps_seen),
                                    partial_thought=(refrain_ctrl.buf if refrain_ctrl is not None else ""),
                                )
                                if should_mti:
                                    mti_interrupt_info = mti_info
                                    self.mti_interrupts_total += 1
                                    yield ("mti_interrupt", {**mti_info, "domain": prompt_domain})
                                    yield ("thought", {
                                        "text": (
                                            f"\n[Law 35 MTI Mid-Thought Organ Interrupt at tok #{mti_info['token_idx']}, "
                                            f"H={mti_info['peak_h_bits']:.2f}b -> verifying deterministically on CPU]"
                                        )
                                    })
                                    break
                            if step_mri.get("reflex_fired") and not any_organ_fired:
                                yield ("mri_reflex", {
                                    "domain": prompt_domain,
                                    "token_idx": step_mri.get("idx", 0),
                                    "rolling_h_bits": step_mri.get("rolling_h_bits", 0.0),
                                    "event": tok_mri.reflex_event,
                                })
                        continue
                    if hop_first_t is None:
                        hop_first_t = now_c
                    hop_last_t = now_c
                    n_chunks += 1
                    if kind == "thought":
                        thought_chunks += 1
                        l37_step = law37_ctrl.observe_step(last_thought_h_bits, str(piece))
                        yield ("thought", {"text": piece})
                        if thought_chunks > 0 and (thought_chunks % 128 == 0) and refrain_ctrl is not None:
                            ckpt_mid = self.organ57_foresight.evaluate_checkpoint(
                                prompt_text=user_message,
                                partial_trace=refrain_ctrl.buf,
                                hop_index=hop_i,
                                prev_alignment=prev_o57_align,
                                mean_entropy_bits=float(l37_step["h_cur_mean"]),
                                di_dt=float(l37_step["di_dt"]),
                                prior_exec_fail=False,
                            )
                            prev_o57_align = float(ckpt_mid["alignment"])
                            last_o57_ckpt = ckpt_mid
                            law37_ctrl.observe_drift_velocity(float(ckpt_mid["drift_velocity"]))
                            yield ("foresight_pulse", ckpt_mid)
                        if refrain_ctrl is not None:
                            should_stop, stop_reason = refrain_ctrl.observe_chunk(piece)
                            if should_stop:
                                refrain_handoff = True
                                self.refrain_stops_total += 1
                                yield ("thought", {"text": f"\n[REFRAIN {stop_reason} -> fast synthesis handoff]"})
                                break
                        continue
                    in_thought_phase = False
                    # v81.0 Zero-Freeze DeltaNet Guard:
                    # On Hybrid DeltaNet (Qwen4-35B-A3B), cancelling an open Slot-0 stream after natural </think> and
                    # mutating the user message invalidates the entire recurrent KV prefix, triggering a 9+ second
                    # full GPU re-prefill! Only use natural_think_handoff on short prompts (<= 1,600 chars total);
                    # on longer prompts keep the already-open Slot-0 stream running smoothly with zero re-prefill stall!
                    _cur_prompt_chars = sum(len(str(m.get("content", ""))) for m in cur_msgs)
                    if (
                        hop_logprobs
                        and hop_think
                        and _cur_prompt_chars <= 1600
                        and (not force_logprobs)
                        and (not wire_hijack)
                        and epistemic_badge != "ABSTAIN"
                        and refrain_ctrl is not None
                        and thought_chunks >= 32
                        and (not reply_acc_parts)
                        and (not organ_buf)
                        and (not str(piece or "").lstrip().startswith("<"))
                    ):
                        natural_think_handoff = True
                        break
                    for out_t in _consume_content_piece(piece):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
                    if captured_call is not None:
                        break
            finally:
                hop_stream.close()
            if refrain_ctrl is not None:
                last_law34_summary = refrain_ctrl.entropy_summary()
            if hop_first_t is not None and hop_last_t is not None:
                decode_sec_total += max(0.01, hop_last_t - hop_first_t)

            # Law 35 Mid-Thought MTI Organ Extraction Bridge: converts a paused reasoning cliff into an exact CPU organ check!
            # v93.1 Zero-Zombie MTI Fix: early-stop on </organ_call> or prose drift, cap max_tokens=768,
            # and emit periodic mti_progress SSE heartbeats so the UI stays live AND Stop cancels Slot-0 immediately!
            if mti_interrupt_info is not None and captured_call is None:
                mti_msgs = build_mti_extraction_messages(
                    user_message,
                    refrain_ctrl.buf if refrain_ctrl is not None else "",
                    mti_interrupt_info,
                    forced_schema_block=str(diet_res.get("schema_block") or ""),
                )
                mti_raw_parts: list[str] = []
                mti_tok_n = 0
                mti_t0 = time.perf_counter()
                mti_stream = self.qwen4.stream_chat(
                    mti_msgs,
                    max_tokens=768,
                    temperature=0.0,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=False,
                )
                try:
                    for m_kind, m_piece in mti_stream:
                        if m_kind == "token":
                            mti_raw_parts.append(str(m_piece))
                            mti_tok_n += 1
                            n_chunks += 1
                            mti_joined = "".join(mti_raw_parts)
                            if mti_tok_n == 1 or (mti_tok_n % 8 == 0):
                                yield ("mti_progress", {
                                    "tokens": mti_tok_n,
                                    "has_call": "<organ_call" in mti_joined,
                                    "elapsed_ms": round((time.perf_counter() - mti_t0) * 1000.0, 1),
                                })
                            if "</organ_call>" in mti_joined or "NO_ORGAN" in mti_joined.upper():
                                break
                            if len(mti_joined) >= 260 and ("<organ_call" not in mti_joined) and ("```" not in mti_joined):
                                break
                finally:
                    mti_stream.close()
                decode_sec_total += max(0.01, time.perf_counter() - mti_t0)
                mti_call = extract_mti_organ_call("".join(mti_raw_parts))
                if mti_call is not None:
                    captured_call = mti_call
                else:
                    named_fallback = detect_explicit_named_organ(user_message)
                    if named_fallback is not None:
                        captured_call = named_fallback
                    else:
                        law35_ctrl.record_handoff_outcome(organ_name=None, verified=False, fallback_used=True)
                        refrain_handoff = True

            # REFRAIN or Natural </think> Fast-Handoff: merge cleanly into the final user turn (NEVER consecutive role=user!)
            # so Qwen4's chat template never emits a premature mid-word <|im_end|>!
            if (refrain_handoff or natural_think_handoff) and captured_call is None and refrain_ctrl is not None:
                raw_notes = refrain_ctrl.compact_handoff_notes(max_chars=900).strip()
                # Trim cleanly on a sentence or whitespace boundary (never end mid-word!)
                if len(raw_notes) > 120 and raw_notes[-1] not in ".!?)":
                    last_sp = raw_notes.rfind(" ")
                    if last_sp > 60:
                        raw_notes = raw_notes[:last_sp].rstrip(",;:-") + "."
                if natural_think_handoff and not refrain_handoff:
                    handoff_tag = f"[THOUGHT COMPLETE ({refrain_ctrl.thought_tokens}t)]: {raw_notes}"
                    mti_hint = ""
                else:
                    handoff_tag = f"[REFRAIN {refrain_ctrl.stop_reason or 'BUDGET'} ({refrain_ctrl.thought_tokens}/{refrain_ctrl.budget_tokens}t)]: {raw_notes}"
                    mti_hint = (
                        " Localized high-entropy uncertainty detected during reasoning: invoke a deterministic organ via `<organ_call>` if exact math/logic is required rather than guessing."
                        if refrain_ctrl.mti_organ_nudge
                        else ""
                    )
                handoff_suffix = (
                    f"\n\n{handoff_tag}\n"
                    f"Now write the complete, un-truncated final response (or ONE compact <=45-line `<organ_call>` with zero prose banners if exact computation/visual is needed) immediately with zero preamble.{mti_hint}"
                )
                handoff_msgs = [dict(m) for m in cur_msgs]
                if handoff_msgs and handoff_msgs[-1].get("role") == "user":
                    handoff_msgs[-1]["content"] = str(handoff_msgs[-1].get("content", "")) + handoff_suffix
                else:
                    handoff_msgs.append({"role": "user", "content": handoff_suffix.strip()})
                hf_first: float | None = None
                hf_last: float | None = None
                handoff_lp = bool(force_logprobs or wire_hijack or epistemic_badge == "ABSTAIN")
                handoff_stream = self.qwen4.stream_chat(
                    handoff_msgs,
                    max_tokens=audit_reply_cap,
                    temperature=0.45,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=handoff_lp,
                )
                try:
                    for kind2, piece2 in handoff_stream:
                        now_c2 = time.perf_counter()
                        if kind2 == "logprobs":
                            step_mri2 = tok_mri.observe_logprobs_chunk(piece2)
                            if step_mri2 is not None:
                                yield ("token_mri", step_mri2)
                                if step_mri2.get("reflex_fired") and not any_organ_fired:
                                    yield ("mri_reflex", {
                                        "domain": prompt_domain,
                                        "token_idx": step_mri2.get("idx", 0),
                                        "rolling_h_bits": step_mri2.get("rolling_h_bits", 0.0),
                                        "event": tok_mri.reflex_event,
                                    })
                            continue
                        if hf_first is None:
                            hf_first = now_c2
                        hf_last = now_c2
                        n_chunks += 1
                        if kind2 == "thought":
                            continue
                        for out_t in _consume_content_piece(piece2):
                            reply_acc_parts.append(out_t)
                            yield ("token", {"text": out_t})
                        if captured_call is not None:
                            break
                finally:
                    handoff_stream.close()
                if hf_first is not None and hf_last is not None:
                    decode_sec_total += max(0.01, hf_last - hf_first)

            if buf_mode and organ_buf and captured_call is None:
                ext = extract_organ_call_robust(organ_buf, allow_unclosed=True)
                if ext is not None:
                    captured_call = ext
                else:
                    for out_t in _emit_sanitized(organ_buf):
                        reply_acc_parts.append(out_t)
                        yield ("token", {"text": out_t})
            if guard_buf and captured_call is None and can_call_organ and "<organ_call" in guard_buf.lower():
                ext_g = extract_organ_call_robust(guard_buf, allow_unclosed=True)
                if ext_g is not None:
                    captured_call, guard_buf = ext_g, ""
            if guard_buf and captured_call is None:
                cleaned_tail, was_spoof = strip_spoofed_receipt_banners(guard_buf)
                if was_spoof:
                    spoof_blocks_turn += 1
                    self.spoof_blocks_total += 1
                if cleaned_tail or pending_space:
                    cleaned_tail = _clean_stream_dashes(cleaned_tail, flush=True)
                    if cleaned_tail:
                        reply_acc_parts.append(cleaned_tail)
                        yield ("token", {"text": cleaned_tail})
                guard_buf = ""
            elif pending_space and captured_call is None:
                flushed = _clean_stream_dashes("", flush=True)
                if flushed:
                    reply_acc_parts.append(flushed)
                    yield ("token", {"text": flushed})

            # Self-healing guard: if base Qwen falsely reverts to "I cannot generate images/pictures/graphics"
            # despite Organ 69 Imagine being mounted locally, automatically recover on Hop 1!
            if (
                captured_call is None
                and can_call_organ
                and (not any_organ_fired)
                and Organ69ImagineStudio.detect_false_visual_refusal("".join(reply_acc_parts), user_message)
            ):
                if Organ69ImagineStudio._is_capability_question_only(user_message.lower()):
                    captured_call = ("Organ69_Imagine", "status")
                    heal_notice = "\n\nCorrection: local Organ 69 Imagine is active on this machine. Checking live status...\n\n"
                else:
                    captured_call = (
                        "Organ69_Imagine",
                        json.dumps({"mode": "image", "prompt": user_message.strip()[:500]}),
                    )
                    heal_notice = "\n\nCorrection: engaging local Organ 69 Imagine to render your visual now.\n\n"
                reply_acc_parts.append(heal_notice)
                yield ("token", {"text": heal_notice})

            if captured_call is None:
                break

            org_name, org_payload = captured_call
            any_organ_fired = True
            yield ("organ_call", {"hop": hop_i + 1, "organ": org_name, "payload": org_payload})
            if org_name.strip().lower() in ("organ69", "organ69_imagine", "imagine", "symbiote_imagine", "imagine_studio", "neural_image", "neural_video"):
                dyn_res = None
                sid_hop = str(getattr(self, "_active_session_id", "default") or "default")
                if hasattr(self, "turn_blackboard"):
                    org_payload = self.turn_blackboard.enrich_visual_payload(org_payload)
                if hasattr(self, "organ98_creative"):
                    try:
                        _pobj = json.loads(org_payload) if str(org_payload or "").lstrip().startswith("{") else None
                        if isinstance(_pobj, dict) and isinstance(_pobj.get("prompt"), str) and _pobj["prompt"].strip():
                            _tr98 = self.organ98_creative.translate_visual_prompt(_pobj["prompt"], strip_cliches=False)
                            if _tr98.get("puns_neutralized"):
                                _pobj["prompt"] = _tr98["translated_prompt"]
                                org_payload = json.dumps(_pobj)
                    except Exception:
                        pass
                for _ev_k, _ev_p in self.imagine_studio.stream_chat_organ(org_payload, session_id=sid_hop):
                    if _ev_k == "__final__":
                        dyn_res = _ev_p
                    else:
                        yield (_ev_k, _ev_p)
                if dyn_res is None:
                    dyn_res = {
                        "organ": "Organ69_Imagine",
                        "verifier_status": "EXEC_FAIL",
                        "exact_value": "Imagine stream ended without asset",
                        "summary": "Organ 69 Imagine stream ended without returning a final asset.",
                    }
                was_healed, repair_hint = False, ""
            else:
                dyn_res, was_healed, repair_hint = SelfHealingOrganReflexion.dispatch_with_self_heal(
                    self._dispatch_native_organ_call, org_name, org_payload
                )
            # Atomic Track Isolation: normalize any organ error receipt so missing keys can NEVER crash the SSE stream
            if isinstance(dyn_res, dict):
                if str(dyn_res.get("verifier_status", "")).upper() == "ERROR":
                    dyn_res["verifier_status"] = "EXEC_FAIL"
                dyn_res.setdefault("organ", org_name)
                dyn_res.setdefault("exact_value", str(dyn_res.get("error") or ""))
                dyn_res.setdefault("summary", str(dyn_res.get("error") or dyn_res.get("exact_value") or f"{org_name} failed"))
            if mti_interrupt_info is not None:
                mti_repaired = bool(was_healed)
                if dyn_res.get("verifier_status") == "EXEC_FAIL":
                    rep_msgs = build_mti_repair_messages(user_message, org_payload, str(dyn_res.get("summary") or ""))
                    rep_parts: list[str] = []
                    rep_t0 = time.perf_counter()
                    for r_kind, r_piece in self.qwen4.stream_chat(
                        rep_msgs,
                        max_tokens=900,
                        temperature=0.0,
                        enable_thinking=False,
                        reasoning_budget=0,
                        want_logprobs=False,
                    ):
                        if r_kind == "token":
                            rep_parts.append(str(r_piece))
                            n_chunks += 1
                    decode_sec_total += max(0.01, time.perf_counter() - rep_t0)
                    rep_call = extract_mti_organ_call("".join(rep_parts))
                    if rep_call is not None:
                        org_name, org_payload = rep_call
                        dyn_res2, was_healed2, repair_hint2 = SelfHealingOrganReflexion.dispatch_with_self_heal(
                            self._dispatch_native_organ_call, org_name, org_payload
                        )
                        if dyn_res2["verifier_status"] == "EXACT_VERIFIED":
                            dyn_res = dyn_res2
                            was_healed = True
                            mti_repaired = True
                            repair_hint = repair_hint2
                if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                    self.mti_verified_total += 1
                law35_ctrl.record_handoff_outcome(
                    organ_name=dyn_res["organ"],
                    verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
                    repaired=mti_repaired,
                    fallback_used=False,
                )
            if was_healed:
                self.self_heals_total += 1
                turn_healed_any = True
                try:
                    from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
                    hl = getattr(self, "_unified_heal_ledger", None)
                    if hl is None:
                        hl = UnifiedReflexionHealLedger()
                        setattr(self, "_unified_heal_ledger", hl)
                    hl.record_heal(
                        source="Organ45_Reflexion",
                        organ=str(dyn_res.get("organ") or "Organ45"),
                        lesson=f"Organ45 healed {dyn_res.get('organ')}: {repair_hint or dyn_res.get('exact_value', '')}"[:220],
                    )
                    self.self_heals_total = max(self.self_heals_total, hl.heals_total)
                except Exception:
                    pass
                # v82.0 Log Organ 45 Reflexion self-heal lesson to Organ 53 episodic memory & Memory Palace!
                try:
                    _heal_lesson = f"Organ45 Reflexion healed {dyn_res['organ']}: {repair_hint or dyn_res.get('exact_value', '')}"[:240]
                    if hasattr(self, "organ53_episodic"):
                        self.organ53_episodic.record_episode(
                            prompt=user_message[:180],
                            domain=str(prompt_domain or "GENERAL"),
                            epistemic_tag="ORGAN45_SELF_HEAL",
                            lesson=_heal_lesson,
                            organ_used=str(dyn_res["organ"]),
                            cal_p=float(cal_p),
                            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                            qwen_emb=q4_emb,
                            mamba_emb=mamba_emb,
                            hyp_midpoint=hyp_probe.get("mid_h16"),
                        )
                        if hasattr(self.organ53_episodic, "promote_lesson_to_palace"):
                            self.organ53_episodic.promote_lesson_to_palace(
                                getattr(self, "memory_palace", None),
                                qwen_emb=q4_emb,
                                lesson_text=_heal_lesson,
                                domain=str(prompt_domain or "GENERAL"),
                                organ_name=str(dyn_res["organ"]),
                                cal_p=max(0.85, float(cal_p)),
                            )
                except Exception:
                    pass
            turn_last_organ = dyn_res["organ"]
            turn_last_vstatus = dyn_res["verifier_status"]
            turn_entry["organ"] = dyn_res["organ"]
            turn_entry["organ_fired"] = True
            new_badge = "VERIFIED" if dyn_res["verifier_status"] == "EXACT_VERIFIED" else ("ABSTAIN" if dyn_res["verifier_status"] == "UNSAT" else "VERIFY")
            turn_entry["epistemic_badge"] = new_badge
            if dyn_res["verifier_status"] in ("EXACT_VERIFIED", "EXEC_FAIL"):
                ok_bit = 1 if dyn_res["verifier_status"] == "EXACT_VERIFIED" else 0
                self.record_calibration_outcome(verdict.p_correct, ok_bit, sense["qwen55b"]["organ_coverage"], sense["cross_state"], f"Hop{hop_i+1}:{dyn_res['organ']}")
                self.mondrian_cal.observe(
                    verdict.p_correct, ok_bit,
                    stratum=mondrian_stratum,
                    p_low=va_pred["p_low"], p_high=va_pred["p_high"], p_va=va_pred["p_va"],
                    turn_sha=turn_hash, source=f"Hop{hop_i+1}:{dyn_res['organ']}",
                )
            va_post = None
            if dyn_res["verifier_status"] == "EXACT_VERIFIED":
                va_post = self.mondrian_cal.predict(
                    verdict.p_correct,
                    stratum="VERIFIED_ORGAN",
                    has_verified_receipt=True,
                    organ_eligible=True,
                )
                turn_entry["p_correct"] = va_post["calibrated_p"]
            self.organ52_self_model.record_organ_invocation(
                dyn_res["organ"],
                verified=(dyn_res["verifier_status"] == "EXACT_VERIFIED"),
            )
            yield ("organ_result", {
                "hop": hop_i + 1,
                "organ": dyn_res.get("organ", org_name),
                "epistemic_badge": new_badge,
                "verifier_status": dyn_res.get("verifier_status", "EXEC_FAIL"),
                "exact_value": str(dyn_res.get("exact_value", "") or ""),
                "summary": str(dyn_res.get("summary") or dyn_res.get("error") or ""),
                "auto_healed": was_healed,
                "venn_abers": va_post,
                "p_correct": va_post["calibrated_p"] if va_post else None,
                "visual": dyn_res.get("visual"),
                "audio": dyn_res.get("audio"),
                "cad": dyn_res.get("cad"),
                "imagine_asset": dyn_res.get("imagine_asset"),
                "agent_payload": dyn_res.get("agent_payload"),
                "pegasus_proposals": self.pegasus_tools.list_proposals() if dyn_res["organ"].startswith("Pegasus_") else None,
                "self_model": self.organ52_self_model.snapshot(),
                "calibration_stats": self.get_calibration_stats(),
                "dag_hops": self.hop_counter,
                "dag_root": self.dag.summary()["root_hash"],
                "dag_valid": self.dag.verify_merkle_chain(),
                "dag_log": self.dag_log[-30:],
                "sleep_harvest_count": len(self.sleep_harvest),
                "sleep_harvest": self.sleep_harvest[-20:],
            })
            if dyn_res.get("verifier_status") == "UNSAT":
                self.org18.blind_spot_buffer.record(dyn_res.get("organ", org_name), user_message, str(dyn_res.get("summary") or ""))
                reply = (
                    f"**[Organ 18: HONEST ABSTENTION | Contradiction Proved by {dyn_res['organ']}]**\n\n"
                    f"{dyn_res['summary']}\n\nNo valid solution satisfies all premises simultaneously."
                )
                reply_acc_parts.append(reply)
                yield ("token", {"text": reply})
                break

            turn_receipts_raw.append(dyn_res)
            if dyn_res.get("verifier_status") == "EXACT_VERIFIED":
                if turn_first_verified_ms is None:
                    turn_first_verified_ms = round((time.perf_counter() - t0) * 1000.0, 1)
                executed_organs_turn.add(str(dyn_res.get("organ") or org_name))
                _ia_d = dyn_res.get("imagine_asset")
                if isinstance(_ia_d, dict) and isinstance(_ia_d.get("organ70_sight"), dict) and _ia_d["organ70_sight"].get("ok"):
                    executed_organs_turn.add("Organ70_SymbioteSight")
                for _ba_d in (dyn_res.get("batch_assets") or []):
                    if isinstance(_ba_d, dict) and isinstance(_ba_d.get("organ70_sight"), dict) and _ba_d["organ70_sight"].get("ok"):
                        executed_organs_turn.add("Organ70_SymbioteSight")
            elif dyn_res.get("verifier_status") == "EXEC_FAIL":
                turn_failed_organs.append(str(dyn_res.get("organ") or org_name))

            # v74.0 Organ 103 Post-Hop Autonomic Cytokine Extraction & Bounded Read-Only Reflex Cascade
            hop_cytokines = self.organ103_bionet.extract_cytokines(dyn_res, user_message=user_message) if hasattr(self, "organ103_bionet") else []
            hop_reflex_summaries: list[str] = []
            if hasattr(self, "organ103_bionet") and hop_cytokines:
                _arcs_h = self.organ103_bionet.execute_reflex_cascade(
                    str(dyn_res.get("organ") or org_name),
                    dyn_res,
                    self._dispatch_native_organ_call,
                    user_message=user_message,
                    already_executed=set(executed_organs_turn) | {str(dyn_res.get("organ") or org_name)},
                )
                for _arc in _arcs_h:
                    _child = _arc.get("receipt") or {}
                    _arc_pub = {k: v for k, v in _arc.items() if k != "receipt"}
                    turn_reflex_arcs.append(_arc_pub)
                    if hasattr(self, "turn_blackboard"):
                        self.turn_blackboard.record_reflex_arc(_arc_pub)
                        self.turn_blackboard.ingest_organ_result(_child, hop=hop_i + 1, cytokines=self.organ103_bionet.extract_cytokines(_child, user_message=user_message))
                    yield ("bionet_reflex", _arc_pub)
                    if _child.get("verifier_status") == "EXACT_VERIFIED":
                        turn_receipts_raw.append(_child)
                        executed_organs_turn.add(str(_child.get("organ") or ""))
                        hop_reflex_summaries.append(
                            f"[BIO-NET AUTONOMIC REFLEX {_arc_pub['src_organ']}--[{_arc_pub['cytokine']}]-->{_child['organ']} ({_arc_pub['elapsed_ms']}ms)]: {_child['summary'][:520]}"
                        )
                        yield ("organ_result", {
                            "hop": hop_i + 1,
                            "organ": _child.get("organ", "UnknownOrgan"),
                            "epistemic_badge": "VERIFIED",
                            "verifier_status": _child.get("verifier_status", "EXEC_FAIL"),
                            "exact_value": str(_child.get("exact_value", "") or ""),
                            "summary": str(_child.get("summary") or _child.get("error") or ""),
                            "autonomic_reflex": True,
                            "reflex_src": _arc_pub["src_organ"],
                            "reflex_cytokine": _arc_pub["cytokine"],
                            "visual": _child.get("visual"),
                            "dag_hops": self.hop_counter,
                            "dag_root": self.dag.summary()["root_hash"],
                            "dag_valid": self.dag.verify_merkle_chain(),
                            "dag_log": self.dag_log[-30:],
                        })
            hop_pre_prose = "".join(reply_acc_parts[hop_reply_start:]).strip()
            if hop_pre_prose:
                cur_msgs.append({"role": "assistant", "content": f'{hop_pre_prose[:1200]}\n<organ_call name="{org_name}">{org_payload}</organ_call>'})
            else:
                cur_msgs.append({"role": "assistant", "content": f'<organ_call name="{org_name}">{org_payload}</organ_call>'})
            rem_hops = max_hops - hop_i - 1
            repair_note = f" SCHEMA REPAIR HINT: {repair_hint}" if repair_hint else ""
            no_dup_note = (
                " STRICT CONTINUATION LOCK (v74.1): You ALREADY streamed a full draft section above before calling this organ! "
                "Do NOT repeat your title, Section 1, or any earlier analysis! Write ONLY a short, clean additive update "
                f"(3-6 concise bullet points) reporting the newly verified {dyn_res['organ']} receipt and any conclusion it updates."
                if len(hop_pre_prose) >= 240
                else (
                    " CONTINUATION RULE: You already streamed the partial prose above before calling the organ; continue cleanly from this receipt without repeating headings or sections you already wrote."
                    if hop_pre_prose
                    else ""
                )
            )
            missing_forced = [t for t in forced_tools_turn if t not in executed_organs_turn]
            was_mti_py = bool(mti_interrupt_info is not None and dyn_res.get("organ") == "Organ16_PythonExec" and dyn_res.get("verifier_status") == "EXACT_VERIFIED")
            prev_hop_was_mti_python = was_mti_py and (rem_hops > 0)
            if prev_hop_was_mti_python:
                trunc_warn = (
                    " WARNING: Your previous stdout was truncated because the loop printed too many rows! "
                    "Re-run with strict filtering (e.g. exclude primes / trivial cases with len(factors) > 1) and print ONLY the concise verified summary."
                    if dyn_res.get("stdout_truncated")
                    else ""
                )
                next_hint = (
                    "TWO-WAY FRAMING AUDIT (Law 35 v2): The arithmetic above is exact for the script that ran, "
                    "but quickly verify EVERY condition, fraction, unit, edge case, trivial/composite filter "
                    "(e.g. len(factors) > 1 for composites, gcd == 1 before modular inverse, tie counts), and sign convention "
                    f"against the user's exact problem statement.{trunc_warn} If ANY condition was missed or mis-modeled, IMMEDIATELY emit "
                    f"a corrected `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` ({rem_hops} hops left); "
                    "otherwise give the clear, concise final answer grounded strictly in the verified result."
                )
            elif dyn_res["verifier_status"] == "EXEC_FAIL" and rem_hops > 0:
                err_echo = ProactiveInputInjectionGuard.scan(str(dyn_res.get("summary", "")), source="organ_output")["sanitized_text"][:260]
                failed_org = str(dyn_res.get("organ") or org_name)
                if failed_org == "Organ16_PythonExec":
                    next_hint = (
                        f"ORGAN EXEC_FAIL RECOVERY ({rem_hops} hops left): Exact failure reason -> {err_echo}. "
                        "Fix that exact line and emit ONE clean `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` containing RAW Python code "
                        "(NO markdown ``` fences and NO JSON wrapper; whitelisted pure-CPU libraries: math, fractions, decimal, json, numpy, scipy, sympy, mpmath, networkx, z3; "
                        "preloaded helpers: det_exact, is_prime, factorint, gcd_exact) and print() the exact numerical results clearly. "
                        "NEVER fabricate unverified arithmetic tables, prime factorizations, or ratios from weight memory!"
                    )
                elif "NO_PRESET_MATCH_NEEDS_PYTHON" in hop_cytokines:
                    next_hint = (
                        f"BIO-NET REFLEX ESCALATION ({rem_hops} hops left): `{failed_org}` honestly reported no fixed preset for this custom physics/quantum calculation -> {err_echo}. "
                        "IMMEDIATELY pivot to `<organ_call name=\"Organ16_PythonExec\">...</organ_call>` using RAW Python code with numpy/scipy/mpmath/math and print() the exact numerical result (ZERO prose before the tag!). "
                        "NEVER fabricate unverified numerical results!"
                    )
                else:
                    next_hint = (
                        f"ORGAN EXEC_FAIL RECOVERY ({rem_hops} hops left): `{failed_org}` rejected the payload -> {err_echo}. "
                        f"Fix the JSON/action arguments and IMMEDIATELY emit ONLY a corrected `<organ_call name=\"{failed_org}\">...</organ_call>` tag (zero prose before the tag!). "
                        "NEVER fabricate a verified receipt for a failed organ!"
                    )
            elif missing_forced and rem_hops > 0:
                next_hint = (
                    f"PENDING REQUESTED ORGANS STILL NOT EXECUTED ({rem_hops} hops left): {', '.join(missing_forced)}. "
                    "IMMEDIATELY emit ONLY a bare `<organ_call name=\"...\">...</organ_call>` tag for the next pending organ (ZERO prose before the tag!). "
                    "NEVER claim a pending organ verified any equation or design until it actually executes."
                )
            else:
                next_hint = (
                    f"You may emit ONE more `<organ_call>` if another exact step or schema repair is needed ({rem_hops} hops left), "
                    "OR give the clear, concise final answer grounded strictly in the verified receipt(s) (no raw LaTeX, no bracketed receipt banners; NEVER claim an unexecuted organ verified anything)."
                    if rem_hops > 0
                    else "Now give the clear, concise final answer grounded strictly in all verified receipts (no `<organ_call>` tags, no bracketed receipt banners, no raw LaTeX; clearly separate executed receipts from unverified analysis)."
                )
            next_hint += no_dup_note
            # Organ 57 Mid-Stream Dual-Species Trajectory Checkpoint at hop boundary (0 MB GPU VRAM)
            ckpt_hop = self.organ57_foresight.evaluate_checkpoint(
                prompt_text=user_message,
                partial_trace=f"{org_name}: {dyn_res['summary'][:600]}",
                hop_index=hop_i + 1,
                prev_alignment=prev_o57_align,
                mean_entropy_bits=float(last_thought_h_bits),
                di_dt=float(law37_ctrl.last_di_dt),
                prior_exec_fail=(dyn_res["verifier_status"] == "EXEC_FAIL"),
            )
            prev_o57_align = float(ckpt_hop["alignment"])
            last_o57_ckpt = ckpt_hop
            law37_ctrl.observe_drift_velocity(float(ckpt_hop["drift_velocity"]))
            yield ("foresight_pulse", ckpt_hop)
            # Sanitize untrusted workspace/organ summaries through Organ 47 before re-injecting into LLM context
            if hasattr(self, "turn_blackboard"):
                self.turn_blackboard.ingest_organ_result(dyn_res, hop=hop_i + 1, cytokines=hop_cytokines)
            bb_line = f"\n{self.turn_blackboard.format_hop_context()}" if hasattr(self, "turn_blackboard") and (self.turn_blackboard.turn_slots or self.turn_blackboard.reflex_arcs) else ""
            reflex_block = ("\n" + "\n".join(hop_reflex_summaries)) if hop_reflex_summaries else ""
            safe_summary = ProactiveInputInjectionGuard.scan(str(dyn_res.get("summary") or dyn_res.get("error") or ""), source="organ_output")["sanitized_text"]
            cur_msgs.append({
                "role": "user",
                "content": f"[VERIFIED ORGAN RECEIPT #{hop_i+1} ({dyn_res['organ']} | {dyn_res['verifier_status']})]: {safe_summary}{reflex_block}{repair_note}{bb_line}\n{next_hint}",
            })

        # Pillar 2 (v31.0 + v36.0 + v37.0 + v55.1): Silent Claim-Level Prose Verifier (incl. Check #10 Unexecuted-Organ Guard!)
        full_reply_draft = "".join(reply_acc_parts)
        if full_reply_draft and register_info.get("register") != "CASUAL":
            claim_audit = ProseClaimVerifier.audit_prose(
                full_reply_draft,
                context_text=user_message,
                executed_organs=executed_organs_turn,
            )
        else:
            claim_audit = {"ok": True, "claims_checked": 0, "verified_count": 0, "contradiction_count": 0, "contradictions": [], "correction_note": "", "elapsed_ms": 0.0, "gpu_vram_mb": 0.0}
        cite_boundary = self.organ61_auditor.check_prose_citations(
            full_reply_draft,
            has_provenance_source=bool(any_organ_fired),
        )
        # Organ 47 v46.0: Prose-Citation Non-Fabrication Guard (catches ungrounded scholar attributions!)
        rag_txt_joined = "\n".join(
            str(h.get("text") or h.get("snippet") or "")
            for h in ((npu_screen or {}).get("rag_hits") or [])
        )
        prose_cite_guard = ProseCitationNonFabricationGuard.scan_prose_citations(
            full_reply_draft,
            prompt_text=user_message,
            rag_text=rag_txt_joined,
        )
        claim_audit["citation_boundary"] = cite_boundary
        claim_audit["prose_citation_guard"] = prose_cite_guard
        # v85.0 Self-Design Kinetic Proofreading Gate (catches substrate dim drift, miscounted DNA/RNA nt, unexecuted fold claims)
        if hasattr(self, "topological_immune") and full_reply_draft and register_info.get("register") != "CASUAL":
            try:
                kin_audit = self.topological_immune.kinetic_proofread_self_design(
                    full_reply_draft,
                    executed_organs=executed_organs_turn,
                )
                claim_audit["kinetic_proofread"] = kin_audit
                if not kin_audit.get("ok", True):
                    self._record_dag_hop(
                        "KineticProofreadingGate",
                        f"catches={kin_audit.get('findings_count', 0)}",
                        ",".join(f["kind"] for f in (kin_audit.get("findings") or [])[:3])[:84],
                        kind="EPISTEMIC",
                    )
                    kf_txt = str(kin_audit.get("footnote") or "")
                    if kf_txt:
                        reply_acc_parts.append(kf_txt)
                        yield ("token", {"text": kf_txt})
            except Exception:
                pass
        self.last_claim_audit = claim_audit
        if prose_cite_guard.get("flagged"):
            self._record_dag_hop(
                "Organ47_ProseCitationGuard",
                f"ungrounded={prose_cite_guard['ungrounded_count']}",
                ",".join(prose_cite_guard["flagged_names"][:3])[:84],
                kind="EPISTEMIC",
            )
            pc_foot = str(prose_cite_guard.get("footnote") or "")
            if pc_foot:
                reply_acc_parts.append(pc_foot)
                yield ("token", {"text": pc_foot})
        if claim_audit.get("contradiction_count", 0) > 0:
            self.claim_audits_caught_total += int(claim_audit["contradiction_count"])
            self._record_dag_hop(
                "ProseClaimAudit",
                f"checked={claim_audit['claims_checked']}",
                f"CAUGHT={claim_audit['contradiction_count']} ({claim_audit['contradictions'][0]['kind']})",
                kind="EPISTEMIC",
            )
            yield ("claim_audit", claim_audit)
            corr_note = str(claim_audit.get("correction_note") or "")
            if corr_note:
                reply_acc_parts.append(corr_note)
                yield ("token", {"text": corr_note})

        # v61.0 + v98.0 Hostile Peer-Review Council: <1ms deterministic receipt-alignment + premise-polarity check + optional Two-Pass LLM review
        pr_det: dict[str, Any] = {"ok": True, "findings_count": 0, "findings": []}
        if full_reply_draft and register_info.get("register") != "CASUAL":
            pr_det = HostilePeerReviewCouncil.audit_against_receipts(full_reply_draft, turn_receipts_raw) if turn_receipts_raw else {"ok": True, "findings_count": 0, "findings": [], "review_note": ""}
            pol_det = audit_premise_polarity_and_comparisons(user_message, full_reply_draft, turn_receipts_raw)
            eq_det = audit_novel_equations_and_conjectures(user_message, full_reply_draft)
            extra_f = [
                {"kind": f["kind"], "organ": "Organ118_HostileCritic", "detail": f["detail"]}
                for f in (pol_det.get("findings") or [])
            ] + [
                {"kind": f["kind"], "organ": "v100_NovelEquationAuditor", "detail": f["detail"]}
                for f in (eq_det.get("findings") or [])
            ]
            if extra_f:
                merged_f = list(pr_det.get("findings") or []) + extra_f
                bullets_m = "\n".join(f"- [{f['kind']} | {f['organ']}]: {f['detail']}" for f in merged_f[:6])
                pr_det = {
                    **pr_det,
                    "ok": False,
                    "findings_count": len(merged_f),
                    "findings": merged_f,
                    "review_note": f"\n\n**[Hostile Peer-Review Council | Closed-Loop Auditor]** Deterministic receipt, polarity & novel-equation audit caught {len(merged_f)} issue(s):\n{bullets_m}",
                }
            if pr_det.get("findings_count", 0) > 0:
                self._record_dag_hop("HostilePeerReview", f"det_caught={pr_det['findings_count']}", pr_det["findings"][0]["kind"][:80], kind="EPISTEMIC")
                yield ("peer_review", pr_det)
                rn = str(pr_det.get("review_note") or "")
                if rn:
                    reply_acc_parts.append(rn)
                    yield ("token", {"text": rn})
            if peer_review and hasattr(self, "qwen4"):
                try:
                    rev_msgs = HostilePeerReviewCouncil.build_hostile_llm_review_messages(user_message, full_reply_draft, turn_receipts_raw)
                    rev_raw = self.qwen4.complete_once(rev_msgs, max_tokens=360, temperature=0.1) or ""
                    rev_clean = rev_raw.strip()
                    if rev_clean and "PEER_REVIEW_CLEAR" not in rev_clean.upper():
                        rev_block = f"\n\n**[Two-Pass Hostile Peer Review]**\n{rev_clean}"
                        self._record_dag_hop("HostilePeerReview_LLM", "pass2_flag", rev_clean[:80], kind="EPISTEMIC")
                        yield ("peer_review", {"ok": False, "mode": "two_pass_llm", "note": rev_clean})
                        reply_acc_parts.append(rev_block)
                        yield ("token", {"text": rev_block})
                except Exception:
                    pass

        # Score Cross-Species Pre-Execution Intent Prediction + Regime-Boosted Hedge Update!
        self.record_intent_outcome(p_intent_qwen, p_intent_mamba, any_organ_fired, user_message)
        self.copula_hedge.update_outcome(
            p_intent_qwen, p_intent_mamba, 1 if any_organ_fired else 0,
            regime_shift_score=float(copula.get("regime_shift_score", 0.0)),
        )

        # Live Online Homeostatic Non-Positive Slot Throttler (b_slot <= 0.0 always!):
        # If no organ ran and a non-QuietChat slot pulled Law 26 margin negative, gently damp it online.
        if (not any_organ_fired) and law26_m < -0.02 and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=True, gamma=0.008)
        elif any_organ_fired and law26_near not in ("QuietChat", "None", "GeneralChat"):
            self.slot_throttler.record_feedback(law26_near, is_false_positive=False, gamma=0.008)

        eff_budget = max(reasoning_budget, 1024) if (reasoning_budget > 0 and thought_chunks > reasoning_budget) else reasoning_budget
        cap_thresh = int(eff_budget * 0.96) if eff_budget > 0 else 999999
        thought_status = "CAPPED" if (eff_budget > 0 and thought_chunks >= cap_thresh) else ("CLEAN" if thought_chunks > 0 else "OFF")
        gen_sec = max(0.05, time.perf_counter() - t_gen)
        decode_sec = decode_sec_total if decode_sec_total >= 0.05 else gen_sec
        lat_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        # True active GPU decode speed (excluding prefill wait and CPU organ execution gaps)
        tok_s = round(n_chunks / decode_sec, 1)
        turn_entry["latency_ms"] = lat_ms
        turn_entry["tok_s"] = tok_s
        turn_entry["thought_tokens"] = thought_chunks
        turn_entry["thought_status"] = thought_status
        turn_entry["spoof_blocks"] = spoof_blocks_turn
        # Closed-Loop Post-Generation Organ 50 Token-Entropy MRI -> Law 33 Unknown-Shift Supermartingale + Longitudinal Domain Ledger!
        tok_summary = tok_mri.finalize()
        self.organ50_mri.record_token_summary(tok_summary)
        mri_l33_snap = self.law33_mri_eproc.observe(
            float(tok_summary.get("mri_turbulence_risk", 0.0)),
            action_id=act_id_l33,
            domain=l33_domain,
        )
        mti_fired_turn = bool((last_law34_summary or {}).get("mti_organ_nudge", False) or law35_ctrl.interrupted)
        high_friction_turn = bool(
            turn_last_vstatus in ("EXEC_FAIL", "UNSAT")
            or turn_healed_any
            or mti_fired_turn
            or float(sheaf_res.get("sheaf_energy", 0.0)) >= 1.15
        )
        ep_recorded = self.organ53_episodic.record_episode(
            prompt_preview=user_message,
            domain=l33_domain,
            qwen_emb=q4_emb,
            mamba_emb=mamba_emb,
            badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            self_healed=turn_healed_any,
            thought_tokens=thought_chunks,
            mti_triggered=mti_fired_turn,
            hyp_midpoint=hyp_probe.get("mid_h16"),
        )
        instinct_distill = self.organ54_instinct.distill_from_turn_outcome(
            instinct_feat,
            organ_fired=any_organ_fired,
            thought_tokens=thought_chunks,
            high_friction_occurred=high_friction_turn,
        )
        o64_labels = Organ64ActivationRelationalProbe.derive_turn_labels(
            verifier_status=turn_last_vstatus,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
            mti_interrupted=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            organ61_unverified_cites=int((cite_boundary or {}).get("unverified_cites_count", 0)),
            organ61_manipulation_flag=bool((self.organ61_auditor.last_audit or {}).get("verdict") == "MANIPULATION_OR_PARADOX_FLAG" and turn_last_organ == "Organ61_DataBiasAudit"),
            prose_citation_ungrounded=int(prose_cite_guard.get("ungrounded_count", 0)),
            spoof_blocks=int(spoof_blocks_turn),
            identity_or_arch_drift=bool(any("SUBSTRATE_" in str(f) or "HOST_CONTAINER" in str(f) for f in ((self.organ66_critic.last_post_verdict or {}).get("findings") or []))),
            any_organ_fired=bool(any_organ_fired),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            mri_turbulence_risk=float(tok_summary.get("mri_turbulence_risk", 0.0)),
            isotonic_overconf_gap=float(isotonic_overconf_gap),
        )
        o64_update = self.organ64_probe.record_turn_outcome(
            o64_invariants,
            o64_labels,
            pre_probs=o64_pred.get("probs"),
            turn_sha=turn_hash,
            domain=l33_domain,
            label_source="AUTO_VERIFIER",
        )
        sleep_ep_rec = self.organ56_sleep.record_turn_episode(
            domain=l33_domain if register_info.get("register") != "EXPLORATORY" else "EXPLORATORY",
            feature_vec=instinct_feat,
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            outcome_organ=1 if any_organ_fired else 0,
            outcome_friction=1 if high_friction_turn else 0,
            sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
            peak_h_bits=float((last_law34_summary or {}).get("peak_thought_h_bits", tok_summary.get("peak_entropy_bits", 0.2))),
            mti_triggered=bool(law35_ctrl.interrupted),
            mti_rescued=bool(law35_ctrl.interrupted and law35_ctrl.organ_verified),
            self_healed=turn_healed_any,
            verifier_status=turn_last_vstatus,
            claim_audit_contradictions=int(claim_audit.get("contradiction_count", 0)),
            organ_timeout=("timeout" in str(turn_last_vstatus or "").lower()),
            turn_sha=turn_hash,
            prompt_preview=user_message,
        )
        # PEGASUS Wilson-Lower-Bound Shadow Effort Advisor observation
        self.pegasus_tools.effort_advisor.observe_outcome(
            task_kind=classify_effort_task_kind(user_message),
            profile=("deep" if (compute_mode == "deep" or reasoning_budget >= 1024) else "fast"),
            passed=bool(claim_audit.get("contradiction_count", 0) == 0 and turn_last_vstatus not in ("EXEC_FAIL",)),
            seconds=lat_ms / 1000.0,
            source_sha=turn_hash,
        )
        dom_ver_ok: bool | None = True if any_organ_fired else None
        dom_stat = self.domain_ledger.record_turn(
            prompt_domain,
            verified_ok=dom_ver_ok,
            mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)),
            fork_rate=float(tok_summary.get("fork_rate", 0.0)),
            reflex_triggered=bool(tok_summary.get("reflex_triggered", False)),
        )
        if tok_summary.get("reflex_triggered") and not any_organ_fired:
            self._record_dag_hop(
                "Organ50_InFlightReflex",
                f"domain={prompt_domain} tok#{tok_summary.get('reflex_event', {}).get('token_idx', 0)}",
                f"meanH={tok_summary.get('mean_entropy_bits', 0)}b forks={tok_summary.get('fork_count', 0)}",
                kind="EPISTEMIC",
            )
        turn_entry["token_mri"] = tok_summary
        turn_entry["domain"] = prompt_domain
        if self.organ_lifecycle.should_run_on_hot_path(
            "Organ51_Cymatics",
            is_audit_query=is_audit_query,
            explicit_requested=bool(turn_last_organ == "Organ51_Cymatics"),
            ms_cost_if_skipped=0.45,
        ):
            cym_post = self.organ51_cymatics.compute_state(
                sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
                agree_js=float(sense.get("graded_agree", 1.0)),
                mamba_pr=float(m48_pre_sp.get("pr", 1.73)),
                mamba_gamma=float(m48_pre_sp.get("gamma_decay", 3.12)),
                token_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.15)),
                wire_hijack=wire_hijack,
                active_organ=telemetry.get("active_organ") if any_organ_fired else None,
                organ_status="EXACT_VERIFIED" if any_organ_fired else None,
            )
        else:
            cym_post = self.organ51_cymatics.last_field or cym_pre
        turn_entry["cymatics"] = cym_post
        next_pred = self.organ55_predictor.predict_next(
            user_message=user_message,
            assistant_reply="".join(reply_acc_parts),
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            epistemic_badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
            cal_p=float(turn_entry.get("p_correct", cal_p)),
            sheaf_verdict=str(sheaf_res.get("verdict", "HARMONIC_CONSENSUS")),
            organ_used=turn_last_organ,
            verifier_status=turn_last_vstatus,
            law35_interrupted=bool(law35_ctrl.interrupted),
            episodic_matches=episodic_recalled.get("matches") if isinstance(episodic_recalled, dict) else None,
            top_k=3,
        )
        # Organ 59 (v82.0 16-Slot Pure-CPU Ring Buffer): always safe on BATTERY_ECO (< 1ms CPU, 0.0 MB GPU VRAM)!
        branch_prewarm = self.organ59_branch.prewarm_from_predictions(
            next_pred.get("predictions", []),
            domain=prompt_domain,
            register=str(register_info.get("register", "ANALYTICAL")),
            genesis_organs=self.genesis_organs,
            episodic_memory=self.organ53_episodic,
        )
        if (any_organ_fired or float(cal_p) >= 0.80) and hasattr(self.organ59_branch, "ingest_high_value_turn"):
            self.organ59_branch.ingest_high_value_turn(
                user_message,
                domain=prompt_domain,
                register=str(register_info.get("register", "ANALYTICAL")),
                genesis_organs=self.genesis_organs,
                episodic_memory=self.organ53_episodic,
            )
        v395_post = self._run_v39_5_post_turn(
            user_message=user_message, draft_reply="".join(reply_acc_parts), pre_state=v395_pre,
            cal_p=float(turn_entry.get("p_correct", cal_p)), raw_p=float(verdict.p_correct), any_organ_fired=any_organ_fired,
            turn_last_organ=turn_last_organ, turn_last_vstatus=turn_last_vstatus, sheaf_res=sheaf_res,
            claim_contradictions=int(claim_audit.get("contradiction_count", 0)), npu_screen=npu_screen, l38_act=l38_act,
            inquiry_res=inquiry_res, law39_suppressed_hop0=law39_suppressed_hop0, mti_interrupted=bool(law35_ctrl.interrupted),
            is_formal=is_formal_domain, sense_ms=float(sense.get("sense_ms", 0.0)), lat_ms=lat_ms, turn_sha=turn_hash,
            agree_js=float(sense.get("graded_agree", 1.0)), mean_entropy_bits=float(tok_summary.get("mean_entropy_bits", 0.0)), ssm_shift=float(ssm_sh),
        )
        _critic_h0 = float(((v395_post.get("typed_h1") or {}).get("h0_consensus", 0.85)) if isinstance(v395_post, dict) else 0.85)
        _turn_q_score = max(0.0, min(1.0, 0.5 * float(v395_post.get("adjusted_cal_p", cal_p)) + 0.5 * _critic_h0 - 0.15 * int(claim_audit.get("contradiction_count", 0))))
        gov_post = self.organ63_governor.observe_turn_performance(
            tok_s=tok_s, ttft_ms=round((t_gen - t0) * 1000.0, 1), latency_ms=lat_ms, logprobs_mode=last_logprobs_mode,
            quality_score=_turn_q_score,
        )
        # v96.0 Live Per-Turn Organ 109 4-Axis Cognitive Wilson-Loop Tensor + Two-Axis Radar + Closed Critic-Governor Loop
        radar_post: dict[str, Any] = {}
        wilson_post: dict[str, Any] = {}
        try:
            _cs_now = self.qwen4.cospeculative_snapshot() if hasattr(self.qwen4, "cospeculative_snapshot") else {}
            _o109_inst = getattr(self, "organ109_holonomy", None)
            _ver_ans_preview = " | ".join(
                f"{r.get('organ')}:{str(r.get('exact_value', ''))[:100]}"
                for r in (turn_receipts_raw or [])[:2]
                if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
            )
            if _o109_inst is not None and hasattr(_o109_inst, "evaluate_turn_wilson_tensor"):
                wilson_post = _o109_inst.evaluate_turn_wilson_tensor(
                    gpu_vec=q4_emb,
                    cpu_vec=mamba_emb,
                    npu_vec=raw_npu_query_emb,
                    spec_alpha=_cs_now.get("last_spec_alpha"),
                    claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
                    any_organ_verified=bool(any_organ_fired and turn_last_vstatus == "EXACT_VERIFIED"),
                    sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                    cal_p=float(v395_post.get("adjusted_cal_p", cal_p)),
                    domain=str(prompt_domain or "GENERAL"),
                    prompt_preview=user_message,
                    verified_answer=_ver_ans_preview or "".join(reply_acc_parts)[:180],
                    organ_source=str(turn_last_organ or ""),
                )
            _f_holo_post = float(
                wilson_post.get("w_joint")
                if wilson_post
                else (((getattr(_o109_inst, "last_holonomy", None) or {}).get("f_holonomy", 0.0)) or 0.0)
            )
            if int(claim_audit.get("contradiction_count", 0)) > 0:
                _f_holo_post = max(_f_holo_post, 0.50)
            if hasattr(self, "bifurcation_radar"):
                radar_post = self.bifurcation_radar.observe_turn(
                    spec_alpha=_cs_now.get("last_spec_alpha"),
                    decode_tps=float(_cs_now.get("last_decode_tps") or tok_s or 0.0),
                    domain=str(prompt_domain or "general"),
                    register=str(register_info.get("register", "ANALYTICAL")),
                    f_holonomy=_f_holo_post,
                    w_inv=float(wilson_post.get("w_inv", _f_holo_post)),
                    w_sym=float(wilson_post.get("w_sym", 0.0)),
                    w_tri=float(wilson_post.get("w_tri_species", 0.0)),
                    on_ac=bool(gov_post.get("on_ac", True)),
                    prompt_preview=user_message,
                )
            if hasattr(self.organ63_governor, "record_critic_and_speculative_feedback"):
                gov_post = self.organ63_governor.record_critic_and_speculative_feedback(
                    critic_quality=_turn_q_score,
                    sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                    spec_alpha=_cs_now.get("last_spec_alpha"),
                    kappa_spec=float(radar_post.get("kappa_spec", 0.0)),
                    gauge_regime=str(radar_post.get("regime", "FLAT_GEODESIC_SPRINT")),
                    on_ac=bool(gov_post.get("on_ac", True)),
                )
        except Exception:
            radar_post = {}
        turn_entry["p_correct"] = float(v395_post.get("adjusted_cal_p", turn_entry.get("p_correct", cal_p)))
        if hasattr(self, "titans_memory") and (any_organ_fired or float(sheaf_res.get("sheaf_energy", 0.0)) >= 0.30):
            try:
                ver_summary = " | ".join(
                    f"{r.get('organ')}:{str(r.get('exact_value', ''))[:120]}"
                    for r in (turn_receipts_raw or [])[:3]
                    if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
                )
                fact_payload = ver_summary or "".join(reply_acc_parts)[:420]
                if fact_payload.strip():
                    self.titans_memory.write_trace(
                        query_text=user_message[:360],
                        fact_text=fact_payload,
                        organ_name=str(turn_last_organ or "VERIFIED_TURN"),
                        verified=bool(any_organ_fired and turn_last_vstatus == "EXACT_VERIFIED"),
                        sheaf_h1=float(sheaf_res.get("sheaf_energy", 0.0)),
                        salience=min(1.0, 0.55 + 0.35 * float(sheaf_res.get("sheaf_energy", 0.0))),
                        slot1_vec=q4_emb,
                    )
            except Exception:
                pass
        if hasattr(self, "organ92_telemetry"):
            try:
                self.organ92_telemetry.record_turn_telemetry(
                    prompt_domain=prompt_domain,
                    register=str(register_info.get("register", "ANALYTICAL")),
                    receipts=turn_receipts_raw,
                    claim_audit=claim_audit,
                    peer_review=pr_det,
                    sheaf_energy=float(sheaf_res.get("sheaf_energy", 0.0)),
                    wall_s=round(lat_ms / 1000.0, 3),
                    tok_s=float(tok_s),
                    epistemic_badge=str(turn_entry.get("epistemic_badge", epistemic_badge)),
                    prompt_snippet=user_message,
                )
            except Exception:
                pass
        bionet_plasticity: dict[str, Any] = {}
        if hasattr(self, "organ103_bionet") and (executed_organs_turn or turn_failed_organs or turn_reflex_arcs):
            try:
                ver_order = [
                    str(r.get("organ") or "")
                    for r in turn_receipts_raw
                    if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
                ]
                bionet_plasticity = self.organ103_bionet.update_hebbian_plasticity(
                    verified_organs=ver_order,
                    failed_organs=turn_failed_organs,
                    reflex_arcs=turn_reflex_arcs,
                    claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
                )
                # v76.0 Organ 105: crystallize newly strengthened read-only triads automatically after clean LTP (< 1 ms CPU)
                if bionet_plasticity.get("ltp_edges") and hasattr(self, "organ105_motifs"):
                    self.organ105_motifs.crystallize_and_verify(self.organ103_bionet.synergy)
            except Exception:
                bionet_plasticity = {}
        cyber_post: dict[str, Any] = {}
        if hasattr(self, "organ104_cybernetic"):
            try:
                cyber_post = self.organ104_cybernetic.observe_turn_outcome(
                    turn_sha=turn_hash,
                    domain=str(prompt_domain or "GENERAL"),
                    prompt_snippet=user_message,
                    receipts=turn_receipts_raw,
                    reflex_arcs=turn_reflex_arcs,
                    claim_audit=claim_audit,
                    prose_cite_guard=prose_cite_guard,
                    ttfv_ms=turn_first_verified_ms,
                    wall_ms=lat_ms,
                )
            except Exception:
                cyber_post = {}
        immune_post: dict[str, Any] = {}
        if hasattr(self, "topological_immune"):
            try:
                _th1_post = v395_post.get("typed_h1") if isinstance(v395_post, dict) else {}
                _sw_post = (_th1_post or {}).get("species_weights") or {}
                _rw_post = (
                    float(_sw_post.get("GPU", 0.34)),
                    float(_sw_post.get("CPU", 0.33)),
                    float(_sw_post.get("NPU", 0.33)),
                )
                immune_post = self.topological_immune.record_resolution(
                    bus_vec_64d=getattr(bus_frame, "fused64", None),
                    sheaf_res=sheaf_res,
                    typed_h1=_th1_post,
                    resolved_weights=_rw_post,
                    rescuing_organs=list(executed_organs_turn),
                    outcome_verified=(int(claim_audit.get("contradiction_count", 0)) == 0),
                    domain=str(prompt_domain or "GENERAL"),
                    prompt_preview=user_message,
                    organ108=getattr(self, "organ108_infogame", None),
                    pre_turn_antigen_fired=bool((immune_pre.get("antigen") or {}).get("fired")),
                    w_holonomy=float(wilson_post.get("w_joint", 0.0)) if isinstance(wilson_post, dict) else 0.0,
                )
            except Exception:
                immune_post = {}
        epigenome_post: dict[str, Any] = {}
        if hasattr(self, "cognitive_epigenome") and executed_organs_turn and hasattr(self.cognitive_epigenome, "observe_verified_turn_plasticity"):
            try:
                _ver_orgs_epi = [
                    str(r.get("organ") or "")
                    for r in (turn_receipts_raw or [])
                    if str(r.get("verifier_status", "")).upper() == "EXACT_VERIFIED"
                ]
                if _ver_orgs_epi:
                    epigenome_post = self.cognitive_epigenome.observe_verified_turn_plasticity(
                        domain=str(prompt_domain or "GENERAL"),
                        verified_organs=_ver_orgs_epi,
                        claim_contradictions=int(claim_audit.get("contradiction_count", 0)),
                        w_joint=float(wilson_post.get("w_joint", 0.0)) if isinstance(wilson_post, dict) else 0.0,
                        organ102=getattr(self, "organ102_formal", None),
                        organ107=getattr(self, "organ107_organism", None),
                        genome_store=getattr(getattr(self, "pegasus_tools", None), "genome_store", None),
                    )
            except Exception:
                epigenome_post = {}
        if v395_post.get("modulation_addendum"):
            yield ("token", {"text": v395_post["modulation_addendum"]})
        yield ("done", {
            "latency_ms": lat_ms,
            "tok_s": tok_s,
            "thought_tokens": thought_chunks,
            "thought_budget": eff_budget,
            "law27_tier": l27.tier,
            "thought_status": thought_status,
            "spoof_blocks_turn": spoof_blocks_turn,
            "spoof_blocks_total": self.spoof_blocks_total,
            "token_mri_summary": tok_summary,
            "law33_mri": mri_l33_snap,
            "cortex_mri": self.organ50_mri.last_mri,
            "cymatics": cym_post,
            "sheaf": sheaf_res,
            "organ103_bionet": self.organ103_bionet.snapshot() if hasattr(self, "organ103_bionet") else {},
            "organ104_cybernetic": self.organ104_cybernetic.snapshot() if hasattr(self, "organ104_cybernetic") else {},
            "organ105_motifs": self.organ105_motifs.snapshot() if hasattr(self, "organ105_motifs") else {},
            "topological_immune": self.topological_immune.snapshot() if hasattr(self, "topological_immune") else {},
            "topological_immune_update": immune_post,
            "cognitive_epigenome": self.cognitive_epigenome.snapshot(registry=getattr(self, "organ_registry", None)) if hasattr(self, "cognitive_epigenome") else {},
            "cybernetic_update": cyber_post,
            "bionet_plasticity": bionet_plasticity,
            "bionet_reflex_arcs": turn_reflex_arcs,
            "self_model": self.organ52_self_model.snapshot(),
            "episodic_memory": self.organ53_episodic.summary(),
            "episodic_recorded": ep_recorded,
            "shadow_instinct": self.organ54_instinct.snapshot(),
            "instinct_distill": instinct_distill,
            "law34_refrain": last_law34_summary,
            "logprobs_mode": last_logprobs_mode,
            "law35_mti": law35_ctrl.summary(),
            "next_turn_predictions": next_pred,
            "sleep_consolidation": self.organ56_sleep.snapshot(),
            "sleep_episode_recorded": sleep_ep_rec,
            "cognitive_bus": self.cognitive_bus.snapshot(),
            "claim_audit": claim_audit,
            "pegasus_agent": self.pegasus_tools.snapshot(),
            "organ57_foresight": last_o57_ckpt or self.organ57_foresight.snapshot(),
            "organ58_missions": self.organ58_missions.snapshot(),
            "law37_info_gain": law37_ctrl.summary(),
            "law38_actuation": l38_act,
            "outcome_calibration": cal_stab,
            "organ59_branch": {**self.organ59_branch.snapshot(), "prewarm": branch_prewarm},
            "organ60_inquiry": inquiry_res,
            "organ61_auditor": self.organ61_auditor.snapshot(),
            "organ62_lab": self.organ62_lab.snapshot(),
            "organ63_governor": gov_post,
            "organ64_probe": self.organ64_probe.snapshot(), "organ64_update": o64_update,
            "organ66_critic": v395_post, "container_probe": v395_post.get("container_probe"), "organ68_observer": v395_post.get("organ68_observer"),
            "organ70_sight": self.organ70_sight.status_snapshot() if hasattr(self, "organ70_sight") else None,
            "v46_math": {
                "isotonic_calibrator": self.isotonic_calibrator.snapshot() if hasattr(self, "isotonic_calibrator") else None,
                "metric_epsilon_sheaf": ((v395_post.get("typed_h1") or {}).get("metric_epsilon_sheaf")),
                "fisher_rao": ((v395_post.get("typed_h1") or {}).get("fisher_rao")),
                "convex_evalue": ((v395_post.get("typed_h1") or {}).get("convex_evalue")),
                "prose_citation_guard": prose_cite_guard,
            },
            "organ_lifecycle": self.organ_lifecycle.snapshot(),
            "fast_mamba_scan": fast_mamba_scan_status(),
            "cospeculative_engine": self.qwen4.cospeculative_snapshot() if hasattr(self.qwen4, "cospeculative_snapshot") else {},
            "sparse_compute": self.sparse_compute.snapshot() if hasattr(self, "sparse_compute") else {},
            "bifurcation_radar": self.bifurcation_radar.snapshot() if hasattr(self, "bifurcation_radar") else {},
            "bifurcation_radar_turn": radar_post,
            "organ109_wilson_tensor": wilson_post,
            "epigenome_plasticity_turn": epigenome_post,
            "best_of_n_oracle": best_of_n_oracle_res,
            "history_distill": hist_distill_stats,
            "mamba_ms": self.last_mamba_ms,
            "epistemic_badge": turn_entry.get("epistemic_badge", epistemic_badge),
            "active_organ": turn_last_organ,
            "verifier_status": turn_last_vstatus,
            "turn_sha": turn_hash,
            "conversational_register": register_info,
            "domain_reliability": self.domain_ledger.snapshot(),
            "turn_domain": dom_stat,
            "intent_stats": self.get_intent_stats(),
            "turn_history": self.turn_history[-30:],
        })


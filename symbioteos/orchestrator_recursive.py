"""
SymbioteOS v107.0 Extracted Module: In-Chat Deep Recursive Multi-Agent
Streaming Pipeline (Google ADK/A2A + LATS Backtracking, 0.0 MB extra VRAM)
==========================================================================
Extracted cleanly from `chat_orchestrator.py` (`_stream_recursive_agent_turn`)
with Pillar 2 Frozen-Organ Peer Bypass integrated into `_dispatch_org`.

Strictly pure CPU (`0.0 MB` extra GPU VRAM). Strictly zero AI dashes.
"""
from __future__ import annotations

import queue as _queue
import threading as _threading
import time
from typing import Any

from symbioteos.core.adaptive_visual_compiler import compile_visuals_from_receipts
from symbioteos.core.cognitive_immune_monitor import UnifiedReflexionHealLedger
from symbioteos.core.log_odds_fusion import sanitize_history_for_context
from symbioteos.core.morphogenetic_router import execute_with_frozen_organ_bypass
from symbioteos.core.sparse_verifier_compute import split_immutable_prefix_and_suffix


def apply_surgical_d2_patch(pass1_text: str, patch_output: str) -> tuple[str, int]:
    """
    v113.0+v115.1 Targeted Section-Patch D2 Critic Repair helper (`0.0 MB` GPU VRAM):
    Applies one or more `<<<FIND>>>...<<<REPLACE>>>...<<<END>>>` surgical edits
    against Pass 1 while strictly enforcing word/line-boundary safety so a partial
    prefix/suffix match can NEVER leave a mid-word splice artifact (like `.erge`).
    Returns `(patched_text, applied_count)`.
    """
    import re as _re
    base = str(pass1_text or "")
    out = base
    applied = 0
    for m in _re.finditer(r"<<<FIND>>>\s*([\s\S]*?)\s*<<<REPLACE>>>\s*([\s\S]*?)\s*<<<END>>>", str(patch_output or "")):
        find_blk = m.group(1).strip()
        rep_blk = m.group(2).strip()
        if not find_blk:
            continue
        idx = out.find(find_blk)
        if idx < 0:
            continue
        end = idx + len(find_blk)
        # Reject mid-word prefix split; if end lands mid-word, expand cleanly to word boundary
        if idx > 0 and out[idx - 1].isalnum() and find_blk[0].isalnum():
            continue
        if end < len(out) and out[end].isalnum() and find_blk[-1].isalnum():
            while end < len(out) and out[end].isalnum():
                end += 1
        out = out[:idx] + rep_blk + out[end:]
        applied += 1
    return out, applied


def stream_recursive_agent_turn(
    engine: Any,
    *,
    goal: str,
    history: list[dict[str, str]],
    plan_first: bool = False,
    approved_run_id: str = "",
    session_id: str = "default",
    response_density: str = "balanced",
    discover_mode: bool = False,
):
    """
    v98.0+v107.0+v116.0 In-Chat Deep Recursive Multi-Agent & /discover Streaming Pipeline:
    D0 PlannerAgent -> [Optional A2A Human Approval Gate] -> D1 Parallel VerifierAgent
    (with Frozen-Organ Peer Bypass, Organ 103 Z3 reflexes & D2 counterfactual backtracking)
    -> Shared-Prefix Slot-0 Qwen4 Streaming Synthesis (Density-Dialed: concise/balanced/exhaustive)
    -> HostileCriticAgent Maker-Checker Gate -> Sealed Walkthrough & Public Trace.
    """
    t0 = time.perf_counter()
    if discover_mode:
        from symbioteos.core.autonomous_discovery_loop import AutonomousDiscoveryLoop, format_discovery_markdown
        from symbioteos.recursive_agent_routes import _get_db_hub, _get_organ78
        yield ("agent_focus", {
            "trace_id": "discover",
            "focus": "Running Adversarial 2-Round Discovery Lab (Stage-0 Peek -> Organ 123 SQL -> Hostile Kill-Tests)...",
            "agent": "AutonomousDiscoveryLoop",
            "depth": 1,
            "buffering": False,
        })
        dl = getattr(engine, "_autonomous_discovery_loop", None)
        if dl is None:
            dl = AutonomousDiscoveryLoop(db_dir=_get_db_hub(engine).db_dir, organ78=_get_organ78(engine))
            setattr(engine, "_autonomous_discovery_loop", dl)
        disc_res = dl.run_discovery_mission(
            topic=str(goal or ""),
            qwen4_client=getattr(engine, "qwen4", None),
            max_queries=2,
            max_rounds=2,
            record_notebook=True,
        )
        yield ("organ_result", {"hop": 0, "organ": "Organ_AutonomousDiscoveryLoop", "result": disc_res})
        for _vis in compile_visuals_from_receipts([disc_res], max_visuals=2):
            yield ("adaptive_visual", _vis)
        md_report = format_discovery_markdown(disc_res)
        yield ("token", {"text": md_report})
        if hasattr(engine, "_record_dag_hop"):
            engine._record_dag_hop(
                "Organ_AutonomousDiscoveryLoop",
                str(disc_res.get("topic") or "")[:56],
                f"surv={disc_res.get('survived_count')} fals={disc_res.get('falsified_count')} | SHA:{disc_res.get('proof_sha16', '')}",
                kind="EPISTEMIC",
            )
        yield ("done", {
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 1),
            "tok_s": 0.0,
            "discovery_run": {
                "discovery_id": disc_res.get("discovery_id", ""),
                "proof_sha16": disc_res.get("proof_sha16", ""),
                "survived_count": int(disc_res.get("survived_count", 0)),
                "falsified_count": int(disc_res.get("falsified_count", 0)),
            },
            "turn_history": engine.turn_history[-40:],
        })
        return
    resp_density = str(response_density or "balanced").strip().lower()
    if resp_density not in ("concise", "balanced", "exhaustive"):
        resp_density = "balanced"
    _density_pass1_cap = {"concise": 2048, "balanced": 4608, "exhaustive": 7168}[resp_density]
    _density_repair_cap = {"concise": 2048, "balanced": 4096, "exhaustive": 4608}[resp_density]
    orch = getattr(engine, "organ118_recursive_agents", None)
    if orch is None:
        yield ("token", {"text": "Organ 118 Recursive Agent Orchestrator is initializing; please retry in a moment."})
        yield ("done", {"latency_ms": round((time.perf_counter() - t0) * 1000.0, 1), "tok_s": 0.0, "turn_history": engine.turn_history[-40:]})
        return

    if getattr(orch, "db_hub", None) is None or getattr(orch, "abduction_engine", None) is None:
        try:
            from symbioteos.recursive_agent_routes import _get_abduction_engine, _get_db_hub
            _get_db_hub(engine)
            _get_abduction_engine(engine)
        except Exception:
            pass

    eff_goal = str(goal or "").strip()
    if approved_run_id:
        pend = orch.get_pending_run(approved_run_id)
        if pend and pend.get("goal"):
            eff_goal = str(pend["goal"])
        orch.approve_run(approved_run_id)

    ev_q: _queue.Queue[tuple[str, dict[str, Any]] | None] = _queue.Queue()
    reflex_receipts_acc: list[dict[str, Any]] = []
    streamed_chunks = {"n": 0, "decode_s": 0.0, "has_streamed": False, "pass1_text": ""}

    def _emit(ev_name: str, data: dict[str, Any]) -> None:
        ev_q.put((ev_name, data))

    def _dispatch_org(org_name: str, payload: str) -> dict[str, Any]:
        res = dict(
            execute_with_frozen_organ_bypass(
                org_name,
                payload,
                dispatch_fn=engine._dispatch_native_organ_call,
                max_detours=2,
            )
            or {}
        )
        ev_q.put(("organ_result", {"hop": 0, "organ": res.get("organ") or org_name, "result": res}))
        local_reflex: list[dict[str, Any]] = []
        if hasattr(engine, "organ103_bionet") and str(res.get("verifier_status") or "").upper() == "EXACT_VERIFIED":
            try:
                arcs = engine.organ103_bionet.execute_reflex_cascade(
                    str(res.get("organ") or org_name),
                    res,
                    engine._dispatch_native_organ_call,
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
                    ev_q.put(("bionet_reflex", arc_emit))
            except Exception:
                pass
        if local_reflex:
            res["reflex_receipts"] = local_reflex
        return res

    sys_prefix_clean, _ = split_immutable_prefix_and_suffix(engine._build_system_prompt())
    raw_hist = sanitize_history_for_context(history, max_turns=4)
    # v112.1 Prefill Freeze Guard: compact oversized prior assistant audit dumps (>1200 chars)
    # so Turn 2+ does not spend 20+ seconds re-prefilling 6,000+ stale tokens before Token #1!
    compact_hist: list[dict[str, str]] = []
    for hm in raw_hist[-4:]:
        h_role = str(hm.get("role") or "user")
        h_txt = str(hm.get("content") or "")
        if len(h_txt) > 1200:
            h_txt = h_txt[:900].rstrip() + "\n... [prior turn compacted for fast prefill] ...\n" + h_txt[-260:].lstrip()
        compact_hist.append({"role": h_role, "content": h_txt})
    base_msgs: list[dict[str, str]] = [{"role": "system", "content": sys_prefix_clean}]
    base_msgs.extend(compact_hist)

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
            f"{str(r.get('summary') or r.get('exact_value') or '')[:2200]}"
            for r in all_recs[:14]
        ) or "(No external organ receipts; answer from first principles and clearly mark epistemic boundaries.)"
        try:
            from symbioteos.orchestrator_prompt import (
                build_prompt_citation_trap_note as _rec_cite_fn,
                build_prompt_formula_trap_note as _rec_trap_fn,
            )
            _rec_trap = _rec_trap_fn(g_txt)
            if _rec_trap:
                rec_lines = rec_lines + "\n- " + _rec_trap
            _rec_cite = _rec_cite_fn(g_txt)
            if _rec_cite:
                rec_lines = rec_lines + "\n- " + _rec_cite
        except Exception:
            pass
        is_surgical_patch = False
        if iter_i == 1:
            density_note = (
                "DENSITY MODE = CONCISE (STRICT <=1536 TOKENS): Lead immediately with exact verified verdicts, key numbers, SHA prefixes, and a compact final Verdict Table. "
                "Reference the sealed proof-carrying visual cards directly instead of duplicating raw tables or verbose prose; finish every requested section cleanly in ~450-850 words."
                if resp_density == "concise"
                else (
                    "Be thorough yet crisp (target ~1,800-2,400 tokens, strictly <=3600 tokens) so every requested section and final Verdict Table completes cleanly on Pass 1 with ZERO truncation and ZERO self-argument; "
                    "quote verified Organ 124 step-by-step arithmetic breakdowns and Organ 113/114/123 receipts directly instead of re-deriving them by hand or second-guessing them; "
                    "when Organ 123 or physics visual cards already display raw 20-row tables, summarize top verified rows crisply rather than re-typing every row verbatim."
                    if resp_density == "balanced"
                    else "Deliver exhaustive deep monograph synthesis covering every proof derivation, quantitative trade-off, and final Verdict Table cleanly."
                )
            )
            usr_content = (
                f"{g_txt}\n\n"
                f"[RECURSIVE VERIFIER EVIDENCE ARTIFACT (EXACT CPU RECEIPTS)]:\n{rec_lines}\n\n"
                "Synthesize a clear, rigorous, well-structured answer grounded strictly in the verified receipts above. "
                f"{density_note} "
                "Quote exact Organ 124 parenthesization, step-by-step arithmetic breakdowns, and witness strings verbatim without inventing extra matrices or re-calculating by hand. "
                "For any repaired stability index involving efficiency and quorum/honest overlap, place BOTH efficiency AND honest_overlap/margin strictly in the numerator, and stress/flux/load strictly in the denominator. "
                "Never invert a vendor claim's direction, never invent SHA prefixes, never confirm unverified prompt citations, never use em/en dashes; "
                "use clean LaTeX ($...$ inline, $$...$$ display) for multi-term equations and fenced mermaid/chart/svg/html/csv blocks when visuals clarify."
            )
        else:
            p1_prev = str(streamed_chunks.get("pass1_text") or "")
            crit_items = [ln.strip() for ln in str(critic_fb or "").splitlines() if ln.strip().startswith("-")]
            is_surgical_patch = bool(len(p1_prev) >= 1400 and 1 <= len(crit_items) <= 2)
            if is_surgical_patch:
                usr_content = (
                    f"[PASS 1 DRAFT TO PATCH SURGICALLY]:\n{p1_prev[:6500]}\n\n"
                    f"[VERIFIED CPU RECEIPTS]:\n{rec_lines[:3200]}\n\n"
                    f"[HOSTILE CRITIC LOCALIZED ISSUES (D2 SURGICAL PATCH #{iter_i})]:\n{critic_fb}\n\n"
                    "Do NOT rewrite the whole answer. Emit ONLY 1 to 2 exact surgical replacement blocks using this exact format:\n"
                    "<<<FIND>>>\n<exact flawed lines copied verbatim from Pass 1>\n<<<REPLACE>>>\n<exact corrected lines>\n<<<END>>>\n"
                    "Fix every flagged issue cleanly, keep zero unverified SHAs, and emit zero em/en dashes."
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
        if not (hasattr(engine, "qwen4") and getattr(engine.qwen4, "available", False)):
            return f"Verified Recursive Evidence:\n{rec_lines}"

        parts_out: list[str] = []
        t_s0 = time.perf_counter()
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
            _first_tok_ev = _threading.Event()

            def _prefill_heartbeat() -> None:
                while not _first_tok_ev.wait(2.0):
                    dt_p = max(1.0, time.perf_counter() - t_s0)
                    ev_q.put(("agent_focus", {
                        "trace_id": getattr(orch, "last_trace_id", ""),
                        "focus": f"Prefilling verified evidence on GPU ({dt_p:.0f}s)...",
                        "agent": "RecursiveSolverAgent",
                        "depth": min(3, iter_i),
                        "buffering": is_buffered_repair,
                    }))

            _hb_th = _threading.Thread(target=_prefill_heartbeat, daemon=True)
            _hb_th.start()
            _pass_finish_reason = ""
            try:
                for kind, piece in engine.qwen4.stream_chat(
                    call_msgs,
                    max_tokens=(1024 if is_surgical_patch else (_density_repair_cap if is_buffered_repair else _density_pass1_cap)),
                    temperature=0.20 if iter_i > 1 else 0.35,
                    enable_thinking=False,
                    reasoning_budget=0,
                    want_logprobs=False,
                ):
                    if kind == "finish_reason":
                        _pass_finish_reason = str(piece or "")
                        continue
                    if kind in ("silicon_neurophysics", "silicon_neurophysics_prefill") and isinstance(piece, dict):
                        engine.last_pre_speech_diag = dict(piece)
                        ev_q.put((kind, piece))
                        continue
                    if kind == "token" and piece:
                        if not _first_tok_ev.is_set():
                            _first_tok_ev.set()
                        clean_p = str(piece).replace("\u2014", ", ").replace("\u2013", "-")
                        parts_out.append(clean_p)
                        streamed_chunks["n"] += 1
                        if is_buffered_repair:
                            if len(parts_out) % 35 == 0:
                                dt_s = max(0.1, time.perf_counter() - t_s0)
                                tps_r = round(len(parts_out) / dt_s, 1)
                                ev_q.put(("agent_focus", {
                                    "trace_id": getattr(orch, "last_trace_id", ""),
                                    "focus": f"D2 Repair | {len(parts_out)} tok | {tps_r} t/s | {dt_s:.0f}s",
                                    "agent": "RecursiveSolverAgent",
                                    "depth": min(3, iter_i),
                                    "buffering": True,
                                    "tokens_staged": len(parts_out),
                                    "tok_s": tps_r,
                                }))
                        else:
                            streamed_chunks["has_streamed"] = True
                            ev_q.put(("token", {"text": clean_p}))
                # v115.1 Seamless Anti-Truncation Tail Guard: if Pass 1 hit max_tokens mid-sentence, finish cleanly!
                if (not is_surgical_patch) and (not is_buffered_repair) and _pass_finish_reason == "length":
                    so_far = "".join(parts_out)
                    if so_far.rstrip() and so_far.rstrip()[-1] not in ".!?`|)":
                        tail_msgs = list(call_msgs) + [
                            {"role": "assistant", "content": so_far[-3200:]},
                            {"role": "user", "content": "Continue seamlessly from the exact last word to finish the closing sentence cleanly in 1-2 sentences without repeating earlier sections."},
                        ]
                        for tk_k, tk_p in engine.qwen4.stream_chat(
                            tail_msgs,
                            max_tokens=280,
                            temperature=0.20,
                            enable_thinking=False,
                            reasoning_budget=0,
                            want_logprobs=False,
                        ):
                            if tk_k == "token" and tk_p:
                                clean_tp = str(tk_p).replace("\u2014", ", ").replace("\u2013", "-")
                                parts_out.append(clean_tp)
                                streamed_chunks["n"] += 1
                                ev_q.put(("token", {"text": clean_tp}))
            finally:
                _first_tok_ev.set()
        except Exception as exc:
            err_txt = f"\n(Recursive LLM synthesis fallback: {type(exc).__name__})"
            parts_out.append(err_txt)
            if not is_buffered_repair:
                ev_q.put(("token", {"text": err_txt}))
        streamed_chunks["decode_s"] += max(0.05, time.perf_counter() - t_s0)
        out_txt = "".join(parts_out)
        if iter_i == 1:
            streamed_chunks["pass1_text"] = out_txt
        if is_buffered_repair and out_txt.strip():
            reason_tag = "d2_buffered_critic_repair"
            summary_tag = f"Atomically replaced Pass 1 with verified D2 repair ({len(parts_out)} tokens)"
            if is_surgical_patch:
                patched_txt, n_applied = apply_surgical_d2_patch(str(streamed_chunks.get("pass1_text") or ""), out_txt)
                if n_applied > 0:
                    out_txt = patched_txt
                    reason_tag = "d2_surgical_section_patch"
                    summary_tag = f"Surgically patched {n_applied} section(s) in {len(parts_out)} tokens"
            ev_q.put(("draft_replace", {
                "trace_id": getattr(orch, "last_trace_id", ""),
                "text": out_txt,
                "reason": reason_tag,
                "pass_num": iter_i,
                "summary": summary_tag,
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
    if res.get("status") == "COMPLETED":
        try:
            _sh = int(res.get("sha_heals", 0))
            _bt = int(res.get("backtracks", 0))
            if _sh > 0 or _bt > 0:
                hl = getattr(engine, "_unified_heal_ledger", None)
                if hl is None:
                    hl = UnifiedReflexionHealLedger()
                    setattr(engine, "_unified_heal_ledger", hl)
                hl.record_heal(
                    source="Organ118_SHA_SelfHeal" if _sh > 0 else "Organ118_D2_CriticRepair",
                    organ="Organ118_RecursiveAgentOrchestrator",
                    lesson=f"Recursive turn healed (sha_heals={_sh}, d2_repairs={_bt}) on: {eff_goal[:120]}",
                    proof_sha16=str(res.get("trace_sha16") or ""),
                )
                engine.self_heals_total = max(int(getattr(engine, "self_heals_total", 0)) + 1, hl.heals_total)
        except Exception:
            pass

    if result_holder.get("error"):
        yield ("token", {"text": f"Recursive orchestrator error: {result_holder['error']}"})
    elif res.get("status") == "COMPLETED":
        try:
            _rec_all = list(res.get("receipts") or []) + list(reflex_receipts_acc)
            for _vis in compile_visuals_from_receipts(_rec_all, max_visuals=4):
                yield ("adaptive_visual", _vis)
        except Exception:
            pass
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
    if hasattr(engine, "_record_dag_hop") and res.get("trace_id"):
        engine._record_dag_hop(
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
            "response_density": resp_density,
            "backtracks": int(res.get("backtracks", 0)),
            "max_depth_reached": int(res.get("max_depth_reached", 0)),
            "artifact_ids": list(res.get("artifact_ids") or []),
        },
        "turn_history": engine.turn_history[-40:],
    })

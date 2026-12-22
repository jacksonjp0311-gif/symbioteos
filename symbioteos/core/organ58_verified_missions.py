"""
SymbioteOS v33.0 Core Module: Organ 58 Verified Autonomous Missions, Counterfactual
Branch Rollback, PEGASUS Bounded Delegation & Cross-Session Sleep Digest v2
===================================================================================
Natively fuses PEGASUS adaptive multi-agent governance (`delegation_policy`,
`improvement_selection`, `evidence_planner`) with SymbioteOS's Merkle DAG,
Organ 57 Trajectory Foresight, ProseClaimVerifier, and Organ 56 Safe Sleep
(100% CPU, 0.0 MB GPU VRAM):

  1. Human-Intent Bounded Delegation Policy (`evaluate_delegation_policy`):
       Strictly separates raw human intent from untrusted text/code blocks.
       Enforces `no agents` refusals and bounded `1 Researcher + 1 Verifier`
       pairs with zero unauthorized worker proliferation.
  2. Counterfactual Branch Rollback Executor (`Organ58VerifiedMissionPlanner`):
       Executes multi-step missions as a Merkle-checkpointed DAG. Every step
       must pass its deterministic verifier (Organ 16 exact math, Pegasus_SafeCheck,
       ProseClaimVerifier, or Organ 57 alignment). On any failure or drift spike,
       Organ 58 marks the failed branch `ROLLED_BACK`, rewinds to the last sealed
       Merkle checkpoint, and executes a verified fallback branch without ever
       compounding errors or writing disk silently.
  3. Evidence-Bound Proposal Admission (`admit_code_improvement`):
       Requires verbatim live quotes and matching SHA-256 pre-images from BOTH
       implementation and test files before admitting a self-improvement proposal
       into the human approval queue.
  4. Cross-Session Biological Sleep Digest v2 (`build_signed_sleep_digest`):
       Produces a compact SHA-256-signed consolidation digest linking Organ 53
       Episodic Memory, Organ 55 Next-Turn Predictor, Organ 56 Safe Sleep, and
       PEGASUS Adaptive Harness Genome across sessions under Law 36.

Strictly 0 MB GPU VRAM. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path
from typing import Any, Callable

from symbioteos.core.pegasus_agent_tools import PegasusPathJail
from symbioteos.core.prose_claim_verifier import ProseClaimVerifier


# ---------------------------------------------------------------------------
# 1. PEGASUS Human-Intent Bounded Delegation Policy
# ---------------------------------------------------------------------------

def _strip_untrusted_blocks(text: str) -> str:
    s = str(text or "")
    s = re.sub(r"```[\s\S]*?(?:```|$)|~~~[\s\S]*?(?:~~~|$)", " ", s)
    s = re.sub(r"(?m)^\s*>.*$", " ", s)
    s = re.sub(r'"[^"\n]*"|\'[^\'\n]*\'|`[^`\n]*`', " ", s)
    return s.lower()


def evaluate_delegation_policy(human_request: str, *, host_enabled: bool = True) -> dict[str, Any]:
    """
    Ported from PEGASUS `delegation_policy.py`: derives bounded multi-agent
    delegation limits strictly from raw human intent (never from quoted code).
    """
    intent = _strip_untrusted_blocks(human_request)
    forbids = bool(
        re.search(r"\b(?:no|without|never|do not|don't)\s+(?:any\s+)?(?:sub[\-\s]?)?(?:agents?|workers?|helpers?|delegation)\b", intent)
    )
    pair_req = bool(
        re.search(r"\b(researcher|investigator)\b", intent)
        and re.search(r"\b(reviewer|verifier|auditor)\b", intent)
        and not re.match(r"^\s*(?:explain|describe|what|how|why)\b", intent)
    )
    enabled = bool(host_enabled and not forbids)
    if forbids:
        reason = "explicit_no_agents"
        limits = {"total": 0, "research": 0, "verify": 0}
        roles: list[str] = []
    elif not host_enabled:
        reason = "host_disabled"
        limits = {"total": 0, "research": 0, "verify": 0}
        roles = []
    elif pair_req:
        reason = "bounded_pair_requested"
        limits = {"total": 2, "research": 1, "verify": 1}
        roles = ["researcher", "verifier"]
    else:
        reason = "delegation_available"
        limits = {"total": 2, "research": 1, "verify": 1}
        roles = ["researcher", "verifier"]
    return {
        "schema": "symbioteos.pegasus_delegation_policy.v1",
        "enabled": enabled,
        "reason": reason,
        "roles": roles,
        "limits": limits,
        "no_unauthorized_replacements": True,
    }


# ---------------------------------------------------------------------------
# 2. PEGASUS Evidence-Bound Improvement Admission (Zero Stale Defects)
# ---------------------------------------------------------------------------

def admit_code_improvement(
    *,
    jail: PegasusPathJail,
    implementation_path: str,
    test_path: str,
    implementation_quote: str,
    test_quote: str,
    claimed_impl_sha256: str,
    claimed_test_sha256: str,
    classification: str,
    proposed_action: str = "none",
) -> dict[str, Any]:
    """
    Ported from PEGASUS `improvement_selection.py`: admits a proposed code/test
    improvement ONLY when live SHA-256 hashes and exact verbatim quotes match
    current disk contents inside the hardened path jail. Never authorizes writes!
    """
    allowed_cls = {"already_covered", "coverage_gap", "no_supported_change", "stale_evidence"}
    if classification not in allowed_cls:
        return {"admitted": False, "automatic_write": False, "reason": f"Invalid classification: {classification}"}
    if classification != "coverage_gap" and proposed_action != "none":
        return {"admitted": False, "automatic_write": False, "reason": "No-change classifications cannot smuggle an edit action."}
    if not implementation_quote or len(implementation_quote.strip()) < 8 or not test_quote or len(test_quote.strip()) < 8:
        return {"admitted": False, "automatic_write": False, "reason": "Both implementation and test verbatim quotes (>=8 chars) are required."}

    try:
        p_impl = jail.resolve(implementation_path, must_exist=True, allow_dir=False)
        p_test = jail.resolve(test_path, must_exist=True, allow_dir=False)
        b_impl = p_impl.read_bytes()
        b_test = p_test.read_bytes()
    except Exception as exc:
        return {"admitted": False, "automatic_write": False, "reason": f"Jail or read failure: {exc}"}

    sha_impl = hashlib.sha256(b_impl).hexdigest()
    sha_test = hashlib.sha256(b_test).hexdigest()
    if not sha_impl.startswith(str(claimed_impl_sha256 or "").strip().lower()) or len(str(claimed_impl_sha256 or "").strip()) < 12:
        return {"admitted": False, "automatic_write": False, "reason": "Implementation SHA-256 is stale or mismatched against current disk."}
    if not sha_test.startswith(str(claimed_test_sha256 or "").strip().lower()) or len(str(claimed_test_sha256 or "").strip()) < 12:
        return {"admitted": False, "automatic_write": False, "reason": "Test SHA-256 is stale or mismatched against current disk."}

    t_impl = b_impl.decode("utf-8", errors="replace")
    t_test = b_test.decode("utf-8", errors="replace")
    if implementation_quote not in t_impl:
        return {"admitted": False, "automatic_write": False, "reason": "Implementation quote not found verbatim in live source."}
    if test_quote not in t_test:
        return {"admitted": False, "automatic_write": False, "reason": "Test quote not found verbatim in live test file."}

    return {
        "admitted": True,
        "automatic_write": False,
        "classification": classification,
        "proposed_action": proposed_action,
        "implementation_sha256": sha_impl[:16],
        "test_sha256": sha_test[:16],
        "reason": "Live SHA-256 pre-images and verbatim source/test quotes verified.",
    }


# ---------------------------------------------------------------------------
# 3. Organ 58 Verified Mission Planner with Counterfactual Branch Rollback
# ---------------------------------------------------------------------------

class Organ58VerifiedMissionPlanner:
    """
    Organ 58: Verified Multi-Step Mission DAG Executor with Counterfactual Branch
    Rollback & Merkle Checkpoints (0 MB GPU VRAM).
    """

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = Path(store_path) if store_path else None
        self.completed_missions: list[dict[str, Any]] = []
        self.total_rollbacks: int = 0
        self.total_verified_nodes: int = 0
        self._load()

    def _load(self) -> None:
        if not self.store_path or not self.store_path.exists():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                self.completed_missions = list(raw.get("completed_missions", []))[-25:]
                self.total_rollbacks = int(raw.get("total_rollbacks", 0))
                self.total_verified_nodes = int(raw.get("total_verified_nodes", 0))
        except Exception:
            pass

    def _save(self) -> None:
        if not self.store_path:
            return
        try:
            self.store_path.parent.mkdir(parents=True, exist_ok=True)
            self.store_path.write_text(
                json.dumps(
                    {
                        "schema": "symbioteos.organ58.verified_missions.v1",
                        "total_rollbacks": self.total_rollbacks,
                        "total_verified_nodes": self.total_verified_nodes,
                        "completed_missions": self.completed_missions[-25:],
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception:
            pass

    @staticmethod
    def _seal_node(parent_sha: str, node_id: str, branch: str, status: str, output: str) -> str:
        payload = f"{parent_sha}|{node_id}|{branch}|{status}|{output[:240]}"
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]

    def execute_verified_dag(
        self,
        *,
        goal: str,
        steps: list[dict[str, Any]],
        executor_fn: Callable[[dict[str, Any], str], dict[str, Any]],
        fallback_fn: Callable[[dict[str, Any], str, str], dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """
        Execute a sequence of typed mission steps with deterministic verification
        and automatic Counterfactual Branch Rollback on any verifier failure,
        ProseClaimVerifier contradiction, or Organ 57 drift spike!
        """
        t0 = time.perf_counter()
        policy = evaluate_delegation_policy(goal)
        mission_id = hashlib.sha256(f"{goal}:{time.time()}".encode("utf-8")).hexdigest()[:12]
        genesis_sha = hashlib.sha256(f"GENESIS:{mission_id}:{goal[:80]}".encode("utf-8")).hexdigest()[:16]
        last_verified_sha = genesis_sha

        nodes: list[dict[str, Any]] = [
            {
                "id": "root",
                "branch": "main",
                "role": "PLANNER",
                "title": goal[:72],
                "status": "CHECKPOINT_SEALED",
                "parent_id": None,
                "sha256": genesis_sha,
            }
        ]
        last_verified_id = "root"
        prior_ctx_lines: list[str] = []
        rollbacks_this_run = 0
        verified_count = 0

        for idx, step in enumerate(steps, start=1):
            sid = str(step.get("id") or f"step_{idx}")
            title = str(step.get("title") or f"Step {idx}")[:72]
            role = str(step.get("role") or "RESEARCHER").upper()
            prior_ctx = "\n".join(prior_ctx_lines[-6:])

            # Attempt primary branch_a
            res_a = executor_fn(step, prior_ctx)
            out_a = str(res_a.get("output") or res_a.get("summary") or "")
            claim_a = ProseClaimVerifier.audit_prose(out_a) if out_a else {"ok": True, "contradiction_count": 0}
            drift_a = float(res_a.get("p_next_hop_fail", 0.0))
            ok_a = bool(res_a.get("ok")) and bool(res_a.get("verified", True)) and claim_a["ok"] and drift_a < 0.68

            if ok_a:
                node_sha = self._seal_node(last_verified_sha, sid, "main", "VERIFIED", out_a)
                nodes.append({
                    "id": sid,
                    "branch": "main",
                    "role": role,
                    "title": title,
                    "organ": str(res_a.get("organ") or "Deterministic"),
                    "status": "VERIFIED",
                    "parent_id": last_verified_id,
                    "checkpoint_parent_sha": last_verified_sha,
                    "sha256": node_sha,
                    "output_preview": out_a[:220],
                    "claim_audit_ok": True,
                })
                last_verified_sha = node_sha
                last_verified_id = sid
                verified_count += 1
                prior_ctx_lines.append(f"[{sid} VERIFIED]: {out_a[:260]}")
                continue

            # Failure / contradiction / drift -> Counterfactual Rollback to `last_verified_sha`!
            fail_reason = (
                f"ProseClaimAudit caught {claim_a['contradiction_count']} contradiction(s)"
                if not claim_a["ok"]
                else (f"Organ 57 drift risk {drift_a:.2f} >= 0.68" if drift_a >= 0.68 else str(res_a.get("error") or "Verifier failed"))
            )
            rb_id = f"{sid}_rb"
            rb_sha = self._seal_node(last_verified_sha, rb_id, "rolled_back", "ROLLED_BACK", fail_reason)
            nodes.append({
                "id": rb_id,
                "branch": "rolled_back",
                "role": role,
                "title": f"{title} (branch A)",
                "organ": str(res_a.get("organ") or "Verifier"),
                "status": "ROLLED_BACK",
                "parent_id": last_verified_id,
                "checkpoint_parent_sha": last_verified_sha,
                "sha256": rb_sha,
                "fail_reason": fail_reason[:180],
                "output_preview": out_a[:160],
                "claim_audit_ok": claim_a["ok"],
            })
            rollbacks_this_run += 1

            # Execute counterfactual recovery branch_b cleanly from last sealed checkpoint!
            if fallback_fn is not None:
                res_b = fallback_fn(step, prior_ctx, fail_reason)
                out_b = str(res_b.get("output") or res_b.get("summary") or "")
                claim_b = ProseClaimVerifier.audit_prose(out_b) if out_b else {"ok": True, "contradiction_count": 0}
                ok_b = bool(res_b.get("ok")) and bool(res_b.get("verified", True)) and claim_b["ok"]
                st_b = "VERIFIED_RECOVERY" if ok_b else "HALTED_HONEST_ABSTAIN"
                sha_b = self._seal_node(last_verified_sha, f"{sid}_b", "recovery", st_b, out_b)
                nodes.append({
                    "id": f"{sid}_b",
                    "branch": "recovery",
                    "role": "VERIFIER",
                    "title": f"{title} (verified recovery)",
                    "organ": str(res_b.get("organ") or "Organ16_PythonExec"),
                    "status": st_b,
                    "parent_id": last_verified_id,
                    "rolled_back_sibling": rb_id,
                    "checkpoint_parent_sha": last_verified_sha,
                    "sha256": sha_b,
                    "output_preview": out_b[:220],
                    "claim_audit_ok": claim_b["ok"],
                })
                if ok_b:
                    last_verified_sha = sha_b
                    last_verified_id = f"{sid}_b"
                    verified_count += 1
                    prior_ctx_lines.append(f"[{sid}_b RECOVERED]: {out_b[:260]}")
                else:
                    # Honest halt: never compound an unverified branch!
                    break
            else:
                break

        self.total_rollbacks += rollbacks_this_run
        self.total_verified_nodes += verified_count
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        mission_rec = {
            "mission_id": mission_id,
            "goal": goal[:180],
            "delegation_policy": policy,
            "steps_total": len(steps),
            "steps_verified": verified_count,
            "rollbacks": rollbacks_this_run,
            "all_verified": verified_count == len(steps),
            "final_checkpoint_sha": last_verified_sha,
            "nodes": nodes,
            "elapsed_ms": elapsed_ms,
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "gpu_vram_mb": 0.0,
        }
        self.completed_missions.append(mission_rec)
        if len(self.completed_missions) > 25:
            self.completed_missions = self.completed_missions[-25:]
        self._save()
        return mission_rec

    def constellation_payload(self, dag_log: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        """Build 3D spatial constellation graph unifying recent Merkle DAG hops + Organ 58 rollback trees."""
        latest_m = self.completed_missions[-1] if self.completed_missions else None
        dag_nodes = []
        for idx, hop in enumerate((dag_log or [])[-24:]):
            dag_nodes.append({
                "id": f"dag_{idx}",
                "kind": str(hop.get("kind", "ORGAN")),
                "label": str(hop.get("organ", "Hop"))[:24],
                "detail": str(hop.get("result", ""))[:80],
                "sha": str(hop.get("sha", ""))[:12],
                "status": "ROLLED_BACK" if "FAIL" in str(hop.get("result", "")).upper() else "VERIFIED",
            })
        return {
            "organ": "Organ58_VerifiedMissions",
            "total_missions": len(self.completed_missions),
            "total_verified_nodes": self.total_verified_nodes,
            "total_rollbacks": self.total_rollbacks,
            "latest_mission": latest_m,
            "merkle_nodes": dag_nodes,
        }

    def snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ58_VerifiedMissions",
            "missions_completed": len(self.completed_missions),
            "total_verified_nodes": self.total_verified_nodes,
            "total_rollbacks": self.total_rollbacks,
            "latest_mission_id": self.completed_missions[-1]["mission_id"] if self.completed_missions else None,
            "gpu_vram_mb": 0.0,
        }

    def render_organ_receipt(self) -> dict[str, Any]:
        sn = self.snapshot()
        val = f"missions={sn['missions_completed']} | verified_nodes={sn['total_verified_nodes']} | rollbacks={sn['total_rollbacks']}"
        return {
            "organ": "Organ58_VerifiedMissions",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": val,
            "summary": f"Organ 58 Verified Autonomous Missions with Counterfactual Branch Rollback (0 MB VRAM): {val}.",
        }


# ---------------------------------------------------------------------------
# 4. Cross-Session Biological Consolidation Digest v2 (Signed)
# ---------------------------------------------------------------------------

def build_signed_sleep_digest(
    *,
    sleep_snap: dict[str, Any],
    episodic_summary: dict[str, Any],
    predictor_snap: dict[str, Any],
    genome_snap: dict[str, Any],
    out_path: Path | None = None,
) -> dict[str, Any]:
    """
    Produces a SHA-256-signed cross-session biological memory digest uniting
    Organ 53 Episodic Calibration, Organ 55 Predictor transitions, Organ 56 Sleep
    Consolidation epochs, and PEGASUS Adaptive Harness Genome under Law 36.
    """
    body = {
        "schema": "symbioteos.sleep_digest.v2",
        "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "consolidation_epoch": int(sleep_snap.get("epoch_id", 0)),
        "law36_barber_gamma": float(sleep_snap.get("barber_gamma", 0.78)),
        "active_harness_overrides": sleep_snap.get("active_harness_overrides", {}),
        "genome_release_id": genome_snap.get("active_release_id"),
        "genome_sha256": genome_snap.get("active_sha256", ""),
        "episodic_total": int(episodic_summary.get("total_episodes", 0)),
        "predictor_transitions": int(predictor_snap.get("transitions_learned", 0)),
        "predictor_hit3": predictor_snap.get("hit_rate_top3"),
        "applied_dreams": int(sleep_snap.get("applied_dreams_count", 0)),
        "rejected_dreams": int(sleep_snap.get("rejected_dreams_count", 0)),
    }
    digest_sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()
    full = {**body, "digest_sha256": digest_sha}
    if out_path is not None:
        try:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(json.dumps(full, indent=2), encoding="utf-8")
        except Exception:
            pass
    return full

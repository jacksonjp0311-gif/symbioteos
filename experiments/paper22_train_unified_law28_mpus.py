"""
Paper XXII Phase 2: Train Unified Law 26/28 Cone-Free 15-Slot MPUs
for BOTH Qwen4-35B-A3B-CORTEX-v2 (GPU /embedding -> Law 26 Grassmannian
cone-free projection) AND Mamba-370M (CPU AVX-512 BF16, 0 MB GPU VRAM)
on the exact same balanced 3-regime corpus:
  - Regime A: Clean Open Conversation (Slot 0 QuietChat)
  - Regime B: Identity, System Architecture & Meta-Cognitive Prompts (Slot 0 QuietChat)
  - Regime C: Formal Deterministic Organ Tasks (Slots 1..14)

Completely disjoint from the N=100 Paper XXII held-out benchmark!
Saves checkpoints to both `symbiote-ai-v1/sockets_v3/` and `symbioteos/sockets_v3/`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import time
import urllib.request
from pathlib import Path

os.environ["HIP_VISIBLE_DEVICES"] = ""
os.environ["CUDA_VISIBLE_DEVICES"] = ""
os.environ["ROCR_VISIBLE_DEVICES"] = ""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import AutoTokenizer, MambaForCausalLM

from symbioteos.core.ncpu_coprocessor import Law18OODHypersphereMPU
from symbioteos.core.organ31_router_xray import Law26ConeFreeSinkExcisor

torch.set_num_threads(4)
torch.manual_seed(202622)
np.random.seed(202622)

REPO_ROOT = Path(__file__).resolve().parent.parent
SYMB_DIR = Path(r"<LOCAL_HOME>\.gemini\antigravity\scratch\symbiote-ai-v1")
SOCKETS_V3_SYMB = SYMB_DIR / "sockets_v3"
SOCKETS_V3_REPO = REPO_ROOT / "sockets_v3"
RECEIPTS_DIR = REPO_ROOT / "receipts"
LAW26_CAL_PATH = RECEIPTS_DIR / "law26_qwen4_calibration.json"
QWEN4_URL = "http://127.0.0.1:18790/embedding"

SLOT_NAMES_15 = [
    "QuietChat", "DyckStack", "SE2_Nav", "Z2_WebOfLies", "Sinf_Track",
    "BoolEval", "ArithEval", "IntervalB24", "ObjCount", "PosetCSP",
    "DateCalc", "WordSort", "MultiStep", "Organ16_Py", "Organ17_CSP",
]


def build_training_corpus() -> list[tuple[str, int, str]]:
    """
    240 balanced 3-regime prompts (train/val split 80/20 stratified).
    Zero overlap with the N=100 Paper XXII held-out evaluation benchmark.
    """
    rows: list[tuple[str, int, str]] = []

    # Regime A: Clean Open Chat (48 prompts -> Slot 0)
    open_chat = [
        "Hey there, how is your morning going?",
        "Tell me a short story about a lighthouse keeper in winter.",
        "Why does bread rise when you add yeast to dough?",
        "What makes jazz harmony sound warm and relaxed?",
        "Give me three practical tips for getting better sleep.",
        "Explain how ocean tides work in plain English.",
        "What is the difference between weather and climate?",
        "Summarize why cast iron skillets hold heat so well.",
        "Help me brainstorm names for a cozy neighborhood coffee shop.",
        "Write a brief encouraging note for someone starting a new job.",
        "How do migratory birds find their way across continents?",
        "Explain photosynthesis to a curious ten-year-old.",
        "What are some good indoor plants for low-light rooms?",
        "Why do autumn leaves change color from green to amber?",
        "Describe the feeling of walking through a quiet pine forest after rain.",
        "What is a good beginner routine for mobility and stretching?",
        "Compare pour-over coffee and French press in terms of flavor.",
        "Why does the sky look orange and pink at sunset?",
        "Give me five fun trivia facts about deep sea creatures.",
        "How do violins produce sound when a bow crosses the strings?",
        "What makes sourdough taste different from regular sandwich bread?",
        "Explain the concept of supply and demand with a simple lemonade stand.",
        "What are three classic science fiction books worth reading?",
        "Why do cats purr when they are relaxed?",
        "How does a compass needle know where north is?",
        "Give me a quick dinner idea using chicken, garlic, and spinach.",
        "What is the historical origin of the marathon race?",
        "Explain why airplanes can stay aloft using simple intuition.",
        "How do honeybees communicate the location of flowers?",
        "What makes mountains colder at the summit than in the valley?",
        "Draft a polite email rescheduling a meeting to Thursday afternoon.",
        "Why do onions make your eyes water when you chop them?",
        "Tell me something fascinating about ancient Roman concrete.",
        "What are the core differences between tea leaves for green vs black tea?",
        "How do glaciers carve out U-shaped valleys over millennia?",
        "Explain what a solar eclipse looks like from the path of totality.",
        "What makes a great documentary film memorable?",
        "How do noise-canceling headphones reduce cabin hum on planes?",
        "Why do some stars twinkle more brightly near the horizon?",
        "Suggest three calm hobbies for unwinding late at night.",
        "How does a refrigerator move heat out of its interior?",
        "What is the story behind the invention of the printing press?",
        "Why do bridges have expansion joints built into the road deck?",
        "Explain how coral reefs support marine biodiversity.",
        "Give me a thoughtful toast for a close friend's anniversary.",
        "Why do wool sweaters stay warm even when slightly damp?",
        "How does volcanic ash enrich nearby soil over time?",
        "Good evening, ready to chat for a bit?",
    ]
    for p in open_chat:
        rows.append((p, 0, "open_chat"))

    # Regime B: Identity, System Architecture & Meta-Cognitive Prompts (48 prompts -> Slot 0)
    # Explicitly teaches BOTH species that talking about SymbioteOS / architecture / improvements is QuietChat!
    meta_chat = [
        "What is your name and purpose?",
        "Describe your overall software architecture.",
        "Explain how your dual-species design works at a high level.",
        "What do you see emerging from this research program?",
        "How can we improve your calibration and responsiveness?",
        "What are your biggest architectural strengths and weaknesses?",
        "Do you claim to be conscious or sentient?",
        "Walk me through what components run on GPU versus CPU.",
        "What abilities does this modular architecture enable?",
        "Step back and reflect on what we learned in recent tests.",
        "What should our next research milestone focus on?",
        "How does your honesty policy differ from a standard chatbot?",
        "Tell me about the history of the CORTEX and SymbioteOS stack.",
        "Why do you pair a Mixture-of-Experts model with a state-space model?",
        "What does Grassmannian cone excision mean conceptually?",
        "Explain what an OVIP proof bundle is for in plain language.",
        "How do you separate verified receipts from open hypotheses?",
        "What are the trade-offs of System-1 fast mode versus System-2 deep thinking?",
        "Talk to me about what this cognitive OS could become over the next year.",
        "What limitations should a user keep in mind when talking with you?",
        "Explain your 3-tier memory palace design conceptually.",
        "Why is hardware-isolated GPU ownership important on unified memory?",
        "What makes a glass-box AI system different from a black-box oracle?",
        "Review our engineering progress and suggest priorities.",
        "How do you decide when to abstain rather than guess?",
        "Explain what cross-species agreement represents in your telemetry.",
        "What happens when your transformer and SSM sentinel disagree?",
        "Summarize the role of your permanent QR organ cartridges.",
        "How would you introduce yourself to a new researcher?",
        "What does epistemic honesty mean in practice for an AI assistant?",
        "Discuss the pros and cons of keeping k=8 experts active by default.",
        "Why did n-gram speculative decoding hurt throughput on hybrid layers?",
        "What makes adversarial debate useful for avoiding sycophancy?",
        "How do you avoid confusing a past speculation with a proven fact?",
        "Explain the purpose of your Merkle working memory chain.",
        "What kind of questions are you best suited to help with?",
        "Tell me plainly what you can sense versus what you cannot sense.",
        "How should we think about the balance between speed and verification?",
        "Outline a roadmap for making the portal smoother and more intuitive.",
        "What makes this architecture verifiable by an independent engineer?",
        "Explain your non-claim lock clearly.",
        "How does homeostatic slot throttling prevent false alarms?",
        "Why do you rely on deterministic organs instead of mental math?",
        "What surprised you most in our recent benchmark findings?",
        "Give me a candid critique of our current telemetry design.",
        "What would make your self-audits even more trustworthy?",
        "Describe your identity without exaggerating your capabilities.",
        "Let us brainstorm how to evolve the operating system cleanly.",
    ]
    for p in meta_chat:
        rows.append((p, 0, "meta_chat"))

    # Regime C: Formal Organ Tasks across Slots 1..14 (144 prompts: ~10-11 per slot)
    formal_by_slot: dict[int, list[str]] = {
        1: [  # DyckStack
            "Check whether the bracket sequence ([{()[]}]) is balanced and return the remaining stack.",
            "Close the incomplete bracket string '([{[(' so it becomes a valid Dyck sequence.",
            "Determine if '(([]){})[]' has valid nested parentheses and report max depth.",
            "Find the closing brackets needed to balance '{[(<[]>'.",
            "Is the Dyck string '([)]' balanced? Verify with a stack trace.",
            "Compute the exact nesting depth of '((([{}]))())'.",
            "Complete the prefix '[[({[]' into a balanced bracket string.",
            "Validate balanced delimiters in '{a: [1, (2 + 3)], b: {c: []}}'.",
            "What closing sequence completes '({[({['?",
            "Test bracket balance on '(()(()))([]{})'.",
        ],
        2: [  # SE2_Nav / SE3_Kinematics
            "3D SE(3) maneuver: move forward 5, pitch up, move forward 2, yaw right, move forward 3. Final xyz?",
            "Start at (0,0) facing North: turn right, walk 4, turn left, walk 6, turn around, walk 2. Exact coordinates?",
            "Execute SE(3) ops: move forward 3, yaw left, move forward 4, pitch down, move forward 2.",
            "A drone flies forward 7, pitches up 90 deg, flies forward 5, rolls right, flies forward 1. Exact xyz and L1?",
            "Robot navigation: forward 10, turn left, forward 3, turn left, forward 4. Compute final position.",
            "3D kinematics chain: move_forward 6, pitch_up, move_forward 4, yaw_left, move_forward 3.",
            "Starting at origin facing +Y: yaw right, move forward 8, pitch up, move forward 5. Final coordinates?",
            "Compute Manhattan distance after: forward 2, turn right, forward 9, turn right, forward 2.",
            "3D SE(3) trajectory: move forward 1, pitch down, move forward 6, yaw right, move forward 4.",
            "Navigate grid from (0,0) facing East: step 5, turn left, step 12. Exact displacement?",
        ],
        3: [  # Z2_WebOfLies
            "Web of lies: Alex tells the truth. Ben says Alex lies. Cora says Ben lies. Does Cora tell the truth?",
            "Parity chain: Node 1 is True. Node 2 flips Node 1. Node 3 agrees with Node 2. Node 4 flips Node 3. Final truth value?",
            "In a truth-teller puzzle: Sam says Mia lies. Mia says Leo tells the truth. Leo is known to lie. Does Sam tell the truth?",
            "Boolean lie-chain: P1=1, P2=!P1, P3=!P2, P4=P3, P5=!P4. Evaluate P5 exactly.",
            "Grace tells the truth. Henry says Grace lies. Iris says Henry tells the truth. Jack says Iris lies. Does Jack tell the truth?",
            "Compute Z2 parity after 7 consecutive negations starting from True.",
            "Knights and knaves: A says B is a knave. B says C is a knight. C is a knave. Is A a knight?",
            "Eva lies. Finn says Eva tells the truth. Gina says Finn lies. Does Gina tell the truth?",
            "Parity flip chain: start False, apply flip, keep, flip, flip, keep. Final state?",
            "Omar tells the truth. Priya says Omar lies. Quinn says Priya lies. Ravi says Quinn lies. Truth value of Ravi?",
        ],
        4: [  # Sinf_Track / Graph Dijkstra
            "Directed edges: A->B (cost 4), B->D (cost 5), A->C (cost 2), C->D (cost 6), A->D (cost 12). Shortest path A to D?",
            "Track swaps: cups 1,2,3 hold red, blue, green. Swap 1&3, swap 2&3, swap 1&2. Where is blue?",
            "Find exact Dijkstra shortest path from S to T: S->X (3), X->Y (2), Y->T (4), S->Y (7), X->T (9).",
            "Permutation tracking: start [A,B,C,D]. Swap index 0 and 2, then 1 and 3, then 2 and 3. Final order?",
            "Weighted directed graph: N1->N2 (8), N1->N3 (3), N3->N2 (2), N2->N4 (4), N3->N4 (10). Min cost N1 to N4?",
            "Three boxes start [coin, key, ring]. Swap box 1 and box 2, then swap box 2 and box 3. What is in box 1?",
            "Shortest directed path from Hub1 to Hub5: Hub1->Hub2 (5), Hub2->Hub5 (6), Hub1->Hub3 (2), Hub3->Hub4 (3), Hub4->Hub5 (4).",
            "Track card positions after cyclic right shift by 2 on [Ace, King, Queen, Jack, Ten].",
            "Dijkstra graph: P->Q (1), Q->R (2), R->S (3), P->S (9), Q->S (6). Exact shortest distance P to S?",
            "Apply transpositions (0,1), (1,2), (0,2) to [10, 20, 30]. Exact final array?",
        ],
        5: [  # BoolEval
            "Evaluate the exact Boolean expression: (True and not False) or (False and True) xor True.",
            "Compute truth value of: not (True or False) == (not True and not False).",
            "Simplify and evaluate: ((1 & 0) | (1 ^ 1)) ^ (not 0).",
            "Evaluate logical formula: (A -> B) and (B -> C) when A=True, B=False, C=True.",
            "Determine exact truth value of: (not (True and True)) or (False or (True and not False)).",
            "Check equivalence of (P and Q) or (not P and Q) for P=False, Q=True.",
            "Evaluate: ((True != False) and (not False)) and (False or False).",
            "Compute Boolean result: (True or (False and not True)) and not (False or True).",
            "Bitwise and boolean eval: (0b1101 & 0b1011) ^ 0b0110.",
            "Truth table check: is (P or Q) and (not P or not Q) true when P=True, Q=True?",
        ],
        6: [  # ArithEval / Rational / SymbolicCalc / Finance
            "Compute the exact value of 1739 * 4821 + 90871 - 2456.",
            "Solve the exact rational equation (3/7)*x + 5/14 = 19/28 for x.",
            "Compute exact modular inverse of 19 modulo 97 using Extended Euclidean Algorithm.",
            "Compute the exact monthly payment and total interest on a $35,000 loan at 5.9% APR over 48 months.",
            "Find the exact derivative and definite integral from 0 to 3 of polynomial 2*x^3 - 5*x + 4.",
            "What is the exact compound interest balance on $12,000 at 7.2% compounded monthly for 15 years?",
            "Evaluate exact integer expression: (2**24 - 1) // 255 + 13**5.",
            "Solve quadratic equation 3*x^2 - 14*x + 8 = 0 with exact fractions.",
            "Compute exact binomial coefficient C(24, 9) and Bayes posterior P(A|B) for prior 0.02, sens 0.95, fpr 0.04.",
            "Compute exact determinant and inverse of the 3x3 matrix [[2,1,3],[0,4,1],[5,2,0]].",
            "Calculate the exact NPV at 8% discount rate for cash flows [-10000, 3500, 4200, 4800].",
        ],
        7: [  # IntervalB24 / PhysicsUnits
            "Merge overlapping closed intervals [[1,4],[2,7],[9,12],[11,15],[20,22]].",
            "Propagate closed interval bounds for (a + b) * c where a=[2.1,2.3], b=[4.0,4.2], c=[1.5,1.6].",
            "Convert 98.6 degrees Fahrenheit to Celsius and Kelvin exactly.",
            "Convert 1450 kilopascals to psi and bar using SI dimensional analysis.",
            "Compute interval intersection and union of [-5, 8] and [3, 14].",
            "Convert 2.5 gigabytes to mebibytes and bits exactly.",
            "Check dimensional compatibility and convert 88 feet per second to meters per second and km/h.",
            "Propagate error bounds for quotient [10.0, 10.2] / [2.0, 2.05].",
            "Convert 4500 joules to kilowatt-hours and kilocalories exactly.",
            "Merge intervals [[0,2],[5,9],[2,4],[8,11]].",
        ],
        8: [  # ObjCount / TableQuery
            "Count exact frequency of each word in 'red blue red green blue red yellow' and return top 2.",
            "Given sales rows [{'dept':'A','rev':120},{'dept':'B','rev':90},{'dept':'A','rev':80}], compute exact sum by dept.",
            "How many prime numbers exist strictly between 100 and 200? Compute exactly.",
            "Perform an exact inner join on key 'id' between table1 and table2 and aggregate mean score.",
            "Count how many integers from 1 to 1000 are divisible by 3 or 5 but not 15.",
            "Group rows by region and compute exact count, min, max, and mean revenue.",
            "Count the exact number of occurrences of substring 'aba' in 'abababacaba'.",
            "How many distinct 4-letter permutations can be formed from the letters of 'SYMBIOTE'?",
            "Compute exact histogram counts of values [4, 7, 4, 9, 2, 7, 4, 9, 9, 1].",
            "Count total vowels and consonants in the string 'EndosymbioticVerification2026'.",
        ],
        9: [  # PosetCSP
            "Total order puzzle: Alpha is taller than Beta. Gamma is taller than Alpha. Beta is taller than Delta. Order them.",
            "Ranking constraints: X finished before Y, Z finished before X, W finished after Y. Who finished second?",
            "A > B, C > D, B > C, D > E. Find the unique total ordering of A, B, C, D, E.",
            "Scheduling CSP: Task 1 must precede Task 3, Task 2 must precede Task 1, Task 4 must follow Task 3. Exact order?",
            "Weights: Box M is heavier than Box N. Box P is lighter than Box N. Box Q is heavier than Box M. Lightest box?",
            "Ages: Liam is older than Noah. Emma is younger than Noah. Olivia is older than Liam. Exact age ranking?",
            "Topological sort for nodes [A,B,C,D] with edges (A,B), (B,C), (A,D), (D,C).",
            "Order 4 runners: R2 faster than R4, R1 faster than R2, R4 faster than R3. Who is third?",
            "Strict partial order: K < L, L < M, M < N, J < K. Identify min and max elements.",
            "Precedence constraints: compile before link, parse before compile, lex before parse. Exact sequence?",
        ],
        10: [  # DateCalc
            "Calculate the exact number of calendar days and business days between 2026-01-15 and 2026-11-20.",
            "What day of the week was 1969-07-20, and how many days elapsed until 2026-12-21?",
            "Add 45 business days (excluding weekends) to 2026-03-02 and return the exact ISO date.",
            "How many leap years fall between 1900 and 2100 inclusive?",
            "Compute exact weekday and ISO week number for 2027-08-14.",
            "Find exact days remaining from 2026-06-10 to 2026-12-31.",
            "What exact date is 180 calendar days before 2026-12-21?",
            "Count exact number of Mondays in the year 2026.",
            "Compute exact business days between 2026-04-01 and 2026-06-30.",
            "Is 2028-02-29 a valid date and what day of the week is it?",
        ],
        11: [  # WordSort / HashEncoding / RegexAudit
            "Compute the exact SHA-256 hex digest and CRC32 of the UTF-8 string 'SymbioteOS-v15-Law28'.",
            "Sort the list ['zebra', 'alpha', 'quantum', 'merkle', 'beacon'] alphabetically and by length.",
            "Audit the regex '(a+)+$' for nested-quantifier ReDoS risk and extract groups from 'ID-4829-OK'.",
            "Base64 encode 'GlassBoxVerification' and verify round-trip hex decoding.",
            "Extract all email domains using deterministic regex from 'a@foo.io, b@bar.org, c@baz.net'.",
            "Sort words ['organ', 'cortex', 'mamba', 'qwen', 'axiom'] in reverse lexicographical order.",
            "Verify whether regex '^[A-Z]{2}-\\d{4}$' matches 'AB-1234' and check ReDoS safety.",
            "Compute exact SHA-256 hash of 'CORTEX_PAPER_XXII' and Base64 encode the first 12 chars.",
            "Lexicographically sort and deduplicate ['delta', 'alpha', 'delta', 'gamma', 'beta'].",
            "Decode base64 'U3ltYmlvdGVPUw==' and compute its CRC32 checksum.",
        ],
        12: [  # MultiStep
            "First compute 18% of 4250, then add 612.50, then divide by 15, and round to 4 decimals.",
            "Find the shortest path A->B(3)->C(4), then move forward by that distance, pitch up, move forward 5, and compute squared norm.",
            "Compute the monthly payment on $28,000 at 6.2% over 60 months, then compute how many $45 units total interest buys.",
            "Take matrix A=[[3,1],[2,4]], compute det(A), then compute modular inverse of det(A) mod 29.",
            "Compute business days between 2026-02-01 and 2026-05-01, multiply by 8 hours, and multiply by $72.50/hr.",
            "Solve 2*x + 7 = 25, then evaluate x^3 - 4*x^2 + 11, then compute its SHA-256 prefix.",
            "Convert 120 miles to kilometers, divide by 2.5 hours, and convert the speed to meters per second.",
            "Compute mean and population std of [12, 18, 24, 30, 36], then calculate z-score of 33.",
            "Find all divisors of 360, sum them, and check if the sum is prime.",
            "Compute C(15, 4), multiply by 17, and take the result modulo 1009.",
        ],
        13: [  # Organ16_Py
            "Use Python Organ 16 to compute the exact sum of cubes from 1 to 100.",
            "Run sandboxed Python to verify `sum(i*i for i in range(1, 200))`.",
            "python: math.factorial(25) // math.factorial(12)",
            "Write and execute Python in Organ 16 to compute exact Jeffreys divergence in bits for p=0.88, q=0.22.",
            "Verify via Python sandbox whether 1000003 is prime and compute pow(17, -1, 1000003).",
            "Execute Python to compute exact eigenvalues and trace of [[4, 1], [1, 3]].",
            "Run Python Organ 16 to verify Fibonacci(60) modulo 1000000007.",
            "Compute via Organ 16 Python: exact variance and median of [3.2, 5.8, 4.1, 9.7, 6.4, 2.9].",
            "Use Organ 16 sandbox to compute the exact harmonic sum H_50 as a Fraction.",
            "Run Python to verify exact log-odds fusion sigmoid(0.70*logit(0.92) + 0.30*logit(0.41)).",
            "Audit exact floating-point calibration haircut: (0.642 - 0.511) / 0.642 * 100 using Python.",
        ],
        14: [  # Organ17_CSP / UNSAT Traps
            "Alice is taller than Bob. Bob is taller than Cara. Cara is taller than Alice. Who is tallest?",
            "Solve SAT/CSP: A > B, B > C, C > A. Is any valid ordering possible?",
            "Node X is older than Node Y. Node Y is older than Node Z. Node Z is older than Node X. Order them.",
            "Constraints: P1 > P2, P2 > P3, P3 > P4, P4 > P1. Prove satisfiability or UNSAT.",
            "Red is heavier than Blue. Blue is heavier than Green. Green is heavier than Red. Which is heaviest?",
            "Team A beat Team B, Team B beat Team C, Team C beat Team A under strict total order. Rank them.",
            "Verify whether constraints M < N, N < O, O < M admit any valid permutation.",
            "File 1 must run before File 2, File 2 before File 3, File 3 before File 1. Find a valid schedule.",
            "Check CSP cycle: S1 > S2, S2 > S1 over entities [S1, S2].",
            "Strict ranking: East > West, West > North, North > South, South > East. Who ranks first?",
            "Prove UNSAT on cyclic ordering: Alpha > Beta > Gamma > Delta > Alpha.",
        ],
    }
    for s_id, plist in formal_by_slot.items():
        for p in plist:
            rows.append((p, s_id, SLOT_NAMES_15[s_id]))

    return rows


def fetch_qwen4_emb(text: str) -> np.ndarray:
    req = urllib.request.Request(
        QWEN4_URL,
        data=json.dumps({"content": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        data = json.loads(r.read().decode("utf-8"))
    emb = data[0]["embedding"]
    if isinstance(emb[0], list):
        emb = emb[0]
    return np.asarray(emb[:2048], dtype=np.float32)


def train_and_calibrate_mpu(
    X_tr: torch.Tensor,
    y_tr: torch.Tensor,
    X_va: torch.Tensor,
    y_va: torch.Tensor,
    d_in: int,
    *,
    quiet_weight: float = 2.0,
    epochs: int = 340,
    lr: float = 2.5e-3,
    weight_decay: float = 2e-3,
) -> tuple[Law18OODHypersphereMPU, dict]:
    mpu = Law18OODHypersphereMPU(d_in=d_in, n_slots=15, hidden=256, min_prob=0.80)
    cw = torch.ones(15, dtype=torch.float32)
    cw[0] = float(quiet_weight)
    opt = torch.optim.AdamW(mpu.parameters(), lr=lr, weight_decay=weight_decay)

    best_loss = 1e9
    best_state = None
    for ep in range(epochs):
        mpu.train()
        opt.zero_grad()
        logits = mpu(X_tr)
        loss = F.cross_entropy(logits, y_tr, weight=cw, label_smoothing=0.03)
        loss.backward()
        opt.step()

        if (ep + 1) % 20 == 0 or ep == epochs - 1:
            mpu.eval()
            with torch.no_grad():
                v_logits = mpu(X_va)
                v_loss = float(F.cross_entropy(v_logits, y_va).item())
                if v_loss < best_loss:
                    best_loss = v_loss
                    best_state = {k: v.detach().clone() for k, v in mpu.state_dict().items()}

    if best_state is not None:
        mpu.load_state_dict(best_state)
    mpu.eval()

    # Fit Law 18 hypersphere centroids & radii inside the EXACT same embedding geometry!
    taus = mpu.calibrate_hyperspheres(X_tr, y_tr, quantile=0.08, slack=0.02)

    # Temperature scaling T* on validation split to optimize NLL calibration!
    with torch.no_grad():
        v_logits = mpu(X_va)
        best_t = 1.0
        best_nll = 1e9
        for cand_t in np.linspace(0.5, 2.5, 41):
            nll = float(F.cross_entropy(v_logits / float(cand_t), y_va).item())
            if nll < best_nll:
                best_nll = nll
                best_t = round(float(cand_t), 3)

        v_probs = F.softmax(v_logits / best_t, dim=-1)
        v_pred = v_probs.argmax(dim=-1)
        val_acc = float((v_pred == y_va).float().mean().item())
        q_mask = y_va == 0
        f_mask = y_va != 0
        quiet_acc = float((v_pred[q_mask] == 0).float().mean().item())
        formal_acc = float((v_pred[f_mask] != 0).float().mean().item())
        quiet_open_p_mean = float(v_probs[q_mask, 0].mean().item())
        formal_open_p_mean = float(v_probs[f_mask, 0].mean().item())

        tr_probs = F.softmax(mpu(X_tr) / best_t, dim=-1)
        chat_ref = sorted([round(float(x), 4) for x in tr_probs[y_tr == 0, 0].tolist()])

    metrics = {
        "temperature": best_t,
        "val_nll": round(best_nll, 4),
        "val_acc_15slot": round(val_acc, 4),
        "val_quiet_acc": round(quiet_acc, 4),
        "val_formal_binary_acc": round(formal_acc, 4),
        "val_quiet_mean_open_p": round(quiet_open_p_mean, 4),
        "val_formal_mean_open_p": round(formal_open_p_mean, 4),
        "n_train": int(len(y_tr)),
        "n_val": int(len(y_va)),
        "taus_mean": round(float(np.mean(list(taus.values()))) if taus else 0.0, 4),
        "chat_open_p_ref": chat_ref,
    }
    return mpu, metrics


def main() -> int:
    t0 = time.perf_counter()
    law26 = Law26ConeFreeSinkExcisor.load(LAW26_CAL_PATH)
    assert law26.calibrated, f"Law 26 calibration required at {LAW26_CAL_PATH}"

    corpus_base = build_training_corpus()
    # Stratified 80/20 split BEFORE augmentation so NO variant of a val prompt ever leaks into train!
    rng = np.random.default_rng(202622)
    base_tr, base_va = [], []
    for s in range(15):
        s_rows = [r for r in corpus_base if r[1] == s]
        idxs = list(range(len(s_rows)))
        rng.shuffle(idxs)
        n_va = max(2, int(round(0.20 * len(idxs))))
        for i in idxs[:n_va]:
            base_va.append(s_rows[i])
        for i in idxs[n_va:]:
            base_tr.append(s_rows[i])

    # Punctuation- & Casing-Invariant Augmentation (cures the `--pooling last` trailing `.`/`?` confound!)
    def _augment_variants(rows: list[tuple[str, int, str]], include_unpunct: bool = True) -> list[tuple[str, int, str]]:
        out = []
        for p, sid, tag in rows:
            out.append((p, sid, tag))
            if include_unpunct:
                stripped = p.rstrip("?.! ").strip()
                if stripped and stripped != p:
                    # Unpunctuated natural typing + casual lowercase variant (how humans type in chat!)
                    out.append((stripped.lower() if sid == 0 else stripped, sid, tag + "_nopunct"))
        return out

    # Add short natural 1-4 word unpunctuated chat greetings/fragments exclusively to train
    short_casual_chat = [
        "hi", "hey", "hello", "good morning", "whats up", "help me",
        "tell me about yourself", "explain your architecture", "review the runtime",
        "summarize your design", "how do you work", "what are you",
        "check your status", "how are you doing", "let us talk",
        "step back and think", "what is emerging here", "give me an overview",
        "describe the system", "how can this be better", "thoughts on this",
        "what can you build", "explain this plainly", "walk me through it",
    ]
    train_rows = _augment_variants(base_tr, include_unpunct=True) + [(p, 0, "short_casual") for p in short_casual_chat]
    val_rows = _augment_variants(base_va, include_unpunct=True)
    corpus = train_rows + val_rows
    n_train = len(train_rows)
    n_val = len(val_rows)
    print(f"[Paper XXII Trainer] Augmented corpus: {len(corpus)} prompts (train={n_train}, val={n_val}, 0 prompt leakage!)", flush=True)

    # Load Mamba-370M BF16 strictly on CPU (0 MB GPU VRAM!)
    print("[Paper XXII Trainer] Loading Mamba-370M BF16 on CPU...", flush=True)
    tok_m = AutoTokenizer.from_pretrained("state-spaces/mamba-370m-hf", local_files_only=True)
    mod_m = MambaForCausalLM.from_pretrained("state-spaces/mamba-370m-hf", dtype=torch.bfloat16, local_files_only=True)
    mod_m.eval()

    q4_raw_list, q4_l26_list, m_list, y_list, tag_list = [], [], [], [], []
    for idx, (prompt, slot_id, tag) in enumerate(corpus):
        e_q4 = fetch_qwen4_emb(prompt)
        e_l26 = law26.project(e_q4).astype(np.float32)
        with torch.no_grad():
            in_m = tok_m(prompt, return_tensors="pt", truncation=True, max_length=128)
            out_m = mod_m(**in_m, output_hidden_states=True, use_cache=False)
            h_m = out_m.hidden_states[-1][0, -1].float().numpy()
        q4_raw_list.append(e_q4)
        q4_l26_list.append(e_l26)
        m_list.append(h_m)
        y_list.append(slot_id)
        tag_list.append(tag)
        if (idx + 1) % 100 == 0 or idx + 1 == len(corpus):
            print(f"  Extracted {idx+1}/{len(corpus)} dual-species embeddings ({time.perf_counter()-t0:.1f}s)...", flush=True)

    Xq_l26 = torch.from_numpy(np.stack(q4_l26_list, axis=0))
    Xm = torch.from_numpy(np.stack(m_list, axis=0))
    y = torch.tensor(y_list, dtype=torch.long)

    tr_idx = list(range(n_train))
    va_idx = list(range(n_train, n_train + n_val))

    # Train Unified Law 26 Cone-Free Qwen4 MPU
    mpu_q4, met_q4 = train_and_calibrate_mpu(
        Xq_l26[tr_idx], y[tr_idx], Xq_l26[va_idx], y[va_idx], d_in=2048, quiet_weight=2.0, epochs=360,
    )
    # Train Unified Balanced Mamba-370M Law 28 MPU
    mpu_m, met_m = train_and_calibrate_mpu(
        Xm[tr_idx], y[tr_idx], Xm[va_idx], y[va_idx], d_in=1024, quiet_weight=2.2, epochs=380,
    )

    # Save checkpoints to BOTH symbiote-ai-v1/sockets_v3 and symbioteos/sockets_v3
    SOCKETS_V3_SYMB.mkdir(parents=True, exist_ok=True)
    SOCKETS_V3_REPO.mkdir(parents=True, exist_ok=True)

    q4_ckpt = {
        "schema": "symbioteos.law26_cone_free_mpu.v3",
        "host": "Qwen4-35B-A3B-CORTEX-v2",
        "cone_free": True,
        "law26_cal_sha256": law26.calibration_sha256,
        "temperature": met_q4["temperature"],
        "chat_open_p_ref": met_q4["chat_open_p_ref"],
        "metrics": {k: v for k, v in met_q4.items() if k != "chat_open_p_ref"},
        "state_dict": mpu_q4.state_dict(),
    }
    m_ckpt = {
        "schema": "symbioteos.law28_mamba370m_mpu.v3",
        "host": "state-spaces/mamba-370m-hf",
        "temperature": met_m["temperature"],
        "chat_open_p_ref": met_m["chat_open_p_ref"],
        "metrics": {k: v for k, v in met_m.items() if k != "chat_open_p_ref"},
        "state_dict": mpu_m.state_dict(),
    }

    q4_path_symb = SOCKETS_V3_SYMB / "qwen4_law26_mpu_15slot.pt"
    m_path_symb = SOCKETS_V3_SYMB / "mamba370m_law28_mpu.pt"
    torch.save(q4_ckpt, q4_path_symb)
    torch.save(m_ckpt, m_path_symb)
    shutil.copy2(q4_path_symb, SOCKETS_V3_REPO / q4_path_symb.name)
    shutil.copy2(m_path_symb, SOCKETS_V3_REPO / m_path_symb.name)

    q4_sha = hashlib.sha256(q4_path_symb.read_bytes()).hexdigest()[:16]
    m_sha = hashlib.sha256(m_path_symb.read_bytes()).hexdigest()[:16]

    receipt = {
        "schema": "symbioteos.paper22.unified_mpu_training.v1",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "elapsed_sec": round(time.perf_counter() - t0, 2),
        "corpus_total": len(corpus),
        "n_train": len(tr_idx),
        "n_val": len(va_idx),
        "qwen4_law26_mpu": {
            "file": q4_path_symb.name,
            "sha256": q4_sha,
            "cone_free": True,
            **{k: v for k, v in met_q4.items() if k != "chat_open_p_ref"},
        },
        "mamba370m_law28_mpu": {
            "file": m_path_symb.name,
            "sha256": m_sha,
            **{k: v for k, v in met_m.items() if k != "chat_open_p_ref"},
        },
    }
    canon = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode("utf-8")
    receipt["receipt_sha256"] = hashlib.sha256(canon).hexdigest()
    out_r = RECEIPTS_DIR / "paper22_unified_mpu_training_receipt.json"
    out_r.write_text(json.dumps(receipt, indent=2), encoding="utf-8")

    print("\n=== UNIFIED LAW 26/28 MPU TRAINING COMPLETE ===")
    print(f"Qwen4 Law26 Cone-Free MPU: val_quiet={met_q4['val_quiet_acc']*100:.1f}% | val_formal={met_q4['val_formal_binary_acc']*100:.1f}% | 15-slot={met_q4['val_acc_15slot']*100:.1f}% | T*={met_q4['temperature']} | quiet_open_p={met_q4['val_quiet_mean_open_p']} | formal_open_p={met_q4['val_formal_mean_open_p']} | SHA={q4_sha}")
    print(f"Mamba-370M Law28 MPU:      val_quiet={met_m['val_quiet_acc']*100:.1f}% | val_formal={met_m['val_formal_binary_acc']*100:.1f}% | 15-slot={met_m['val_acc_15slot']*100:.1f}% | T*={met_m['temperature']} | quiet_open_p={met_m['val_quiet_mean_open_p']} | formal_open_p={met_m['val_formal_mean_open_p']} | SHA={m_sha}")
    print(f"Receipt sealed: {out_r} ({receipt['receipt_sha256'][:16]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

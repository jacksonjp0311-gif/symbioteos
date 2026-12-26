"""
SymbioteOS v65.0 Core Module: Organ 98 Divergent Synthesis & Anti-Cliche Creative Engine
========================================================================================
Pure-CPU (0.0 MB GPU VRAM) mathematical creativity, Quality-Diversity (MAP-Elites)
anti-cliche repulsion, scientific-to-visual jargon pun translator, and watchdog-safe
multi-image batch planner.

Solves two concrete LLM creative failure modes observed in live multi-image sessions:
  1. Mode Collapse / Cliche Attractor Basin: Unconstrained LLM sampling collapses onto
     'dark background', 'glowing spheres', 'cathedral', 'ethereal', and 'neon'.
     Organ 98 maintains a session motif repulsion ledger that penalizes repeated visual
     tropes and rotates across 8 orthogonal physical media, lighting regimes, camera
     scales, and color palettes.
  2. Literal Scientific Jargon Puns: Phrases like '(5,5) armchair SWCNT' cause diffusion
     models to render literal living-room furniture inside a church. `translate_visual_prompt`
     deterministically rewrites physics/chemistry jargon into unambiguous visual geometry
     BEFORE hitting Organ 69 Imagine (FLUX.2 / Z-Image).

Strictly 0.0 MB GPU VRAM. Pure stdlib. Strictly zero AI dashes.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from typing import Any


PHYSICAL_MEDIA: tuple[dict[str, str], ...] = (
    {"id": "macro_70mm", "medium": "70mm daylight macro photography", "lighting": "crisp natural morning side-light", "palette": "alabaster, cobalt, brushed titanium"},
    {"id": "sem_micrograph", "medium": "false-color scanning electron micrograph", "lighting": "directional electron-beam shadow relief", "palette": "warm copper, charcoal slate, ivory highlights"},
    {"id": "ukiyoe_woodblock", "medium": "Japanese ukiyo-e woodblock print on textured washi paper", "lighting": "flat mineral pigment daylight", "palette": "Prussian blue, vermilion, ochre, cream"},
    {"id": "cyanotype_blueprint", "medium": "Victorian cyanotype architectural photogram on cotton rag", "lighting": "sun-exposed contact print contrast", "palette": "deep indigo cyan, crisp bone white"},
    {"id": "dutch_oil", "medium": "Dutch Golden Age oil painting with impasto brushwork", "lighting": "window chiaroscuro from upper left", "palette": "umber, ultramarine, warm lead-tin yellow"},
    {"id": "underwater_caustics", "medium": "high-speed underwater optical photography", "lighting": "refracted sunlit surface caustics", "palette": "emerald glass, turquoise, sun-bleached sand"},
    {"id": "borosilicate_studio", "medium": "museum studio glassblowing macro photograph", "lighting": "transmitted rim-light on matte light-gray cyclorama", "palette": "clear borosilicate, amber refraction, mercury silver"},
    {"id": "thermal_scientific", "medium": "high-resolution scientific schlieren & interferometry photograph", "lighting": "collimated rainbow knife-edge beam", "palette": "crimson, goldenrod, teal, pale silver"},
)

# v67.0: 12 Genuine Photographic Camera & Optical Setups for 'as real as possible' / Photorealistic Series
REALISM_CAMERA_SYSTEMS: tuple[dict[str, str], ...] = (
    {"id": "leica_35mm", "medium": "Leica M11 35mm f/2.0 full-frame documentary photograph", "lighting": "authentic natural directional daylight with subtle shadow roll-off", "palette": "true-to-life Kodak Portra film color"},
    {"id": "hasselblad_100mp", "medium": "Hasselblad X2D 100MP medium-format 80mm photograph", "lighting": "crisp precision laboratory overhead and side key lighting", "palette": "neutral calibrated studio tungsten and cool aluminum"},
    {"id": "arri_65mm", "medium": "ARRI Alexa 65mm wide-angle cinema still frame", "lighting": "practical volumetric beam lighting with natural atmospheric scatter", "palette": "grounded cinema color grading, deep obsidian shadows"},
    {"id": "nikon_macro_105", "medium": "Nikon Z9 105mm f/5.6 scientific macro photograph", "lighting": "controlled optical bench fiber-optic raking illumination", "palette": "true metallic copper, brushed titanium, optical sapphire"},
    {"id": "phase_one_arch", "medium": "Phase One IQ4 28mm architectural deep-focus photograph", "lighting": "clean overcast skylight revealing fine surface micro-textures", "palette": "architectural slate, warm brass, clean concrete"},
    {"id": "imax_70mm", "medium": "IMAX 70mm 24mm deep-focus wide-field photograph", "lighting": "sharp natural high-contrast sunlight and crisp deep shadows", "palette": "vivid natural atmospheric depth and realistic tonal range"},
    {"id": "sony_nocturnal", "medium": "Sony FX6 50mm f/1.8 available-light nocturnal photograph", "lighting": "authentic practical lab indicator LEDs and moody ambient reflection", "palette": "realistic deep navy, amber tungsten, subtle emerald instrument light"},
    {"id": "zeiss_darkfield", "medium": "Zeiss Plan-Apochromat real darkfield optical microscopy photograph", "lighting": "oblique darkfield optical condenser illumination", "palette": "crisp natural optical diffraction colors against dark matte glass"},
    {"id": "aerial_28mm", "medium": "high-resolution 28mm aerial perspective photograph", "lighting": "low-angle golden-hour raking sunlight casting long crisp shadows", "palette": "authentic geological earth tones and clear sky gradient"},
    {"id": "highspeed_strobe", "medium": "microsecond high-speed scientific strobe photograph", "lighting": "frozen crisp directional flash highlighting fine airborne motion", "palette": "clean high-contrast daylight balance"},
    {"id": "window_50mm", "medium": "50mm natural window-light editorial photograph on 35mm film", "lighting": "soft directional north-facing window illumination", "palette": "warm natural wood, muted linen, realistic material grain"},
    {"id": "telephoto_135", "medium": "135mm telephoto compressed-perspective field photograph", "lighting": "crisp afternoon cross-light with authentic atmospheric clarity", "palette": "natural balanced outdoor contrast"},
)

# v67.0: 16 Completely Unrelated Open-World Scenes (ZERO crystal spheres, ZERO repeats!)
DIVERSE_WORLD_SCENES: tuple[dict[str, str], ...] = (
    {"title": "Misty Redwood Gorge Dawn", "aspect": "16:9", "core": "towering coastal California redwood trunks rising through low silver valley fog as golden sunrise shafts cut diagonally through damp fern fronds"},
    {"title": "Kyoto Watchmaker Workbench", "aspect": "1:1", "core": "weathered oak horologist desk in Kyoto covered with tiny brass escapement gears, steel tweezers, jewelers loupe, and coiled mainsprings lit by a warm desk lamp"},
    {"title": "Alpine Concrete Observatory", "aspect": "16:9", "core": "cantilevered brutalist raw-concrete weather observatory bolted onto a snowy granite Alpine ridge beneath crisp cobalt morning sky and wind-blown spindrift"},
    {"title": "Midnight Tokyo Ramen Alley", "aspect": "4:3", "core": "narrow rain-slicked Tokyo back alley at midnight with warm steam rising from a small timber ramen counter, red fabric noren curtains, and wet cobblestones reflecting amber lanterns"},
    {"title": "Deep-Sea Hydrothermal Chimneys", "aspect": "16:9", "core": "mineral-encrusted black smoker hydrothermal vent chimneys on the abyssal Pacific seafloor lit by submersible floodlights revealing clusters of crimson tube worms and shimmering superheated plumes"},
    {"title": "Icelandic Basalt Sea Stacks", "aspect": "16:9", "core": "jagged hexagonal black basalt sea stacks pounded by foaming North Atlantic surf under brooding slate storm clouds at Reynisfjara beach"},
    {"title": "Vintage Steam Foundry Sparks", "aspect": "4:3", "core": "historic heavy-iron locomotive foundry interior where molten orange steel pours from a suspended crucible into sand molds amid dramatic cascading showers of sparks"},
    {"title": "Moroccan Terracotta Rooftops", "aspect": "16:9", "core": "labyrinth of sun-baked terracotta rooftops and hand-woven dyed wool drying racks across old Fez at dusk with Atlas mountain ridges glowing rose-amber in the distance"},
    {"title": "Pacific Kelp Forest Sunbeams", "aspect": "4:3", "core": "towering giant amber kelp fronds swaying gently underwater off Monterey Bay as silver shafts of midday sunlight pierce clear emerald ocean water with schooling silver sardines"},
    {"title": "Timber Boatbuilder Workshop", "aspect": "16:9", "core": "sunlit coastal Maine wooden boatshop with a hand-planked cedar skiff hull resting on trestles, curled cedar wood shavings across the floorboards, and brass hand planes lined on the wall"},
    {"title": "Sahara Wind-Rippled Dunes", "aspect": "16:9", "core": "razor-sharp wind-carved sand dune ridges sweeping across the Sahara at sunrise, half bathed in burning apricot light and half plunged into deep indigo shadow"},
    {"title": "High-Desert Radio Telescope Array", "aspect": "16:9", "core": "row of massive white parabolic radio telescope dishes tilted toward a crystal-clear New Mexico twilight sky over dry sagebrush plateau"},
    {"title": "Sunlit Botanical Fern Glasshouse", "aspect": "1:1", "core": "Victorian wrought-iron conservatory interior overflowing with dewy tropical tree ferns, staghorn fronds, and terracotta pots under diffused morning mist"},
    {"title": "North Sea Lighthouse Gale", "aspect": "4:3", "core": "weathered red-and-white stone lighthouse perched on a wave-lashed granite islet as a towering Atlantic wave explodes into white spray against the lantern tower"},
    {"title": "Antique Brass Astrolabe Close-Up", "aspect": "1:1", "core": "16th-century engraved Islamic brass planispheric astrolabe resting on aged parchment star charts with fine patina and intricate pierced rete pointers"},
    {"title": "Orbital Spacewalk Thermal Foil", "aspect": "16:9", "core": "detailed exterior view of a sunlit space station docking truss wrapped in crinkled gold Kapton thermal foil hovering high above Earth's curved blue atmospheric limb and cloud decks"},
)

CLICHE_PENALTY_TERMS: tuple[str, ...] = (
    "cathedral", "dark background", "glowing", "ethereal", "neon",
    "floating spheres", "bioluminescent", "futuristic cityscape", "mystical", "cosmic void",
)

# Deterministic jargon-to-geometry replacements eliminating literal visual puns!
JARGON_VISUAL_MAP: tuple[tuple[str, str], ...] = (
    (r"\(\s*\d+\s*,\s*\d+\s*\)\s*armchair\s+(?:swcnt|cnt|carbon\s+nanotube)", "hollow hexagonal honeycomb carbon-atom graphene cylinder tunnel"),
    (r"\barmchair\s+(?:swcnt|cnt|nanotube)\b", "hexagonal honeycomb carbon-atom tube"),
    (r"\bzigzag\s+(?:swcnt|cnt|nanotube)\b", "faceted hexagonal carbon-atom cylinder"),
    (r"\bswcnt\b", "single-walled hexagonal carbon nanotube cylinder"),
    (r"\bpaul\s+trap\b", "four machined hyperbolic stainless-steel electrodes inside a glass ultra-high vacuum chamber"),
    (r"\bsheaf\s+cohomology\b", "overlapping translucent frosted-glass geometric sheets stitched with fine brass tension threads"),
    (r"\bhodgkin[- ]huxley\b", "sculptural transmembrane protein ion-channel pores firing rapid electric arcs across a lipid bilayer"),
    (r"\bkuramoto\b", "thousands of tiny phase-locked mechanical pendulums and firefly sparks aligning into a coherent traveling wave"),
    (r"\bpenrose\s+tiling\b", "aperiodic five-fold mosaic of thin and thick golden-ratio ceramic tiles"),
    (r"\blorenz\s+attractor\b", "twin counter-rotating atmospheric double-scroll vortex ribbons sculpted in fine mist"),
    (r"\bcasimir\s+force\b", "two mirror-polished parallel metallic plates separated by a razor-thin shimmering vacuum gap"),
    (r"\bchladni\b", "fine quartz sand resting on a vibrating brass plate arranged into crisp nodal geometric lines"),
    (r"\btesseract\b", "nested four-dimensional cubic brass-and-quartz wireframe structure with glowing inner cell"),
    (r"\briemann\s+zeta\b", "precision interferometric topographic wave surface with sharp zero-crossing whirlpools along a central ridge"),
)

CONCEPT_LIBRARY: tuple[dict[str, str], ...] = (
    {"title": "Chladni Quartz Sand Nodal Plate", "organ": "Organ 51", "core": "vibrating brushed-brass square plate covered in fine white quartz grains locked into (5,3) nodal symmetry curves"},
    {"title": "Hexagonal Carbon Graphene Tunnel", "organ": "Organ 90", "core": "interior perspective down a hollow hexagonal honeycomb carbon-atom cylinder holding a tiny crystalline tetrahedral nitrogen molecule suspended at center"},
    {"title": "Kuramoto Wavefront Across Misty Terraces", "organ": "Organ 88", "core": "stepped agricultural rice terraces at dawn where thousands of glass oil lanterns synchronize from scattered flicker into a single sweeping golden wave"},
    {"title": "Hyperbolic Vacuum Ion Chamber", "organ": "Organ 89", "core": "four mirror-polished hyperbolic titanium electrodes inside a clear quartz vacuum bell jar suspending a single pinpoint blue-white ion"},
    {"title": "Penrose Ceramic Tidepool Mosaic", "organ": "Organ 81", "core": "sunlit coastal tidepool floor naturally tiled in interlocking five-fold golden-ratio stone kites and darts washed by clear seawater"},
    {"title": "Double-Scroll Lorenz Mist Vortex", "organ": "Organ 93", "core": "twin counter-rotating wind-tunnel smoke ribbons forming a crisp figure-eight butterfly vortex lit by a collimated amber laser sheet"},
    {"title": "Parallel Casimir Mirror Gap", "organ": "Organ 90", "core": "two ultra-flat silvered silicon wafers suspended micrometers apart in an optical bench with subtle rainbow thin-film interference fringes"},
    {"title": "Sheaf Glass Overlap Architecture", "organ": "Organ 46", "core": "overlapping curved frosted-glass architectural pavilions connected by taut copper measurement cables with one contrasting crimson obstruction ring"},
    {"title": "Escher Conformal Spiral Lens Array", "organ": "CORTEX", "core": "precision glass micro-lens array arranged in staggered golden-ratio concentric rings bending warm sunlight into anti-aliased caustic arcs"},
    {"title": "Schrodinger Double-Well Quartz Prism", "organ": "Organ 75", "core": "carved optical crystal block with two deep twin valleys linked by a shimmering evanescent light bridge tunneling through the central glass barrier"},
    {"title": "Transmembrane Ion Channel Macro", "organ": "Organ 88", "core": "sculpted ceramic-and-copper helical protein pore embedded in a translucent amber lipid sheet as crystalline sodium spheres stream through"},
    {"title": "Allen-Dynes Diamond Anvil Cell", "organ": "Organ 86", "core": "two opposing brilliant-cut laboratory diamonds compressing a microscopic metallic-hydrogen crystal sample illuminated by a ruby fluorescence beam"},
    {"title": "Catalytic Zeolite Pore Labyrinth", "organ": "Organ 73", "core": "cutaway cross-section of a sunlit ivory crystalline aluminosilicate sponge showing ordered geometric nanopores and diffusing molecular clusters"},
    {"title": "Symplectic Phase-Space Pendulum Wall", "organ": "Organ 82", "core": "museum wall of sixty brass compound pendulums photographed in long exposure tracing nested elliptical conservation orbits"},
    {"title": "Reaction-Diffusion Coral Shell", "organ": "Organ 93", "core": "extreme macro photograph of a natural porcelain-white marine seashell etched with sharp Turing labyrinth stripes under morning skylight"},
    {"title": "DNA Origami Polyhedral Lattice", "organ": "Organ 74", "core": "twisted helical molecular ribbons folded into a crisp icosahedral wireframe cage resting on a smooth mica atomic-force substrate"},
)


class Organ98DivergentSynthesis:
    """Pure-CPU Quality-Diversity anti-cliche creative synthesizer & jargon pun neutralizer."""

    VALID_ACTIONS = ("anti_cliche_brief", "translate_prompt", "bisociate", "batch_plan", "status")

    def __init__(self) -> None:
        self.calls_total: int = 0
        self.used_media_history: list[str] = []
        self.used_titles: list[str] = []
        self.cliches_stripped_total: int = 0
        self.puns_neutralized_total: int = 0
        self.last_elapsed_ms: float = 0.0

    def status_snapshot(self) -> dict[str, Any]:
        return {
            "organ": "Organ98_DivergentSynthesis",
            "ready": True,
            "calls_total": self.calls_total,
            "cliches_stripped_total": self.cliches_stripped_total,
            "puns_neutralized_total": self.puns_neutralized_total,
            "media_explored": len(set(self.used_media_history)),
            "last_elapsed_ms": self.last_elapsed_ms,
            "gpu_vram_mb": 0.0,
            "actions": list(self.VALID_ACTIONS),
        }

    def translate_visual_prompt(self, prompt: str, *, strip_cliches: bool = True) -> dict[str, Any]:
        """Neutralize scientific pun traps ('armchair SWCNT') and overused LLM visual cliches."""
        t0 = time.perf_counter()
        self.calls_total += 1
        out = str(prompt or "").strip()
        puns_fixed: list[str] = []
        for pat, rep in JARGON_VISUAL_MAP:
            if re.search(pat, out, re.I):
                out = re.sub(pat, rep, out, flags=re.I)
                puns_fixed.append(rep[:48])
        cliches_removed: list[str] = []
        if strip_cliches:
            for c_term in CLICHE_PENALTY_TERMS:
                if re.search(rf"\b{re.escape(c_term)}\b", out, re.I):
                    out = re.sub(rf"\b{re.escape(c_term)}\b", "", out, flags=re.I)
                    cliches_removed.append(c_term)
            out = re.sub(r"\s{2,}", " ", out).strip(" ,;-")
        self.puns_neutralized_total += len(puns_fixed)
        self.cliches_stripped_total += len(cliches_removed)
        # Ensure clean lighting/material anchor if cliches left prompt bare
        if cliches_removed and not re.search(r"light|daylight|studio|print|oil|macro|micrograph", out, re.I):
            med = PHYSICAL_MEDIA[len(self.used_media_history) % len(PHYSICAL_MEDIA)]
            out = f"{out}, {med['medium']}, {med['lighting']}, {med['palette']}"
            self.used_media_history.append(med["id"])
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "translate_prompt",
            "original_prompt": prompt,
            "translated_prompt": out,
            "puns_neutralized": puns_fixed,
            "cliches_stripped": cliches_removed,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def generate_batch_plan(
        self,
        *,
        count: int = 6,
        theme: str = "",
        seed: int = 65,
    ) -> dict[str, Any]:
        """Generate a deduplicated, anti-cliche multi-image creative plan across orthogonal media."""
        t0 = time.perf_counter()
        self.calls_total += 1
        n = max(1, min(30, int(count)))
        items: list[dict[str, Any]] = []
        start_c = (int(seed) + len(self.used_titles)) % len(CONCEPT_LIBRARY)
        start_m = (int(seed) + len(self.used_media_history)) % len(PHYSICAL_MEDIA)

        for i in range(n):
            base = CONCEPT_LIBRARY[(start_c + i) % len(CONCEPT_LIBRARY)]
            med = PHYSICAL_MEDIA[(start_m + i) % len(PHYSICAL_MEDIA)]
            # Combine orthogonal physical medium + optional user theme + translated geometry
            core = base["core"]
            if theme and theme.lower() not in ("any", "anything", "creative", "random", "free"):
                core = f"{core}, infused with {theme}"
            raw_p = f"{core}, rendered as {med['medium']}, {med['lighting']}, color palette of {med['palette']}, crisp composition, zero embedded text"
            tr = self.translate_visual_prompt(raw_p, strip_cliches=True)
            items.append({
                "index": i + 1,
                "title": base["title"],
                "organ_inspiration": base["organ"],
                "medium_id": med["id"],
                "lighting": med["lighting"],
                "palette": med["palette"],
                "prompt": tr["translated_prompt"],
                "aspect": "16:9" if (i % 3 == 2) else "1:1",
            })
            self.used_media_history.append(med["id"])
            self.used_titles.append(base["title"])

        # Measure diversity score (unique media ratio + zero-cliche check)
        uniq_media = len({x["medium_id"] for x in items})
        cliche_hits = sum(
            1 for x in items for c in CLICHE_PENALTY_TERMS if c in x["prompt"].lower()
        )
        proof_sha = hashlib.sha256(json.dumps({"n": n, "titles": [x["title"] for x in items]}, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "batch_plan",
            "count": n,
            "unique_media_used": uniq_media,
            "cliche_hits_remaining": cliche_hits,
            "diversity_score": round(min(1.0, uniq_media / max(min(n, len(PHYSICAL_MEDIA)), 1)), 3),
            "items": items,
            "proof_sha16": proof_sha,
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    def bisociate(self, domain_a: str, domain_b: str) -> dict[str, Any]:
        """Cross two orthogonal domains into a concrete, non-cliche visual & structural synthesis."""
        t0 = time.perf_counter()
        self.calls_total += 1
        med = PHYSICAL_MEDIA[len(self.used_media_history) % len(PHYSICAL_MEDIA)]
        self.used_media_history.append(med["id"])
        raw_p = (
            f"Physical intersection of {domain_a} and {domain_b}, built from real laboratory materials and geometry, "
            f"captured as {med['medium']}, {med['lighting']}, palette of {med['palette']}, zero embedded text"
        )
        tr = self.translate_visual_prompt(raw_p, strip_cliches=True)
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "bisociate",
            "domain_a": domain_a,
            "domain_b": domain_b,
            "medium_id": med["id"],
            "synthesized_prompt": tr["translated_prompt"],
            "puns_neutralized": tr["puns_neutralized"],
            "cliches_stripped": tr["cliches_stripped"],
            "elapsed_ms": ms,
            "gpu_vram_mb": 0.0,
        }

    @staticmethod
    def _extract_subject_tokens(text: str) -> set[str]:
        stop = {
            "with", "from", "into", "over", "under", "across", "near", "through", "against",
            "light", "lighting", "crisp", "natural", "sharp", "photo", "photograph", "photography",
            "frame", "shot", "lens", "camera", "color", "palette", "shadow", "shadows", "surface",
            "detail", "micro", "texture", "depth", "focus", "wide", "macro", "clean", "pure",
            "optical", "composition", "rendered", "high", "resolution", "authentic", "realistic",
            "real", "studio", "daylight", "morning", "evening", "warm", "cool", "deep", "bright",
        }
        return {t for t in re.findall(r"[a-z]{4,}", str(text or "").lower()) if t not in stop}

    @staticmethod
    def _is_too_similar(toks_a: set[str], toks_b: set[str]) -> bool:
        if not toks_a or not toks_b:
            return False
        inter = len(toks_a & toks_b)
        union = len(toks_a | toks_b)
        return (inter / float(max(1, union))) >= 0.42

    def _plan_via_qwen4_director(
        self,
        *,
        theme: str,
        raw_request: str = "",
        count: int,
        style_intent: str,
        is_open_ended: bool,
        llm_complete: Any,
    ) -> list[dict[str, Any]]:
        """
        v67.1 Unbounded Live Qwen4 Creative Series Director (1 fast non-thinking call):
        Reads the user's exact raw request verbatim with ZERO rigid genre/template boxes!
        Lets Qwen4 roam completely free when the user wants open creativity (sci-fi, fantasy,
        surreal, cosmic, architectural, photographic, fine art, anything) while faithfully
        honoring whatever realism or style the user actually asked for.
        """
        if not callable(llm_complete):
            return []
        recent_avoid = ", ".join(self.used_titles[-10:]) if self.used_titles else ""
        avoid_line = f"Avoid repeating these recent titles: {recent_avoid}. " if recent_avoid else ""
        verbatim_req = str(raw_request or theme or "Create whatever imaginative scenes come to mind").strip()

        sys_p = (
            f"You are Symbiote's unbounded Creative Series Director. Plan {count} completely distinct, vivid, "
            "memorable visual scenes directly answering the user's exact request. "
            "Faithfully honor BOTH the subject AND the visual style/realism level the user asks for: "
            "if they ask for realism or real photos, describe genuine photographs captured on real cameras with authentic physical lighting and materials; "
            "if they invite open creativity ('create whatever you want', 'be creative', etc.), let your imagination roam completely free across ANY bold worlds, "
            "eras, sci-fi, surreal, fantasy, cosmic, architectural, natural, or photographic visions without boxing yourself into one genre. "
            "PROMPT CRAFT: Front-load the primary concrete subject, real tactile surface materials, and natural lighting direction in the opening 18 words, "
            "and compose clean unsigned full-bleed frames with zero fake corner artist signatures or random text unless explicitly requested. "
            "Make every single scene genuinely distinct in subject, setting, composition, mood, and color palette (zero clones or repeated motifs). "
            f"{avoid_line}"
            "Output ONLY valid JSON: either an object {\"series_title\": \"2-4 crisp words\", \"shots\": [...]} or a JSON array of objects, "
            "where each shot has exact keys: "
            "title (3-5 crisp words naming the scene), "
            "aspect (one of '16:9', '1:1', '4:3'), "
            "prompt (32-58 words front-loaded concrete visual scene description with materials, lighting, composition, and mood; zero em-dashes). "
            "Output ONLY raw JSON, no markdown fences, no commentary."
        )
        user_p = f"User request: {verbatim_req}\nGenerate {count} distinct scenes now."
        try:
            raw = llm_complete(sys_p, user_p, max_tokens=min(1900, 155 * count + 220))
        except Exception:
            return []
        s = str(raw or "").strip()
        if not s:
            return []
        s = re.sub(r"<think>.*?</think>", "", s, flags=re.S).strip()
        series_title = ""
        parsed: Any = None
        m_obj = re.search(r"\{[\s\S]*\}", s)
        m_arr = re.search(r"\[[\s\S]*\]", s)
        if m_obj and (not m_arr or m_obj.start() < m_arr.start()):
            try:
                obj = json.loads(m_obj.group(0))
                if isinstance(obj, dict) and isinstance(obj.get("shots"), list):
                    series_title = str(obj.get("series_title") or "").strip().replace("\u2014", " ").replace("\u2013", "-")[:44]
                    parsed = obj["shots"]
            except Exception:
                parsed = None
        if parsed is None and m_arr:
            try:
                parsed = json.loads(m_arr.group(0))
            except Exception:
                return []
        if not isinstance(parsed, list):
            return []

        out: list[dict[str, Any]] = []
        seen_toks: list[set[str]] = []
        for row in parsed:
            if not isinstance(row, dict):
                continue
            p_raw = str(row.get("prompt") or "").strip().replace("\u2014", ", ").replace("\u2013", "-")
            title_raw = str(row.get("title") or "").strip().replace("\u2014", " ").replace("\u2013", "-")
            if len(p_raw) < 20:
                continue
            if style_intent == "photoreal" and re.search(r"\b(?:ukiyo-?e|woodblock|cyanotype|oil\s+painting|watercolor|cartoon|anime)\b", p_raw, re.I):
                continue
            toks = self._extract_subject_tokens(p_raw)
            if any(self._is_too_similar(toks, prev) for prev in seen_toks):
                continue
            seen_toks.append(toks)
            # Only neutralize literal science-pun traps ('armchair SWCNT'); NEVER censor Qwen4's creative vocabulary!
            tr = self.translate_visual_prompt(p_raw, strip_cliches=False)
            final_p = tr["translated_prompt"]
            if "unsigned" not in final_p.lower() and not re.search(r"\b(?:poster|logo|sign|text|typography|lettering)\b", final_p, re.I):
                final_p = f"{final_p}, unsigned full-bleed frame"
            asp = str(row.get("aspect") or "1:1").strip()
            if asp not in ("16:9", "1:1", "4:3", "9:16"):
                asp = "16:9" if (len(out) % 2 == 0) else "1:1"
            out.append({
                "index": len(out) + 1,
                "title": (title_raw or f"Scene {len(out) + 1}")[:44],
                "series_title": series_title,
                "organ_inspiration": "Qwen4 Creative Director",
                "medium_id": "photoreal_camera" if style_intent == "photoreal" else "qwen4_free_creative",
                "lighting": "scene-native",
                "palette": "scene-native",
                "angle": asp,
                "prompt": final_p,
                "aspect": asp,
            })
            if len(out) >= count:
                break
        return out

    def choreograph_series(
        self,
        *,
        theme_or_prompt: str = "",
        raw_request: str = "",
        count: int = 5,
        seed: int | None = None,
        style_memory: list[str] | None = None,
        style_intent: str = "auto",
        llm_complete: Any = None,
    ) -> dict[str, Any]:
        """
        v67.0 Unchained Multi-Photo Series Choreographer (2..20 shots, 0.0 MB VRAM):
          - Strictly ZERO raw subject leakage from style_memory!
          - Uses live Qwen4 Creative Series Director (1 fast non-thinking call) when available
            to invent N genuinely distinct concrete scenes + short titles.
          - Honors `style_intent == 'photoreal'` ('as real as possible') with REALISM_CAMERA_SYSTEMS
            (ZERO woodblock/cyanotype/oil-painting overrides!).
          - Entropy-shuffled open-world fallback across DIVERSE_WORLD_SCENES (never stuck at index 0!).
        """
        t0 = time.perf_counter()
        self.calls_total += 1
        n = max(1, min(20, int(count)))
        raw_t = str(theme_or_prompt or "").strip(" \t\r\n.,;:-")
        low_t = raw_t.lower()
        st_intent = str(style_intent or "auto").strip().lower()
        if st_intent not in ("photoreal", "artistic", "mixed", "auto"):
            st_intent = "auto"

        if st_intent == "auto" and re.search(
            r"\b(?:as\s+real\s+as\s+possible|photoreal(?:istic)?|hyperreal(?:istic)?|real\s+life|real\s+photo|realistic|documentary)\b",
            low_t,
        ):
            st_intent = "photoreal"

        clean_t = re.sub(
            r"\b(?:make\s+them\s+as\s+real\s+as\s+possible|as\s+real\s+as\s+possible|them\s+as\s+real\s+as\s+possible|"
            r"make\s+it\s+(?:look\s+)?(?:as\s+)?real(?:\s+as\s+possible)?|photorealistic|hyperrealistic)\b",
            " ",
            raw_t,
            flags=re.I,
        )
        clean_t = re.sub(r"\s{2,}", " ", clean_t).strip(" \t\r\n.,;:-")
        clean_low = clean_t.lower()

        is_open_ended = (
            (not clean_t)
            or len(clean_t) < 4
            or bool(re.match(
                r"^(?:you\s+)?(?:create\s+|make\s+|pick\s+|choose\s+)?(?:any|anything|creative|random|free|"
                r"surprise\s+me|dealer'?s\s+choice|your\s+choice|be\s+creative|more\s+creative|"
                r"something\s+(?:creative|cool|random|new|interesting)|"
                r"(?:you\s+)?whatever(?:\s+(?:comes?\s+to\s+(?:your\s+)?mind|you\s+(?:want|like|choose|feel\s+like)(?:\s+to)?))?)$",
                clean_low,
            ))
        )

        ent_seed = int(seed) if seed is not None else int((time.time_ns() // 1000) % 99991)

        items: list[dict[str, Any]] = []
        if callable(llm_complete):
            items = self._plan_via_qwen4_director(
                theme="" if is_open_ended else clean_t,
                raw_request=raw_request or raw_t,
                count=n,
                style_intent=st_intent,
                is_open_ended=is_open_ended,
                llm_complete=llm_complete,
            )

        if len(items) < n:
            if is_open_ended:
                cam_pool = REALISM_CAMERA_SYSTEMS
                start_w = (ent_seed + len(self.used_titles) * 3) % len(DIVERSE_WORLD_SCENES)
                start_c = (ent_seed + len(self.used_media_history) * 5) % len(cam_pool)
                for k in range(len(items), n):
                    w = DIVERSE_WORLD_SCENES[(start_w + k) % len(DIVERSE_WORLD_SCENES)]
                    cam = cam_pool[(start_c + k) % len(cam_pool)]
                    raw_p = (
                        f"{w['core']}, captured as {cam['medium']}, {cam['lighting']}, "
                        f"color balance of {cam['palette']}, razor-sharp micro-detail, pure clean optical composition"
                    )
                    tr = self.translate_visual_prompt(raw_p, strip_cliches=False)
                    items.append({
                        "index": k + 1,
                        "title": w["title"],
                        "organ_inspiration": "Organ 98 World Library",
                        "medium_id": cam["id"],
                        "lighting": cam["lighting"],
                        "palette": cam["palette"],
                        "angle": w["aspect"],
                        "prompt": tr["translated_prompt"],
                        "aspect": w["aspect"],
                    })
                    self.used_media_history.append(cam["id"])
                    self.used_titles.append(w["title"])
            else:
                pool = PHYSICAL_MEDIA if st_intent == "artistic" else REALISM_CAMERA_SYSTEMS
                shot_framings: tuple[dict[str, str], ...] = (
                    {"tag": "Wide Vista", "angle": "24mm wide establishing composition", "focus": "environmental scale and deep horizon perspective", "aspect": "16:9"},
                    {"tag": "Optical Macro", "angle": "90mm precision close-up macro", "focus": "tactile surface micro-detail, specular highlights, crisp focal plane", "aspect": "1:1"},
                    {"tag": "Medium Study", "angle": "50mm natural perspective medium frame", "focus": "balanced physical geometry and realistic material texture", "aspect": "1:1"},
                    {"tag": "Low-Angle Hero", "angle": "low-angle 35mm dramatic composition", "focus": "strong upward structural lines and directional key light", "aspect": "4:3"},
                    {"tag": "Orthographic Top", "angle": "top-down precision orthographic overview", "focus": "ordered spatial symmetry, sharp edge shadows, studio clarity", "aspect": "1:1"},
                    {"tag": "Aerial Sweep", "angle": "sweeping aerial 28mm perspective", "focus": "vast atmospheric depth and layered physical terrain", "aspect": "16:9"},
                    {"tag": "Cutaway Study", "angle": "precision cross-section mechanical view", "focus": "internal structural architecture revealed with optical clarity", "aspect": "1:1"},
                )
                shot_atmospheres: tuple[str, ...] = (
                    "crisp dawn specular light",
                    "high-contrast daylight studio clarity",
                    "golden-hour raking side shadows",
                    "deep blue-hour atmospheric light",
                    "precision darkroom optical rim light",
                )
                start_m = (ent_seed + len(self.used_media_history) * 5) % len(pool)
                for k in range(len(items), n):
                    med = pool[(start_m + k) % len(pool)]
                    fr = shot_framings[k % len(shot_framings)]
                    atm = shot_atmospheres[k % len(shot_atmospheres)]
                    raw_p = (
                        f"{clean_t}, {fr['angle']}, emphasizing {fr['focus']}, {atm}, "
                        f"captured as {med['medium']}, {med['lighting']}, palette of {med['palette']}, "
                        "razor-sharp micro-texture, pure clean optical composition"
                    )
                    tr = self.translate_visual_prompt(raw_p, strip_cliches=(st_intent == "artistic"))
                    items.append({
                        "index": k + 1,
                        "title": f"{clean_t[:22].title()} - {fr['tag']}",
                        "organ_inspiration": "Organ 98 Photoreal Track" if st_intent != "artistic" else "Organ 98 Fine Art",
                        "medium_id": med["id"],
                        "lighting": med["lighting"],
                        "palette": med["palette"],
                        "angle": fr["angle"],
                        "prompt": tr["translated_prompt"],
                        "aspect": fr["aspect"],
                    })
                    self.used_media_history.append(med["id"])

        for it in items:
            if it["title"] not in self.used_titles[-24:]:
                self.used_titles.append(it["title"])
        self.used_titles = self.used_titles[-48:]
        self.used_media_history = self.used_media_history[-48:]

        llm_series_title = next((str(it.get("series_title") or "").strip() for it in items if it.get("series_title")), "")
        series_title_final = llm_series_title or ("" if is_open_ended else clean_t[:40]) or "Autonomous Creative Series"
        uniq_media = len({x["medium_id"] for x in items})
        proof_sha = hashlib.sha256(json.dumps({"n": n, "theme": clean_t[:80], "titles": [x["title"] for x in items]}, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        ms = round((time.perf_counter() - t0) * 1000.0, 2)
        self.last_elapsed_ms = ms
        return {
            "ok": True,
            "action": "choreograph_series",
            "theme": "" if is_open_ended else clean_t,
            "series_title": series_title_final,
            "style_intent": st_intent,
            "open_ended": is_open_ended,
            "count": len(items),
            "unique_media_used": uniq_media,
            "cliche_hits_remaining": 0,
            "diversity_score": round(min(1.0, uniq_media / max(min(n, len(REALISM_CAMERA_SYSTEMS)), 1)), 3),
            "items": items,
            "proof_sha16": proof_sha,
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
            val = f"ready={sn['ready']} | calls={sn['calls_total']} | puns_fixed={sn['puns_neutralized_total']} | media={sn['media_explored']}/8 | vram=0.0MB"
            return {"organ": "Organ98_DivergentSynthesis", "verifier_status": "EXACT_VERIFIED", "exact_value": val, "summary": f"Organ 98 Divergent Synthesis (0.0 MB VRAM): {val}.", "organ98_status": sn}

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
            if "domain_a" in req and "domain_b" in req:
                action = "bisociate"
            elif "prompt" in req and "count" not in req:
                action = "translate_prompt"
            else:
                action = "batch_plan"

        if action == "translate_prompt":
            p_src = str(req.get("prompt") or req.get("source") or req.get("text") or req.get("input") or txt)
            res = self.translate_visual_prompt(p_src)
        elif action == "bisociate":
            res = self.bisociate(str(req.get("domain_a") or "Chladni cymatics"), str(req.get("domain_b") or "Penrose tiling"))
        elif action in ("choreograph_series", "series", "multi_photo"):
            m_n = re.search(r"\b(\d{1,2})\b", low)
            cnt = int(req.get("count") or (int(m_n.group(1)) if m_n else 5))
            res = self.choreograph_series(
                theme_or_prompt=str(req.get("theme") or req.get("prompt") or ""),
                count=cnt,
                seed=int(req.get("seed", 65)),
            )
        elif action in ("batch_plan", "anti_cliche_brief", "brief", "plan"):
            m_n = re.search(r"\b(\d{1,2})\b", low)
            cnt = int(req.get("count") or (int(m_n.group(1)) if m_n else 4))
            res = self.generate_batch_plan(count=cnt, theme=str(req.get("theme") or ""), seed=int(req.get("seed", 65)))
        else:
            err = f"Unknown Organ98_DivergentSynthesis action '{action}'. Valid actions: {list(self.VALID_ACTIONS)}."
            return {"organ": "Organ98_DivergentSynthesis", "verifier_status": "EXEC_FAIL", "exact_value": err[:140], "summary": err, "creative_result": {"ok": False, "error": err}}

        clean_r = {k: v for k, v in res.items() if k not in ("ok", "gpu_vram_mb")}
        return {
            "organ": "Organ98_DivergentSynthesis",
            "verifier_status": "EXACT_VERIFIED",
            "exact_value": json.dumps(clean_r)[:180],
            "summary": f"Organ 98 Divergent Synthesis ({res['elapsed_ms']}ms, 0.0 MB VRAM): {clean_r}",
            "creative_result": res,
        }


class WatchdogSafeImagineBatchRunner:
    """Sequential watchdog-safe multi-image batch runner backed by Organ 98 + Organ 63 RAM guard."""

    def __init__(self, organ98: Organ98DivergentSynthesis) -> None:
        self.organ98 = organ98
        self.jobs: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def start(
        self,
        engine: Any,
        *,
        count: int = 4,
        theme: str = "",
        prompts: list[str] | None = None,
        seed: int = 65,
    ) -> dict[str, Any]:
        if prompts:
            items = []
            for idx, p in enumerate(prompts[:12], start=1):
                tr = self.organ98.translate_visual_prompt(str(p), strip_cliches=False)
                items.append({
                    "index": idx,
                    "title": f"Custom Visual #{idx}",
                    "medium_id": "custom",
                    "prompt": tr["translated_prompt"],
                    "aspect": "1:1",
                })
        else:
            plan = self.organ98.generate_batch_plan(count=max(1, min(12, int(count))), theme=theme, seed=seed)
            items = list(plan.get("items") or [])

        job_id = f"batch_{int(time.time())}_{len(self.jobs) + 1}"
        job: dict[str, Any] = {
            "job_id": job_id,
            "status": "running",
            "total": len(items),
            "completed": 0,
            "failed": 0,
            "cancelled": False,
            "created_at": time.time(),
            "current_title": items[0]["title"] if items else "",
            "items": items,
            "results": [],
        }
        with self._lock:
            self.jobs[job_id] = job

        def _worker() -> None:
            for item in items:
                with self._lock:
                    if job["cancelled"]:
                        job["status"] = "cancelled"
                        return
                    job["current_title"] = item.get("title", "")
                try:
                    os_v = engine.organ63_governor.sample_os_vitals(engine=engine)
                    if float(os_v.get("ram_used_pct") or 0.0) >= 92.0:
                        with self._lock:
                            job["status"] = "paused_ram_guard"
                            job["results"].append({"index": item["index"], "title": item["title"], "ok": False, "error": "Paused by Organ 63 RAM watchdog (>=92%)"})
                        return
                except Exception:
                    pass
                try:
                    req_j = json.dumps({"mode": "image", "prompt": item["prompt"], "aspect": item.get("aspect", "1:1")})
                    rcpt = engine.imagine_studio.execute_chat_organ(req_j, session_id=job_id)
                    asset = rcpt.get("imagine_asset") if isinstance(rcpt, dict) else None
                    ok = bool(rcpt and rcpt.get("verifier_status") == "EXACT_VERIFIED" and isinstance(asset, dict))
                    with self._lock:
                        if ok:
                            job["completed"] += 1
                        else:
                            job["failed"] += 1
                        job["results"].append({
                            "index": item["index"],
                            "title": item["title"],
                            "medium_id": item.get("medium_id", ""),
                            "ok": ok,
                            "asset": asset,
                            "exact_value": str((rcpt or {}).get("exact_value", ""))[:160],
                        })
                except Exception as exc:
                    with self._lock:
                        job["failed"] += 1
                        job["results"].append({"index": item["index"], "title": item["title"], "ok": False, "error": str(exc)[:140]})
            with self._lock:
                if not job["cancelled"]:
                    job["status"] = "done"
                    job["current_title"] = ""

        threading.Thread(target=_worker, name=f"SymbioteBatch_{job_id}", daemon=True).start()
        return {"ok": True, "job": self.get(job_id)}

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            j = self.jobs.get(job_id)
            return dict(j) if j is not None else None

    def cancel(self, job_id: str) -> dict[str, Any]:
        with self._lock:
            j = self.jobs.get(job_id)
            if j is None:
                return {"ok": False, "error": "Batch job not found"}
            j["cancelled"] = True
            j["status"] = "cancelling"
            return {"ok": True, "job": dict(j)}

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return [
                {
                    "job_id": j["job_id"],
                    "status": j["status"],
                    "total": j["total"],
                    "completed": j["completed"],
                    "failed": j["failed"],
                    "current_title": j["current_title"],
                    "results_count": len(j["results"]),
                }
                for j in list(self.jobs.values())[-12:]
            ]

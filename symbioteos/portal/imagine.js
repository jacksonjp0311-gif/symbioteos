/* Symbiote Imagine Studio Frontend (Standalone + Embedded Organ 69 Chat-in-Flow)
 * Strictly zero interpolated onclick attributes (data-act + delegated addEventListener only).
 * Zero AI dashes anywhere.
 */
(function () {
  'use strict';

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function emitBio(evName, detail) {
    if (window.OrganismEventBus && typeof window.OrganismEventBus.emit === 'function') {
      window.OrganismEventBus.emit(evName, detail || {});
    }
  }

  async function readSSE(resp, onEvent) {
    const reader = resp.body.getReader();
    const dec = new TextDecoder('utf-8');
    let buf = '';
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      const blocks = buf.split('\n\n');
      buf = blocks.pop() || '';
      for (const blk of blocks) {
        const lines = blk.split('\n');
        let ev = 'message';
        const dataLines = [];
        for (const ln of lines) {
          if (ln.startsWith('event:')) ev = ln.slice(6).trim();
          else if (ln.startsWith('data:')) dataLines.push(ln.slice(5).trim());
        }
        if (dataLines.length) {
          try {
            onEvent(ev, JSON.parse(dataLines.join('\n')));
          } catch (_e) {
            onEvent(ev, { raw: dataLines.join('\n') });
          }
        }
      }
    }
  }

  const state = {
    mounted: false,
    rootEl: null,
    standalone: false,
    mode: 'image', // image, edit, video, storyboard
    routeProfile: 'auto', // auto, turbo, hero, cascade, leica, grid4, hires
    status: null,
    gallery: [],
    cast: [],
    filter: 'all',
    selectedAsset: null,
    refAssets: [],
    generating: false,
    progressPct: 0,
    livePreviewUrl: '',
    livePreviewStep: 0,
    livePreviewTotal: 0,
    livePreviewMode: 'TAE',
    liveDeltaK: null,
    liveOscSamples: [],
    liveGridItems: [],
    liveFkParticles: [],
    liveFkCollapsed: false,
    stageExpanded: false,
    compareSplit: false,
    comparePct: 50,
    liveCriticText: '',
    phaseText: 'Ready on Radeon 8060S (Alienware Photonic Apex v5.0)',
    activePipeStage: 'idle', // idle, director, lease, denoise, post, seal
    storyShots: [],
    installingPack: null,
    installNote: '',
  };

  function _drawPhotonicOscilloscope(canvas, samples) {
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const w = canvas.width || 240;
    const h = canvas.height || 44;
    ctx.clearRect(0, 0, w, h);
    ctx.fillStyle = 'rgba(2, 7, 18, 0.72)';
    ctx.fillRect(0, 0, w, h);
    // Subtle Alienware grid lines
    ctx.strokeStyle = 'rgba(0, 245, 196, 0.12)';
    ctx.lineWidth = 1;
    for (let gy = 1; gy <= 3; gy++) {
      const y = Math.round((h * gy) / 4) + 0.5;
      ctx.beginPath();
      ctx.moveTo(0, y);
      ctx.lineTo(w, y);
      ctx.stroke();
    }
    const pts = Array.isArray(samples) ? samples.slice(-24) : [];
    if (!pts.length) {
      ctx.fillStyle = 'rgba(94, 234, 212, 0.55)';
      ctx.font = '9px monospace';
      ctx.fillText('FFT SHARP / DELTA_K STANDBY', 8, h / 2 + 3);
      return;
    }
    const drawWave = (getVal, color, glow) => {
      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.7;
      ctx.shadowColor = glow;
      ctx.shadowBlur = 6;
      ctx.beginPath();
      const denom = Math.max(1, pts.length - 1);
      for (let i = 0; i < pts.length; i++) {
        const x = pts.length === 1 ? w * 0.5 : (i / denom) * (w - 10) + 5;
        const v = Math.max(0.02, Math.min(0.98, Number(getVal(pts[i]) || 0)));
        const y = h - 4 - v * (h - 8);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.restore();
    };
    drawWave((s) => s.sharp, '#00f5c4', 'rgba(0, 245, 196, 0.65)');
    drawWave((s) => Math.min(1, Number(s.dk || 0) * 1.4), '#38bdf8', 'rgba(56, 189, 248, 0.55)');
    const last = pts[pts.length - 1];
    ctx.fillStyle = '#99f6e4';
    ctx.font = '8.5px monospace';
    ctx.fillText(`SHARP ${Number(last.sharp || 0).toFixed(2)}`, 6, 10);
    ctx.fillStyle = '#bae6fd';
    ctx.fillText(`dK ${Number(last.dk || 0).toFixed(3)}`, w - 62, 10);
  }

  function shortPackTag(packId, asset) {
    if (asset && asset.route_profile === 'apex_hero_2k') return { label: 'APEX HERO 2K', cls: 'im-hero' };
    if (asset && asset.route_profile === 'apex_2k') return { label: 'APEX 2K', cls: 'hot' };
    if (asset && asset.fk_steering) return { label: 'FK-STEER SMC', cls: 'hot' };
    if (asset && asset.fourier_split) return { label: 'FOURIER SPLIT', cls: 'im-hero' };
    if (asset && asset.canvasdrift) return { label: 'CANVASDRIFT 2K', cls: 'neural' };
    if (asset && asset.cascade_4b_6b) return { label: 'CASCADE 4B->6B', cls: 'im-hero' };
    if (asset && asset.route_profile === 'leica') return { label: 'LEICA 35MM 6B', cls: 'optics' };
    if (asset && asset.grid_candidates && asset.grid_candidates.length) return { label: '4-UP SPECULATIVE', cls: 'hot' };
    const p = String(packId || '').toLowerCase();
    if (p.includes('chroma1')) return { label: 'PIXEL-PURE 0-VAE', cls: 'optics' };
    if (p.includes('z_image')) return { label: 'Z-IMAGE 6B HERO', cls: 'im-hero' };
    if (p.includes('klein_9b')) return { label: 'FLUX2 9B PRO', cls: 'im-hero' };
    if (p.includes('qwen_image')) return { label: 'QWEN-IMG 2.1 KV', cls: 'im-hero' };
    if (p.includes('wan22') && p.includes('turbo')) return { label: asset && asset.video_tae_fast ? 'WAN2.2 14s TAE' : 'WAN2.2 Q8 4-STEP', cls: 'cinema' };
    if (p.includes('ltx23') || p.includes('ltx2')) return { label: 'LTX-2.3 AV 22B', cls: 'cinema' };
    if (p.includes('hyperflow')) return { label: 'HYPERFLOW AV', cls: 'cinema' };
    if (p.includes('wan22')) return { label: 'WAN2.2 VIDEO', cls: 'cinema' };
    if (p.includes('esrgan') || p.includes('ultrasharp') || p.includes('seedvr')) return { label: 'NEURAL SR', cls: 'neural' };
    if (p.includes('flux2')) return { label: 'FLUX2 4B TURBO', cls: 'hot' };
    return { label: p ? p.toUpperCase().slice(0, 18) : 'VULKAN', cls: '' };
  }

  function formatApexTelemetryPills(asset) {
    if (!asset) return '';
    const bits = [];
    if (asset.width >= 1400 && String(asset.upscaler_used || '').toLowerCase().includes('vulkan')) {
      bits.push('<span class="im-pill neural" title="Tiled Vulkan 4x-UltraSharp / RealESRGAN Apex Super-Resolution">4X-SR 2K</span>');
    }
    if (asset.scm_mask) {
      bits.push(`<span class="im-pill im-hero" title="Cache-DiT SCM-Mask ${esc(asset.scm_mask)}">SCM</span>`);
    }
    if (asset.optics && asset.optics.spa_v2) {
      bits.push('<span class="im-pill optics" title="Multi-Octave Spectral Prior Alignment v2 + Phase-Locked Detail">SPA-v2</span>');
    }
    if (asset.sharpness_healed) {
      bits.push('<span class="im-pill hot" title="Automatic Sharpness Self-Heal Guard triggered">SHARP HEALED</span>');
    }
    if (asset.bandit_driven) {
      bits.push('<span class="im-pill hot" title="Routed by Closed-Loop Organ 64 LinUCB Visual Bandit">O64 BANDIT</span>');
    }
    return bits.join(' ');
  }

  function formatCriticPill(vc, sc) {
    if (!vc || !vc.ok) return '';
    const q = Number(vc.quality_score || 0).toFixed(2);
    const sh = vc.sharpness != null ? ` · Sh=${Number(vc.sharpness).toFixed(2)}` : '';
    const h1 = Number(vc.sheaf_h1_vis || 0).toFixed(2);
    const v = String(vc.smell_verdict || 'OK');
    const cls = v === 'CRISP_COHERENT' ? 'hot' : (v.includes('ABORT') || v.includes('FRY') || v.includes('ALIASING') ? 'warn' : 'neural');
    const rTxt = (sc && sc.ok) ? ` · R=${Number(sc.realism_score || 0).toFixed(2)}` : '';
    const pct = vc.conformal_pct != null ? ` · P${Math.round(vc.conformal_pct)}` : '';
    return `<span class="im-pill ${cls}" title="0-MB-VRAM Visual Sheaf H^1 + 2D FFT Sharpness + Semantic Realism Critic (Sharpness ${vc.sharpness}, GridSpike ${vc.grid_spike ?? '-'})">Q=${q}${sh}${rTxt} · H1=${h1}${pct}</span>`;
  }

  function getSessionId() {
    if (typeof window.currentSessionId === 'string' && window.currentSessionId) return window.currentSessionId;
    return 'default';
  }

  function buildShellHtml() {
    return (
      '<div class="im-shell" id="imShell">' +
        '<div class="im-topbar">' +
          '<div class="im-brand-row">' +
            '<span class="im-title">Symbiote Imagine v5 · Photonic Apex</span>' +
            '<span class="im-pill" id="imVulkanPill">GPU: probing...</span>' +
            '<span class="im-pill im-hero" id="imHeroSlotPill">Hero Slot: Standby</span>' +
            '<span class="im-pill neural" id="imNeuralSrPill">Photonic: ...</span>' +
            '<span class="im-pill" id="imBanditPill" title="Closed-Loop Organ 64 LinUCB Bandit + Domain VisualHyperLearner (0 MB VRAM)">O64 Brain: 0</span>' +
            '<span class="im-pill" id="imLeasePill">Lease: IDLE</span>' +
            '<span class="im-pill" id="imPowerPill">Power: AC</span>' +
            '<span class="im-pill" id="imDiskPill">Disk: --</span>' +
          '</div>' +
          '<div class="im-top-actions">' +
            '<button class="im-btn sm" data-act="warm-gpu" title="Keep BOTH FLUX.2-4B (18792) and Z-Image-6B (18793) warm in 64 GB VRAM for 0s swap">Warm Dual-Hot</button>' +
            '<button class="im-btn sm" data-act="park-gpu" title="Release all resident sd-server VRAM immediately">Park GPU</button>' +
            '<button class="im-btn sm" data-act="toggle-cinema-hold" id="imCinemaHoldBtn" title="Keep Qwen4 paused across consecutive Cinema video clips">Cinema Hold: OFF</button>' +
            '<button class="im-btn sm primary" data-act="wake-llm" id="imWakeLlmBtn" style="display:none">Wake Qwen4</button>' +
            '<button class="im-btn sm" data-act="refresh-status">Refresh</button>' +
          '</div>' +
        '</div>' +
        '<div class="im-grid">' +
          '<div class="im-main">' +
            '<div class="im-card">' +
              '<div class="im-modes" id="imModeBar">' +
                '<button class="im-btn sm active" data-act="set-mode" data-mode="image">Image</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="edit">Edit (Multi-Ref)</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="video">Video (14s TAE)</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="storyboard">Storyboard</button>' +
                '<div class="im-profile-bar" id="imProfileBar">' +
                  '<button class="im-prof-btn active" data-act="set-profile" data-prof="auto" title="Closed-Loop Adaptive Apex Router: 768px SageAttn + 4x-UltraSharp 1536px + SPA-v2">AUTO-ADAPT</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="apex_2k" title="APEX 2K: FLUX.2-4B SageAttn 768px -> Tiled Vulkan 4x-UltraSharp 1536px + SPA-v2">APEX 2K</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="apex_hero_2k" title="APEX HERO 2K: Z-Image-6B res_multistep + SCM-Mask 8st -> 1536px Neural SR + SPA-v2">APEX HERO 2K</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="turbo" title="Instant hot FLUX.2-klein-4B Q8_0 (SageAttn + conv-direct)">4B TURBO</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="hero" title="Fast hot Z-Image-6B (res_multistep + SCM-Mask + TAEF1 live)">HERO 6B</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="fk_steer" title="Feynman-Kac SMC Steering: 4 Golden-Noise 2-step particles -> Gibbs/Curvature prune -> polish winner">FK-STEER</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="fourier" title="Fourier Split-Trajectory: Euler high-noise geometry -> res_2s + Realism LoRA micro-texture tail">FOURIER SPLIT</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="cascade" title="Cross-Species 4B 512px -> 6B 1024px Leica Polish (zero latent aliasing)">CASCADE</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="leica" title="Peak Leica 35mm Film: Z-Image-6B res_2s + bong_tangent + Realism LoRA">LEICA 35MM</button>' +
                  '<button class="im-prof-btn" data-act="set-profile" data-prof="grid4" title="4-Up Speculative Grid (~10s, 4 seeds + 0-MB-VRAM NPU auto-rank)">4-UP GRID</button>' +
                '</div>' +
                '<label class="im-btn sm" style="margin-left:auto;cursor:pointer">+ Ref<input type="file" id="imRefUpload" accept="image/png,image/jpeg,image/webp" style="display:none" /></label>' +
              '</div>' +
              '<div class="im-prompt-row">' +
                '<textarea class="im-prompt-input" id="imPrompt" placeholder="Describe what to create, edit, or animate... (Ctrl+Enter to fire on Dual-Hot Radeon 8060S)"></textarea>' +
                '<button class="im-btn primary" id="imRunBtn" data-act="run-generate" style="min-width:116px">IMAGINE</button>' +
              '</div>' +
              '<div class="im-param-bar">' +
                '<label>Aspect <select class="im-select" id="imAspect"><option value="fast_sq">768 Turbo (~10s)</option><option value="draft_sq">512 Instant (~3s)</option><option value="1:1">1:1 Studio (1024)</option><option value="16:9">16:9 Wide</option><option value="9:16">9:16 Vertical</option><option value="4:3">4:3 Classic</option><option value="21:9">21:9 Cinema</option></select></label>' +
                '<label>Style <select class="im-select" id="imStyle"><option value="auto">Auto</option><option value="photoreal">Photoreal 35mm</option><option value="alienware_scifi">Alienware Sci-Fi</option><option value="anime_cinema">Anime Cinema</option><option value="concept_art">Concept Art</option><option value="macro_product">Macro Studio</option></select></label>' +
                '<label>Optics <select class="im-select" id="imOptics"><option value="">Auto Optics</option><option value="cinema_35mm">35mm Film</option><option value="anamorphic">Anamorphic</option><option value="documentary">Documentary</option><option value="raw">RAW VAE</option></select></label>' +
                '<label id="imCamWrap" style="display:none">Camera <select class="im-select" id="imCamera">' +
                  '<option value="auto">Auto Director</option><option value="dolly_in">Dolly In</option><option value="orbit_left">Orbit Left</option>' +
                  '<option value="pan_right">Pan Right</option><option value="aerial_pullback">Drone Pullback</option><option value="handheld_cinema">Handheld</option>' +
                  '<option value="slow_motion">Ultra Slow-Mo</option><option value="static_breathe">Living Still</option>' +
                '</select></label>' +
                '<label class="im-check"><input type="checkbox" id="imUseDirector" checked /> Optics Director</label>' +
                '<label class="im-check"><input type="checkbox" id="imRealismLora" checked /> Realism LoRA</label>' +
                '<label class="im-check"><input type="checkbox" id="imTurbo2Stage" checked /> 2-Stage 512-&gt;1024</label>' +
                '<label class="im-check"><input type="checkbox" id="imNeural2Stage" /> Neural ESRGAN</label>' +
                '<label class="im-check"><input type="checkbox" id="imMasterVideoVae" /> Master Video VAE (60s)</label>' +
                '<label class="im-check"><input type="checkbox" id="imLivePreview" checked /> Live TAE Preview</label>' +
              '</div>' +
              '<div class="im-ref-strip" id="imRefStrip"></div>' +
              '<div id="imStoryboardBox" style="display:none;margin-top:8px">' +
                '<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">' +
                  '<label style="font-size:11px;color:#94a3b8">Shots <select class="im-select" id="imStoryCount"><option value="2">2</option><option value="3" selected>3</option><option value="4">4</option><option value="5">5</option></select></label>' +
                  '<button class="im-btn sm active" data-act="plan-storyboard">Compile Storyboard (Qwen4)</button>' +
                  '<button class="im-btn sm primary" data-act="render-storyboard">Render &amp; Stitch Film</button>' +
                '</div>' +
                '<div class="im-story-list" id="imStoryList"></div>' +
              '</div>' +
            '</div>' +
            '<div class="im-stage-card">' +
              '<div class="im-stage-head">' +
                '<span id="imStageStatus">Ready on Radeon 8060S Vulkan (v4.0 Cybernetic Photonics)</span>' +
                '<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">' +
                  '<span id="imStageMeta">Zero-pickle GGUF/safetensors | SHA-256 Sealed</span>' +
                  '<button class="im-btn sm" id="imExpandStageBtn" data-act="toggle-stage-expand" title="Expand Stage height for large zero-crop inspection">Expand</button>' +
                '</div>' +
              '</div>' +
              '<div class="im-progress-bar"><div class="im-progress-fill" id="imProgFill"></div></div>' +
              '<div class="im-stage-view" id="imStageView"></div>' +
              '<div class="im-action-dock" id="imActionDock"></div>' +
            '</div>' +
            '<div class="im-card">' +
              '<div class="im-card-h">' +
                '<span>Creation Reel (<span id="imReelCount">0</span>)</span>' +
                '<div style="display:flex;gap:4px">' +
                  '<button class="im-btn sm active" data-act="set-filter" data-filter="all">All</button>' +
                  '<button class="im-btn sm" data-act="set-filter" data-filter="image">Images</button>' +
                  '<button class="im-btn sm" data-act="set-filter" data-filter="edit">Edits</button>' +
                  '<button class="im-btn sm" data-act="set-filter" data-filter="video">Videos</button>' +
                '</div>' +
              '</div>' +
              '<div class="im-reel-grid" id="imReelGrid"></div>' +
            '</div>' +
          '</div>' +
          '<aside class="im-side">' +
            '<div class="im-card">' +
              '<div class="im-card-h"><span>Live Pipeline Graph</span><span id="imPipeState">IDLE</span></div>' +
              '<div class="im-pipe-nodes" id="imPipeNodes"></div>' +
            '</div>' +
            '<div class="im-card">' +
              '<div class="im-card-h"><span>Precision Controls</span></div>' +
              '<div class="im-kv-grid">' +
                '<div class="im-kv" style="grid-column:span 2"><label>Model Pack</label><select class="im-select" id="imPackSel" style="width:100%"><option value="">Auto Best Installed</option></select></div>' +
                '<div class="im-kv"><label>Steps</label><input class="im-input-sm" id="imSteps" type="number" min="1" max="60" placeholder="Auto" style="width:100%" /></div>' +
                '<div class="im-kv"><label>CFG Scale</label><input class="im-input-sm" id="imCfg" type="number" step="0.1" min="1" max="15" placeholder="Auto" style="width:100%" /></div>' +
                '<div class="im-kv"><label>Seed (-1 rand)</label><input class="im-input-sm" id="imSeed" type="number" value="-1" style="width:100%" /></div>' +
                '<div class="im-kv"><label>Video Frames</label><select class="im-select" id="imFrames" style="width:100%"><option value="17">17 (~0.7s)</option><option value="33" selected>33 (~1.4s)</option><option value="49">49 (~2.0s)</option><option value="65">65 (~2.7s)</option><option value="81">81 (~3.4s)</option></select></div>' +
              '</div>' +
              '<div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:8px">' +
                '<label class="im-check"><input type="checkbox" id="imEasyCache" checked /> EasyCache Speedup</label>' +
                '<label class="im-check"><input type="checkbox" id="imForceBatt" /> Allow on Battery</label>' +
              '</div>' +
            '</div>' +
            '<div class="im-card">' +
              '<div class="im-card-h"><span>Cast &amp; Reference Locker</span><span id="imCastCount">0</span></div>' +
              '<div class="im-cast-grid" id="imCastGrid"></div>' +
            '</div>' +
            '<div class="im-card">' +
              '<div class="im-card-h"><span>Verified Model Packs (SHA-256)</span></div>' +
              '<div id="imPackList"></div>' +
            '</div>' +
          '</aside>' +
        '</div>' +
      '</div>'
    );
  }

  function renderPipelineGraph() {
    const el = document.getElementById('imPipeNodes');
    const st = document.getElementById('imPipeState');
    if (!el) return;
    if (st) st.textContent = state.activePipeStage.toUpperCase();
    const order = ['director', 'lease', 'denoise', 'post', 'seal'];
    const labels = [
      ['director', '1. Director', 'Qwen4 Slot-0 / Boost'],
      ['lease', '2. GPU Arbiter', 'Co-Res / 64GB Lease'],
      ['denoise', '3. Vulkan DiT', 'sd-server / sd-cli'],
      ['post', '4. Post & Mux', '0MB NPU / FFmpeg'],
      ['seal', '5. Merkle Seal', 'SHA-256 Provenance'],
    ];
    const activeIdx = order.indexOf(state.activePipeStage);
    el.innerHTML = labels.map(([k, name, sub], idx) => {
      const cls = state.activePipeStage === k ? 'firing' : (activeIdx > idx ? 'done' : '');
      return `<div class="im-pipe-node ${cls}"><span>${esc(name)}</span><span style="opacity:0.78">${esc(sub)}</span></div>`;
    }).join('');
  }

  function renderRefs() {
    const strip = document.getElementById('imRefStrip');
    if (!strip) return;
    if (!state.refAssets.length) {
      strip.innerHTML = state.mode === 'edit' || state.mode === 'video'
        ? '<span style="font-size:11px;color:#94a3b8">Tip: Click any image in the Reel or Cast Locker (or + Ref Image) to bind it for editing / I2V animation.</span>'
        : '';
      return;
    }
    strip.innerHTML = state.refAssets.map((a) => (
      `<span class="im-ref-chip">` +
        `<img src="${esc(a.poster_url || a.url)}" alt="ref" />` +
        `<span>${esc((a.id || '').slice(0, 14))}</span>` +
        `<button class="im-btn sm" data-act="remove-ref" data-id="${esc(a.id)}" style="padding:1px 5px">x</button>` +
      `</span>`
    )).join('');
  }

  function _updateDoubleBufLiveStage(view) {
    let live = view.querySelector('.im-live-stage');
    if (!live) {
      view.innerHTML =
        `<div class="im-live-stage">` +
          `<div class="im-reticle" aria-hidden="true"></div>` +
          `<div class="im-live-hud-top">` +
            `<span class="im-live-badge" id="imLiveStepBadge"><span class="im-live-dot"></span><span>SYNTHESIZING...</span></span>` +
            `<span class="im-live-badge" id="imLiveMetricBadge" style="border-color:rgba(56,189,248,0.45);color:#bae6fd">75ms TAE + SAGE</span>` +
          `</div>` +
          `<div class="im-live-frame">` +
            `<img class="im-live-buf" id="imLiveBufA" alt="Live denoising buffer A" />` +
            `<img class="im-live-buf" id="imLiveBufB" alt="Live denoising buffer B" />` +
            `<div class="im-live-wait" id="imLiveWait">Materializing latent trajectory on Dual-Hot Radeon 8060S (SageAttn + ConvDirect)...</div>` +
          `</div>` +
          `<div class="im-osc-bar">` +
            `<span class="im-osc-lbl">FFT SHARP / DELTA_K</span>` +
            `<canvas class="im-osc-canvas" id="imStudioOsc" width="240" height="40"></canvas>` +
          `</div>` +
          `<div class="im-buf-scan"></div>` +
        `</div>`;
      live = view.querySelector('.im-live-stage');
      if (live) live.dataset.activeBuf = 'A';
    }
    const stepBadge = document.getElementById('imLiveStepBadge');
    const metBadge = document.getElementById('imLiveMetricBadge');
    const waitEl = document.getElementById('imLiveWait');
    const oscEl = document.getElementById('imStudioOsc');
    if (oscEl) _drawPhotonicOscilloscope(oscEl, state.liveOscSamples);
    if (stepBadge) {
      const sLbl = state.livePreviewTotal
        ? `LIVE ${state.livePreviewMode || 'TAE'} · STEP ${state.livePreviewStep}/${state.livePreviewTotal}`
        : `SYNTHESIZING · ${Math.round(state.progressPct)}%`;
      stepBadge.innerHTML = `<span class="im-live-dot"></span><span>${esc(sLbl)}</span>`;
    }
    if (metBadge) {
      const bits = [];
      if (state.liveDeltaK != null) bits.push(`Delta_k=${Number(state.liveDeltaK).toFixed(3)}`);
      if (state.liveCriticText) bits.push(state.liveCriticText);
      metBadge.textContent = bits.length ? bits.join(' · ') : '75ms TAEF1/TAEF2 Stream';
    }
    if (state.livePreviewUrl && live) {
      if (waitEl) waitEl.style.display = 'none';
      if (live.dataset.lastUrl !== state.livePreviewUrl) {
        live.dataset.lastUrl = state.livePreviewUrl;
        const cur = live.dataset.activeBuf === 'A' ? 'B' : 'A';
        const nextImg = document.getElementById(cur === 'A' ? 'imLiveBufA' : 'imLiveBufB');
        const prevImg = document.getElementById(cur === 'A' ? 'imLiveBufB' : 'imLiveBufA');
        if (nextImg) {
          nextImg.onload = () => {
            nextImg.classList.add('visible');
            if (prevImg) prevImg.classList.remove('visible');
          };
          nextImg.src = state.livePreviewUrl;
          live.dataset.activeBuf = cur;
        }
      }
    }
  }

  function renderStage() {
    const view = document.getElementById('imStageView');
    const dock = document.getElementById('imActionDock');
    const meta = document.getElementById('imStageMeta');
    const st = document.getElementById('imStageStatus');
    const fill = document.getElementById('imProgFill');
    const expBtn = document.getElementById('imExpandStageBtn');
    if (!view || !dock) return;

    view.classList.toggle('cinema-expand', Boolean(state.stageExpanded));
    if (expBtn) expBtn.textContent = state.stageExpanded ? 'Fit' : 'Expand';
    if (st) st.textContent = state.phaseText;
    if (fill) fill.style.width = `${Math.max(0, Math.min(100, state.progressPct))}%`;

    if (state.generating && state.liveFkParticles.length && !state.livePreviewUrl) {
      view.innerHTML = `<div class="im-grid4">${state.liveFkParticles.map((p, idx) => {
        const cls = state.liveFkCollapsed ? (p.fk_winner ? 'winner' : 'pruned') : '';
        const wTxt = p.boltzmann_weight != null ? ` · w=${Number(p.boltzmann_weight).toFixed(2)}` : '';
        return (
          `<div class="im-grid4-cell ${cls}">` +
            `<img src="${esc(p.url)}" alt="FK Particle ${idx + 1}" />` +
            `<div class="im-grid4-bar">` +
              `<span>${p.fk_winner ? 'FK WIN' : 'P' + (idx + 1)} · s=${esc(p.seed)}</span>` +
              `<span>G=${Number(p.gibbs_reward || 0).toFixed(2)} · k=${Number(p.curvature_kappa || 0).toFixed(2)}${esc(wTxt)}</span>` +
            `</div>` +
          `</div>`
        );
      }).join('')}</div>`;
      return;
    }

    if (state.generating && state.liveGridItems.length) {
      view.innerHTML = `<div class="im-grid4">${state.liveGridItems.map((c, idx) => (
        `<div class="im-grid4-cell">` +
          `<img src="${esc(c.url)}" alt="Seed ${esc(c.seed)}" />` +
          `<div class="im-grid4-bar"><span>#${idx + 1} seed=${esc(c.seed)}</span><span>Q=${Number((c.visual_critic && c.visual_critic.quality_score) || 0).toFixed(2)}</span></div>` +
        `</div>`
      )).join('')}</div>`;
      return;
    }

    if (state.generating) {
      _updateDoubleBufLiveStage(view);
      return;
    } else if (state.selectedAsset) {
      const a = state.selectedAsset;
      const isVid = a.kind === 'video';
      const hasCompare = Boolean(!isVid && a.compare_before_url);
      const hasGrid = Boolean(!isVid && Array.isArray(a.grid_candidates) && a.grid_candidates.length >= 2 && !a.fk_steering);
      if (isVid) {
        view.innerHTML = `<video src="${esc(a.url)}" poster="${esc(a.poster_url || '')}" controls autoplay loop playsinline></video>`;
      } else if (hasGrid && !state.compareSplit) {
        view.innerHTML = `<div class="im-grid4">${a.grid_candidates.map((c) => (
          `<div class="im-grid4-cell ${c.grid_winner ? 'winner' : ''}" data-act="cascade-seed" data-seed="${esc(c.seed)}" data-id="${esc(a.id)}" title="Click to promote this seed to 1024px Z-Image-6B Cascade">` +
            `<img src="${esc(c.url)}" alt="Seed ${esc(c.seed)}" />` +
            `<div class="im-grid4-bar">` +
              `<span>${c.grid_winner ? '#1 WIN' : '#' + esc(c.grid_rank || '?')} · s=${esc(c.seed)}</span>` +
              `<span>R=${Number((c.semantic_critic && c.semantic_critic.realism_score) || (c.visual_critic && c.visual_critic.quality_score) || 0).toFixed(2)}</span>` +
            `</div>` +
          `</div>`
        )).join('')}</div>`;
      } else if (hasCompare && state.compareSplit) {
        const pct = Math.max(5, Math.min(95, Number(state.comparePct || 50)));
        const beforeLbl = a.fk_steering ? 'FK 2-STEP SEED' : (a.canvasdrift ? '1K BASE' : (a.fourier_split ? 'PHASE 1 GEO' : (a.cascade_4b_6b ? '4B DRAFT' : 'RAW VAE')));
        const afterLbl = a.fk_steering ? 'FK POLISHED' : (a.canvasdrift ? 'CANVASDRIFT 2K' : (a.fourier_split ? 'RES_2S TAIL' : (a.cascade_4b_6b ? '6B 1024px' : ((a.optics && a.optics.preset) ? String(a.optics.preset).toUpperCase() : 'OPTICS'))));
        view.innerHTML =
          `<div class="im-compare-wrap" id="imCompareWrap">` +
            `<img src="${esc(a.url)}" alt="After" />` +
            `<div class="im-compare-before" id="imCompareBefore" style="clip-path:inset(0 ${100 - pct}% 0 0)"><img src="${esc(a.compare_before_url)}" alt="Before" /></div>` +
            `<div class="im-compare-handle" id="imCompareHandle" style="left:${pct}%"><div class="im-compare-knob">&lt;&gt;</div></div>` +
            `<span class="im-compare-lbl left">${esc(beforeLbl)}</span>` +
            `<span class="im-compare-lbl right">${esc(afterLbl)}</span>` +
          `</div>`;
      } else {
        view.innerHTML = `<img src="${esc(a.url)}" alt="${esc(a.raw_prompt || a.prompt || 'Generated')}" data-act="open-lb-stage" />`;
      }
      if (meta) {
        const sec = a.total_ms ? `${(Number(a.total_ms) / 1000).toFixed(2)}s` : '--';
        const pt = shortPackTag(a.pack_id, a);
        const optPill = (a.optics && a.optics.applied) ? `<span class="im-pill optics">${esc(String(a.optics.preset || 'optics').toUpperCase())}</span> ` : '';
        const fkPill = a.fk_steering ? `<span class="im-pill hot" title="Feynman-Kac SMC Golden-Noise Curvature Steering">FK G=${Number(a.fk_steering.winner_gibbs || 0).toFixed(2)} ESS=${Number(a.fk_steering.ess || 0).toFixed(1)}</span> ` : '';
        const cdPill = (a.canvasdrift && a.canvasdrift.seam_audit) ? `<span class="im-pill neural" title="CanvasDrift Hann Seam Audit">H1_seam=${Number(a.canvasdrift.seam_audit.seam_h1_energy || 0).toFixed(3)}</span> ` : '';
        const brk = (a.gen_ms != null)
          ? ` (Dir ${(Number(a.director_ms || 0) / 1000).toFixed(1)}s · Diff ${(Number(a.gen_ms || 0) / 1000).toFixed(1)}s${a.upscale_ms ? ' · Up ' + (Number(a.upscale_ms) / 1000).toFixed(1) + 's' : ''})`
          : '';
        meta.innerHTML =
          `<span class="im-pill ${pt.cls}">${esc(pt.label)}</span> ` +
          `${formatApexTelemetryPills(a)} ` +
          fkPill +
          cdPill +
          optPill +
          `${formatCriticPill(a.visual_critic, a.semantic_critic)} ` +
          `<span>${esc(a.width || '?')}x${esc(a.height || '?')} | ${esc(sec)}${esc(brk)} | seed=${esc(a.seed ?? '-')}</span>`;
      }
      dock.innerHTML =
        `<div class="im-action-group">` +
          `<button class="im-btn sm primary" data-act="animate-asset" data-id="${esc(a.id)}">Animate 14s</button>` +
          `<button class="im-btn sm" data-act="edit-asset" data-id="${esc(a.id)}">Edit</button>` +
          (isVid && a.last_frame_filename ? `<button class="im-btn sm" data-act="extend-asset" data-id="${esc(a.id)}">Extend Shot</button>` : '') +
          (!isVid ? `<button class="im-btn sm im-hero" data-act="cascade-evolve" data-id="${esc(a.id)}" title="Cross-Species 4B->6B 1024px Leica polish">Cascade 1024</button>` : '') +
          (!isVid ? `<button class="im-btn sm neural" data-act="canvasdrift-2k" data-id="${esc(a.id)}" title="CanvasDrift Native 2K Cross-Scale Tiled Refinement (Hann blend + Sheaf H1 seam audit)">CanvasDrift 2K</button>` : '') +
          (!isVid ? `<button class="im-btn sm neural" data-act="upscale-asset" data-scale="2" data-engine="neural" data-id="${esc(a.id)}" title="4x-UltraSharp Neural supersampled to crisp 2x">Neural 2x</button>` : '') +
          (!isVid ? `<button class="im-btn sm optics" data-act="apply-optics" data-preset="cinema_35mm" data-id="${esc(a.id)}" title="174ms CPU Physical 35mm Film Halation + SPA + ACES + Grain (0 MB VRAM)">35mm Optics</button>` : '') +
          (!isVid ? `<button class="im-btn sm optics" data-act="apply-optics" data-preset="anamorphic" data-id="${esc(a.id)}" title="174ms CPU Anamorphic Sci-Fi Bloom + SPA + Film Grade (0 MB VRAM)">Anamorphic</button>` : '') +
          (hasCompare ? `<button class="im-btn sm ${state.compareSplit ? 'active' : ''}" data-act="toggle-compare" title="Drag curtain to compare Before vs After">${state.compareSplit ? 'Exit Split' : 'Compare Split'}</button>` : '') +
          `<button class="im-btn sm" data-act="variation-asset" data-id="${esc(a.id)}">Variation</button>` +
          `<button class="im-btn sm" data-act="pin-cast" data-id="${esc(a.id)}">Pin Cast</button>` +
        `</div>` +
        `<div class="im-action-group">` +
          (!isVid ? `<button class="im-btn sm" data-act="bandit-fb" data-sig="thumbs_up" data-id="${esc(a.id)}" title="Teach Organ 64 Visual Bandit this strategy worked great">+1 Good</button>` : '') +
          (!isVid ? `<button class="im-btn sm" data-act="bandit-fb" data-sig="thumbs_down" data-id="${esc(a.id)}" title="Teach Organ 64 Visual Bandit to adjust strategy">-1 Off</button>` : '') +
          (!state.standalone ? `<button class="im-btn sm" data-act="send-to-chat" data-id="${esc(a.id)}">Chat</button>` : '') +
          `<a class="im-btn sm" data-act="track-dl" data-id="${esc(a.id)}" href="${esc(a.url)}" download="${esc(a.filename || 'imagine')}" style="text-decoration:none">Download</a>` +
          `<button class="im-btn sm" data-act="delete-asset" data-id="${esc(a.id)}" style="color:#fda4af">Delete</button>` +
        `</div>`;
      return;
    } else {
      const packsInstalled = (state.status && state.status.installed_packs) ? state.status.installed_packs.length : 0;
      const tip = packsInstalled
        ? 'Type a prompt above (or use /imagine in Chat) to synthesize sub-3s images, edits, or 24fps video locally on your Radeon 8060S.'
        : 'Vulkan compute binaries are ready! Click Install on FLUX.2-klein-4B Turbo (6.8 GB, SHA-256 verified) in the right rail to start rendering in seconds.';
      view.innerHTML =
        `<div class="im-stage-empty">` +
          `<h3>Symbiote Imagine Local Neural Studio</h3>` +
          `<p>${esc(tip)}</p>` +
          `<div style="display:flex;gap:6px;justify-content:center;flex-wrap:wrap;margin-top:10px">` +
            `<button class="im-btn sm" data-act="quick-prompt" data-p="Obsidian biomechanical observatory perched on a glowing glacial ridge under emerald aurora, 35mm cinema lens, volumetric mist">Try Sci-Fi Prompt</button>` +
            `<button class="im-btn sm" data-act="quick-prompt" data-p="Hyper-detailed studio photograph of a futuristic transparent glass watch revealing glowing emerald micro-gears, dramatic rim light">Try Macro Studio</button>` +
          `</div>` +
        `</div>`;
      dock.innerHTML = '<span style="font-family:var(--mono);font-size:10.5px;color:#94a3b8">Select or generate an asset to unlock 1-click Animate, Edit, Upscale, Cast Pin, and Merkle Export.</span>';
    }
  }

  function renderReel() {
    const grid = document.getElementById('imReelGrid');
    const cnt = document.getElementById('imReelCount');
    if (!grid) return;
    const rows = state.gallery.filter((r) => state.filter === 'all' || r.kind === state.filter);
    if (cnt) cnt.textContent = String(rows.length);
    if (!rows.length) {
      grid.innerHTML = '<div style="grid-column:1/-1;font-size:11.5px;color:#94a3b8;padding:12px 4px">No assets in this view yet.</div>';
      return;
    }
    grid.innerHTML = rows.slice(0, 48).map((r) => {
      const sel = state.selectedAsset && state.selectedAsset.id === r.id ? 'selected' : '';
      const thumb = r.kind === 'video'
        ? (r.poster_url ? `<img src="${esc(r.poster_url)}" alt="${esc(r.id)}" />` : `<video src="${esc(r.url)}" muted playsinline></video>`)
        : `<img src="${esc(r.url)}" alt="${esc(r.id)}" />`;
      const badge = r.kind === 'video' ? 'VID' : (r.kind === 'edit' ? 'EDIT' : (r.kind === 'upscale' ? 'UP' : 'IMG'));
      return (
        `<div class="im-tile ${sel}" data-act="select-asset" data-id="${esc(r.id)}">` +
          thumb +
          `<div class="im-tile-meta"><span>${esc(badge)} · ${esc(r.width || '')}</span><span>${r.total_ms ? (Number(r.total_ms) / 1000).toFixed(1) + 's' : ''}</span></div>` +
        `</div>`
      );
    }).join('');
  }

  function renderCast() {
    const grid = document.getElementById('imCastGrid');
    const cnt = document.getElementById('imCastCount');
    if (!grid) return;
    if (cnt) cnt.textContent = String(state.cast.length);
    if (!state.cast.length) {
      grid.innerHTML = '<div style="grid-column:1/-1;font-size:11px;color:#94a3b8">Pin any generated subject to lock character/style across scenes.</div>';
      return;
    }
    grid.innerHTML = state.cast.map((c) => (
      `<div class="im-cast-item" data-act="bind-cast" data-id="${esc(c.id)}" title="Click to bind as reference (-r)">` +
        `<img src="${esc(c.url)}" alt="${esc(c.label)}" />` +
        `<div class="im-cast-cap">${esc(c.label)}</div>` +
      `</div>`
    )).join('');
  }

  function renderPacks() {
    const box = document.getElementById('imPackList');
    const sel = document.getElementById('imPackSel');
    if (!box || !state.status) return;
    const packs = state.status.packs || [];
    if (sel) {
      const cur = sel.value;
      sel.innerHTML = '<option value="">Auto Best Installed</option>' + packs.filter((p) => p.installed).map((p) => (
        `<option value="${esc(p.pack_id)}">${esc(p.title)}</option>`
      )).join('');
      if (cur) sel.value = cur;
    }
    box.innerHTML = packs.map((p) => {
      const busy = state.installingPack === p.pack_id;
      const statusHtml = p.installed
        ? '<span class="im-pill hot">INSTALLED</span>'
        : (busy
            ? `<span class="im-pill warn">${esc(state.installNote || 'Downloading...')}</span>`
            : `<button class="im-btn sm primary" data-act="install-pack" data-pack="${esc(p.pack_id)}">Install (${(p.total_disk_mb / 1024).toFixed(1)} GB)</button>`);
      return (
        `<div class="im-pack-row ${p.installed ? 'installed' : ''}">` +
          `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px">` +
            `<strong style="color:#f8fafc;font-size:11.5px">${esc(p.title)}</strong>` +
            statusHtml +
          `</div>` +
          `<div style="color:#94a3b8;font-size:10.5px;line-height:1.35">${esc(p.tagline)}</div>` +
          `<div style="font-family:var(--mono);font-size:9.8px;color:#64748b;margin-top:4px">${esc(p.lease_tier)} | ~${p.vram_est_gb}GB VRAM | ${p.installed_files}/${p.total_files} SHA-verified files</div>` +
        `</div>`
      );
    }).join('');
  }

  function renderHeaderStatus() {
    const sn = state.status;
    if (!sn) return;
    const vk = document.getElementById('imVulkanPill');
    const hs = document.getElementById('imHeroSlotPill');
    const nsr = document.getElementById('imNeuralSrPill');
    const ls = document.getElementById('imLeasePill');
    const pw = document.getElementById('imPowerPill');
    const dk = document.getElementById('imDiskPill');
    const ch = document.getElementById('imCinemaHoldBtn');
    const wk = document.getElementById('imWakeLlmBtn');
    const res = (sn.arbiter && sn.arbiter.resident_server) || {};
    const resH = (sn.arbiter && sn.arbiter.resident_hero_server) || {};
    const bkd = (sn.binaries && sn.binaries.rocm_ready) ? 'ROCm HIP' : 'Vulkan 1299';
    if (vk) {
      vk.className = 'im-pill ' + (res.running ? 'hot' : (sn.binaries && sn.binaries.vulkan_ready ? '' : 'warn'));
      vk.textContent = res.running ? `Slot A HOT (${res.active_pack_id}${res.tae_preview_active ? '+TAE' : ''})` : `${bkd} Ready`;
    }
    if (hs) {
      hs.className = 'im-pill ' + (resH.running ? 'im-hero' : '');
      hs.textContent = resH.running ? `Slot B HOT (${resH.active_pack_id}${resH.tae_preview_active ? '+TAE' : ''})` : (sn.arbiter && sn.arbiter.dual_hot_enabled ? 'Dual-Hot Ready' : 'Single-Slot Eco');
    }
    const bp = document.getElementById('imBanditPill');
    if (bp && sn.visual_bandit) {
      const nUp = Number(sn.visual_bandit.total_updates || 0);
      const hUp = Number((sn.visual_hyper_learner && sn.visual_hyper_learner.total_updates) || 0);
      const sMem = Number((sn.visual_hyper_learner && sn.visual_hyper_learner.style_memory_count) || 0);
      bp.className = 'im-pill ' + (nUp >= 8 || hUp > 0 ? 'hot' : '');
      bp.textContent = `O64 Brain: ${nUp}B · ${hUp}H · ${sMem}Mem`;
    }
    if (nsr) {
      nsr.className = 'im-pill ' + ((sn.taew22_ready || sn.realism_lora_ready) ? 'neural' : '');
      const bits = [];
      if (sn.taew22_ready) bits.push('14s Vid');
      if (sn.realism_lora_ready) bits.push('Realism');
      if (sn.physical_optics_ready) bits.push('Optics');
      nsr.textContent = bits.length ? bits.join(' · ') : 'AVX-512 SR';
    }
    if (ls && sn.arbiter) {
      const l = sn.arbiter.lease_state || 'IDLE';
      ls.className = 'im-pill ' + (l.includes('CINEMA') ? 'cinema' : (l.includes('TIER_A') ? 'hot' : ''));
      ls.textContent = `Lease: ${l}`;
    }
    if (pw && sn.arbiter && sn.arbiter.power_profile) {
      const pp = sn.arbiter.power_profile;
      pw.className = 'im-pill ' + (pp.profile === 'AC_TURBO' ? 'hot' : 'warn');
      pw.textContent = pp.battery_pct != null ? `${pp.profile} (${pp.battery_pct}%)` : pp.profile;
    }
    if (dk) dk.textContent = `Disk: ${sn.disk_free_gb} GB free`;
    if (ch && sn.arbiter) {
      ch.classList.toggle('active', Boolean(sn.arbiter.keep_cinema_warm));
      ch.textContent = `Cinema Hold: ${sn.arbiter.keep_cinema_warm ? 'ON' : 'OFF'}`;
    }
    if (wk && sn.arbiter) {
      wk.style.display = sn.arbiter.host_llm_suspended_by_us ? '' : 'none';
    }
  }

  function renderStoryShots() {
    const list = document.getElementById('imStoryList');
    if (!list) return;
    if (!state.storyShots.length) {
      list.innerHTML = '<div style="font-size:11px;color:#94a3b8">Enter a film concept above and click Compile Storyboard (Qwen4) to build a multi-shot sequence.</div>';
      return;
    }
    list.innerHTML = state.storyShots.map((sh, i) => (
      `<div class="im-story-shot">` +
        `<div style="display:flex;justify-content:space-between;align-items:center;gap:6px">` +
          `<strong style="font-size:11.5px;color:#e2e8f0">Shot ${i + 1}: ${esc(sh.title)}</strong>` +
          `<span class="im-pill">${esc(sh.camera_motion)}</span>` +
        `</div>` +
        `<input class="im-input-sm" data-story-idx="${i}" value="${esc(sh.prompt)}" style="width:100%" />` +
      `</div>`
    )).join('');
  }

  function setMode(m) {
    state.mode = m;
    document.querySelectorAll('#imModeBar [data-act="set-mode"]').forEach((b) => {
      b.classList.toggle('active', b.dataset.mode === m);
    });
    const camWrap = document.getElementById('imCamWrap');
    const storyBox = document.getElementById('imStoryboardBox');
    if (camWrap) camWrap.style.display = (m === 'video' || m === 'storyboard') ? '' : 'none';
    if (storyBox) storyBox.style.display = m === 'storyboard' ? '' : 'none';
    const asp = document.getElementById('imAspect');
    if (asp && (m === 'video' || m === 'storyboard') && asp.value === '1:1') asp.value = '16:9';
    renderRefs();
    renderStoryShots();
  }

  async function refreshAll() {
    try {
      const [stR, galR] = await Promise.all([
        fetch('/api/imagine/status', { cache: 'no-store' }),
        fetch('/api/imagine/gallery', { cache: 'no-store' }),
      ]);
      if (stR.ok) state.status = await stR.json();
      if (galR.ok) {
        const gd = await galR.json();
        state.gallery = gd.items || [];
        state.cast = gd.cast || [];
        if (!state.selectedAsset && state.gallery.length) state.selectedAsset = state.gallery[0];
      }
      renderHeaderStatus();
      renderPacks();
      renderReel();
      renderCast();
      renderStage();
      renderPipelineGraph();
    } catch (_e) {}
  }

  async function runGenerate(overrideReq) {
    if (state.generating) {
      await fetch('/api/imagine/cancel', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
      state.generating = false;
      state.phaseText = 'Cancelled.';
      renderStage();
      return;
    }
    const promptEl = document.getElementById('imPrompt');
    const req = Object.assign({
      mode: state.mode === 'storyboard' ? 'image' : state.mode,
      route_profile: state.routeProfile || 'auto',
      prompt: promptEl ? promptEl.value.trim() : '',
      aspect: document.getElementById('imAspect')?.value || '1:1',
      style: document.getElementById('imStyle')?.value || 'auto',
      optics_preset: document.getElementById('imOptics')?.value || '',
      camera_motion: document.getElementById('imCamera')?.value || 'auto',
      use_director: Boolean(document.getElementById('imUseDirector')?.checked),
      realism_lora: Boolean(document.getElementById('imRealismLora')?.checked),
      turbo_2stage: Boolean(document.getElementById('imTurbo2Stage')?.checked),
      upscale_engine: document.getElementById('imNeural2Stage')?.checked ? 'neural' : 'fast',
      video_master_vae: Boolean(document.getElementById('imMasterVideoVae')?.checked),
      live_preview: Boolean(document.getElementById('imLivePreview')?.checked),
      pack_id: document.getElementById('imPackSel')?.value || '',
      steps: document.getElementById('imSteps')?.value ? Number(document.getElementById('imSteps').value) : undefined,
      cfg_scale: document.getElementById('imCfg')?.value ? Number(document.getElementById('imCfg').value) : undefined,
      seed: document.getElementById('imSeed')?.value ? Number(document.getElementById('imSeed').value) : -1,
      video_frames: Number(document.getElementById('imFrames')?.value || 33),
      easycache: Boolean(document.getElementById('imEasyCache')?.checked),
      force_on_battery: Boolean(document.getElementById('imForceBatt')?.checked),
      ref_asset_ids: state.refAssets.map((a) => a.id),
      session_id: getSessionId(),
    }, overrideReq || {});

    if (!req.prompt) {
      state.phaseText = 'Enter a visual prompt first.';
      renderStage();
      return;
    }

    state.generating = true;
    state.progressPct = 6;
    state.livePreviewUrl = '';
    state.livePreviewStep = 0;
    state.livePreviewTotal = 0;
    state.livePreviewMode = 'TAE';
    state.liveDeltaK = null;
    state.liveOscSamples = [];
    state.liveCriticText = '';
    state.liveGridItems = [];
    state.liveFkParticles = [];
    state.liveFkCollapsed = false;
    state.compareSplit = false;
    state.activePipeStage = 'director';
    state.phaseText = 'Starting Organ 69 Cybernetic Photonics synthesis...';
    const btn = document.getElementById('imRunBtn');
    if (btn) { btn.className = 'im-btn danger'; btn.textContent = 'CANCEL'; }
    renderStage();
    renderPipelineGraph();
    emitBio('bio:organ_fire', { organ: 'Organ69_Imagine', status: 'firing' });

    try {
      const resp = await fetch('/api/imagine/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(req),
      });
      await readSSE(resp, (ev, data) => {
        if (ev === 'phase') {
          state.phaseText = data.detail || data.phase || 'Processing...';
          const p = String(data.phase || '').toUpperCase();
          if (p === 'DIRECTING') { state.activePipeStage = 'director'; state.progressPct = 12; }
          else if (p === 'DENOISING') { state.activePipeStage = 'denoise'; state.progressPct = 24; }
          else if (p === 'POST_PROCESS' || p === 'NPU_UPSCALE') { state.activePipeStage = 'post'; state.progressPct = 88; }
          emitBio('bio:imagine_sync', { active: true, phase: p, step: data.step || 0, total_steps: data.total_steps || 4 });
          renderStage();
          renderPipelineGraph();
        } else if (ev === 'lease') {
          state.activePipeStage = 'lease';
          state.phaseText = data.detail || `GPU Lease: ${data.lease_state}`;
          emitBio('bio:imagine_sync', { active: true, phase: 'LEASE', detail: data.lease_state });
          renderStage();
          renderPipelineGraph();
        } else if (ev === 'progress') {
          state.activePipeStage = 'denoise';
          const pct = data.total_steps ? Math.round(20 + (Number(data.step || 0) / Number(data.total_steps)) * 66) : 50;
          state.progressPct = pct;
          state.phaseText = `${data.stage || 'Denoising'} step ${data.step}/${data.total_steps} (${data.elapsed_s || 0}s)...`;
          emitBio('bio:imagine_sync', { active: true, phase: 'DENOISING', pack: data.pack_id, step: data.step, total_steps: data.total_steps });
          renderStage();
        } else if (ev === 'fk_particle' && data.particle) {
          state.liveFkParticles.push(data.particle);
          state.livePreviewUrl = '';
          state.progressPct = Math.round(16 + (Number(data.completed || 0) / Math.max(1, Number(data.total || 4))) * 34);
          state.phaseText = `Feynman-Kac SMC: Particle ${data.completed}/${data.total} (G=${Number(data.particle.gibbs_reward || 0).toFixed(2)}, k=${Number(data.particle.curvature_kappa || 0).toFixed(2)})...`;
          renderStage();
        } else if (ev === 'fk_collapse' && data.fk) {
          state.liveFkParticles = data.fk.particles || state.liveFkParticles;
          state.liveFkCollapsed = true;
          state.progressPct = 54;
          state.phaseText = data.detail || `Feynman-Kac Collapse: Seed ${data.fk.winner_seed} won -> polishing winner!`;
          renderStage();
        } else if (ev === 'grid_item' && data.candidate) {
          state.liveGridItems.push(data.candidate);
          state.phaseText = `4-Up Grid: ${data.completed}/${data.total} candidates scored by 0-MB-VRAM Critic...`;
          renderStage();
        } else if (ev === 'preview' && data.preview_b64) {
          state.livePreviewUrl = data.preview_b64;
          state.livePreviewStep = Number(data.step || 0);
          state.livePreviewTotal = Number(data.total_steps || 0);
          state.livePreviewMode = String(data.preview_mode || 'TAE').toUpperCase();
          state.liveDeltaK = data.delta_k != null ? data.delta_k : (data.critic ? data.critic.delta_k : null);
          state.liveOscSamples.push({
            sharp: (data.critic && data.critic.sharpness != null) ? Number(data.critic.sharpness) : Number((data.critic && data.critic.quality_score) || 0.5),
            dk: Number(state.liveDeltaK || 0),
          });
          if (state.liveOscSamples.length > 32) state.liveOscSamples.shift();
          if (data.critic && data.critic.ok) {
            state.liveCriticText = `Q=${data.critic.quality_score} · H1=${data.critic.sheaf_h1_vis}`;
            const dStr = state.liveDeltaK != null ? ` · Delta_k=${Number(state.liveDeltaK).toFixed(3)}` : '';
            state.phaseText = `Step ${data.step}/${data.total_steps} (${data.elapsed_s || 0}s${dStr}) · Visual Critic Q=${data.critic.quality_score} H1=${data.critic.sheaf_h1_vis}`;
          }
          renderStage();
        } else if (ev === 'complete' && data.asset) {
          state.selectedAsset = data.asset;
          state.livePreviewUrl = '';
          state.liveGridItems = [];
          state.liveFkParticles = [];
          state.liveFkCollapsed = false;
          state.compareSplit = false;
          state.progressPct = 100;
          state.activePipeStage = 'seal';
          const vc = data.asset.visual_critic;
          const qStr = (vc && vc.ok) ? ` · Q=${vc.quality_score} H1=${vc.sheaf_h1_vis}` : '';
          state.phaseText = `Sealed in ${(Number(data.asset.total_ms || 0) / 1000).toFixed(2)}s (${data.asset.route_label || data.asset.pack_title || 'vulkan'}${qStr})`;
          emitBio('bio:imagine_sync', { active: false, phase: 'SEALED', pack: data.asset.pack_id, detail: `Organ 69: Sealed ${data.asset.width}x${data.asset.height}${qStr}` });
          refreshBufferRail();
        } else if (ev === 'error') {
          state.phaseText = `Error: ${data.error || 'Generation failed'}`;
          state.progressPct = 0;
          emitBio('bio:imagine_sync', { active: false, phase: 'IDLE', detail: 'Organ 69 Visual Cortex: Ready' });
        }
      });
    } catch (err) {
      state.phaseText = `Network/Engine error: ${err.message || err}`;
    } finally {
      state.generating = false;
      if (btn) { btn.className = 'im-btn primary'; btn.textContent = 'IMAGINE'; }
      await refreshAll();
    }
  }

  async function installPack(packId) {
    if (state.installingPack) return;
    state.installingPack = packId;
    state.installNote = 'Starting...';
    renderPacks();
    try {
      const resp = await fetch('/api/imagine/models/install', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pack_id: packId }),
      });
      await readSSE(resp, (ev, data) => {
        if (ev === 'progress') {
          const pct = data.overall_pct != null ? data.overall_pct : data.pct;
          state.installNote = `${pct || 0}% (${data.mb_s || 0} MB/s)`;
          state.phaseText = `Downloading ${data.file || packId}: ${pct || 0}% (${data.downloaded_mb || 0}/${data.total_mb || 0} MB)`;
          state.progressPct = Number(pct || 0);
          renderPacks();
          renderStage();
        } else if (ev === 'error') {
          state.phaseText = `Install failed: ${data.error}`;
        }
      });
    } finally {
      state.installingPack = null;
      state.installNote = '';
      await refreshAll();
    }
  }

  async function planStoryboard() {
    const concept = document.getElementById('imPrompt')?.value.trim();
    if (!concept) return;
    const shots = Number(document.getElementById('imStoryCount')?.value || 3);
    const style = document.getElementById('imStyle')?.value || 'auto';
    state.phaseText = 'Qwen4 Cinematographer planning multi-shot storyboard...';
    renderStage();
    const r = await fetch('/api/imagine/storyboard/plan', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ concept, shots, style }),
    });
    const d = await r.json();
    if (d.ok && Array.isArray(d.shots)) {
      state.storyShots = d.shots;
      state.phaseText = `Compiled ${d.shots.length}-shot storyboard. Review shots or click Render & Stitch Film.`;
      renderStoryShots();
      renderStage();
    }
  }

  async function renderStoryboardFilm() {
    if (!state.storyShots.length) await planStoryboard();
    if (!state.storyShots.length) return;
    document.querySelectorAll('#imStoryList input[data-story-idx]').forEach((inp) => {
      const idx = Number(inp.dataset.storyIdx);
      if (state.storyShots[idx]) state.storyShots[idx].prompt = inp.value;
    });
    const clipIds = [];
    let prevId = null;
    for (let i = 0; i < state.storyShots.length; i++) {
      const sh = state.storyShots[i];
      state.phaseText = `Rendering storyboard shot ${i + 1}/${state.storyShots.length}: ${sh.title}...`;
      renderStage();
      await runGenerate({
        mode: prevId ? 'i2v' : 'video',
        prompt: sh.prompt,
        camera_motion: sh.camera_motion || 'auto',
        init_asset_id: prevId || undefined,
        from_last_frame: Boolean(prevId),
        use_director: false,
      });
      if (state.selectedAsset && state.selectedAsset.kind === 'video') {
        clipIds.push(state.selectedAsset.id);
        prevId = state.selectedAsset.id;
      } else {
        break;
      }
    }
    if (clipIds.length >= 2) {
      state.phaseText = `Stitching ${clipIds.length} shots with FFmpeg into final short film...`;
      renderStage();
      const r = await fetch('/api/imagine/storyboard/stitch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          clip_ids: clipIds,
          title: document.getElementById('imPrompt')?.value.trim() || 'Storyboard Film',
          session_id: getSessionId(),
        }),
      });
      const d = await r.json();
      if (d.ok && d.asset) {
        state.selectedAsset = d.asset;
        state.phaseText = `Storyboard film sealed (${clipIds.length} shots)!`;
        await refreshAll();
      }
    }
  }

  function bindEvents(root) {
    root.addEventListener('click', async (ev) => {
      const el = ev.target.closest('[data-act]');
      if (!el) return;
      const act = el.dataset.act;
      const aid = el.dataset.id || '';

      if (act === 'set-mode') {
        setMode(el.dataset.mode || 'image');
      } else if (act === 'set-profile') {
        state.routeProfile = el.dataset.prof || 'auto';
        root.querySelectorAll('#imProfileBar [data-act="set-profile"]').forEach((b) => {
          b.classList.toggle('active', b.dataset.prof === state.routeProfile);
        });
      } else if (act === 'run-generate') {
        runGenerate();
      } else if (act === 'refresh-status') {
        refreshAll();
      } else if (act === 'quick-prompt') {
        const p = document.getElementById('imPrompt');
        if (p) p.value = el.dataset.p || '';
      } else if (act === 'warm-gpu') {
        state.phaseText = 'Warming FLUX.2-klein in Vulkan VRAM...';
        renderStage();
        const r = await fetch('/api/imagine/warm', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        const d = await r.json();
        state.phaseText = d.ok ? 'Vulkan resident server is HOT (sub-3s mode active).' : `Warm failed: ${d.error}`;
        await refreshAll();
      } else if (act === 'park-gpu') {
        await fetch('/api/imagine/park', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        state.phaseText = 'Resident Vulkan server parked (VRAM freed).';
        await refreshAll();
      } else if (act === 'toggle-cinema-hold') {
        const cur = Boolean(state.status && state.status.arbiter && state.status.arbiter.keep_cinema_warm);
        await fetch('/api/imagine/cinema_hold', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ keep_cinema_warm: !cur }),
        });
        await refreshAll();
      } else if (act === 'wake-llm') {
        state.phaseText = 'Waking Qwen4-35B GPU core...';
        renderStage();
        await fetch('/api/imagine/wake_llm', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
        await refreshAll();
      } else if (act === 'install-pack') {
        installPack(el.dataset.pack || '');
      } else if (act === 'select-asset') {
        const found = state.gallery.find((g) => g.id === aid);
        if (found) { state.selectedAsset = found; renderStage(); renderReel(); }
      } else if (act === 'set-filter') {
        state.filter = el.dataset.filter || 'all';
        root.querySelectorAll('[data-act="set-filter"]').forEach((b) => b.classList.toggle('active', b.dataset.filter === state.filter));
        renderReel();
      } else if (act === 'remove-ref') {
        state.refAssets = state.refAssets.filter((a) => a.id !== aid);
        renderRefs();
      } else if (act === 'animate-asset') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) {
          state.refAssets = [a];
          setMode('video');
          const p = document.getElementById('imPrompt');
          if (p && !p.value.trim()) p.value = a.raw_prompt || a.prompt || 'Smooth cinematic camera motion';
          p?.focus();
        }
      } else if (act === 'extend-asset') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) {
          runGenerate({
            mode: 'i2v',
            prompt: document.getElementById('imPrompt')?.value.trim() || a.raw_prompt || 'Continue the scene with smooth forward camera motion',
            init_asset_id: a.id,
            from_last_frame: true,
          });
        }
      } else if (act === 'edit-asset') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) {
          state.refAssets = [a];
          setMode('edit');
          const p = document.getElementById('imPrompt');
          if (p) { p.value = ''; p.placeholder = 'Describe what to change while keeping the subject intact...'; p.focus(); }
        }
      } else if (act === 'variation-asset') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) runGenerate({ mode: a.kind === 'video' ? 'video' : 'image', prompt: a.raw_prompt || a.prompt, seed: -1 });
      } else if (act === 'toggle-compare') {
        state.compareSplit = !state.compareSplit;
        renderStage();
      } else if (act === 'toggle-stage-expand') {
        state.stageExpanded = !state.stageExpanded;
        renderStage();
      } else if (act === 'bandit-fb') {
        const sig = el.dataset.sig || 'thumbs_up';
        const r = await fetch('/api/imagine/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid, signal: sig }),
        });
        const d = await r.json();
        if (d.ok) {
          state.phaseText = `Visual Organ 64 Bandit updated (${d.arm_id}: ${d.pulls} pulls, mean=${d.mean_reward}).`;
          await refreshAll();
        }
      } else if (act === 'track-dl') {
        fetch('/api/imagine/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid, signal: 'download' }),
        }).catch(() => {});
      } else if (act === 'canvasdrift-2k') {
        state.generating = true;
        state.progressPct = 10;
        state.livePreviewUrl = '';
        state.activePipeStage = 'post';
        state.phaseText = 'CanvasDrift Native 2K: Initializing cross-scale Hann tiling...';
        renderStage();
        renderPipelineGraph();
        try {
          const resp = await fetch('/api/imagine/canvasdrift', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ asset_id: aid, scale: 2, strength: 0.28, session_id: getSessionId() }),
          });
          await readSSE(resp, (evName, data) => {
            if (evName === 'phase') {
              state.phaseText = data.detail || 'CanvasDrift refining tiles...';
              renderStage();
            } else if (evName === 'progress') {
              const pct = data.total_steps ? Math.round(14 + (Number(data.step || 0) / Number(data.total_steps)) * 82) : 50;
              state.progressPct = pct;
              state.phaseText = `CanvasDrift Native 2K: Tile ${data.step}/${data.total_steps} (${data.elapsed_s || 0}s)...`;
              renderStage();
            } else if (evName === 'complete' && data.asset) {
              state.selectedAsset = data.asset;
              state.compareSplit = true;
              state.comparePct = 50;
              state.progressPct = 100;
              const sh1 = data.asset.canvasdrift && data.asset.canvasdrift.seam_audit ? data.asset.canvasdrift.seam_audit.seam_h1_energy : 0;
              state.phaseText = `CanvasDrift ${data.asset.width}x${data.asset.height} sealed (H1_seam=${sh1}). Drag slider to inspect 2K micro-detail!`;
            } else if (evName === 'error') {
              state.phaseText = `CanvasDrift error: ${data.error || 'failed'}`;
            }
          });
        } finally {
          state.generating = false;
          await refreshAll();
        }
      } else if (act === 'apply-optics') {
        const preset = el.dataset.preset || 'cinema_35mm';
        state.phaseText = `Applying ${preset} Physical Camera Optics (0 MB GPU VRAM, ~174ms)...`;
        renderStage();
        const r = await fetch('/api/imagine/optics', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid, preset, session_id: getSessionId() }),
        });
        const d = await r.json();
        if (d.ok && d.asset) {
          state.selectedAsset = d.asset;
          state.compareSplit = true;
          state.comparePct = 50;
          state.phaseText = `Optics (${preset}) applied in ${d.asset.total_ms || 0}ms CPU. Drag the split curtain to compare!`;
        }
        await refreshAll();
      } else if (act === 'cascade-evolve') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) {
          const p = document.getElementById('imPrompt');
          if (p) p.value = a.raw_prompt || a.prompt || '';
          runGenerate({ mode: 'image', route_profile: 'cascade', prompt: a.raw_prompt || a.prompt || '', aspect: '1:1', seed: a.seed || -1 });
        }
      } else if (act === 'cascade-seed') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        const chosenSeed = Number(el.dataset.seed || -1);
        if (a) {
          runGenerate({ mode: 'image', route_profile: 'cascade', prompt: a.raw_prompt || a.prompt || '', aspect: '1:1', seed: chosenSeed });
        }
      } else if (act === 'hero-evolve') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a) {
          const p = document.getElementById('imPrompt');
          if (p) p.value = a.raw_prompt || a.prompt || '';
          runGenerate({ mode: 'image', route_profile: 'hero', prompt: a.raw_prompt || a.prompt || '', aspect: '1:1', turbo_2stage: false, seed: -1 });
        }
      } else if (act === 'upscale-asset') {
        const sc = Number(el.dataset.scale || 2);
        const eng = el.dataset.engine || 'auto';
        state.phaseText = `Running ${eng === 'neural' ? 'Vulkan Neural UltraSharp' : '0-MB-VRAM'} ${sc}x super-resolution...`;
        renderStage();
        const r = await fetch('/api/imagine/upscale', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid, scale: sc, engine: eng, session_id: getSessionId() }),
        });
        const d = await r.json();
        if (d.ok && d.asset) {
          state.selectedAsset = d.asset;
          state.phaseText = `Upscaled to ${d.asset.width}x${d.asset.height} in ${(Number(d.asset.total_ms || 0) / 1000).toFixed(2)}s (${d.asset.upscaler_used || 'upscaled'}).`;
        }
        await refreshAll();
      } else if (act === 'pin-cast') {
        await fetch('/api/imagine/cast/pin', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid }),
        });
        await refreshAll();
      } else if (act === 'bind-cast') {
        const slot = state.cast.find((c) => c.id === aid);
        if (slot) {
          if (!state.refAssets.some((x) => x.id === slot.id)) state.refAssets.push(slot);
          renderRefs();
        }
      } else if (act === 'delete-asset') {
        await fetch('/api/imagine/asset/delete', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid }),
        });
        if (state.selectedAsset && state.selectedAsset.id === aid) state.selectedAsset = null;
        await refreshAll();
      } else if (act === 'send-to-chat') {
        const a = state.gallery.find((g) => g.id === aid) || state.selectedAsset;
        if (a && typeof window.switchTab === 'function') {
          window.switchTab('chat');
          const inp = document.getElementById('chatInput');
          if (inp) { inp.value = `/edit ${a.raw_prompt || ''}`; inp.focus(); }
        }
      } else if (act === 'open-lb-stage' && state.selectedAsset && typeof window.openMediaLightbox === 'function') {
        window.openMediaLightbox(state.selectedAsset.raw_prompt || 'Symbiote Imagine', state.selectedAsset.url, state.selectedAsset.kind, null);
      } else if (act === 'plan-storyboard') {
        planStoryboard();
      } else if (act === 'render-storyboard') {
        renderStoryboardFilm();
      }
    });

    root.addEventListener('pointermove', (ev) => {
      if (!(ev.buttons & 1)) return;
      const wrap = ev.target.closest && ev.target.closest('#imCompareWrap');
      if (!wrap) return;
      const rect = wrap.getBoundingClientRect();
      if (rect.width <= 0) return;
      const pct = Math.max(4, Math.min(96, ((ev.clientX - rect.left) / rect.width) * 100));
      state.comparePct = pct;
      const bf = document.getElementById('imCompareBefore');
      const hd = document.getElementById('imCompareHandle');
      if (bf) bf.style.clipPath = `inset(0 ${100 - pct}% 0 0)`;
      if (hd) hd.style.left = `${pct}%`;
    });

    root.addEventListener('keydown', (ev) => {
      if ((ev.ctrlKey || ev.metaKey) && ev.key === 'Enter' && ev.target && ev.target.id === 'imPrompt') {
        ev.preventDefault();
        runGenerate();
      }
    });

    const upInput = root.querySelector('#imRefUpload');
    if (upInput) {
      upInput.addEventListener('change', () => {
        const file = upInput.files && upInput.files[0];
        if (!file) return;
        const fr = new FileReader();
        fr.onload = async () => {
          const r = await fetch('/api/imagine/upload_ref', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ data_b64: String(fr.result || ''), filename: file.name }),
          });
          const d = await r.json();
          if (d.ok && d.asset) {
            state.refAssets.push(d.asset);
            renderRefs();
            await refreshAll();
          }
          upInput.value = '';
        };
        fr.readAsDataURL(file);
      });
    }
  }

  function mount(containerId, opts) {
    const el = document.getElementById(containerId || 'view-imagine');
    if (!el) return;
    if (!state.mounted) {
      state.rootEl = el;
      state.standalone = Boolean(opts && opts.standalone);
      el.innerHTML = buildShellHtml();
      bindEvents(el);
      state.mounted = true;
    }
    refreshAll();
  }

  function openAssetInStudio(asset, mode) {
    if (typeof window.switchTab === 'function') window.switchTab('imagine');
    mount('view-imagine');
    if (asset) {
      state.selectedAsset = asset;
      if (mode === 'edit' || mode === 'video') state.refAssets = [asset];
      if (mode) setMode(mode);
      renderStage();
      renderRefs();
    }
  }

  let _bufRailOpen = false;
  let _bufLivePreview = '';
  let _bufLiveLabel = '';

  function _syncVisBufToggleBtn(itemCount) {
    const btn = document.getElementById('visBufToggleBtn');
    const txt = document.getElementById('visBufToggleTxt');
    if (!btn) return;
    const hasAny = Boolean(_bufLiveLabel || itemCount > 0);
    btn.style.display = hasAny ? 'inline-flex' : 'none';
    btn.classList.toggle('active', _bufRailOpen && hasAny);
    btn.classList.toggle('live', Boolean(_bufLiveLabel));
    if (txt) {
      txt.textContent = _bufLiveLabel
        ? `Rendering · ${_bufLiveLabel}`
        : `Visuals · ${itemCount}`;
    }
  }

  function toggleBufferRail(forceOpen) {
    const rail = document.getElementById('visBufRail');
    if (!rail) return;
    const items = (state.gallery || []).slice(0, 8);
    const hasAny = Boolean(_bufLiveLabel || items.length);
    const nextOpen = typeof forceOpen === 'boolean' ? forceOpen : !_bufRailOpen;
    _bufRailOpen = Boolean(nextOpen && hasAny);
    if (_bufRailOpen && typeof window.hideNextPredictions === 'function') {
      window.hideNextPredictions();
    }
    rail.classList.toggle('open', _bufRailOpen);
    rail.classList.toggle('collapsed', !_bufRailOpen);
    _syncVisBufToggleBtn(items.length);
  }

  function renderBufferRailDom() {
    const rail = document.getElementById('visBufRail');
    if (!rail) return;
    const items = (state.gallery || []).slice(0, 8);
    const hasAny = Boolean(_bufLiveLabel || items.length);
    if (!hasAny) _bufRailOpen = false;
    rail.classList.toggle('has-items', hasAny);
    rail.classList.toggle('open', _bufRailOpen && hasAny);
    rail.classList.toggle('collapsed', !_bufRailOpen);
    _syncVisBufToggleBtn(items.length);
    if (!hasAny) {
      rail.innerHTML = '';
      return;
    }
    const liveSlot = _bufLiveLabel
      ? `<div class="vis-buf-slot live" data-ract="open-studio" title="Active synthesis in progress">` +
          (_bufLivePreview ? `<img src="${esc(_bufLivePreview)}" alt="Synthesizing" />` : `<div style="height:100%;display:grid;place-items:center;font-family:var(--mono);font-size:9px;color:#e879f9">LIVE</div>`) +
          `<span class="vis-buf-tag">${esc(_bufLiveLabel)}</span>` +
        `</div>`
      : '';
    const histSlots = items.map((it) => {
      const thumb = it.poster_url || it.url;
      const tag = it.kind === 'video' ? 'VID' : (it.kind === 'edit' ? 'EDT' : (it.kind === 'upscale' ? '2X' : 'IMG'));
      return (
        `<div class="vis-buf-slot" data-ract="open-asset" data-id="${esc(it.id)}" title="${esc(it.raw_prompt || it.id)} · Click to inspect in Studio">` +
          `<img src="${esc(thumb)}" alt="${esc(it.id)}" />` +
          `<span class="vis-buf-tag">${esc(tag)}</span>` +
        `</div>`
      );
    }).join('');
    rail.innerHTML =
      `<div class="vis-buf-top">` +
        `<span>Visual Synthesis Buffer (${items.length}${_bufLiveLabel ? ' + LIVE' : ''}) · Organ 69</span>` +
        `<div style="display:flex;gap:5px;align-items:center">` +
          `<button type="button" class="im-btn sm" data-ract="open-studio">Open Studio</button>` +
          `<button type="button" class="im-btn sm" data-ract="close" title="Close drawer (Esc)">&times;</button>` +
        `</div>` +
      `</div>` +
      `<div class="vis-buf-strip">${liveSlot}${histSlots}</div>`;

    if (!rail.dataset.bound) {
      rail.dataset.bound = '1';
      rail.addEventListener('click', (ev) => {
        const el = ev.target.closest('[data-ract]');
        if (!el) return;
        const ract = el.dataset.ract;
        if (ract === 'toggle' || ract === 'close') toggleBufferRail(false);
        else if (ract === 'open-studio') {
          toggleBufferRail(false);
          openAssetInStudio(state.selectedAsset || state.gallery[0] || null, null);
        } else if (ract === 'open-asset') {
          toggleBufferRail(false);
          const hit = state.gallery.find((g) => g.id === el.dataset.id);
          if (hit) openAssetInStudio(hit, null);
        }
      });
      document.addEventListener('click', (ev) => {
        if (!_bufRailOpen) return;
        const btn = document.getElementById('visBufToggleBtn');
        if (rail.contains(ev.target) || (btn && btn.contains(ev.target))) return;
        toggleBufferRail(false);
      });
      document.addEventListener('keydown', (ev) => {
        if (ev.key === 'Escape' && _bufRailOpen) toggleBufferRail(false);
        if ((ev.ctrlKey || ev.metaKey) && ev.shiftKey && ev.key.toLowerCase() === 'v') {
          ev.preventDefault();
          toggleBufferRail();
        }
      });
    }
  }

  async function refreshBufferRail() {
    try {
      const r = await fetch('/api/imagine/gallery', { cache: 'no-store' });
      if (r.ok) {
        const d = await r.json();
        state.gallery = d.items || [];
        state.cast = d.cast || [];
      }
    } catch (_e) {}
    renderBufferRailDom();
  }

  function _setBufStages(card, activeStage) {
    const order = ['director', 'denoise', 'post', 'seal'];
    const aIdx = order.indexOf(activeStage);
    card.querySelectorAll('.im-buf-st').forEach((el) => {
      const i = order.indexOf(el.dataset.bst);
      el.classList.toggle('active', i === aIdx);
      el.classList.toggle('done', i >= 0 && i < aIdx);
    });
  }

  function _renderBatchSlotDone(slotEl, asset, shotTitle) {
    if (!slotEl || !asset) return;
    slotEl.classList.remove('active');
    slotEl.classList.add('done');
    const url = asset.url || '';
    if (url && window.SymbioteSciDash && typeof window.SymbioteSciDash.pushMediaItem === 'function') {
      const vc0 = asset.visual_critic || {};
      window.SymbioteSciDash.pushMediaItem({
        url,
        title: shotTitle || asset.prompt?.slice(0, 38) || 'Organ 69 Render',
        organ: 'Organ69_Imagine',
        kind: 'image_png',
        sha: asset.sha256 || '',
        meta: `${asset.width || ''}x${asset.height || ''}${vc0.sharpness != null ? ' · Sh ' + Number(vc0.sharpness).toFixed(2) : ''}`,
      });
    }
    const vc = asset.visual_critic || {};
    const sg = asset.organ70_sight || {};
    const shTxt = vc.sharpness != null ? `Sh ${Number(vc.sharpness).toFixed(2)}` : (vc.quality_score != null ? `Q ${Number(vc.quality_score).toFixed(2)}` : 'VERIFIED');
    const sgTxt = (sg && sg.ok && sg.prompt_match_score != null) ? ` · S ${Number(sg.prompt_match_score).toFixed(2)}` : '';
    const dimTxt = `${asset.width || '?'}x${asset.height || '?'}`;
    slotEl.dataset.assetId = asset.id || '';
    slotEl.dataset.assetUrl = url;
    slotEl.dataset.assetPrompt = asset.raw_prompt || shotTitle || '';
    slotEl.innerHTML =
      `<div class="im-batch-thumb">` +
        `<img src="${esc(url)}" alt="${esc(shotTitle || asset.raw_prompt || 'Generated')}" data-cbact="expand-slot" />` +
      `</div>` +
      `<div class="im-batch-slot-foot">` +
        `<div class="im-batch-slot-top">` +
          `<span class="im-batch-slot-title" title="${esc(shotTitle || '')}">#${esc(slotEl.dataset.shotIdx || '')} ${esc(shotTitle || 'Shot')}</span>` +
          `<span class="im-pill hot" style="padding:1px 5px;font-size:8.6px">${esc(shTxt)}${esc(sgTxt)}</span>` +
        `</div>` +
        `<div class="im-batch-slot-acts">` +
          `<span style="font-family:var(--mono);font-size:8.6px;color:#94a3b8;margin-right:auto">${esc(dimTxt)}</span>` +
          `<button type="button" class="im-btn sm neural" style="padding:1px 5px;font-size:8.8px" data-cbact="canvasdrift-slot" data-id="${esc(asset.id || '')}" title="Refine with CanvasDrift Native 2K Tiled 6B Diffusion">2K Diff</button>` +
          `<button type="button" class="im-btn sm" style="padding:1px 5px;font-size:9px" data-cbact="fb-slot" data-sig="thumbs_up" data-id="${esc(asset.id || '')}" title="Reward Visual Bandit +1">+1</button>` +
          `<button type="button" class="im-btn sm" style="padding:1px 5px;font-size:9px" data-cbact="fb-slot" data-sig="thumbs_down" data-id="${esc(asset.id || '')}" title="Penalize Visual Bandit -1">-1</button>` +
          `<a class="im-btn sm" style="padding:1px 5px;font-size:9px;text-decoration:none" href="${esc(url)}" download="${esc(asset.filename || 'imagine.png')}">DL</a>` +
        `</div>` +
      `</div>`;
  }

  function handleChatStreamEvent(evName, payload, visualSlot) {
    if (!visualSlot) return;

    // v66.0 Continuous Streaming Multi-Photo Alienware Contact Sheet
    if (evName === 'imagine_batch_start') {
      const bid = String(payload.batch_id || 'batch');
      const tot = Number(payload.total || 0);
      const shots = Array.isArray(payload.shots) ? payload.shots : [];
      let sheet = visualSlot.querySelector(`.im-batch-sheet[data-batch-id="${bid}"]`);
      if (!sheet) {
        sheet = document.createElement('div');
        sheet.className = 'im-batch-sheet';
        sheet.dataset.batchId = bid;
        sheet.dataset.total = String(tot);
        sheet.dataset.completed = '0';
        sheet.dataset.paused = '0';
        const slotsHtml = shots.map((sh) => (
          `<div class="im-batch-slot" data-shot-idx="${esc(sh.index)}">` +
            `<div class="im-batch-thumb">` +
              `<div class="im-batch-placeholder">#${esc(sh.index)} · QUEUED<br/><span style="opacity:0.75">${esc(sh.title || 'Divergent Shot')}</span></div>` +
            `</div>` +
            `<div class="im-batch-slot-foot">` +
              `<div class="im-batch-slot-top">` +
                `<span class="im-batch-slot-title">#${esc(sh.index)} ${esc(sh.title || 'Shot')}</span>` +
                `<span class="im-pill" style="padding:1px 5px;font-size:8.5px">QUEUED</span>` +
              `</div>` +
            `</div>` +
          `</div>`
        )).join('');
        sheet.innerHTML =
          `<div class="im-batch-head">` +
            `<div class="im-batch-title-wrap">` +
              `<span class="im-live-dot"></span>` +
              `<span class="im-batch-hdr-txt">ORGAN 69 PHOTONIC SERIES · 0 / ${esc(tot)}</span>` +
              `<span class="im-pill neural">${esc(String(payload.theme || 'Divergent Series').slice(0, 44))}</span>` +
            `</div>` +
            `<div class="im-batch-ctrl">` +
              `<button type="button" class="im-btn sm" data-cbact="pause">Pause</button>` +
              `<button type="button" class="im-btn sm" data-cbact="skip">Skip Shot</button>` +
              `<button type="button" class="im-btn sm danger" data-cbact="cancel">Stop</button>` +
            `</div>` +
          `</div>` +
          `<div class="im-progress-bar"><div class="im-progress-fill im-batch-prog" style="width:4%"></div></div>` +
          `<div class="im-batch-live-dock"></div>` +
          `<div class="im-batch-grid">${slotsHtml}</div>`;

        sheet.addEventListener('click', async (ev) => {
          const btn = ev.target.closest('[data-cbact]');
          if (!btn) return;
          const act = btn.dataset.cbact;
          if (act === 'pause' || act === 'resume') {
            const wantResume = sheet.dataset.paused === '1';
            const sendAct = wantResume ? 'resume' : 'pause';
            sheet.dataset.paused = wantResume ? '0' : '1';
            btn.textContent = wantResume ? 'Pause' : 'Resume';
            btn.classList.toggle('active', !wantResume);
            await fetch('/api/imagine/chat_batch_control', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ batch_id: bid, action: sendAct }),
            }).catch(() => {});
          } else if (act === 'skip') {
            btn.disabled = true;
            setTimeout(() => { btn.disabled = false; }, 1200);
            await fetch('/api/imagine/chat_batch_control', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ batch_id: bid, action: 'skip' }),
            }).catch(() => {});
          } else if (act === 'cancel') {
            btn.disabled = true;
            btn.textContent = 'Stopping...';
            await fetch('/api/imagine/chat_batch_control', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ batch_id: bid, action: 'cancel' }),
            }).catch(() => {});
          } else if (act === 'expand-slot') {
            const slotEl = btn.closest('.im-batch-slot');
            if (slotEl && slotEl.dataset.assetUrl && typeof window.openMediaLightbox === 'function') {
              window.openMediaLightbox(slotEl.dataset.assetPrompt || 'Symbiote Imagine', slotEl.dataset.assetUrl, 'image', null);
            }
          } else if (act === 'fb-slot') {
            const aid = btn.dataset.id || '';
            const sig = btn.dataset.sig || 'thumbs_up';
            btn.disabled = true;
            btn.classList.add('active');
            fetch('/api/imagine/feedback', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ asset_id: aid, signal: sig }),
            }).catch(() => {});
          } else if (act === 'canvasdrift-slot') {
            const aid = btn.dataset.id || '';
            const slotEl = btn.closest('.im-batch-slot');
            if (!aid) return;
            const origTxt = btn.textContent;
            btn.disabled = true;
            btn.textContent = '2K...';
            try {
              const resp = await fetch('/api/imagine/canvasdrift', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ asset_id: aid, scale: 2, strength: 0.28, session_id: getSessionId() }),
              });
              await readSSE(resp, (evN, dt) => {
                if (evN === 'progress' && dt.total_steps) {
                  btn.textContent = `${dt.step}/${dt.total_steps}`;
                } else if (evN === 'complete' && dt.asset && slotEl) {
                  _renderBatchSlotDone(slotEl, dt.asset, slotEl.dataset.assetPrompt ? `${slotEl.dataset.assetPrompt.slice(0, 24)} (2K Diff)` : '2K Diff');
                  refreshBufferRail();
                }
              });
            } catch (_e) {
              btn.disabled = false;
              btn.textContent = origTxt;
            }
          }
        });
        visualSlot.appendChild(sheet);
      }
      _bufLiveLabel = `0/${tot}`;
      renderBufferRailDom();
      emitBio('bio:imagine_sync', { active: true, phase: 'DIRECTING', step: 0, total_steps: tot, targetEl: sheet });
      return;
    }

    if (evName === 'imagine_batch_item') {
      const bid = String(payload.batch_id || '');
      const sheet = bid ? visualSlot.querySelector(`.im-batch-sheet[data-batch-id="${bid}"]`) : visualSlot.querySelector('.im-batch-sheet');
      if (sheet) {
        const idx = Number(payload.index || 1);
        const tot = Number(payload.total || sheet.dataset.total || 1);
        const hdr = sheet.querySelector('.im-batch-hdr-txt');
        if (hdr) hdr.textContent = `ORGAN 69 PHOTONIC SERIES · RENDERING #${idx} / ${tot} (${payload.title || ''})`;
        sheet.querySelectorAll('.im-batch-slot.active').forEach((s) => s.classList.remove('active'));
        const slot = sheet.querySelector(`.im-batch-slot[data-shot-idx="${idx}"]`);
        if (slot) {
          slot.classList.add('active');
          const ph = slot.querySelector('.im-batch-placeholder');
          if (ph) ph.innerHTML = `<span class="im-live-dot" style="display:inline-block;margin-right:5px"></span>SYNTHESIZING #${esc(idx)}<br/><span style="opacity:0.85">${esc(payload.title || '')}</span>`;
        }
        _bufLiveLabel = `${idx}/${tot}`;
        renderBufferRailDom();
      }
      return;
    }

    if (evName === 'imagine_batch_done') {
      const bid = String(payload.batch_id || '');
      const sheet = bid ? visualSlot.querySelector(`.im-batch-sheet[data-batch-id="${bid}"]`) : visualSlot.querySelector('.im-batch-sheet');
      _bufLiveLabel = '';
      _bufLivePreview = '';
      if (sheet) {
        const dock = sheet.querySelector('.im-batch-live-dock');
        if (dock) dock.innerHTML = '';
        const hdr = sheet.querySelector('.im-batch-hdr-txt');
        const reqN = Number(payload.requested || sheet.dataset.total || 0);
        const doneN = Number(payload.completed || 0);
        const stopTxt = payload.stopped_reason ? ` · ${payload.stopped_reason}` : ' · ALL VERIFIED';
        if (hdr) hdr.textContent = `ORGAN 69 PHOTONIC SERIES SEALED · ${doneN} / ${reqN}${stopTxt}`;
        const prog = sheet.querySelector('.im-batch-prog');
        if (prog) prog.style.width = `${reqN > 0 ? Math.round((doneN / reqN) * 100) : 100}%`;
        sheet.querySelectorAll('.im-batch-ctrl button').forEach((b) => { b.disabled = true; });
        const dot = sheet.querySelector('.im-batch-title-wrap .im-live-dot');
        if (dot) dot.style.animation = 'none';
        // Cleanly mark any unfinished slots as STOPPED instead of leaving them pulsing/QUEUED
        sheet.querySelectorAll('.im-batch-slot:not(.done)').forEach((s) => {
          s.classList.remove('active');
          s.classList.add('stopped');
          const ph = s.querySelector('.im-batch-placeholder');
          if (ph) ph.innerHTML = `#${esc(s.dataset.shotIdx || '')} · STOPPED`;
          const pill = s.querySelector('.im-batch-slot-top .im-pill');
          if (pill) pill.textContent = 'STOPPED';
        });
      }
      emitBio('bio:imagine_sync', { active: false, phase: 'SEALED', detail: `Organ 69 Series: ${payload.completed || 0}/${payload.requested || 0} Sealed` });
      refreshBufferRail();
      return;
    }

    const activeBatchSheet = (payload && payload.batch_id)
      ? visualSlot.querySelector(`.im-batch-sheet[data-batch-id="${payload.batch_id}"]`)
      : null;
    const hostSlot = activeBatchSheet ? (activeBatchSheet.querySelector('.im-batch-live-dock') || visualSlot) : visualSlot;

    let card = hostSlot.querySelector('.im-buf-card');
    if (evName === 'imagine_start') {
      if (!card) {
        card = document.createElement('div');
        card.className = 'im-buf-card';
        card._oscSamples = [];
        const shotPrefix = (payload && payload.batch_index)
          ? `Shot #${payload.batch_index}/${payload.batch_total || '?'} (${payload.batch_title || ''}) · `
          : '';
        card.innerHTML =
          `<div class="im-buf-head">` +
            `<span class="im-buf-title">${esc(shotPrefix)}Organ 69 Photonic Apex · Initializing Vulkan SageAttn...</span>` +
            `<button type="button" class="im-btn sm danger" data-bact="cancel">Cancel</button>` +
          `</div>` +
          `<div class="im-buf-stages">` +
            `<span class="im-buf-st active" data-bst="director">1. Director</span>` +
            `<span class="im-buf-st" data-bst="denoise">2. Vulkan Latent</span>` +
            `<span class="im-buf-st" data-bst="post">3. 4x-SR + SPA-v2</span>` +
            `<span class="im-buf-st" data-bst="seal">4. Sight + Seal</span>` +
          `</div>` +
          `<div class="im-buf-director" style="display:none"></div>` +
          `<div class="im-progress-bar"><div class="im-progress-fill" style="width:10%"></div></div>` +
          `<div class="im-buf-canvas-wrap">` +
            `<div class="im-reticle" aria-hidden="true"></div>` +
            `<div class="im-buf-scan"></div>` +
            `<div class="im-buf-pulse-note">Connecting Qwen4 &lt;-&gt; Radeon 8060S Vulkan Photonic Apex...</div>` +
            `<div class="im-osc-bar"><span class="im-osc-lbl">FFT SHARP / dK</span><canvas class="im-osc-canvas" width="240" height="36"></canvas></div>` +
          `</div>`;
        card.addEventListener('click', (ev) => {
          const btn = ev.target.closest('[data-bact="cancel"]');
          if (btn) {
            btn.disabled = true;
            btn.textContent = 'Cancelling...';
            fetch('/api/imagine/cancel', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
          }
        });
        hostSlot.appendChild(card);
        const osc0 = card.querySelector('.im-osc-canvas');
        if (osc0) _drawPhotonicOscilloscope(osc0, []);
      }
      _bufLiveLabel = (payload && payload.batch_index) ? `${payload.batch_index}/${payload.batch_total}` : 'INIT';
      _bufLivePreview = '';
      renderBufferRailDom();
      emitBio('bio:imagine_sync', { active: true, phase: 'DIRECTING', step: 0, total_steps: 4, targetEl: card });
      return;
    }

    if (!card) return;
    const titleEl = card.querySelector('.im-buf-title');
    const dirEl = card.querySelector('.im-buf-director');
    const fillEl = card.querySelector('.im-progress-fill');
    const wrapEl = card.querySelector('.im-buf-canvas-wrap');

    if (evName === 'imagine_director') {
      if (dirEl && payload.prompt) {
        dirEl.style.display = '';
        const rtTag = payload.route_label ? `[${payload.route_label}] ` : '';
        const dMs = payload.director_ms ? ` (${(Number(payload.director_ms) / 1000).toFixed(1)}s)` : '';
        dirEl.textContent = `${rtTag}Director${dMs}: ${payload.prompt}`;
      }
      if (fillEl) fillEl.style.width = '18%';
      _setBufStages(card, 'denoise');
      emitBio('bio:imagine_sync', { active: true, phase: 'DENOISING', step: 0, total_steps: payload.steps || 4, pack: payload.pack_id, targetEl: card });
    } else if (evName === 'imagine_step') {
      const ph = String(payload.phase || payload.stage || 'DENOISING').toUpperCase();
      const st = Number(payload.step || 0);
      const tot = Number(payload.total_steps || 4);
      const isPost = ph.includes('UPSCALE') || ph.includes('POST') || ph.includes('VAE') || ph.includes('SIGHT');
      _setBufStages(card, ph.includes('SIGHT') ? 'seal' : (isPost ? 'post' : 'denoise'));
      const pct = ph.includes('SIGHT') ? 94 : (isPost ? 89 : (tot > 0 ? Math.min(84, Math.round(20 + (st / tot) * 64)) : 40));
      if (fillEl) fillEl.style.width = `${pct}%`;
      if (titleEl) {
        const bPre = payload.batch_index ? `[#${payload.batch_index}/${payload.batch_total}] ` : '';
        titleEl.textContent = `${bPre}${payload.detail || `Organ 69 Vulkan · ${ph} ${st}/${tot} (${payload.elapsed_s || 0}s)`}`;
      }
      _bufLiveLabel = isPost ? 'SR' : `${st}/${tot}`;
      renderBufferRailDom();
      emitBio('bio:imagine_sync', { active: true, phase: isPost ? 'UPSCALE' : 'DENOISING', pack: payload.pack_id, step: st, total_steps: tot, targetEl: card });
    } else if (evName === 'imagine_preview' && payload.preview_b64) {
      const dkVal = payload.delta_k != null ? payload.delta_k : (payload.critic ? payload.critic.delta_k : null);
      if (!Array.isArray(card._oscSamples)) card._oscSamples = [];
      card._oscSamples.push({
        sharp: (payload.critic && payload.critic.sharpness != null) ? Number(payload.critic.sharpness) : Number((payload.critic && payload.critic.quality_score) || 0.5),
        dk: Number(dkVal || 0),
      });
      if (card._oscSamples.length > 28) card._oscSamples.shift();
      if (wrapEl) {
        let im = wrapEl.querySelector('img');
        if (!im) {
          wrapEl.innerHTML =
            `<div class="im-reticle" aria-hidden="true"></div>` +
            `<div class="im-live-hud-top">` +
              `<span class="im-live-badge im-buf-step-pill"><span class="im-live-dot"></span><span>LIVE</span></span>` +
              `<span class="im-live-badge im-buf-met-pill" style="border-color:rgba(56,189,248,0.45);color:#bae6fd">TAE</span>` +
            `</div>` +
            `<div class="im-buf-scan"></div>` +
            `<img alt="Live denoising preview" />` +
            `<div class="im-osc-bar"><span class="im-osc-lbl">FFT SHARP / dK</span><canvas class="im-osc-canvas" width="240" height="36"></canvas></div>`;
          im = wrapEl.querySelector('img');
        }
        if (im) im.src = payload.preview_b64;
        const osc = wrapEl.querySelector('.im-osc-canvas');
        if (osc) _drawPhotonicOscilloscope(osc, card._oscSamples);
        const sp = wrapEl.querySelector('.im-buf-step-pill');
        const mp = wrapEl.querySelector('.im-buf-met-pill');
        const stNum = Number(payload.step || 0);
        const totNum = Number(payload.total_steps || 4);
        if (sp) sp.innerHTML = `<span class="im-live-dot"></span><span>LIVE ${esc(String(payload.preview_mode || 'TAE').toUpperCase())} · ${stNum}/${totNum}</span>`;
        if (mp) {
          const vc = payload.critic;
          const mBits = [];
          if (dkVal != null) mBits.push(`dK=${Number(dkVal).toFixed(3)}`);
          if (vc && vc.ok) mBits.push(`Sh=${vc.sharpness ?? vc.quality_score} H1=${vc.sheaf_h1_vis}`);
          mp.textContent = mBits.length ? mBits.join(' · ') : 'Streaming...';
        }
      }
      const st = Number(payload.step || 0);
      const tot = Number(payload.total_steps || 4);
      const vc = payload.critic;
      const dk = dkVal != null ? ` · Delta_k=${Number(dkVal).toFixed(3)}` : '';
      const vcStr = (vc && vc.ok) ? ` · Q=${vc.quality_score} Sh=${vc.sharpness ?? '-'} H1=${vc.sheaf_h1_vis}` : '';
      const bPre = payload.batch_index ? `[#${payload.batch_index}/${payload.batch_total}] ` : '';
      if (titleEl) titleEl.textContent = `${bPre}Organ 69 Photonic Buffer · Step ${st}/${tot} (${payload.elapsed_s || 0}s${dk}${vcStr})`;
      if (fillEl && tot > 0) fillEl.style.width = `${Math.min(86, Math.round(22 + (st / tot) * 64))}%`;
      _bufLivePreview = payload.preview_b64;
      _bufLiveLabel = payload.batch_index ? `#${payload.batch_index} ${st}/${tot}` : `${st}/${tot}`;
      renderBufferRailDom();
      if (window.SymbioteSciDash && typeof window.SymbioteSciDash.pushMediaItem === 'function') {
        window.SymbioteSciDash.pushMediaItem({
          url: payload.preview_b64,
          title: payload.batch_index ? `Live Shot #${payload.batch_index}` : 'Live Organ 69 Synthesis',
          organ: 'Organ69_Imagine',
          kind: 'image_png',
          meta: `LIVE TAE ${st}/${tot}`,
          slotKey: `live_tae_${payload.batch_index || 0}`,
        });
      }
      emitBio('bio:imagine_sync', { active: true, phase: 'DENOISING', pack: payload.pack_id, step: st, total_steps: tot, targetEl: card });
    } else if (evName === 'imagine_sight' && payload) {
      const sc = payload.prompt_match_score != null ? Number(payload.prompt_match_score).toFixed(2) : '--';
      const aa = payload.anatomy_audit || {};
      const anatTag = aa.used
        ? (aa.anatomy_ok === false ? ` · LIMB DEFECT (${aa.arms_visible || '?'} arms)` : (aa.unwanted_garbled_text ? ' · GARBLED TEXT' : ' · ANATOMY OK'))
        : '';
      if (titleEl) titleEl.textContent = `Organ 70 Sight Audit · Match ${sc}${anatTag}${payload.needs_heal ? ' (Auto-Healing...)' : ' (Verified)'}`;
      if (fillEl) fillEl.style.width = payload.needs_heal ? '62%' : '96%';
      emitBio('bio:imagine_sync', { active: !!payload.needs_heal, phase: payload.needs_heal ? 'SIGHT_HEAL' : 'SIGHT_VERIFIED', detail: `Organ 70 Sight: match=${sc}${anatTag}` });
    } else if (evName === 'imagine_ready' && payload.asset) {
      const a = payload.asset;
      if (card) card.remove();
      if (activeBatchSheet && payload.batch_index) {
        const idx = Number(payload.batch_index);
        const slotEl = activeBatchSheet.querySelector(`.im-batch-slot[data-shot-idx="${idx}"]`);
        _renderBatchSlotDone(slotEl, a, payload.batch_title || '');
        const doneNow = Number(activeBatchSheet.dataset.completed || 0) + 1;
        const totN = Number(activeBatchSheet.dataset.total || payload.batch_total || doneNow);
        activeBatchSheet.dataset.completed = String(doneNow);
        const prog = activeBatchSheet.querySelector('.im-batch-prog');
        if (prog && totN > 0) prog.style.width = `${Math.min(100, Math.round((doneNow / totN) * 100))}%`;
        const hdr = activeBatchSheet.querySelector('.im-batch-hdr-txt');
        if (hdr) hdr.textContent = `ORGAN 69 PHOTONIC SERIES · ${doneNow} / ${totN} SEALED`;
        refreshBufferRail();
        return;
      }
      _bufLiveLabel = '';
      _bufLivePreview = '';
      // Replace any earlier unhealed card in the same turn slot if Organ 70 Sight auto-healed it
      const prevCards = visualSlot.querySelectorAll('.im-chat-card');
      if (a.sight_healed_from && prevCards.length) prevCards.forEach((n) => n.remove());
      visualSlot.dataset.renderedImagineId = a.id;
      renderChatCard(visualSlot, {
        kind: 'imagine_media',
        media_kind: a.kind === 'video' ? 'video' : 'image',
        url: a.url,
        poster_url: a.poster_url,
        asset: a,
      }, 'Organ69_Imagine');
      const vc = a.visual_critic;
      const qTxt = (vc && vc.ok) ? ` · Q=${vc.quality_score} Sh=${vc.sharpness ?? '-'} H1=${vc.sheaf_h1_vis}` : '';
      emitBio('bio:imagine_sync', { active: false, phase: 'SEALED', pack: a.pack_id, detail: `Organ 69: Sealed ${a.width}x${a.height}${qTxt}` });
      refreshBufferRail();
    } else if (evName === 'imagine_error') {
      _bufLiveLabel = '';
      _bufLivePreview = '';
      if (titleEl) titleEl.textContent = `Organ 69 Notice: ${payload.error || 'Synthesis stopped'}`;
      const scan = card.querySelector('.im-buf-scan');
      if (scan) scan.remove();
      emitBio('bio:imagine_sync', { active: false, phase: 'IDLE', detail: 'Organ 69 Visual Cortex: Ready' });
      renderBufferRailDom();
    }
  }

  function renderChatCard(container, visual, organName) {
    if (!container || !visual) return;
    const asset = visual.asset || {};
    if (asset.id && container.querySelector(`.im-chat-card[data-asset-id="${asset.id}"]`)) return;
    const isVid = visual.media_kind === 'video' || asset.kind === 'video';
    const url = visual.url || asset.url || '';
    if (url && !isVid && window.SymbioteSciDash && typeof window.SymbioteSciDash.pushMediaItem === 'function') {
      const vc1 = asset.visual_critic || {};
      window.SymbioteSciDash.pushMediaItem({
        url,
        title: visual.title || asset.prompt?.slice(0, 42) || 'Organ 69 Photonic Render',
        organ: organName || 'Organ69_Imagine',
        kind: 'image_png',
        sha: asset.sha256 || visual.sha256 || '',
        meta: `${asset.width || ''}x${asset.height || ''}${vc1.sharpness != null ? ' · Sh ' + Number(vc1.sharpness).toFixed(2) : ''}`,
      });
    }
    const sec = asset.total_ms ? `${(Number(asset.total_ms) / 1000).toFixed(2)}s` : '--';
    const pt = shortPackTag(asset.pack_id, asset);
    const apexPills = formatApexTelemetryPills(asset);
    const criticHtml = formatCriticPill(asset.visual_critic, asset.semantic_critic);
    const sg = asset.organ70_sight;
    const sightHtml = (sg && sg.ok)
      ? `<span class="im-pill ${sg.needs_heal ? 'warn' : 'ok'}" title="${esc(String(sg.observed_scene || 'Organ 70 Sight verified'))}">SIGHT ${Number(sg.prompt_match_score ?? 0).toFixed(2)}${asset.sight_healed_from ? ' · HEALED' : ''}</span>`
      : '';
    const aa = (sg && sg.ok && sg.anatomy_audit && sg.anatomy_audit.used) ? sg.anatomy_audit : null;
    const anatHtml = aa
      ? `<span class="im-pill ${(aa.anatomy_ok !== false && !aa.unwanted_garbled_text) ? 'ok' : 'warn'}" title="${esc(`PBD-CoL Forensic Audit: arms=${aa.arms_visible ?? '?'}, hands=${aa.hands_visible ?? '?'}, legs=${aa.legs_visible ?? '?'}${aa.note ? ' | ' + aa.note : ''}`)}">${(aa.anatomy_ok !== false && !aa.unwanted_garbled_text) ? (asset.sight_healed_from ? 'ANATOMY HEALED' : 'ANATOMY OK') : 'ANATOMY WARN'}</span>`
      : '';
    const optHtml = (asset.optics && asset.optics.applied) ? `<span class="im-pill optics">${esc(String(asset.optics.preset).toUpperCase())}</span>` : '';
    const card = document.createElement('div');
    card.className = 'im-chat-card';
    if (asset.id) card.dataset.assetId = asset.id;
    card.innerHTML =
      `<div class="im-chat-head">` +
        `<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">` +
          `<span class="im-pill ${pt.cls}">${esc(pt.label)}</span>` +
          `<span class="pill SPEED">${esc(sec)}</span>` +
          apexPills +
          optHtml +
          criticHtml +
          sightHtml +
          anatHtml +
          `<span class="pill MUTED">${esc(asset.width || '?')}x${esc(asset.height || '?')} · SHA ${esc(String(asset.sha256 || '').slice(0, 10))}</span>` +
        `</div>` +
        `<a class="mini-btn" href="${esc(url)}" download="${esc(asset.filename || 'imagine')}" style="text-decoration:none">Download</a>` +
      `</div>` +
      `<div class="im-chat-media">` +
        (isVid
          ? `<video src="${esc(url)}" poster="${esc(visual.poster_url || '')}" controls autoplay loop muted playsinline></video>`
          : `<img src="${esc(url)}" alt="${esc(asset.raw_prompt || 'Symbiote Imagine')}" data-cact="expand" />`) +
      `</div>` +
      `<div class="im-chat-bar">` +
        `<button class="im-btn sm primary" data-cact="animate">Animate 14s</button>` +
        `<button class="im-btn sm" data-cact="edit">Edit in Flow</button>` +
        (!isVid ? `<button class="im-btn sm im-hero" data-cact="cascade">Cascade 1024</button>` : '') +
        (!isVid ? `<button class="im-btn sm optics" data-cact="optics">35mm Optics</button>` : '') +
        (!isVid ? `<button class="im-btn sm neural" data-cact="upscale" data-scale="2">Neural 2x</button>` : '') +
        (!isVid ? `<button class="im-btn sm neural" data-cact="upscale" data-scale="4">4x UltraSharp</button>` : '') +
        `<button class="im-btn sm" data-cact="variation">Variation</button>` +
        (!isVid ? `<button class="im-btn sm" data-cact="bandit-fb" data-sig="thumbs_up" title="Train Organ 64 Visual Brain (+1)">+1</button>` : '') +
        (!isVid ? `<button class="im-btn sm" data-cact="bandit-fb" data-sig="thumbs_down" title="Train Organ 64 Visual Brain (-1)">-1</button>` : '') +
        `<button class="im-btn sm" data-cact="studio">Studio</button>` +
      `</div>`;

    card.addEventListener('click', async (ev) => {
      const b = ev.target.closest('[data-cact]');
      if (!b) return;
      const cact = b.dataset.cact;
      if (cact === 'expand' && typeof window.openMediaLightbox === 'function') {
        window.openMediaLightbox(asset.raw_prompt || 'Symbiote Imagine', url, isVid ? 'video' : 'image', null);
      } else if (cact === 'bandit-fb') {
        b.disabled = true;
        b.classList.add('active');
        fetch('/api/imagine/feedback', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: asset.id, signal: b.dataset.sig || 'thumbs_up' }),
        }).catch(() => {});
      } else if (cact === 'studio') {
        openAssetInStudio(asset, null);
      } else if (cact === 'animate') {
        openAssetInStudio(asset, 'video');
      } else if (cact === 'edit') {
        const inp = document.getElementById('input') || document.getElementById('chatInput');
        if (inp) { inp.value = 'Edit that image: '; inp.focus(); }
      } else if (cact === 'variation' && typeof window.usePrompt === 'function') {
        window.usePrompt(`Make me another variation picture of ${asset.raw_prompt || asset.prompt || ''}`);
      } else if (cact === 'cascade') {
        openAssetInStudio(asset, 'image');
        const p = document.getElementById('imPrompt');
        if (p) p.value = asset.raw_prompt || asset.prompt || '';
        runGenerate({ mode: 'image', route_profile: 'cascade', prompt: asset.raw_prompt || asset.prompt || '', aspect: '1:1', seed: asset.seed || -1 });
      } else if (cact === 'optics') {
        const origLbl = b.textContent;
        b.disabled = true;
        b.textContent = 'Grading...';
        try {
          const r = await fetch('/api/imagine/optics', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ asset_id: asset.id, preset: 'cinema_35mm', session_id: getSessionId() }),
          });
          const d = await r.json();
          if (d.ok && d.asset) {
            renderChatCard(container, { kind: 'imagine_media', media_kind: 'image', url: d.asset.url, asset: d.asset }, 'Organ69_Imagine (35mm Optics)');
            refreshBufferRail();
          }
        } finally {
          b.disabled = false;
          b.textContent = origLbl;
        }
      } else if (cact === 'hero') {
        openAssetInStudio(asset, 'image');
        const p = document.getElementById('imPrompt');
        if (p) p.value = asset.raw_prompt || asset.prompt || '';
        runGenerate({ mode: 'image', route_profile: 'hero', prompt: asset.raw_prompt || asset.prompt || '', aspect: '1:1', turbo_2stage: false, seed: -1 });
      } else if (cact === 'upscale') {
        const sc = Number(b.dataset.scale || 2);
        const origLbl = b.textContent;
        b.disabled = true;
        b.textContent = `Neural ${sc}x...`;
        try {
          const r = await fetch('/api/imagine/upscale', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ asset_id: asset.id, scale: sc, engine: 'neural', session_id: getSessionId() }),
          });
          const d = await r.json();
          if (d.ok && d.asset) {
            renderChatCard(container, { kind: 'imagine_media', media_kind: 'image', url: d.asset.url, asset: d.asset }, `Organ69_Imagine (${sc}x Neural)`);
            refreshBufferRail();
          }
        } finally {
          b.disabled = false;
          b.textContent = origLbl;
        }
      }
    });
    container.appendChild(card);
  }

  window.SymbioteImagine = {
    mount,
    refresh: refreshAll,
    openAssetInStudio,
    renderChatCard,
    handleChatStreamEvent,
    refreshBufferRail,
    toggleBufferRail,
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => { setTimeout(refreshBufferRail, 1200); });
  } else {
    setTimeout(refreshBufferRail, 1200);
  }
})();

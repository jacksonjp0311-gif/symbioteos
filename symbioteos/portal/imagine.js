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
    status: null,
    gallery: [],
    cast: [],
    filter: 'all',
    selectedAsset: null,
    refAssets: [],
    generating: false,
    progressPct: 0,
    livePreviewUrl: '',
    phaseText: 'Ready on Radeon 8060S Vulkan',
    activePipeStage: 'idle', // idle, director, lease, denoise, post, seal
    storyShots: [],
    installingPack: null,
    installNote: '',
  };

  function getSessionId() {
    if (typeof window.currentSessionId === 'string' && window.currentSessionId) return window.currentSessionId;
    return 'default';
  }

  function buildShellHtml() {
    return (
      '<div class="im-shell" id="imShell">' +
        '<div class="im-topbar">' +
          '<div class="im-brand-row">' +
            '<span class="im-title">Symbiote Imagine</span>' +
            '<span class="im-pill" id="imVulkanPill">Vulkan: probing...</span>' +
            '<span class="im-pill" id="imLeasePill">Lease: IDLE</span>' +
            '<span class="im-pill" id="imPowerPill">Power: AC</span>' +
            '<span class="im-pill" id="imDiskPill">Disk: --</span>' +
          '</div>' +
          '<div class="im-top-actions">' +
            '<button class="im-btn sm" data-act="warm-gpu" title="Keep FLUX.2-klein warm in Vulkan VRAM for sub-3s renders">Warm Hot GPU</button>' +
            '<button class="im-btn sm" data-act="park-gpu" title="Release resident sd-server VRAM immediately">Park GPU</button>' +
            '<button class="im-btn sm" data-act="toggle-cinema-hold" id="imCinemaHoldBtn" title="Keep Qwen4 paused across consecutive Cinema video clips">Cinema Hold: OFF</button>' +
            '<button class="im-btn sm primary" data-act="wake-llm" id="imWakeLlmBtn" style="display:none">Wake Qwen4</button>' +
            '<button class="im-btn sm" data-act="refresh-status">Refresh</button>' +
          '</div>' +
        '</div>' +
        '<div class="im-grid">' +
          '<div class="im-main">' +
            '<div class="im-card">' +
              '<div class="im-modes" id="imModeBar">' +
                '<button class="im-btn sm active" data-act="set-mode" data-mode="image">Image (Turbo)</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="edit">Edit (Multi-Ref)</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="video">Video (I2V / T2V)</button>' +
                '<button class="im-btn sm" data-act="set-mode" data-mode="storyboard">Storyboard Film</button>' +
                '<label class="im-btn sm" style="margin-left:auto;cursor:pointer">+ Ref Image<input type="file" id="imRefUpload" accept="image/png,image/jpeg,image/webp" style="display:none" /></label>' +
              '</div>' +
              '<div class="im-prompt-row">' +
                '<textarea class="im-prompt-input" id="imPrompt" placeholder="Describe what to create, edit, or animate... (Ctrl+Enter to fire on Vulkan GPU)"></textarea>' +
                '<button class="im-btn primary" id="imRunBtn" data-act="run-generate" style="min-width:116px">IMAGINE</button>' +
              '</div>' +
              '<div class="im-param-bar">' +
                '<label>Aspect <select class="im-select" id="imAspect"><option value="fast_sq">768 Turbo (~10s)</option><option value="draft_sq">512 Instant (~5s)</option><option value="1:1">1:1 Studio (1024)</option><option value="16:9">16:9 Wide</option><option value="9:16">9:16 Vertical</option><option value="4:3">4:3 Classic</option><option value="21:9">21:9 Cinema</option></select></label>' +
                '<label>Style <select class="im-select" id="imStyle"><option value="auto">Auto</option><option value="photoreal">Photoreal 35mm</option><option value="alienware_scifi">Alienware Sci-Fi</option><option value="anime_cinema">Anime Cinema</option><option value="concept_art">Concept Art</option><option value="macro_product">Macro Studio</option></select></label>' +
                '<label id="imCamWrap" style="display:none">Camera <select class="im-select" id="imCamera">' +
                  '<option value="auto">Auto Director</option><option value="dolly_in">Dolly In</option><option value="orbit_left">Orbit Left</option>' +
                  '<option value="pan_right">Pan Right</option><option value="aerial_pullback">Drone Pullback</option><option value="handheld_cinema">Handheld</option>' +
                  '<option value="slow_motion">Ultra Slow-Mo</option><option value="static_breathe">Living Still</option>' +
                '</select></label>' +
                '<label class="im-check"><input type="checkbox" id="imUseDirector" checked /> Qwen4 Director</label>' +
                '<label class="im-check"><input type="checkbox" id="imLivePreview" /> Live Denoise Preview</label>' +
                '<label class="im-check"><input type="checkbox" id="imAutoUpscale" /> Auto 2x Upscale</label>' +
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
                '<span id="imStageStatus">Ready on Radeon 8060S Vulkan</span>' +
                '<span id="imStageMeta">Zero-pickle GGUF/safetensors | SHA-256 Sealed</span>' +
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

  function renderStage() {
    const view = document.getElementById('imStageView');
    const dock = document.getElementById('imActionDock');
    const meta = document.getElementById('imStageMeta');
    const st = document.getElementById('imStageStatus');
    const fill = document.getElementById('imProgFill');
    if (!view || !dock) return;

    if (st) st.textContent = state.phaseText;
    if (fill) fill.style.width = `${Math.max(0, Math.min(100, state.progressPct))}%`;

    if (state.generating && state.livePreviewUrl) {
      view.innerHTML = `<img src="${esc(state.livePreviewUrl)}" alt="Live denoising preview" style="filter:saturate(1.06)" />`;
    } else if (state.selectedAsset) {
      const a = state.selectedAsset;
      const isVid = a.kind === 'video';
      if (isVid) {
        view.innerHTML = `<video src="${esc(a.url)}" poster="${esc(a.poster_url || '')}" controls autoplay loop playsinline></video>`;
      } else {
        view.innerHTML = `<img src="${esc(a.url)}" alt="${esc(a.raw_prompt || a.prompt || 'Generated')}" data-act="open-lb-stage" />`;
      }
      if (meta) {
        const sec = a.total_ms ? `${(Number(a.total_ms) / 1000).toFixed(2)}s` : '--';
        meta.textContent = `${a.width || '?'}x${a.height || '?'} | ${sec} | ${a.engine_path || a.pack_id || 'vulkan'} | seed=${a.seed ?? '-'} | SHA ${String(a.sha256 || '').slice(0, 12)}`;
      }
      dock.innerHTML =
        `<div class="im-action-group">` +
          `<button class="im-btn sm primary" data-act="animate-asset" data-id="${esc(a.id)}">Animate -> Video</button>` +
          `<button class="im-btn sm" data-act="edit-asset" data-id="${esc(a.id)}">Edit This</button>` +
          (isVid && a.last_frame_filename ? `<button class="im-btn sm" data-act="extend-asset" data-id="${esc(a.id)}">Extend Shot</button>` : '') +
          (!isVid ? `<button class="im-btn sm" data-act="upscale-asset" data-scale="2" data-id="${esc(a.id)}">2x Upscale</button>` : '') +
          `<button class="im-btn sm" data-act="variation-asset" data-id="${esc(a.id)}">Variation</button>` +
          `<button class="im-btn sm" data-act="pin-cast" data-id="${esc(a.id)}">Pin to Cast</button>` +
        `</div>` +
        `<div class="im-action-group">` +
          (!state.standalone ? `<button class="im-btn sm" data-act="send-to-chat" data-id="${esc(a.id)}">Discuss in Chat</button>` : '') +
          `<a class="im-btn sm" href="${esc(a.url)}" download="${esc(a.filename || 'imagine')}" style="text-decoration:none">Download</a>` +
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
    const ls = document.getElementById('imLeasePill');
    const pw = document.getElementById('imPowerPill');
    const dk = document.getElementById('imDiskPill');
    const ch = document.getElementById('imCinemaHoldBtn');
    const wk = document.getElementById('imWakeLlmBtn');
    const res = (sn.arbiter && sn.arbiter.resident_server) || {};
    if (vk) {
      vk.className = 'im-pill ' + (res.running ? 'hot' : (sn.binaries && sn.binaries.vulkan_ready ? '' : 'warn'));
      vk.textContent = res.running ? `Vulkan HOT (${res.active_pack_id})` : (sn.binaries && sn.binaries.vulkan_ready ? 'Vulkan Ready' : 'Vulkan Missing');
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
      prompt: promptEl ? promptEl.value.trim() : '',
      aspect: document.getElementById('imAspect')?.value || '1:1',
      style: document.getElementById('imStyle')?.value || 'auto',
      camera_motion: document.getElementById('imCamera')?.value || 'auto',
      use_director: Boolean(document.getElementById('imUseDirector')?.checked),
      live_preview: Boolean(document.getElementById('imLivePreview')?.checked),
      auto_upscale_2x: Boolean(document.getElementById('imAutoUpscale')?.checked),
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
    state.activePipeStage = 'director';
    state.phaseText = 'Starting Organ 69 synthesis...';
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
          renderStage();
          renderPipelineGraph();
        } else if (ev === 'lease') {
          state.activePipeStage = 'lease';
          state.phaseText = data.detail || `GPU Lease: ${data.lease_state}`;
          renderStage();
          renderPipelineGraph();
        } else if (ev === 'progress') {
          state.activePipeStage = 'denoise';
          const pct = data.total_steps ? Math.round(20 + (Number(data.step || 0) / Number(data.total_steps)) * 66) : 50;
          state.progressPct = pct;
          state.phaseText = `Denoising step ${data.step}/${data.total_steps} (${data.elapsed_s || 0}s)...`;
          renderStage();
        } else if (ev === 'preview' && data.preview_b64) {
          state.livePreviewUrl = data.preview_b64;
          renderStage();
        } else if (ev === 'complete' && data.asset) {
          state.selectedAsset = data.asset;
          state.livePreviewUrl = '';
          state.progressPct = 100;
          state.activePipeStage = 'seal';
          state.phaseText = `Sealed in ${(Number(data.asset.total_ms || 0) / 1000).toFixed(2)}s (${data.asset.engine_path || 'vulkan'})`;
          emitBio('bio:spark', { color: '#00f5c4' });
        } else if (ev === 'error') {
          state.phaseText = `Error: ${data.error || 'Generation failed'}`;
          state.progressPct = 0;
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
      } else if (act === 'upscale-asset') {
        state.phaseText = `Running 0-MB-VRAM ${el.dataset.scale || 2}x detail upscale...`;
        renderStage();
        const r = await fetch('/api/imagine/upscale', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ asset_id: aid, scale: Number(el.dataset.scale || 2), session_id: getSessionId() }),
        });
        const d = await r.json();
        if (d.ok && d.asset) { state.selectedAsset = d.asset; state.phaseText = `Upscaled to ${d.asset.width}x${d.asset.height} (0 MB GPU VRAM).`; }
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

  function renderChatCard(container, visual, organName) {
    if (!container || !visual) return;
    const asset = visual.asset || {};
    const isVid = visual.media_kind === 'video' || asset.kind === 'video';
    const url = visual.url || asset.url || '';
    const sec = asset.total_ms ? `${(Number(asset.total_ms) / 1000).toFixed(2)}s` : '--';
    const card = document.createElement('div');
    card.className = 'im-chat-card';
    card.innerHTML =
      `<div class="im-chat-head">` +
        `<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap">` +
          `<span class="pill ORGAN">${esc(organName || 'Organ69_Imagine')}</span>` +
          `<span class="pill SPEED">${esc(sec)} · ${esc(asset.engine_path || 'Vulkan')}</span>` +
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
        `<button class="im-btn sm primary" data-cact="animate">Animate -> Video</button>` +
        `<button class="im-btn sm" data-cact="edit">Edit in Flow</button>` +
        (!isVid ? `<button class="im-btn sm" data-cact="upscale">2x Upscale</button>` : '') +
        `<button class="im-btn sm" data-cact="variation">Variation</button>` +
        `<button class="im-btn sm" data-cact="studio">Open in Studio</button>` +
      `</div>`;

    card.addEventListener('click', async (ev) => {
      const b = ev.target.closest('[data-cact]');
      if (!b) return;
      const cact = b.dataset.cact;
      if (cact === 'expand' && typeof window.openMediaLightbox === 'function') {
        window.openMediaLightbox(asset.raw_prompt || 'Symbiote Imagine', url, isVid ? 'video' : 'image', null);
      } else if (cact === 'studio') {
        openAssetInStudio(asset, null);
      } else if (cact === 'animate') {
        openAssetInStudio(asset, 'video');
      } else if (cact === 'edit') {
        const inp = document.getElementById('chatInput');
        if (inp) { inp.value = '/edit '; inp.focus(); }
      } else if (cact === 'variation' && typeof window.usePrompt === 'function') {
        window.usePrompt(`/imagine ${asset.raw_prompt || asset.prompt || ''}`);
      } else if (cact === 'upscale') {
        b.disabled = true;
        b.textContent = 'Upscaling 2x...';
        try {
          const r = await fetch('/api/imagine/upscale', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ asset_id: asset.id, scale: 2, session_id: getSessionId() }),
          });
          const d = await r.json();
          if (d.ok && d.asset) {
            renderChatCard(container, { kind: 'imagine_media', media_kind: 'image', url: d.asset.url, asset: d.asset }, 'Organ69_Imagine (2x)');
          }
        } finally {
          b.disabled = false;
          b.textContent = '2x Upscale';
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
  };
})();

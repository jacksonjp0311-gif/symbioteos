/* ARCHIVED TECH (SymbioteOS v40.0): BioWave 4-Channel Telemetry Chart
 * Detached from the live Chat + 3D Organism sanctuary in v42.0 to enlarge and center
 * the 3D Organism and eliminate per-frame 2D chart overhead. Preserved for future
 * optional mounting inside the dedicated Telemetry tab.
 */
export function renderArchivedBioWaveChart(canvas, historyPoints, opts = {}) {
  if (!canvas || !Array.isArray(historyPoints) || !historyPoints.length) return;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const cw = canvas.clientWidth || 640;
  const ch = canvas.clientHeight || 110;
  if (canvas.width !== Math.round(cw * dpr) || canvas.height !== Math.round(ch * dpr)) {
    canvas.width = Math.round(cw * dpr);
    canvas.height = Math.round(ch * dpr);
  }
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(dpr, dpr);
  ctx.clearRect(0, 0, cw, ch);

  const padL = 32, padR = 46, padT = 14, padB = 14;
  const plotW = Math.max(40, cw - padL - padR);
  const plotH = Math.max(24, ch - padT - padB);
  const xAt = (i, n) => padL + (n <= 1 ? plotW : (i / (n - 1)) * plotW);
  const yAt = (v) => padT + (1.0 - Math.max(0.0, Math.min(1.0, v))) * plotH;

  const lanes = [
    { key: 'drift',   color: '#a78bfa', vals: historyPoints.map((p) => Number(p.drift || 0)) },
    { key: 'sheaf',   color: '#fbbf24', vals: historyPoints.map((p) => Number(p.sheaf || 0)) },
    { key: 'entropy', color: '#f472b6', vals: historyPoints.map((p) => Number(p.entropy || 0)) },
    { key: 'agree',   color: '#00f5c4', vals: historyPoints.map((p) => Number(p.agree || 0)) },
  ];

  const solo = opts.soloLane || null;
  lanes.forEach((lane) => {
    const m = lane.vals.length;
    if (!m) return;
    ctx.beginPath();
    ctx.moveTo(xAt(0, m), yAt(lane.vals[0]));
    for (let i = 0; i < m - 1; i++) {
      const x0 = xAt(i, m), y0 = yAt(lane.vals[i]);
      const x1 = xAt(i + 1, m), y1 = yAt(lane.vals[i + 1]);
      const cxm = (x0 + x1) * 0.5;
      ctx.bezierCurveTo(cxm, y0, cxm, y1, x1, y1);
    }
    ctx.strokeStyle = lane.color;
    ctx.globalAlpha = (solo && solo !== lane.key) ? 0.2 : 1.0;
    ctx.lineWidth = (solo === lane.key) ? 2.2 : 1.6;
    ctx.stroke();
  });
  ctx.restore();
}

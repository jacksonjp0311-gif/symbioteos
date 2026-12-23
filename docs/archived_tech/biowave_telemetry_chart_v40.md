# Archived Technology: BioWave 4-Channel Telemetry Chart (`v40.0`)

## Status
**Archived in SymbioteOS v42.0** (detached from the live Chat sanctuary DOM and 60fps `requestAnimationFrame` loop; preserved intact in `symbioteos/portal/archive/biowave_chart_legacy.js`).

## Why Archived
1. Reclaimed `~140px` of vertical sanctuary height at `1280x800` so the **3D Living Organism** can sit dead-center (`cy = ch * 0.49`) at `~1.17x` larger diameter (`~37%` more luminous surface area) with the closeable Sheaf Drift Notification docked cleanly underneath instead of overlapping the sphere.
2. Eliminated per-frame 2D telemetry canvas redraw overhead on the main Chat view while preserving full telemetry access inside the dedicated `Telemetry` tab, Organ 68 Decision Timeline Actuator, and Token MRI overlay.

## Preserved Technical Design (`symbioteos/portal/archive/biowave_chart_legacy.js`)
- **4 Independent Normalized Channels:**
  - `Agree / H^0 Consensus` (`#00f5c4`, `[0, 1]`)
  - `Token Entropy H_t` (`#f472b6`, normalized `H_t / 2.5 bits`)
  - `Sheaf H^1 Energy` (`#fbbf24`, normalized `E_sheaf / 2.2`)
  - `Mamba SSM Shift / Law 33 Drift` (`#a78bfa`, `[0, 1]`)
- **Rendering Primitives:** Horizontal-tangent cubic Bezier splines clipped strictly to plot bounds, `100% / 50% / 0%` reference grid, greedy vertical deconfliction (`minGap = 11.5px`) for right-edge live numeric callouts, interactive hover crosshair, and click-to-solo channel isolation.
- **Re-integration Path:** Can be re-mounted inside the dedicated `Telemetry` tab without touching the primary Chat + 3D Organism sanctuary.

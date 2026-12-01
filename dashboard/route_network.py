"""Self-contained animated route SVG for Streamlit.

The geographical outlines are precomputed from offline US basemap geometry,
so the dashboard has no additional runtime map dependency. Route positions
come exclusively from validated airport-coordinate lookup (airportsdata).
This is a connection diagram, not a real aircraft trajectory or flight timing.
"""
from __future__ import annotations

import html
import math
from pathlib import Path

import pandas as pd
import streamlit.components.v1 as components

MAP_PATHS = Path(__file__).resolve().parent / 'assets' / 'continental_us_paths.svg'


def _xy(lon: float, lat: float) -> tuple[float, float]:
    """Same linear projection used by the bundled static geographic outlines."""
    return 40 + (float(lon) + 126) * 15.25, 25 + (51 - float(lat)) * 14.6


def _qpath(x0: float, y0: float, x1: float, y1: float) -> str:
    # Small curve keeps overlapping opposite-direction routes recognizable.
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    curve = min(19.0, dist * 0.045)
    nx, ny = (-dy / dist, dx / dist) if dist else (0.0, 0.0)
    cx = (x0 + x1) / 2 + nx * curve
    cy = (y0 + y1) / 2 + ny * curve
    return f'M{x0:.2f} {y0:.2f} Q{cx:.2f} {cy:.2f} {x1:.2f} {y1:.2f}'


def render_route_map(routes: pd.DataFrame, selected_route: str, *, motion: bool = True) -> None:
    """Render a responsive USA route network with automatic SVG path shimmer.

    ``routes`` should already be filtered to geolocated rows. Animation only
    changes line appearance; no claim about plane position is made.
    """
    if routes.empty:
        return

    outlines = MAP_PATHS.read_text(encoding='utf-8')
    background, focus = [], []
    airports: dict[str, tuple[float, float]] = {}
    for _, r in routes.iterrows():
        x0, y0 = _xy(r['origin_lon'], r['origin_lat'])
        x1, y1 = _xy(r['dest_lon'], r['dest_lat'])
        p = _qpath(x0, y0, x1, y1)
        is_target = str(r['route_label']) == str(selected_route)
        score = r.get('on_time_pct')
        score_str = f'{float(score):.2f}%' if pd.notna(score) else 'belum dapat dihitung'
        desc = html.escape(
            f"{r['route_label']} | {int(r['flights']):,} penerbangan | "
            f"Ketepatan {score_str}"
        )
        if is_target:
            focus.append(
                f'<path d="{p}" class="rn-focus-halo"/>'
                f'<path d="{p}" class="rn-focus-base"><title>{desc}</title></path>'
                + (f'<path d="{p}" class="rn-moving-light" aria-hidden="true"/>' if motion else '')
            )
        else:
            background.append(
                f'<path d="{p}" class="rn-other-route"><title>{desc}</title></path>'
            )
        airports[str(r['origin_airport_code'])] = (x0, y0)
        airports[str(r['dest_airport_code'])] = (x1, y1)

    circles = []
    for code, (x, y) in sorted(airports.items()):
        circles.append(
            f'<g class="rn-airport-point"><circle cx="{x:.1f}" cy="{y:.1f}" r="5"/>'
            f'<text x="{x:.1f}" y="{y - 12:.1f}" text-anchor="middle">'
            f'{html.escape(code)}</text><title>Bandara {html.escape(code)}</title></g>'
        )

    focus_row = routes[routes.route_label.astype(str) == str(selected_route)].iloc[0]
    for col in ['origin', 'dest']:
        x, y = _xy(focus_row[f'{col}_lon'], focus_row[f'{col}_lat'])
        circles.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="9" class="rn-target-pin"/>')

    label = html.escape(str(selected_route))
    svg = f'''<!doctype html>
<html lang="id"><head><meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<style>
html,body {{margin:0;background:transparent;color:#E8F4FF;font-family:Arial,Helvetica,sans-serif;}}
.rn-panel {{position:relative;background:linear-gradient(140deg,#0b1e35,#0d233d);
  border:1px solid #315574;border-radius:18px;overflow:hidden;min-height:470px;}}
.rn-panel svg {{width:100%;height:450px;display:block;}}
.rn-other-route {{stroke:#6586AF;stroke-width:2;fill:none;opacity:.20;transition:opacity .2s;}}
.rn-focus-halo {{stroke:#37E8DE;stroke-width:10;fill:none;opacity:.13;filter:drop-shadow(0 0 8px #34DED9);}}
.rn-focus-base {{stroke:#38E2D6;stroke-width:3.5;fill:none;stroke-linecap:round;opacity:.8;}}
.rn-moving-light {{stroke:#E2FFFC;stroke-width:4.8;fill:none;stroke-linecap:round;
  stroke-dasharray:12 40;stroke-dashoffset:0;filter:drop-shadow(0 0 7px #49F6E5);
  animation:rnFlow 2.8s linear infinite;}}
@keyframes rnFlow {{to {{stroke-dashoffset:-208;}}}}
@media(prefers-reduced-motion:reduce) {{.rn-moving-light {{animation:none;}}}}
.rn-airport-point circle {{fill:#7FADFF;stroke:#EAF6FF;stroke-width:1.4;}}
.rn-airport-point text {{fill:#DBF4FF;font:600 13px Arial,Helvetica,sans-serif;paint-order:stroke;stroke:#0b1d33;stroke-width:3px;}}
.rn-target-pin {{fill:#FFE296;stroke:#FFF9DD;stroke-width:2.4;filter:drop-shadow(0 0 5px #FFD767);}}
.rn-route-tag {{position:absolute;left:20px;top:14px;padding:8px 11px;
  background:#102c47db;color:#C7F9F5;border:1px solid #387B84;border-radius:8px;
  font-size:12px;font-weight:700;max-width:calc(100% - 65px);white-space:nowrap;
  overflow:hidden;text-overflow:ellipsis;}}
.rn-hint {{position:absolute;right:15px;bottom:12px;color:#A4BCD5;font-size:11px;
  background:#0d213acc;border-radius:7px;padding:6px 8px;}}
</style></head><body>
<div class="rn-panel" aria-label="Peta rute penerbangan dan sorotan jalur terpilih">
  <div class="rn-route-tag">{label}</div>
  <svg viewBox="0 0 1000 480" role="img" aria-label="Peta Amerika Serikat. Jalur terpilih disorot.">
    {outlines}
    {''.join(background)}
    {''.join(focus)}
    {''.join(circles)}
  </svg>
  <div class="rn-hint">Garis menunjukkan koneksi, bukan lintasan GPS</div>
</div></body></html>'''
    components.html(svg, height=483, scrolling=False)

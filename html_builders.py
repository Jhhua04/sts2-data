import datetime
import html
import math
import plotly.graph_objects as go
import re
from wiki_urls import wiki_enemy_image_url, wiki_image_url, wiki_relic_image_url


# =============================================================================
# NAME CLEANERS
# =============================================================================

def clean_enemy_name(raw_id: str) -> str:
    part = raw_id.split('.')[-1]
    spaced = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', part)
    return spaced.title()

_FILLER_PREFIXES = re.compile(
    r'^(test_subject|encounter|unknown)[_\s]+', re.IGNORECASE
)

_CATEGORY_SUFFIXES = re.compile(r'_(boss|elite|normal|weak)$', re.IGNORECASE)

def clean_encounter_name(raw_id: str) -> str:
    """Return a clean display name for an encounter ID.

    Rules:
    - Strip trailing _BOSS, _ELITE, _NORMAL, or _WEAK suffixes.
    - Strip known filler prefixes (Test_Subject_, etc.).
    - Convert SCREAMING_SNAKE or CamelCase into spaced title case.
    """
    part = raw_id.split('.')[-1]  # drop any ENCOUNTER. prefix

    # Strip trailing _BOSS / _ELITE / _NORMAL / _WEAK (case-insensitive)
    part = _CATEGORY_SUFFIXES.sub("", part)

    # Strip generic filler prefixes
    part = _FILLER_PREFIXES.sub("", part)

    # Convert SCREAMING_SNAKE or CamelCase → spaced title
    # First replace underscores with spaces
    part = part.replace("_", " ").strip()
    # Then split CamelCase
    part = re.sub(r'(?<=[a-z])(?=[A-Z])', ' ', part)
    return part.title()


# =============================================================================
# HTML BUILDERS
# =============================================================================

def _dmg_color(val: float) -> str:
    if val == 0:
        return "#00b7ff"
    if val <= 8:
        return "#2ecc71"
    if val <= 18:
        return "#f0a500"
    return "#e74c3c"


def _fmt_num(val: float) -> str:
    return str(int(val)) if float(val).is_integer() else f"{val:.1f}"


def _format_win_delta(win_delta) -> tuple[str, str, float, float]:
    """Return (label, color, left_pct, width_pct) for a center-zero diverging win-delta bar."""
    if win_delta is None or (isinstance(win_delta, float) and math.isnan(win_delta)):
        return "—", "#888", 50.0, 0.0
    delta = float(win_delta)
    if delta > 0.05:
        w = min(delta / 50.0 * 50.0, 50.0)
        return f"+{delta:.1f}%", "#2ecc71", 50.0, w
    if delta < -0.05:
        w = min(-delta / 50.0 * 50.0, 50.0)
        return f"{delta:.1f}%", "#e74c3c", 50.0 - w, w
    return "0.0%", "#9ca3af", 50.0, 0.0


def build_enemy_grid_html(rows, mode: str) -> str:
    tiles = []
    for row in rows:
        name = html.escape(str(row["Name"]))
        encounters = int(row["Encounters"])
        min_dmg = int(row["Min Damage"])
        med_dmg = float(row["Median Damage"])
        max_dmg = int(row["Max Damage"])
        avg_turns = float(row["Avg Turns"])
        avg_potions = float(row["Avg Potions"])
        deaths_to = int(row.get("Deaths to", 0))
        members = row.get("Members", "")

        min_colour = _dmg_color(min_dmg)
        med_colour = _dmg_color(med_dmg)
        max_colour = _dmg_color(max_dmg)
        med_fmt = _fmt_num(med_dmg)

        stats_html = (
            f'    <div class="stat-row">'
            f'      <span class="stat-label-enemy">Encountered</span>'
            f'      <span class="stat-val-plain">{encounters}</span>'
            f'    </div>'
            + (
                f'    <div class="stat-row">'
                f'      <span class="stat-label-enemy">Killed By</span>'
                f'      <span class="stat-val-plain">{deaths_to}</span>'
                f'    </div>'
                if mode == "Encounters" else ""
            )
            +   f'<span class="stat-label-enemy">Damage Taken</span>'
            f'    <div class="dmg-triplet">'
            f'      <div class="dmg-cell"><span class="dmg-sub">Min</span><span class="dmg-num" style="color:{min_colour}">{min_dmg}</span></div>'
            f'      <div class="dmg-cell dmg-med"><span class="dmg-sub">Med</span><span class="dmg-num" style="color:{med_colour}">{med_fmt}</span></div>'
            f'      <div class="dmg-cell"><span class="dmg-sub">Max</span><span class="dmg-num" style="color:{max_colour}">{max_dmg}</span></div>'
            f'    </div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label-enemy">Avg Turns</span>'
            f'      <span class="stat-val-plain">{avg_turns:.1f}</span>'
            f'    </div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label-enemy">Avg Potions</span>'
            f'      <span class="stat-val-plain">{avg_potions:.2f}</span>'
            f'    </div>'
        )

        # ── ENCOUNTER TILE: large card, full-size portraits side by side ──────
        if mode == "Encounters" and members:
            member_list = [m.strip() for m in members.split(",") if m.strip()]
            portrait_parts = []
            for m in member_list:
                murl = wiki_enemy_image_url(m)
                m_safe = html.escape(m)
                minitials = "".join(w[0] for w in m.split()[:2]).upper()
                portrait_parts.append(
                    f'<div class="enc-portrait-wrap">'
                    f'  <div class="enc-portrait-img-wrap">'
                    f'    <img src="{murl}" class="enc-portrait-img" alt="{m_safe}"'
                    f'      onerror="this.style.display=\'none\';'
                    f'this.nextElementSibling.style.display=\'flex\';">'
                    f'    <div class="enc-portrait-placeholder">{minitials}</div>'
                    f'  </div>'
                    f'  <div class="enc-portrait-name">{m_safe.replace("_", " ")}</div>'
                    f'</div>'
                )

            portraits_html = "\n".join(portrait_parts)

            tiles.append(
                f'<div class="enc-tile">'
                f'  <div class="enc-portraits-row">{portraits_html}</div>'
                f'  <div class="card-body">'
                f'    <div class="card-name enc-name">{name.replace("_", " ")}</div>'
                f'{stats_html}'
                f'  </div>'
                f'</div>'
            )

        # ── MONSTER TILE ──────────────────────────────────────────────────────
        else:
            img_url = wiki_enemy_image_url(name)
            initials = "".join(w[0] for w in name.split()[:2]).upper()
            tiles.append(
                f'<div class="enc-tile">'
                f'  <div class="enc-portraits-row">'
                f'    <div class="enc-portrait-wrap">'
                f'      <div class="enc-portrait-img-wrap">'
                f'        <img src="{img_url}" class="enc-portrait-img" alt="{name.replace("_", " ")}"'
                f'          onerror="this.style.display=\'none\';'
                f'this.nextElementSibling.style.display=\'flex\';">'
                f'        <div class="enc-portrait-placeholder">{initials}</div>'
                f'      </div>'
                f'    </div>'
                f'  </div>'
                f'  <div class="card-body">'
                f'    <div class="card-name enc-name">{name.replace("_", " ")}</div>'
                f'{stats_html}'
                f'  </div>'
                f'</div>'
            )

    return "\n".join(tiles)


_CHAR_COLORS = {
    "Ironclad": "#D62000", "Silent": "#5EBD00", "Defect": "#3EB3ED",
    "Regent": "#E36600", "Necrobinder": "#CD4EED", "Fool": "#F0C808",
    "Colorless": "#A3A3A3",
}
_TYPE_COLORS = {
    "Attack": "#ff8172", "Skill": "#70fa70", "Power": "#798dff",
}


def build_baseline_bar_html(
    overall_wr: float,
    char_wr: dict[str, float],
    selected_char: str | None = None,
) -> str:
    """Build a compact horizontal summary bar showing overall and per-character baseline win rates."""
    pills = []
    overall_active = not selected_char or selected_char == "Colorless"
    overall_opacity = "1" if overall_active else "0.45"
    pills.append(
        f'<span style="background:#a3a3a322;color:#d4d4d8;border:1px solid #a3a3a355;'
        f'border-radius:6px;padding:3px 9px;font-size:12px;font-weight:600;opacity:{overall_opacity};'
        f'font-variant-numeric:tabular-nums">Overall: {overall_wr:.1f}%</span>'
    )
    for ch in ("Ironclad", "Silent", "Regent", "Necrobinder", "Defect", "Fool"):
        if ch not in char_wr:
            continue
        color = _CHAR_COLORS.get(ch, "#aaa")
        is_active = not selected_char or selected_char == ch
        opacity = "1" if is_active else "0.35"
        ring = f"box-shadow:0 0 0 1px {color};" if selected_char == ch else ""
        pills.append(
            f'<span style="background:{color}22;color:{color};border:1px solid {color}55;{ring}'
            f'border-radius:6px;padding:3px 9px;font-size:12px;font-weight:600;opacity:{opacity};'
            f'font-variant-numeric:tabular-nums">{html.escape(ch)}: {char_wr[ch]:.1f}%</span>'
        )
    return (
        '<div style="display:flex;flex-wrap:wrap;align-items:center;gap:8px;'
        'background:#16162a;border:1px solid #2a2a4a;border-radius:10px;padding:8px 12px;margin:4px 0 0">'
        '<span style="font-size:12px;font-weight:600;color:#8888aa;margin-right:4px">Baseline Win Rates</span>'
        + "".join(pills)
        + '</div>'
    )


def build_card_grid_html(rows, upgraded: bool, beta: bool) -> str:
    """Build the card grid tiles for the Cards page.

    `rows` is an iterable of dict-like records (e.g. from
    `df.to_dict("records")`) with keys: Card Name, Card Class, Type,
    Rarity, Cost, Offered, Picked, Wins, Pick Rate (%), Win Rate (%),
    Win Delta (%), Baseline (%).
    """
    tiles = []
    for row in rows:
        raw_name = row["Card Name"]
        raw_character = row["Card Class"]
        raw_type = row["Type"]
        name = html.escape(str(raw_name))
        character = html.escape(str(raw_character))
        card_type = html.escape(str(raw_type))
        offered = int(row["Offered"])
        picked = int(row["Picked"])
        wins = int(row["Wins"])
        pick_rate = float(row["Pick Rate (%)"])
        win_rate = float(row["Win Rate (%)"])
        baseline = float(row.get("Baseline (%)", 0.0))
        win_delta = row.get("Win Delta (%)")

        # Raw (unescaped) values are used for URL building and dict
        # lookups so HTML-escaping doesn't corrupt slugs or miss
        # known-value matches; escaped versions are display-only.
        img_url = wiki_image_url(raw_name, raw_character, upgraded, beta)
        initials = "".join(w[0] for w in raw_name.split()[:2]).upper()

        delta_text, delta_color, delta_left, delta_width = _format_win_delta(win_delta)

        badge_color = _CHAR_COLORS.get(raw_character, "#555")
        type_color = _TYPE_COLORS.get(raw_type, "#555")
        tooltip_html = (
            f'<div class="tt-title">{name}</div>'
            f'<div class="tt-char" style="color:{badge_color}">{character}</div>'
            f'<table class="tt-table">'
            f'<tr><td>Picked</td><td>{picked} / {offered} ({pick_rate:.1f}%)</td></tr>'
            f'<tr><td>Wins with card</td><td>{wins}</td></tr>'
            f'<tr><td>Win rate</td><td>{win_rate:.1f}%</td></tr>'
            f'<tr><td>Baseline</td><td>{baseline:.1f}%</td></tr>'
            f'<tr><td>Win delta</td><td style="color:{delta_color};font-weight:600">{delta_text}</td></tr>'
            f'</table>'
        ).replace('"', '&quot;')

        tiles.append(
            f'<div class="card-tile" data-tooltip="{tooltip_html}" data-badge="{badge_color}">'
            f'  <div class="card-img-wrap">'
            f'    <img src="{img_url}" class="card-art" alt="{name}"'
            f'      onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';">'
            f'    <div class="card-art-placeholder" style="display:none">{initials}</div>'
            f'  </div>'
            f'  <div class="card-body">'
            f'    <div class="card-name">{name}</div>'
            f'    <div class="char-badge" style="background:{badge_color}22;color:{badge_color};'
            f'border:1px solid {badge_color}55">{character}</div>'
            f'    <div class="char-badge" style="background:{type_color}22;color:{type_color};'
            f'border:1px solid {type_color}55">{card_type}</div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label">Pick</span>'
            f'      <span class="stat-ratio">{picked} / {offered}</span>'
            f'    </div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label">Win</span>'
            f'      <div class="delta-bar-col">'
            f'        <div class="delta-bar-wrap">'
            f'          <div class="delta-bar-mid"></div>'
            f'          <div class="delta-bar-fill" style="left:{delta_left:.1f}%;width:{delta_width:.1f}%;background:{delta_color}"></div>'
            f'        </div>'
            f'        <span class="delta-base-label">Base {baseline:.1f}%</span>'
            f'      </div>'
            f'      <span class="stat-val-delta" style="color:{delta_color}">{delta_text}</span>'
            f'    </div>'
            f'  </div>'
            f'</div>'
        )
    return "\n".join(tiles)


def build_relic_grid_html(rows) -> str:
    tiles = []
    for row in rows:
        raw_name = str(row["Relic Name"] or "Unknown")
        name = html.escape(raw_name)
        picked = int(row["Taken"])
        wins = int(row["Wins"])
        win_rate = float(row["Win Rate (%)"])
        baseline = float(row.get("Baseline (%)", 0.0))
        win_delta = row.get("Win Delta (%)")
        description = html.escape(str(row["Description"]))

        delta_text, delta_color, delta_left, delta_width = _format_win_delta(win_delta)

        img_url = wiki_relic_image_url(raw_name)
        initials = "".join(w[0] for w in raw_name.split()[:2]).upper()
        tooltip_html = (
            f'<div class="tt-title">{name}</div>'
            f'<div class="tt-desc">{description}</div>'
            f'<table class="tt-table">'
            f'<tr><td>Taken</td><td>{picked}</td></tr>'
            f'<tr><td>Wins with relic</td><td>{wins}</td></tr>'
            f'<tr><td>Win rate</td><td>{win_rate:.1f}%</td></tr>'
            f'<tr><td>Baseline</td><td>{baseline:.1f}%</td></tr>'
            f'<tr><td>Win delta</td><td style="color:{delta_color};font-weight:600">{delta_text}</td></tr>'
            f'</table>'
        ).replace('"', '&quot;')

        tiles.append(
            f'<div class="card-tile" data-tooltip="{tooltip_html}">'
            f'  <div class="relic-img-wrap">'
            f'    <img src="{img_url}" class="relic-art" alt="{name}"'
            f'      onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';">'
            f'    <div class="card-art-placeholder relic-placeholder" style="display:none">{initials}</div>'
            f'  </div>'
            f'  <div class="card-body">'
            f'    <div class="card-name">{name}</div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label">Taken</span>'
            f'      <span class="stat-ratio">{picked}</span>'
            f'    </div>'
            f'    <div class="stat-row">'
            f'      <span class="stat-label">Win</span>'
            f'      <div class="delta-bar-col">'
            f'        <div class="delta-bar-wrap">'
            f'          <div class="delta-bar-mid"></div>'
            f'          <div class="delta-bar-fill" style="left:{delta_left:.1f}%;width:{delta_width:.1f}%;background:{delta_color}"></div>'
            f'        </div>'
            f'        <span class="delta-base-label">Base {baseline:.1f}%</span>'
            f'      </div>'
            f'      <span class="stat-val-delta" style="color:{delta_color}">{delta_text}</span>'
            f'    </div>'
            f'  </div>'
            f'</div>'
        )
    return "\n".join(tiles)

# =============================================================================
# RUN HISTORY
# =============================================================================

DECK_CSS = """
.deck-wrap { position: relative; display: inline-block; }
.deck-trigger {
    color: #f0a500; font-weight: 600;
    border-bottom: 1px dotted #f0a500; cursor: default;
}
.deck-popup {
    display: none; position: fixed;
    background: #12121f; border: 1px solid #333355;
    border-radius: 8px; padding: 10px 12px;
    z-index: 9999; min-width: 260px; max-width: 420px;
    box-shadow: 0 8px 32px #00000088;
    pointer-events: auto;
}
.deck-wrap:hover .deck-popup { display: block; }
/* also kept open by JS when mouse is inside popup */
.deck-grid {
    display: grid; grid-template-columns: 1fr 1fr;
    gap: 5px;
}
.deck-card {
    position: relative;
    background: #1a1a2e; border: 1px solid #2a2a4a;
    border-radius: 4px; padding: 3px 7px;
    font-size: 12px; color: #ccc; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis;
    cursor: default;
    transition: border-color 0.15s, background 0.15s;
}
.deck-card:hover {
    border-color: #5b8dee;
    background: #1e1e3a;
    z-index: 2;
}
/* floating card image shown on individual card hover */
.deck-card-preview {
    display: none;
    position: fixed;
    z-index: 99999;
    pointer-events: none;
    border-radius: 8px;
    box-shadow: 0 8px 32px #000000cc;
    width: 180px;
    background: #1a1a2e;
    border: 1px solid #333355;
    overflow: hidden;
}
.deck-card-preview.visible { display: block; }
.deck-card-preview img {
    width: 100%;
    display: block;
    aspect-ratio: 3/4;
    object-fit: cover;
}
.deck-card-preview .preview-name {
    font-size: 12px; color: #ccc;
    padding: 4px 8px 6px;
    text-align: center;
    background: #12121f;
    border-top: 1px solid #2a2a4a;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.deck-card-preview .preview-placeholder {
    width: 100%; aspect-ratio: 3/4;
    display: flex; align-items: center; justify-content: center;
    background: linear-gradient(135deg, #2a2a4a 0%, #3a2060 100%);
    font-size: 28px; font-weight: 700; color: rgba(255,255,255,0.3);
}
"""

DECK_JS = """
(function() {
    // Position & show deck popup; keep it open while hovering popup itself
    document.querySelectorAll('.deck-wrap').forEach(function(wrap) {
        var popup = wrap.querySelector('.deck-popup');
        var hideTimer = null;

        function showPopup() {
            clearTimeout(hideTimer);
            var r = wrap.getBoundingClientRect();
            var popW = popup.offsetWidth || 260;
            var left = r.left;
            if (left + popW > window.innerWidth - 10) {
                left = window.innerWidth - popW - 10;
            }
            popup.style.left = left + 'px';
            popup.style.top  = (r.bottom + 4) + 'px';
            popup.style.display = 'block';
        }

        function scheduleHide() {
            hideTimer = setTimeout(function() {
                popup.style.display = 'none';
                preview.classList.remove('visible');
            }, 80);
        }

        wrap.addEventListener('mouseenter', showPopup);
        wrap.addEventListener('mouseleave', scheduleHide);
        popup.addEventListener('mouseenter', function() { clearTimeout(hideTimer); });
        popup.addEventListener('mouseleave', scheduleHide);
    });

    // Single shared card-image preview element
    var preview = document.createElement('div');
    preview.className = 'deck-card-preview';
    preview.innerHTML = '<img src="" alt=""><div class="preview-name"></div>';
    document.body.appendChild(preview);

    var previewImg  = preview.querySelector('img');
    var previewName = preview.querySelector('.preview-name');

    document.querySelectorAll('.deck-card').forEach(function(card) {
        card.addEventListener('mouseenter', function() {
            var imgSrc = card.dataset.img || '';
            var name   = card.textContent.trim();

            previewName.textContent = name;
            previewImg.style.display = 'block';

            if (imgSrc) {
                previewImg.src = imgSrc;
                previewImg.onerror = function() { previewImg.style.display = 'none'; };
                previewImg.onload  = function() { previewImg.style.display = 'block'; };
            } else {
                previewImg.style.display = 'none';
            }

            preview.classList.add('visible');
            positionPreview(card);
        });

        card.addEventListener('mouseleave', function() {
            preview.classList.remove('visible');
        });
    });

    function positionPreview(card) {
        var rect   = card.getBoundingClientRect();
        var pw     = preview.offsetWidth  || 180;
        var ph     = preview.offsetHeight || 240;
        var vw     = window.innerWidth;
        var vh     = window.innerHeight;
        var MARGIN = 8;

        // Prefer right of the deck popup; fall back to left of deck popup
        var left = rect.right + MARGIN;
        if (left + pw > vw - MARGIN) left = rect.left - pw - MARGIN;
        if (left < MARGIN) left = MARGIN;

        // Vertically centre on card; clamp to viewport
        var top = rect.top + rect.height / 2 - ph / 2;
        if (top < MARGIN) top = MARGIN;
        if (top + ph > vh - MARGIN) top = vh - ph - MARGIN;

        preview.style.left = left + 'px';
        preview.style.top  = top  + 'px';
    }
})();
"""

def _asc_badge(asc: int) -> str:
    if asc == 0:
        color = "#22f379"
    elif asc >= 10:
        color = "#c678dd"
    elif asc >= 6:
        color = "#e74c3c"
    elif asc >= 3:
        color = "#f0a500"
    else:
        color = "#5b8dee"
    return (
        f'<span style="background:{color}22;color:{color};border:1px solid {color}55;'
        f'border-radius:4px;padding:2px 8px;font-size:13px;font-weight:600">A{asc}</span>'
    )


def build_run_history_table_html(filtered) -> str:
    """Build the run-history HTML table (including header row).

    `filtered` is a list of run dicts with keys: timestamp, win,
    character, ascension, deck_size, deck, floor, killed_by.
    """
    rows_html = []
    for i, r in enumerate(filtered):
        dt = datetime.datetime.fromtimestamp(r["timestamp"]).strftime("%Y-%m-%d %H:%M")
        win_label = "✅ Win" if r["win"] else "💀 Loss"
        win_color = "#2ecc71" if r["win"] else "#e74c3c"
        # Raw values used for lookups/URLs; escaped versions for display text.
        raw_char = r.get("character", "")
        char_display = html.escape(str(raw_char))
        killed_by_display = html.escape(str(r["killed_by"])) if r["killed_by"] else ""
        char_color = _CHAR_COLORS.get(raw_char, "#aaa")
        killed_cell = (
            f'<span style="color:#e74c3c;font-size:12px">{killed_by_display}</span>'
            if killed_by_display else
            '<span style="color:#444">—</span>'
        )
        row_bg = "#1a1a2e" if i % 2 == 0 else "#16162a"
        deck_cards = r.get("deck") or []
        deck_items = []
        for orig_name in deck_cards:
            if not orig_name:
                continue
            is_upgraded = orig_name.endswith("+")
            base_name = orig_name.rstrip("+")
            img_url = html.escape(wiki_image_url(base_name, raw_char, is_upgraded, False), quote=True)
            deck_items.append(
                f'<div class="deck-card" data-img="{img_url}">{html.escape(orig_name)}</div>'
            )
        deck_items_html = "".join(deck_items)
        rows_html.append(
            f'<tr style="background:{row_bg}">'
            f'  <td style="padding:8px 12px;color:#888;font-size:13px">{dt}</td>'
            f'  <td style="padding:8px 12px;font-weight:600;color:{win_color}">{win_label}</td>'
            f'  <td style="padding:8px 12px">'
            f'    <span style="background:{char_color}22;color:{char_color};border:1px solid {char_color}55;'
            f'border-radius:4px;padding:2px 8px;font-size:13px;font-weight:600">{char_display}</span>'
            f'  </td>'
            f'  <td style="padding:8px 12px;text-align:center">{_asc_badge(r["ascension"])}</td>'
            f'  <td style="padding:8px 12px;text-align:center">'
            f'    <span class="deck-wrap">'
            f'      <span class="deck-trigger">{r["deck_size"]}</span>'
            f'      <div class="deck-popup"><div class="deck-grid">{deck_items_html}</div></div>'
            f'    </span>'
            f'  </td>'
            f'  <td style="padding:8px 12px;text-align:center;color:#ddd">{r["floor"]}</td>'
            f'  <td style="padding:8px 12px">{killed_cell}</td>'
            f'</tr>'
        )

    table_html = (
        '<table style="width:100%;border-collapse:collapse;font-family:sans-serif">'
        '<thead>'
        '<tr style="background:#12121f;border-bottom:2px solid #333355">'
        '  <th style="padding:10px 12px;text-align:left;color:#8888aa;font-size:13px;font-weight:600">Date</th>'
        '  <th style="padding:10px 12px;text-align:left;color:#8888aa;font-size:13px;font-weight:600">Outcome</th>'
        '  <th style="padding:10px 12px;text-align:left;color:#8888aa;font-size:13px;font-weight:600">Character</th>'
        '  <th style="padding:10px 12px;text-align:center;color:#8888aa;font-size:13px;font-weight:600">Ascension</th>'
        '  <th style="padding:10px 12px;text-align:center;color:#8888aa;font-size:13px;font-weight:600">Deck Size</th>'
        '  <th style="padding:10px 12px;text-align:center;color:#8888aa;font-size:13px;font-weight:600">Floors</th>'
        '  <th style="padding:10px 12px;text-align:left;color:#8888aa;font-size:13px;font-weight:600">Killed By</th>'
        '</tr>'
        '</thead>'
        '<tbody>'
        + "\n".join(rows_html) +
        '</tbody>'
        '</table>'
    )
    return table_html

def build_run_history_graph_html(filtered) -> str:
    # Process data in chronological order
    runs = filtered[::-1]
    
    run_numbers = []
    timestamps = []
    floors = []
    ascensions = []
    deck_sizes = []
    colors = []
    hover_texts = []
    
    for i, r in enumerate(runs):
        run_no = i + 1
        run_numbers.append(run_no)

        # 2. Append standard ISO datetime strings for Plotly to parse
        iso_ts = datetime.datetime.fromtimestamp(r["timestamp"]).isoformat()
        timestamps.append(iso_ts)

        # 3. Keep your formatted dt for the hover text
        dt = datetime.datetime.fromtimestamp(r["timestamp"]).strftime("%Y-%m-%d %H:%M")
        floor = r.get("floor", 0)
        asc = r.get("ascension", 0)
        deck = r.get("deck_size", 0)
        
        floors.append(floor)
        ascensions.append(asc)
        deck_sizes.append(deck)
        
        win = r.get("win", False)
        colors.append("#2ecc71" if win else "#e74c3c")
        
        char = html.escape(str(r.get("character", "Unknown")))
        killed_by = html.escape(str(r.get("killed_by", ""))) if not win else ""
        killed_by_text = re.sub(r'(\w+)(\W*)$', r'(\1)\2', killed_by)
        outcome = "Victory" if win else f"Killed by {killed_by_text}"
        
        # Build HTML-formatted string for the Plotly tooltip
        hover_text = (
            f"<b>Run #{run_no}</b><br><br>"
            f"Floor: {floor}<br>"
            f"Ascension: A{asc}<br>"
            f"Deck Size: {deck}<br>"
            f"Character: {char}<br>"
            f"Outcome: {outcome}<br>"
            f"Date: {dt}"
        )  
        hover_texts.append(hover_text)

    # Build the base figure (defaults to Floors Reached)
    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=run_numbers,
            y=floors,
            mode='lines+markers',
            line=dict(color='rgba(91, 141, 238, 0.4)', width=2),
            marker=dict(
                color=colors, 
                size=10,
                line=dict(color='#12121f', width=2)
            ),
            text=hover_texts,
            hovertemplate="%{text}<extra></extra>"
        )
    )

    # Configure Layout, Styling, and the Dropdown Menu
    fig.update_layout(
        plot_bgcolor='#12121f',
        paper_bgcolor='#0d0d1a',
        font=dict(color='#8888aa', family="sans-serif"),
        margin=dict(t=80, b=40, l=60, r=40),
        
        xaxis=dict(title='Run Number', gridcolor='#2a2a4a', zerolinecolor='#2a2a4a'),
        yaxis=dict(title='Floor', gridcolor='#2a2a4a', zerolinecolor='#2a2a4a', rangemode='tozero'),
        
        hoverlabel=dict(bgcolor='rgba(26, 26, 46, 0.95)', font_size=13, font_color='#ffffff', bordercolor='#333355'),
        
        updatemenus=[
            # X-AXIS DROPDOWN
            dict(
                active=0,
                direction="down",
                x=0.25,
                xanchor="left",
                y=1.15,
                yanchor="top",
                font=dict(color="#cccccc"),
                bgcolor="#12121f",
                bordercolor="#333355",
                buttons=[
                    dict(
                        label="X: Run Number", 
                        method="update", 
                        args=[
                            {"x": [run_numbers], "mode": "lines+markers"}, 
                            {
                                "xaxis.title.text": "Run Number",
                                "xaxis.type": "linear",
                                "xaxis.tickformat": ""
                            }
                        ]
                    ),      
                    dict(
                        label="X: Timestamp", 
                        method="update", 
                        args=[
                            # 4. Pass the full list of timestamps here instead of [dt]
                            {"x": [timestamps], "mode": "markers"}, 
                            {
                                "xaxis.title.text": "Date / Time",
                                "xaxis.type": "date",
                                "xaxis.tickformat": "%-m-%-d-%Y" 
                            }
                        ]
                    ),
                ]
            ),
            # Y-AXIS DROPDOWN
            dict(
                active=0,
                direction="down",
                x=0.0,
                xanchor="left",
                y=1.15,
                yanchor="top",
                font=dict(color="#cccccc"),
                bgcolor="#12121f",
                bordercolor="#333355",
                buttons=[
                    dict(label="Y: Floors", method="update", args=[{"y": [floors]}, {"yaxis.title.text": "Floor"}]),
                    dict(label="Y: Ascension", method="update", args=[{"y": [ascensions]}, {"yaxis.title.text": "Ascension"}]),
                    dict(label="Y: Deck Size", method="update", args=[{"y": [deck_sizes]}, {"yaxis.title.text": "Cards"}])
                ]
            ),
        ]
    )

    return fig.to_html(full_html=False, include_plotlyjs='cdn')
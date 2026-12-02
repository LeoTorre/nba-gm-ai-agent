"""Chart for RESULTS.md section 4.8 A: how often the agent lowered its score when one player was made weaker.

Reads results/claude_v1/hard120_cli/summary.json and writes graded_weakening.svg next to it. Standard library only.
Each bar is one weakening level, split into: score lower (correct direction), equal, higher (wrong direction).
"""
import json
from html import escape
from pathlib import Path

D = Path(__file__).resolve().parents[2] / 'results' / 'claude_v1' / 'hard120_cli'
SURFACE, INK, INK2, GRID = '#fcfcfb', '#0b0b0b', '#52514e', '#deddd6'
PARTS = [('score_lower_detected', 'Score lower (correct direction)', '#2a78d6', '#ffffff'),
         ('equal', 'Score equal', '#c3c2b7', INK),
         ('score_higher_wrong_direction', 'Score higher (wrong direction)', '#e34948', INK)]
FONT = 'font-family="system-ui, -apple-system, Segoe UI, Helvetica, Arial, sans-serif"'
W, H, X0, X1, TOP, BAR, STEP = 760, 330, 120, 600, 118, 34, 56


def text(x, y, s, size=13, fill=INK2, anchor='start', weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{escape(s)}</text>'


def main():
    g = json.loads((D / 'summary.json').read_text(encoding='utf-8'))['graded_weakening_by_level']
    levels = sorted(g, key=float)
    desc = '; '.join(f"{float(k):.0%} weaker: {g[k]['score_lower_detected']} lower, {g[k]['equal']} equal, "
                     f"{g[k]['score_higher_wrong_direction']} higher, of {g[k]['valid']}; mean drop {g[k]['mean_drop']}" for k in levels)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d" {FONT}>',
           '<title id="t">How often the agent lowered its score when one player was made weaker</title>', f'<desc id="d">{escape(desc)}</desc>',
           f'<rect width="{W}" height="{H}" rx="8" fill="{SURFACE}"/>',
           text(24, 34, 'The agent always noticed a 30% weaker player, but a 5% weaker one only about half the time', 16, INK, weight=600),
           text(24, 56, 'Share of trades by how the score changed from the real trade. Numbers in the bars are trades.')]
    x = 24
    for _, name, fill, _ in PARTS:
        out += [f'<rect x="{x}" y="75" width="12" height="12" rx="3" fill="{fill}"/>', text(x + 18, 86, name)]
        x += 42 + 5.9 * len(name)
    bottom = TOP + STEP * (len(levels) - 1) + BAR
    for p in (0, 25, 50, 75, 100):
        gx = X0 + (X1 - X0) * p / 100
        out += [f'<line x1="{gx}" y1="{TOP - 6}" x2="{gx}" y2="{bottom + 6}" stroke="{GRID}" stroke-width="1"/>',
                text(gx, bottom + 24, f'{p}%', 12, anchor='middle')]
    out.append(text(X1 + 26, TOP - 12, 'Mean score drop', 12))
    for i, k in enumerate(levels):
        y, n, x = TOP + STEP * i, g[k]['valid'], float(X0)
        assert sum(g[k][p[0]] for p in PARTS) == n
        out.append(text(X0 - 14, y + BAR / 2 + 5, f'{float(k):.0%} weaker', 14, INK, 'end', 600))
        shown = [p for p in PARTS if g[k][p[0]]]
        for j, (key, name, fill, ink) in enumerate(shown):
            v = g[k][key]
            w = (X1 - X0) * v / n
            gap = 2 if j < len(shown) - 1 else 0   # 2 px of surface between segments
            out.append(f'<rect x="{x:.1f}" y="{y}" width="{w - gap:.1f}" height="{BAR}" fill="{fill}"><title>{escape(f"{float(k):.0%} weaker: {name}, {v} of {n}")}</title></rect>')
            out.append(text(x + (w - gap) / 2, y + BAR / 2 + 5, str(v), 14, ink, 'middle', 600))
            x += w
        out.append(text(X1 + 26, y + BAR / 2 + 5, f"{g[k]['mean_drop']:.1f} points", 14, INK))
    out += [text(24, H - 16, f"Valid runs: {', '.join(str(g[k]['valid']) + ' of ' + str(g[k]['of']) for k in levels)}. One run per trade and level. Source: hard120_cli/summary.json", 12), '</svg>']
    (D / 'graded_weakening.svg').write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(desc)


if __name__ == '__main__':
    main()

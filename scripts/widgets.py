#!/usr/bin/env python3
"""Draws the profile widgets in assets/widgets from public GitHub data. Needs only python3 and the gh CLI."""
import base64, datetime as dt, json, pathlib, subprocess

LOGIN = 'programmistpotato'
HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent / 'assets' / 'widgets'
ATLAS = json.loads((HERE / 'glyphs.json').read_text())
CAT = base64.b64encode((HERE / 'cat-mini.png').read_bytes()).decode()
TOOLS = ['TypeScript', 'React', 'Node.js', 'Vite', 'Three.js', 'Electron', 'Swift', 'HTML & CSS', 'Git']

QUERY = '''query($login: String!) { user(login: $login) {
  contributionsCollection {
    totalCommitContributions totalPullRequestContributions
    contributionCalendar { totalContributions weeks { contributionDays { date weekday contributionCount contributionLevel } } }
  }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
    totalCount
    nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
  }
} }'''

NAVY = dict(a='#0b1030', b='#1c2059', ink='#eaf7ff', muted='#93a6dc', accent='#5fe3ff', soft='#ffffff', glow='#2fd6ff')
GOLD = dict(a='#ffda6b', b='#ffa332', ink='#2b1606', muted='#6e3f0c', accent='#c93a0a', soft='#fff6da', glow='#fff6d6')
LEVELS = {'FIRST_QUARTILE': '#1f5d8c', 'SECOND_QUARTILE': '#2a8fc0', 'THIRD_QUARTILE': '#43c4ea', 'FOURTH_QUARTILE': '#8ff5ff'}


def text(s, x, y, size, face='mono', fill='#000', anchor='start', track=0):
    font = ATLAS[face]
    scale = size / font['upm']
    glyphs = [font['g'].get(c, font['g']['?']) for c in s]
    width = sum(g[0] * scale + track for g in glyphs) - track
    x -= {'start': 0, 'middle': width / 2, 'end': width}[anchor]
    out = []
    for adv, d in glyphs:
        if d:
            out.append(f'<path transform="translate({x:.2f} {y}) scale({scale:.5f} {-scale:.5f})" d="{d}"/>')
        x += adv * scale + track
    return f'<g fill="{fill}">' + ''.join(out) + '</g>'


def card(name, title, theme, body, w=420, h=210):
    t = theme
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
<title>{title}</title>
<defs><clipPath id="c"><rect width="{w}" height="{h}" rx="22"/></clipPath>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset="1" stop-color="{t['b']}"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="{t['glow']}" stop-opacity=".45"/><stop offset="1" stop-color="{t['glow']}" stop-opacity="0"/></radialGradient></defs>
<style>
.fade{{animation:fade .6s ease-out both}}@keyframes fade{{from{{opacity:0;transform:translateY(8px)}}}}
.up{{transform-box:fill-box;transform-origin:50% 100%;animation:up .7s cubic-bezier(.2,.9,.25,1.2) both}}@keyframes up{{from{{transform:scaleY(0)}}}}
.wide{{transform-box:fill-box;transform-origin:0 50%;animation:wide 1.1s .3s cubic-bezier(.6,0,.2,1) both}}@keyframes wide{{from{{transform:scaleX(0)}}}}
.draw{{stroke-dasharray:1;animation:draw 2s .3s ease-in-out both}}@keyframes draw{{from{{stroke-dashoffset:1}}}}
.drift{{animation:drift 12s ease-in-out infinite}}@keyframes drift{{50%{{transform:translate(-36px,18px)}}}}
.flame{{transform-box:fill-box;transform-origin:50% 100%;animation:flame 1.3s ease-in-out infinite}}@keyframes flame{{50%{{transform:scale(.9,1.08) skewX(3deg)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#bg)"/><circle class="drift" cx="{w - 40}" cy="20" r="170" fill="url(#glow)"/>
{body}
</g></svg>
'''
    (OUT / f'{name}.svg').write_text(svg)


def stats(data, days, weeks):
    t = NAVY
    body = text('last 12 months', 26, 38, 13, fill=t['muted'])
    body += '<g class="fade">' + text(str(data['total']), 24, 108, 66, 'num', t['ink']) + text('contributions', 26, 132, 13, fill=t['accent']) + '</g>'
    rows = [('commits', data['commits']), ('pull requests', data['prs']), ('public repos', data['repos'])]
    for i, (label, value) in enumerate(rows):
        y = 56 + i * 34
        body += f'<g class="fade" style="animation-delay:{.2 + i * .12:.2f}s">' + text(label, 236, y, 13, fill=t['muted']) + text(str(value), 394, y + 2, 22, 'num', t['ink'], 'end') + '</g>'
    sums = [sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks][-30:]
    top = max(sums) or 1
    for i, v in enumerate(sums):
        height = 3 + 36 * v / top
        body += f'<rect class="up" style="animation-delay:{.4 + i * .025:.2f}s" x="{26 + i * 12.4:.1f}" y="{190 - height:.1f}" width="8" height="{height:.1f}" rx="2.5" fill="{t["accent"]}" fill-opacity="{.95 if v else .22}"/>'
    card('stats', 'Contributions in the last 12 months', t, body)


def streaks(days):
    counts = [d['contributionCount'] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    tail = counts if counts[-1] else counts[:-1]  # today is not over yet
    current = 0
    for c in reversed(tail):
        if not c:
            break
        current += 1
    return current, longest, sum(1 for c in counts if c)


def streak(days):
    t = GOLD
    current, longest, active = streaks(days)
    body = text('streak', 26, 38, 13, fill=t['muted'])
    body += ('<g transform="translate(262 34)"><g class="flame"><path fill="#ff5a1f" d="M62 0C70 34 112 52 112 96c0 30-24 52-54 52S4 128 4 98c0-24 14-38 24-52 2 14 8 22 17 25C40 42 48 18 62 0z"/>'
             '<path fill="#fff3c4" d="M60 70c4 20 28 28 28 50 0 15-13 26-29 26s-29-10-29-26c0-19 20-28 30-50z"/></g></g>')
    body += '<g class="fade">' + text(str(current), 24, 108, 66, 'num', t['ink']) + text('day in a row' if current == 1 else 'days in a row', 26, 132, 13, fill=t['accent']) + '</g>'
    for i, (label, value) in enumerate([('longest', longest), ('active days', active)]):
        x = 26 + i * 112
        body += f'<g class="fade" style="animation-delay:{.2 + i * .12:.2f}s">' + text(str(value), x, 176, 24, 'num', t['ink']) + text(label, x, 193, 11, fill=t['muted']) + '</g>'
    card('streak', 'Contribution streak', t, body)


def languages(repos):
    t = NAVY
    size, color = {}, {}
    for repo in repos:
        for edge in repo['languages']['edges']:
            name = edge['node']['name']
            size[name] = size.get(name, 0) + edge['size']
            color[name] = edge['node']['color'] or '#8b949e'
    total = sum(size.values()) or 1
    top = sorted(size.items(), key=lambda kv: -kv[1])[:5]
    rest = total - sum(v for _, v in top)
    if rest > 0:
        top.append(('Other', rest))
        color['Other'] = '#8b949e'
    body = text('languages in my repos', 26, 38, 13, fill=t['muted'])
    body += '<clipPath id="bar"><rect x="26" y="58" width="368" height="16" rx="8"/></clipPath><g clip-path="url(#bar)"><g class="wide">'
    x = 26.0
    for name, v in top:
        width = 368 * v / total
        body += f'<rect x="{x:.2f}" y="58" width="{width + .5:.2f}" height="16" fill="{color[name]}"/>'
        x += width
    body += '</g></g>'
    for i, (name, v) in enumerate(top):
        cx, y = 26 + (i % 2) * 192, 112 + (i // 2) * 34
        share = 100 * v / total
        body += f'<g class="fade" style="animation-delay:{.4 + i * .08:.2f}s"><circle cx="{cx + 6}" cy="{y - 4}" r="6" fill="{color[name]}"/>'
        body += text(name, cx + 20, y, 13, fill=t['ink']) + text('<1%' if share < 1 else f'{share:.0f}%', cx + 176, y, 13, fill=t['muted'], anchor='end') + '</g>'
    card('languages', 'Languages in my repositories', t, body)


def toolbox():
    t = GOLD
    body = text('toolbox', 26, 38, 13, fill=t['muted'])
    x, y, i = 26, 58, 0
    for tool in TOOLS:
        width = len(tool) * 8.4 + 26
        if x + width > 396:
            x, y = 26, y + 44
        dark = i % 3 == 0
        body += f'<g class="fade" style="animation-delay:{i * .08:.2f}s"><rect x="{x}" y="{y}" width="{width:.0f}" height="34" rx="17" fill="{t["ink"] if dark else t["soft"]}"/>'
        body += text(tool, x + width / 2, y + 22, 14, fill=t['soft'] if dark else t['ink'], anchor='middle') + '</g>'
        x += width + 10
        i += 1
    card('toolbox', 'Tools: ' + ', '.join(TOOLS).replace('&', 'and'), t, body)


def weekdays(days):
    t = NAVY
    names = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
    totals = [sum(d['contributionCount'] for d in days if d['weekday'] == i) for i in range(7)]
    best = max(range(7), key=totals.__getitem__)
    top = totals[best] or 1
    body = text('my week', 26, 38, 13, fill=t['muted']) + text('busiest: ' + names[best], 394, 38, 13, fill=t['accent'], anchor='end')
    for slot, day in enumerate([1, 2, 3, 4, 5, 6, 0]):  # Monday first
        x, height = 30 + slot * 53, 5 + 100 * totals[day] / top
        fill = t['accent'] if day == best else '#6f7fd6'
        body += f'<rect class="up" style="animation-delay:{.2 + slot * .08:.2f}s" x="{x}" y="{178 - height:.1f}" width="42" height="{height:.1f}" rx="7" fill="{fill}"/>'
        body += f'<g class="fade" style="animation-delay:{.6 + slot * .08:.2f}s">' + text(str(totals[day]), x + 21, 170 - height, 13, 'num', t['ink'], 'middle') + '</g>'
        body += text(names[day][:3], x + 21, 196, 11, fill=t['muted'], anchor='middle')
    card('weekdays', 'Contributions by day of the week', t, body)


def levels(total, prs, days):
    """Progress towards the next round number."""
    t = GOLD
    _, longest, active = streaks(days)
    rows = [('contributions', total, (50, 100, 250, 500, 1000, 2500, 5000)),
            ('pull requests', prs, (10, 25, 50, 100, 250, 500, 1000)),
            ('longest streak', longest, (3, 7, 14, 30, 60, 100, 366)),
            ('active days', active, (10, 30, 60, 100, 200, 300, 366))]
    body = text('next level', 26, 36, 13, fill=t['muted'])
    for i, (label, value, steps) in enumerate(rows):
        goal = next((s for s in steps if s > value), steps[-1])
        y = 62 + i * 36
        body += text(label, 26, y, 13, fill=t['ink']) + text(f'{value} / {goal}', 394, y, 13, 'num', t['ink'], 'end')
        body += f'<rect x="26" y="{y + 8}" width="368" height="8" rx="4" fill="{t["soft"]}"/>'
        width = 368 * min(value / goal, 1)
        body += f'<rect class="wide" style="animation-delay:{.3 + i * .12:.2f}s" x="26" y="{y + 8}" width="{width:.1f}" height="8" rx="4" fill="#e8480f"/>'
    card('levels', 'Progress to the next milestone', t, body)


def activity(weeks):
    t = GOLD
    sums = [sum(d['contributionCount'] for d in w['contributionDays']) for w in weeks]
    top, base, left, step = max(sums) or 1, 184, 30, 820 / max(len(sums) - 1, 1)
    points = [(left + i * step, base - 112 * v / top) for i, v in enumerate(sums)]
    path = f'M{points[0][0]:.1f} {points[0][1]:.1f}'
    for i in range(len(points) - 1):
        p0, p1, p2, p3 = points[max(i - 1, 0)], points[i], points[i + 1], points[min(i + 2, len(points) - 1)]
        # smooth curve that never dips under zero
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(p1[1] + (p2[1] - p0[1]) / 6, base))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(p2[1] - (p3[1] - p1[1]) / 6, base))
        path += f'C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]:.1f} {p2[1]:.1f}'
    peak = max(range(len(sums)), key=sums.__getitem__)
    px, py = points[peak]
    body = text('activity, week by week', 26, 36, 13, fill=t['muted'])
    body += text(f'best week: {sums[peak]}', 854, 36, 13, fill=t['accent'], anchor='end')
    body += f'<path class="fade" style="animation-delay:1s" d="{path}L{points[-1][0]:.1f} {base}H{left}Z" fill="#ff5a1f" fill-opacity=".3"/>'
    body += f'<path class="draw" pathLength="1" d="{path}" fill="none" stroke="{t["ink"]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>'
    body += f'<circle class="fade" style="animation-delay:1.8s" cx="{px:.1f}" cy="{py:.1f}" r="5.5" fill="#e8480f" stroke="{t["soft"]}" stroke-width="2.5"/>'
    month, last_x = None, -99
    for i, week in enumerate(weeks):
        first = dt.date.fromisoformat(week['contributionDays'][0]['date'])
        if first.month != month:
            if month is not None and points[i][0] - last_x > 34 and points[i][0] < 830:
                body += text(first.strftime('%b'), points[i][0], 204, 10, fill=t['muted'])
                last_x = points[i][0]
            month = first.month
    card('activity', 'Weekly contributions over the last 12 months', t, body, w=880, h=220)


def snake(weeks, total):
    """The cat chases a mouse along the contribution graph and eats the busy days."""
    cols, step, size, left, top = len(weeks), 15, 12, (880 - len(weeks) * 15 + 3) / 2, 66
    cells = 7 * cols
    loop = 32.0
    tick = loop / cells
    pos = lambda col, row: (left + col * step + size / 2, top + row * step + size / 2)
    body = text(f'{total} contributions', 26, 34, 13, fill=NAVY['muted'])
    body += text('the cat is hungry', 854, 34, 13, fill=NAVY['accent'], anchor='end')
    month, last_x = None, -99
    for col, week in enumerate(weeks):
        first = dt.date.fromisoformat(week['contributionDays'][0]['date'])
        x = left + col * step
        if first.month != month:
            if month is not None and x - last_x > 34 and x < 840:
                body += text(first.strftime('%b'), x, 57, 10, fill=NAVY['muted'])
                last_x = x
            month = first.month
        for day in week['contributionDays']:
            row = day['weekday']
            y = top + row * step
            body += f'<rect x="{x:.1f}" y="{y}" width="{size}" height="{size}" rx="3" fill="#fff" fill-opacity=".07"/>'
            fill = LEVELS.get(day['contributionLevel'])
            if fill:
                index = row * cols + (col if row % 2 == 0 else cols - 1 - col)
                body += f'<rect class="eat" style="animation-delay:{index * tick:.2f}s" x="{x:.1f}" y="{y}" width="{size}" height="{size}" rx="3" fill="{fill}"/>'
    cat_frames, mouse_frames = [], []
    for row in range(7):
        a, b = (0, cols - 1) if row % 2 == 0 else (cols - 1, 0)
        face = -1 if row % 2 == 0 else 1  # the mouse is drawn looking left
        for col, index in ((a, row * cols), (b, row * cols + cols - 1)):
            x, y = pos(col, row)
            percent = 100 * index / cells
            cat_frames.append(f'{percent:.3f}%{{transform:translate({x:.1f}px,{y}px)}}')
            mouse_frames.append(f'{percent:.3f}%{{transform:translate({x:.1f}px,{y}px) scale({face},1)}}')
    mouse = ('<path d="M-9 1C-6-5 4-6 8 0 10 3 8 5 4 5H-4C-7 5-9 3-9 1Z" fill="#ffc533"/><circle cx="-1" cy="-4" r="3.2" fill="#ffda6b"/>'
             '<circle cx="-6" cy="0" r="1" fill="#2b1606"/><path d="M8 2q7 4 11-2" fill="none" stroke="#ffc533" stroke-width="1.4" stroke-linecap="round"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="190" viewBox="0 0 880 190">
<title>A cat chasing a mouse across {total} contributions</title>
<defs><clipPath id="c"><rect width="880" height="190" rx="22"/></clipPath>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{NAVY['a']}"/><stop offset="1" stop-color="{NAVY['b']}"/></linearGradient></defs>
<style>
.eat{{animation:eat {loop}s linear infinite}}@keyframes eat{{0%,55%{{opacity:0}}62%,100%{{opacity:1}}}}
.cat{{animation:cat {loop}s linear infinite}}@keyframes cat{{{''.join(cat_frames)}}}
.mouse{{animation:mouse {loop}s linear {-6 * tick:.2f}s infinite}}@keyframes mouse{{{''.join(mouse_frames)}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.cat,.mouse{{display:none}}}}
</style>
<g clip-path="url(#c)"><rect width="880" height="190" fill="url(#bg)"/>
{body}
<g class="mouse">{mouse}</g>
<g class="cat"><image href="data:image/png;base64,{CAT}" x="-17" y="-18" width="34" height="34"/></g>
</g></svg>
'''
    (OUT / 'snake.svg').write_text(svg)


def main():
    raw = subprocess.run(['gh', 'api', 'graphql', '-f', f'query={QUERY}', '-f', f'login={LOGIN}'],
                         check=True, capture_output=True, text=True).stdout
    user = json.loads(raw)['data']['user']
    contributions = user['contributionsCollection']
    calendar = contributions['contributionCalendar']
    weeks = calendar['weeks']
    days = [d for w in weeks for d in w['contributionDays']]
    repos = user['repositories']
    OUT.mkdir(parents=True, exist_ok=True)
    stats(dict(total=calendar['totalContributions'], commits=contributions['totalCommitContributions'],
               prs=contributions['totalPullRequestContributions'], repos=repos['totalCount']), days, weeks)
    streak(days)
    languages(repos['nodes'])
    toolbox()
    weekdays(days)
    levels(calendar['totalContributions'], contributions['totalPullRequestContributions'], days)
    activity(weeks)
    snake(weeks, calendar['totalContributions'])


if __name__ == '__main__':
    main()

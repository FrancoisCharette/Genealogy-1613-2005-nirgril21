#!/usr/bin/env python3
"""Add links to the narrated YouTube videos on the pages they were made from.

Reads tools/video_links.json (which pages each video comes from, and the playlist of each series) and:
  * on every listed page and its English twin (page.en.htm), adds a small fixed box at the bottom left
    linking to the video(s) made from that page and to the whole series (playlist);
  * on the root index.html / index.en.html, adds a "Vidéos" line under each site that has videos.
The inserted HTML sits between <!--video-link--> and <!--/video-link--> so the script can be re-run
safely (it replaces its own previous output). Run it again after regenerating pages with i18n.py.

  python tools/video_links.py          # apply
  python tools/video_links.py --check  # only report what would change
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = json.load(open(os.path.join(ROOT, 'tools', 'video_links.json'), encoding='utf-8'))
START, END = '<!--video-link-->', '<!--/video-link-->'
BLOCK_RE = re.compile(re.escape(START) + '.*?' + re.escape(END), re.S)
BOX_STYLE = ('position:fixed;bottom:8px;left:8px;z-index:9999;max-width:min(560px,80vw);margin:0;padding:4px 9px;'
             'font:12px/1.5 Arial,Helvetica,sans-serif;color:#333;background:rgba(255,255,255,.93);'
             'border:1px solid #bbb;border-radius:4px;box-shadow:0 1px 3px rgba(0,0,0,.15)')
A_STYLE = 'color:#a0351c;text-decoration:none'


def watch(vid, pl):
    return f'https://www.youtube.com/watch?v={vid}&amp;list={pl}'


def playlist(pl):
    return f'https://www.youtube.com/playlist?list={pl}'


def a(href, text):
    return f'<a href="{href}" target="_blank" rel="noopener" style="{A_STYLE}">{html.escape(text)}</a>'


def en_twin(rel):
    b, e = os.path.splitext(rel)
    return b + '.en' + e


def box(videos, en):
    """videos: list of (id, title, playlist name) for one page."""
    pls = list(dict.fromkeys(v[2] for v in videos))
    links = [a(watch(v[0], DATA['playlists'][v[2]]), v[1]) for v in videos]
    series = [a(playlist(DATA['playlists'][p]), ('Whole series: ' if en else 'Toute la série : ') + p) for p in pls]
    label = '&#9654; Video (in French): ' if en else '&#9654; En vidéo : '
    return (f'{START}<div id="video-link" style="{BOX_STYLE}">{label}' + ' · '.join(links) +
            '<br>' + ' · '.join(series) + f'</div>{END}')


def put(path, block, check):
    raw = open(path, encoding='utf-8', newline='').read()
    if BLOCK_RE.search(raw):
        new = BLOCK_RE.sub(lambda m: block, raw, count=1)
    elif '<!--/lang-switch-->' in raw:
        new = raw.replace('<!--/lang-switch-->', '<!--/lang-switch-->' + block, 1)
    else:
        m = re.search(r'<body\b[^>]*>', raw, re.I)
        if not m:
            return 'no <body>'
        new = raw[:m.end()] + block + raw[m.end():]
    if new == raw:
        return 'unchanged'
    if not check:
        open(path, 'w', encoding='utf-8', newline='').write(new)
    return 'updated'


def root_index(path, en, check):
    raw = open(path, encoding='utf-8', newline='').read()
    raw2 = BLOCK_RE.sub('', raw)
    out = raw2
    for site, pls in DATA['site_playlists'].items():
        href = en_twin(site) if en and os.path.exists(os.path.join(ROOT, en_twin(site))) else site
        # insert after the closing </p> of the date line of the <li> holding this site's link
        m = re.search(r'<a href="' + re.escape(href) + r'">.*?(</li>)', out, re.S)
        if not m:
            m = re.search(r'<a href="' + re.escape(site) + r'">.*?(</li>)', out, re.S)
        if not m:
            continue
        label = 'Videos (in French): ' if en else 'Vidéos : '
        links = ' · '.join(a(playlist(DATA['playlists'][p]), p) for p in pls)
        block = f'{START}<p style="margin:.3rem 0 0;font-size:.95rem">&#9654; {label}{links}</p>{END}'
        out = out[:m.start(1)] + block + out[m.start(1):]
    if out == raw:
        return 'unchanged'
    if not check:
        open(path, 'w', encoding='utf-8', newline='').write(out)
    return 'updated'


def main():
    check = '--check' in sys.argv
    pages = {}
    for v in DATA['videos']:
        for p in v['pages']:
            pages.setdefault(p, []).append((v['id'], v['title'], v['playlist']))
    stats = {}
    for rel, vids in pages.items():
        for path_rel, en in ((rel, False), (en_twin(rel), True)):
            path = os.path.join(ROOT, path_rel)
            if not os.path.exists(path):
                if not en:
                    stats.setdefault('missing', []).append(path_rel)
                continue
            r = put(path, box(vids, en), check)
            stats.setdefault(r, []).append(path_rel)
    for name, en in (('index.html', False), ('index.en.html', True)):
        stats.setdefault(root_index(os.path.join(ROOT, name), en, check), []).append(name)
    for k, v in stats.items():
        print(f'{k}: {len(v)}' + (f'  {v[:10]}' if k in ('missing', 'no <body>') else ''))


if __name__ == '__main__':
    main()

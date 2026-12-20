"""Fetch a full-year ordo for a version from the running web container and parse it."""
import os, re, subprocess, urllib.parse, html

CONTAINER = os.environ.get('DO_ENGINE_CONTAINER', 'divinum-officium-fssp-northamerica-web-1')
ROW = re.compile(r"callbrevi\('(\d\d)-(\d\d)-(\d{4})'\);\">\d+</A></TD>(.*?)</TR>", re.S)


def strip(s):
    return html.unescape(re.sub(r'<[^>]*>', '', s)).strip()


def year(version, y):
    q = urllib.parse.urlencode({'kyear': y, 'kmonth': 14, 'version': version, 'compare': 0, 'yearlist': 1, 'command': ''})
    out = subprocess.run(['docker', 'exec', CONTAINER, 'curl', '--fail', '--silent', '--show-error', '--max-time', '150',
                          'http://localhost:8080/cgi-bin/horas/kalendar.pl?' + q],
                         capture_output=True, text=True, check=True).stdout
    days = {}
    for m in ROW.finditer(out):
        mo, d, yy, rest = m.groups()
        tds = re.findall(r'<TD[^>]*>(.*?)</TD>', rest, re.S)
        if len(tds) < 3:
            continue
        wi = next((i for i, t in enumerate(tds) if '<B>' in t), None)
        if wi is None:
            continue
        win_html = tds[wi]
        win = strip(win_html)
        # Upstream now displays commemorations beneath the winner in the same
        # cell. Keep them out of rank, but preserve them in extra.
        title, _, rank_and_more = win.partition('\u2002')
        rank_match = re.match(r'((?:I|V|X)+\. classis)(?:\s|$)', rank_and_more.strip())
        rank = rank_match.group(1) if rank_match else rank_and_more
        inline_extra = rank_and_more.strip()[len(rank):].strip() if rank_match else ''
        other = ' '.join(part for part in [
            *(strip(t) for i, t in enumerate(tds[:-1]) if i != wi),
            inline_extra,
        ] if part)
        days['%s-%s' % (mo, d)] = {'title': title.strip(), 'rank': rank.strip(), 'extra': other, 'raw': win}
    return days


if __name__ == '__main__':
    import sys, json
    r = year(sys.argv[1], int(sys.argv[2]))
    print(len(r))
    for k in sys.argv[3:]:
        print(k, r.get(k))

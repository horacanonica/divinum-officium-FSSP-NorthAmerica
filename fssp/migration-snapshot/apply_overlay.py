#!/usr/bin/env python3
"""Move fork calendar lines out of shared upstream files.

Run once, after the baseline snapshot, before merging upstream.
Does not touch the engine code; pair it with the Directorium and dialog hooks.
"""
import os, re, subprocess, shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
MB = 'd1de8f4715a546c8a737aa52bcb66f97602d34b1'
os.chdir(ROOT)

TOKEN_MAP = {
    '12-12n': '12-12np',
    '09-26n': '09-26np',
    '10-25n': '10-25np',
    '11-13n': '11-13np',
}
# Feast files we edited inside the shared tree, so his text must live under the new name.
FEASTS = list(TOKEN_MAP)


def git_show(path):
    r = subprocess.run(['git', 'show', '%s:%s' % (MB, path)], capture_output=True)
    if r.returncode != 0:
        return None
    return r.stdout.decode('utf-8')


def added_files():
    out = subprocess.check_output(
        ['git', 'diff', '--no-renames', '--name-only', '--diff-filter=A', MB, 'HEAD'], text=True)
    return set(out.splitlines())


def is_ours_line(line):
    if 'NAP-' in line:
        return True
    # Sacramento cathedral dedication, the whole token, not a substring of another word.
    return bool(re.search(r'(?:^| )Sacramento(?: |$)', line.split(';;')[-1] if ';;' in line else ''))


def restore_shared_tables():
    """Put NAP and Sacramento lines in Particular/. Restore Newcal on the shared lines."""
    paths = subprocess.check_output(
        ['git', 'diff', '--no-renames', '--name-only', '--diff-filter=M', MB, 'HEAD', '--',
         'web/www/Tabulae/Transfer', 'web/www/Tabulae/Stransfer', 'web/www/Tabulae/Tempora/Generale.txt'],
        text=True).splitlines()
    for path in paths:
        base = git_show(path)
        cur = open(path, encoding='utf-8').read()
        if base is None:
            continue
        base_lines = base.splitlines()
        base_set = set(base_lines)
        kept, moved = [], []
        for line in cur.splitlines():
            if is_ours_line(line):
                moved.append(line)
                continue
            swapped = re.sub(r'(^|[\s;])FSSP(?=$|\s)', r'\1Newcal', line)
            if swapped != line and swapped in base_set:
                kept.append(swapped)
            elif line in base_set:
                kept.append(line)
            elif re.search(r'(^|[\s;])FSSP(?=$|\s)', line) and '1960' not in line.split(';;')[-1]:
                # Nothing in data.txt still selects the bare tag FSSP. Dropping it
                # does not change a live calendar; restoring Newcal would if this
                # line never existed upstream.
                print('DROP-DEAD-FSSP', path, line)
            else:
                kept.append(line)
                print('KEEP-UNMATCHED', path, line)
        # Lines present at the fork point and absent now go back, except ones we intentionally replaced.
        kept_set = set(kept)
        for line in base_lines:
            if line not in kept_set and not is_ours_line(line):
                # only restore if we did not already keep its renamed form
                renamed = re.sub(r'(^| )Newcal(?= |$)', r'\1FSSP', line)
                if renamed not in cur.splitlines() and line not in kept_set:
                    kept.append(line)
        # Preserve base order for shared lines, then nothing of ours.
        order = {l: i for i, l in enumerate(base_lines)}
        kept.sort(key=lambda l: order.get(l, 10**9))
        text = '\n'.join(kept) + ('\n' if kept else '')
        open(path, 'w', encoding='utf-8').write(text)
        if not moved:
            continue
        if path.endswith('Tempora/Generale.txt'):
            dest = 'web/www/Tabulae/Tempora/Particular.txt'
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            prev = open(dest, encoding='utf-8').read().splitlines() if os.path.isfile(dest) else []
            merged = prev + [l for l in moved if l not in prev]
            open(dest, 'w', encoding='utf-8').write('\n'.join(merged) + '\n')
            print('moved', len(moved), 'to', dest)
            continue
        # web/www/Tabulae/Transfer/328.txt -> Transfer/Particular/328.txt
        parts = path.split('/')
        kind = parts[-2]  # Transfer or Stransfer
        dest_dir = os.path.join('web/www/Tabulae', kind, 'Particular')
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, parts[-1])
        prev = open(dest, encoding='utf-8').read().splitlines() if os.path.isfile(dest) else []
        merged = prev + [l for l in moved if l not in prev]
        open(dest, 'w', encoding='utf-8').write('\n'.join(merged) + '\n')
        print('moved', len(moved), 'to', dest)


def copy_feast_files():
    """His edited offices become <name>p files. Unedited languages inherit with @."""
    added = added_files()
    langs = [d for d in os.listdir('web/www/horas') if os.path.isdir(os.path.join('web/www/horas', d, 'Sancti'))]
    for feast, new in TOKEN_MAP.items():
        for lang in langs:
            src = 'web/www/horas/%s/Sancti/%s.txt' % (lang, feast)
            dst = 'web/www/horas/%s/Sancti/%s.txt' % (lang, new)
            if not os.path.isfile(src):
                continue
            base = git_show(src)
            current = open(src, encoding='utf-8').read()
            ours = src in added or (base is not None and base != current) or base is None
            if ours:
                shutil.copyfile(src, dst)
                print('copy', dst)
            else:
                open(dst, 'w', encoding='utf-8').write('@Sancti/%s\n' % feast)
                print('inherit', dst)
            # Shared file goes back to the fork point when upstream had it.
            # Files we created stay until the upstream merge; if upstream lacks them,
            # the shared name is removed so only the np file remains.
            if base is not None:
                open(src, 'w', encoding='utf-8').write(base)
            elif src in added:
                os.remove(src)
                print('removed fork-only shared name', src)


def retarget_references():
    """Point our kalendars and our @-includes at the np files. Leave upstream files alone."""
    added = added_files()
    modified = set(subprocess.check_output(
        ['git', 'diff', '--no-renames', '--name-only', '--diff-filter=M', MB, 'HEAD'], text=True).splitlines())
    ours = added | modified
    # NC.txt is restored to upstream separately; do not retarget it.
    skip = {'web/www/Tabulae/Kalendaria/NC.txt'}
    shared_feast = re.compile(r'/Sancti/(' + '|'.join(TOKEN_MAP) + r')\.txt$')
    pat = re.compile(r'\b(' + '|'.join(TOKEN_MAP) + r')\b')
    for dirpath, _, files in os.walk('web/www'):
        for fn in files:
            if not fn.endswith('.txt'):
                continue
            path = os.path.join(dirpath, fn)
            if path in skip or path not in ours or shared_feast.search(path):
                continue
            # Only our calendars and the offices we added. Shared transfer books stay upstream's.
            if '/Kalendaria/' not in path and '/Sancti/' not in path and '/Tempora/' not in path:
                continue
            text = open(path, encoding='utf-8').read()
            new = pat.sub(lambda m: TOKEN_MAP[m.group(1)], text)
            if new != text:
                open(path, 'w', encoding='utf-8').write(new)
                print('retarget', path)


def split_data_and_dialog():
    data = 'web/www/Tabulae/data.txt'
    lines = open(data, encoding='utf-8').read().splitlines()
    base = git_show(data).splitlines()
    fork, shared = [], []
    for l in lines:
        name = l.split(',', 1)[0]
        if name.startswith('Rubrics 1960 - ') and name not in ('Rubrics 1960 - 1960', 'Rubrics 1960 - 2020 USA'):
            fork.append(l)
        else:
            shared.append(l)
    # Shared file returns to the fork point (upstream merge then updates it).
    open(data, 'w', encoding='utf-8').write('\n'.join(base) + '\n')
    part = 'web/www/Tabulae/data.particular.txt'
    open(part, 'w', encoding='utf-8').write(
        'version,kalendar,transfer,stransfer,base,transferbase\n' + '\n'.join(fork) + '\n')
    print('particular rows', len(fork))
    dialog = 'web/www/horas/horas.dialog'
    open(dialog, 'w', encoding='utf-8').write(git_show(dialog))
    names = [l.split(',', 1)[0] for l in fork]
    open('web/www/horas/horas.particular.versions', 'w', encoding='utf-8').write(','.join(names) + '\n')


def main():
    restore_shared_tables()
    copy_feast_files()
    retarget_references()
    split_data_and_dialog()
    print('overlay files written')


if __name__ == '__main__':
    main()

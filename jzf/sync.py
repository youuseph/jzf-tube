#!/usr/bin/env python3
"""JZF Tube: przenosi zmiany z RideTube (JustAnotherPU/ridetube) do tego forka.

Fork to mechaniczna przeróbka oryginału, więc zamiast scalać, skrypt bierze świeżą wersję RideTube,
nakłada na nią te same zmiany (nazwy, łatki, pliki z jzf/overlay), puszcza testy autora i dopiero wtedy
zapisuje wynik w gałęzi jzf. Gdy oryginał zmienił miejsce, które łatamy, albo testy padają, nic nie
zapisuje i mówi, co poszło nie tak.

  python3 jzf/sync.py            sprawdź i przenieś nowe zmiany (commit w gałęzi jzf)
  python3 jzf/sync.py --check    tylko sprawdź, czy są nowe zmiany (kod 10 = są)
  python3 jzf/sync.py --force    przerób od nowa także bez nowych zmian
  python3 jzf/sync.py --ref TAG  weź wskazany commit lub tag oryginału zamiast upstream/main
Niczego nie publikuje i nie wgrywa do auta.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'jzf', 'UPSTREAM')
OVERLAY = os.path.join(ROOT, 'jzf', 'overlay')
SDK = os.path.expanduser('~/Desktop/iDrive7/idrive7-apps/oap-sdk')
SKIP = {'LICENSE', 'THIRD_PARTY_LICENSES', 'README.md', 'README.zh-CN.md', 'CHANGELOG.md', 'kit/LICENSE'}
NAMES = [('jap-ridetube-media', 'jzf-tube-media'), ('jap-ridetube-d', 'jzf-tube-d'), ('jap_ridetube', 'jzf_tube'),
         ('mgu-video-ridetube', 'mgu-video-jzftube'), ("'ridetube-remote'", "'jzftube-remote'"), ('RideTube', 'JZF Tube')]
PATHS = [('jap-ridetube-d', 'jzf-tube-d'), ('jap-ridetube-media', 'jzf-tube-media'), ('jap_ridetube', 'jzf_tube')]


class Stop(Exception):
    pass


def git(*a, cwd=ROOT):
    return subprocess.check_output(('git',) + a, cwd=cwd, text=True).strip()


def run(cmd, cwd, what):
    r = subprocess.run(cmd, cwd=cwd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if r.returncode:
        raise Stop(f'{what}: nie przeszło\n' + '\n'.join(r.stdout.splitlines()[-25:]))
    print('  ok  ' + what)


def edit(tree, rel, old, new, why, optional_if=None):
    p = os.path.join(tree, rel)
    s = open(p, encoding='utf-8').read()
    if optional_if and optional_if in s:
        return
    if s.count(old) != 1:
        raise Stop(f'łatka „{why}": w {rel} szukany fragment występuje {s.count(old)} razy (ma być 1) - oryginał zmienił to miejsce')
    open(p, 'w', encoding='utf-8').write(s.replace(old, new))


def polish(tree):
    """Polski: pomijane, gdy oryginał ma już pl.json (zgłoszenie przyjęte)."""
    loc = os.path.join(tree, 'kit', 'runtime', 'locales', 'pl.json')
    if os.path.exists(loc):
        print('  polski jest już w oryginale')
        return
    src = json.load(open(os.path.join(OVERLAY, 'kit', 'runtime', 'locales', 'pl.json'), encoding='utf-8'))
    fr = json.load(open(os.path.join(tree, 'kit', 'runtime', 'locales', 'fr.json'), encoding='utf-8'))
    missing = [k for k in fr if k not in src]
    gone = [k for k in src if k not in fr]
    if missing:
        raise Stop('polski: oryginał ma %d nowych tekstów bez tłumaczenia w jzf/overlay/kit/runtime/locales/pl.json:\n  ' % len(missing) + '\n  '.join(missing[:20]))
    json.dump({k: src[k] for k in fr}, open(loc, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if gone:
        print('  polski: pominięto %d tekstów, których oryginał już nie ma' % len(gone))
    edit(tree, 'kit/runtime/i18n.js', "    'zh-CN': () => 0,\n",
         "    pl: (n) => { // one | few | many\n        const mod100 = Math.abs(n) % 100, mod10 = mod100 % 10;\n        if (n === 1) return 0;\n"
         "        return mod10 >= 2 && mod10 <= 4 && !(mod100 >= 12 && mod100 <= 14) ? 1 : 2;\n    },\n    'zh-CN': () => 0,\n", 'polska liczba mnoga')
    p = os.path.join(tree, 'apps', 'jap_ridetube', 'app.json')
    t = open(p, encoding='utf-8').read()
    m = re.search(r'(\n(\s*)\[\n\s*"ru",\n\s*"[^"]+"\n\s*\])', t)
    if not m:
        raise Stop('polski: w app.json nie ma wpisu języka "ru", za którym wstawiam "pl"')
    ind = m.group(2)
    t = t[:m.start()] + f'\n{ind}[\n{ind}  "pl",\n{ind}  "Polski"\n{ind}],' + t[m.start():]
    json.loads(t)
    open(p, 'w', encoding='utf-8').write(t)
    edit(tree, 'kit/tools/test_runtime.js',
         "LATIN.forEach((tag) => test(tag + '.json: complete, the same placeholders, two plural forms, every letter drawn', () => {",
         "LATIN.forEach((tag) => test(tag + '.json: complete, the same placeholders, ' + (tag === 'pl' ? 'three' : 'two') + ' plural forms, every letter drawn', () => {",
         'test: nazwa dla pl')
    edit(tree, 'kit/tools/test_runtime.js', "        if (k.indexOf('|') >= 0) assert.strictEqual(cat[k].split('|').length, 2, k);",
         "        if (k.indexOf('|') >= 0) assert.strictEqual(cat[k].split('|').length, tag === 'pl' ? 3 : 2, k);   // Polish: one | few | many",
         'test: trzy formy dla pl')


def rename(tree):
    for base, dirs, files in os.walk(tree):
        for f in files:
            p = os.path.join(base, f)
            rel = os.path.relpath(p, tree)
            if rel in SKIP or os.path.islink(p):
                continue
            try:
                s = open(p, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                continue
            t = s
            for a, b in NAMES:
                t = t.replace(a, b)
            if t != s:
                open(p, 'w', encoding='utf-8').write(t)
    for base, dirs, files in os.walk(tree, topdown=False):   # od liści, żeby ścieżki rodziców zostały ważne
        for n in files + dirs:
            m = n
            for a, b in PATHS:
                m = m.replace(a, b)
            if m != n:
                os.rename(os.path.join(base, n), os.path.join(base, m))


def patches(tree):
    y = 'native/jzf-tube-d/ytd.js'
    s = open(os.path.join(tree, y), encoding='utf-8').read()
    m = re.search(r"const REPORT_URL = '[^']*';", s)
    if not m:
        raise Stop('łatka „wyłącz wysyłkę logów": w ytd.js nie ma stałej REPORT_URL')
    edit(tree, y, m.group(0), "const REPORT_URL = '';   // JZF Tube: no log relay of its own; logs never go to the RideTube author's relay (send_logs answers closed)", 'REPORT_URL')
    edit(tree, y, "    if (this.reporting) return undefined;\n    this.reporting = true;\n",
         "    if (this.reporting) return undefined;\n    if (!this.opts.reportUrl) return this.emit({ ev: 'logs_error', msg: 'closed' });   // no relay set: nothing is sent\n    this.reporting = true;\n",
         'send_logs bez serwera')
    a = os.path.join(tree, 'apps', 'jzf_tube', 'app.json')
    t = open(a, encoding='utf-8').read()
    t2 = re.sub(r'"loggingId": "[A-Z0-9]{4}"', '"loggingId": "JZFT"', t, count=1)
    if t2 == t:
        raise Stop('łatka „loggingId": nie znaleziono w app.json')
    open(a, 'w', encoding='utf-8').write(t2)
    edit(tree, 'tools/release.py', "REPO = 'JustAnotherPU/ridetube'", "REPO = 'youuseph/jzf-tube'", 'repo wydania')
    edit(tree, 'kit/tools/test_ridetube.js', "const keep = /^(ridetube|youtube|", "const keep = /^(jzf|tube|youtube|", 'test: nazwa nie jest angielskim słowem')
    ty = 'native/jzf-tube-d/test/test_ytd.js'
    edit(tree, ty, "{ ev: 'logs_error', msg: 'failed' });\n    });\n\n    // ---- send_logs through the real fetch helper",
         "{ ev: 'logs_error', msg: 'closed' });   // JZF Tube ships no relay\n    });\n\n    // ---- send_logs through the real fetch helper", 'test: logi zamknięte')
    edit(tree, ty, "const x = new Daemon(Object.assign({ someip: someip, srcGen: srcGen, cacheDir: hcache,",
         "const x = new Daemon(Object.assign({ reportUrl: 'https://relay.invalid', someip: someip, srcGen: srcGen, cacheDir: hcache,", 'test: raport ze zdrowiem')


def overlay(tree):
    os.makedirs(os.path.join(tree, 'docs'), exist_ok=True)
    shutil.move(os.path.join(tree, 'README.md'), os.path.join(tree, 'docs', 'README-RideTube-original.md'))
    for f in ('README.zh-CN.md', os.path.join('apps', 'jzf_tube', 'icon.svg')):
        if os.path.exists(os.path.join(tree, f)):
            os.remove(os.path.join(tree, f))
    shutil.copy(os.path.join(OVERLAY, 'README.md'), os.path.join(tree, 'README.md'))
    shutil.copy(os.path.join(OVERLAY, 'apps', 'jzf_tube', 'icon.png'), os.path.join(tree, 'apps', 'jzf_tube', 'icon.png'))
    shutil.copytree(os.path.join(ROOT, 'jzf'), os.path.join(tree, 'jzf'), ignore=shutil.ignore_patterns('__pycache__'))


def tests(tree):
    if os.path.isdir(SDK):
        os.symlink(SDK, os.path.join(tree, 'oap-sdk'))
    run('node kit/tools/test_runtime.js', tree, 'testy środowiska (bez paczki)')
    if os.path.isdir(SDK):
        run('python3 kit/tools/build.py jzf_tube', tree, 'budowa apki')
        run('node kit/tools/test_runtime.js', tree, 'testy środowiska (z paczką)')
        run('node kit/tools/test_ridetube.js', tree, 'testy apki')
    else:
        print('  UWAGA: brak oap-sdk (%s) - apka niezbudowana, jej testy pominięte' % SDK)
    run('node native/jzf-tube-d/test/test_ytd.js', tree, 'testy usługi')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--check', action='store_true'); ap.add_argument('--force', action='store_true'); ap.add_argument('--ref', default='upstream/main')
    o = ap.parse_args()
    if o.ref.startswith('upstream/'):
        subprocess.run(['git', 'fetch', '-q', '--tags', 'upstream'], cwd=ROOT, check=True)
    new = git('rev-parse', o.ref + '^{commit}')
    old = open(STATE).read().split()[0] if os.path.exists(STATE) else ''
    title = git('log', '-1', '--format=%s', new)
    if new == old and not o.force:
        print('Brak nowych zmian w RideTube (%s: %s).' % (new[:7], title)); return 0
    if old:
        print('Nowe zmiany w RideTube: %s -> %s' % (old[:7], new[:7]))
        try: print(git('log', '--oneline', '%s..%s' % (old, new)))
        except subprocess.CalledProcessError: pass
    if o.check:
        return 10
    if git('status', '--porcelain'):
        raise Stop('są niezapisane zmiany w repo - zapisz je albo odłóż przed synchronizacją')
    if git('rev-parse', '--abbrev-ref', 'HEAD') != 'jzf':
        raise Stop('przełącz się na gałąź jzf')
    tmp = tempfile.mkdtemp(prefix='jzf-sync-')
    tree = os.path.join(tmp, 'tree'); os.makedirs(tree)
    try:
        subprocess.run('git archive %s | tar -x -C "%s"' % (new, tree), cwd=ROOT, shell=True, check=True)
        polish(tree); rename(tree); patches(tree); overlay(tree)
        open(os.path.join(tree, 'jzf', 'UPSTREAM'), 'w').write(new + '  ' + title + '\n')
        print('Przeróbka nałożona, testy:')
        tests(tree)
        for n in os.listdir(ROOT):                       # podmień śledzone pliki; .git, dist, build, oap-sdk zostają
            if n not in ('.git', 'dist', 'oap-sdk', 'build'):
                p = os.path.join(ROOT, n)
                shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
        keep_built = {'dist', 'build', 'oap-sdk'}
        for n in os.listdir(tree):
            if n in keep_built: continue
            shutil.move(os.path.join(tree, n), os.path.join(ROOT, n))
        git('add', '-A')
        if not git('status', '--porcelain'):
            print('Wynik identyczny z obecnym stanem - nic do zapisania.'); return 0
        subprocess.run(['git', '-c', 'user.name=youuseph', '-c', 'user.email=youuseph@users.noreply.github.com', 'commit', '-q', '-m',
                        'Sync with RideTube %s (%s)' % (new[:7], title)], cwd=ROOT, check=True)
        print('Zapisano w gałęzi jzf: ' + git('log', '--oneline', '-1'))
        print('Dalej: zbuduj usługę (native/jzf-tube-d/build.sh), sprawdź na aucie, dopiero potem wydaj.')
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Stop as e:
        print('STOP: %s' % e); sys.exit(1)

# -*- coding: utf-8 -*-
"""Ночной раннер H8 для переписывания уже переведённых глав (1–250) с нуля.
Цепочка на главу: факт-лист (Beam) -> H8 (Iceman) -> check -> второй проход (Iceman) -> check.
Результаты: pipeline/h8_engine/rewritten/NNN.md (final/ не трогается), статус: rewritten/_status.tsv.
Использование:
  python run_rewrite.py --first 1 --last 250 --dry-run
  python run_rewrite.py --first 14 --last 20
  python run_rewrite.py --chapters 13,23
"""
import os, re, sys, json, time, shutil, argparse, subprocess

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ENG, 'work')
REWRITTEN = os.path.join(ENG, 'rewritten')
NODE = 'node'
CALL = os.path.join(ENG, 'scripts', 'call_models.cjs')
PY = sys.executable


def run(cmd, cwd=ENG, quiet=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0 and not quiet:
        print('CMD FAIL', ' '.join(cmd)[:160], r.stderr[-300:])
    return r


def node_call(jobs_path, out_md, tries=5, wait=25):
    for i in range(tries):
        if os.path.exists(out_md) and os.path.getsize(out_md) > 0:
            return True
        run([NODE, CALL, jobs_path], cwd=ENG)
        if os.path.exists(out_md) and os.path.getsize(out_md) > 0:
            return True
        time.sleep(wait)
    return False


def chapter_exists(n):
    return os.path.exists(os.path.join(ROOT, 'final', '%03d.md' % n))


def do_chapter(n, dry=False, facts_model='beam', force=False):
    nn = '%03d' % n
    wd = os.path.join(WORK, nn); os.makedirs(wd, exist_ok=True)
    final_out = os.path.join(REWRITTEN, nn + '.md')
    if os.path.exists(final_out) and not force:
        print('[%s] уже готово, пропуск' % nn); return 'skip'
    if not chapter_exists(n):
        print('[%s] нет final — пропуск' % nn); return 'nofinal'

    log = []
    if dry:
        print('[%s] DRY: facts -> H8 -> check -> clean -> check; результат %s' % (nn, final_out))
        return 'dry'

    # 1. факт-лист
    facts = os.path.join(wd, 'facts.txt')
    if not os.path.exists(facts) or force:
        make_facts_prompt = [PY, os.path.join(ENG, 'make_facts_prompt.py'), '--chapter', str(n), '--mode', 'rewrite', '--model', facts_model]
        run(make_facts_prompt)
        jp = os.path.join(wd, 'jobs_facts_%s.json' % nn)
        fm = os.path.join(wd, 'out_facts', 'facts_%s.md' % nn)
        if os.path.exists(fm) and force:
            os.remove(fm)
        ok = node_call(jp, fm, tries=4, wait=20)
        if not ok:
            print('[%s] FAIL факт-лист не получен' % nn); return 'fail_facts'
        t = open(fm, encoding='utf-8').read().strip()
        t = re.sub(r'^```[a-zA-Z]*\s*', '', t); t = re.sub(r'\s*```$', '', t)
        open(facts, 'w', encoding='utf-8').write(t + '\n')
        log.append('facts: yes')

    # 2. H8
    run([PY, os.path.join(ENG, 'make_h8_prompt.py'), '--chapter', str(n)])
    jp = os.path.join(wd, 'jobs_h8_%s.json' % nn)
    h8m = os.path.join(wd, 'out_h8', 'h8_%s.md' % nn)
    if os.path.exists(h8m) and force:
        os.remove(h8m)
    if not node_call(jp, h8m, tries=6, wait=25):
        print('[%s] FAIL H8 не получен' % nn); return 'fail_h8'
    cur_path = h8m
    log.append('h8: yes')

    # 3. check
    def check(path):
        rr = subprocess.run([PY, os.path.join(ENG, 'check_chapter.py'), '--chapter', str(n), '--result', path],
                            cwd=ENG, capture_output=True, text=True, encoding='utf-8', errors='replace')
        rep = json.load(open(os.path.join(wd, 'report.json'), encoding='utf-8'))
        return rep

    rep = check(cur_path)
    log.append('check: %s' % rep['status'])

    # 4. второй проход, если есть предупреждения или ошибки
    if rep['status'] != 'PASS':
        run([PY, os.path.join(ENG, 'make_clean_prompt.py'), '--chapter', str(n), '--result', cur_path])
        jp2 = os.path.join(wd, 'jobs_clean_%s.json' % nn)
        clm = os.path.join(wd, 'out_clean', 'clean_%s.md' % nn)
        if os.path.exists(clm):
            os.remove(clm)
        if node_call(jp2, clm, tries=6, wait=25):
            rep2 = check(clm)
            log.append('clean: %s' % rep2['status'])
            if rep2['status'] in ('PASS', 'WARN'):
                cur_path = clm
                rep = rep2
        else:
            log.append('clean: FAIL')

    # 5. сохранить результат (только годный: PASS/WARN; FAIL остаётся в work/NNN на ручной разбор)
    if rep['status'] == 'FAIL':
        open(os.path.join(wd, 'status.txt'), 'w', encoding='utf-8').write(' | '.join(log) + ' | FAIL')
        print('[%s] FAIL: в rewritten не сохранён, см. work/%s' % (nn, nn))
        return 'fail_check'
    os.makedirs(REWRITTEN, exist_ok=True)
    txt = open(cur_path, encoding='utf-8').read().strip()
    open(final_out, 'w', encoding='utf-8').write(txt + '\n')
    open(os.path.join(wd, 'status.txt'), 'w', encoding='utf-8').write(' | '.join(log) + ' | %s' % rep['status'])
    print('[%s] готово: %s | %s' % (nn, final_out, ' | '.join(log)))
    return rep['status']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--first', type=int, default=1)
    ap.add_argument('--last', type=int, default=250)
    ap.add_argument('--chapters', default='')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--facts-model', default='beam')
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--workers', type=int, default=1)
    ap.add_argument('--worker', type=int, default=0)
    a = ap.parse_args()
    nums = [int(x) for x in a.chapters.split(',') if x.strip()] if a.chapters else list(range(a.first, a.last + 1))
    if a.workers > 1:
        if not (0 <= a.worker < a.workers):
            raise SystemExit('worker должен быть от 0 до workers-1')
        nums = [x for i, x in enumerate(nums) if i % a.workers == a.worker]
    os.makedirs(REWRITTEN, exist_ok=True)
    statuses = []
    for n in nums:
        try:
            s = do_chapter(n, dry=a.dry_run, facts_model=a.facts_model, force=a.force)
        except Exception as e:
            print('[%03d] EXC: %r' % (n, e)); s = 'exc'
        statuses.append((n, s))
        if not a.dry_run:
            sp = os.path.join(REWRITTEN, '_status.tsv')
            line = '%d\t%s\t%s\n' % (n, s, time.strftime('%Y-%m-%d %H:%M:%S'))
            with open(sp, 'a', encoding='utf-8') as f:
                f.write(line)
    print('done:', len(statuses), '| summary:', {s: sum(1 for _, x in statuses if x == s) for _, s in statuses})


if __name__ == '__main__':
    main()

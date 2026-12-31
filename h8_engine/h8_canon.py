# -*- coding: utf-8 -*-
"""Канон для H8: выборка канонических написаний из глоссария под главу.
Полный лорбук не нужен: берём только те написания, что встречаются в тексте главы."""
import os, re, csv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ENDINGS = ['', 'а', 'я', 'о', 'е', 'ё', 'ы', 'и', 'у', 'ю', 'ь', 'й',
           'ом', 'ем', 'ам', 'ям', 'ах', 'ях', 'ой', 'ей', 'ою', 'ею',
           'ов', 'ев', 'ью', 'ию', 'ия', 'ие', 'ием', 'ии', 'ией',
           'ый', 'ий', 'ая', 'яя', 'ое', 'ее', 'ые', 'ие', 'ую', 'юю',
           'ого', 'его', 'ому', 'ему', 'ым', 'им', 'ых', 'их', 'ыми', 'ими',
           'ами', 'ями', 'ья', 'ье', 'ьи', 'ьев', 'ьям', 'ьями', 'ьях']
_END_RX = '(?:' + '|'.join(re.escape(e) for e in sorted(ENDINGS, key=len, reverse=True)) + ')'


def norm(s):
    return s.lower().replace('ё', 'е')


def _base(w):
    """Основа слова без падежного/родового окончания (грубо, только для поиска в тексте)."""
    w = norm(w)
    if len(w) <= 3:
        return w
    for e in sorted(ENDINGS, key=len, reverse=True):
        if e and w.endswith(e):
            b = w[:-len(e)]
            if len(b) >= 3:
                return b
    return w


def _word_re(w):
    w = norm(w)
    if len(w) <= 3:
        return re.escape(w) + _END_RX
    return re.escape(_base(w)) + _END_RX


def _phrase_re(ru):
    ru = re.sub(r'\([^)]*\)', ' ', ru)
    words = re.findall(r'[а-яa-z0-9]+', norm(ru))
    if not words:
        return None
    return r'(?<![а-яa-z0-9])' + r'[\s\-]+'.join(_word_re(w) + r'(?![а-яa-z0-9])' for w in words)


def _load_glossary(chapter):
    name = 'glossary.tsv' if chapter <= 50 else 'glossary_51.tsv'
    p = os.path.join(ROOT, 'glossary', name)
    rows = []
    if not os.path.exists(p):
        return rows
    with open(p, encoding='utf-8') as f:
        for r in csv.DictReader(f, delimiter='\t'):
            ru = (r.get('ru') or '').strip()
            if ru:
                rows.append({'ru': ru, 'type': (r.get('type') or 'термин').strip()})
    return rows


def select_terms(chapter, text):
    """Канонические написания, встречающиеся в тексте главы."""
    t = norm(text or '')
    out, seen = [], set()
    for r in _load_glossary(chapter):
        ru = r['ru']
        if ru in seen:
            continue
        rx = _phrase_re(ru)
        if rx and re.search(rx, t):
            seen.add(ru)
            out.append(r)
    return out


def missing_terms(chapter, ref_text, res_text):
    """Термины из эталона, пропавшие в результате (по каноническим написаниям)."""
    ref = [r['ru'] for r in select_terms(chapter, ref_text)]
    got = set(r['ru'] for r in select_terms(chapter, res_text))
    return [x for x in ref if x not in got]


def canon_block(chapter, text):
    terms = select_terms(chapter, text)
    if not terms:
        return ''
    by_type = {}
    for r in terms:
        by_type.setdefault(r['type'], []).append(r['ru'])
    lines = ['КАНОН (написания из глоссария — держись их дословно, другие варианты не используй):']
    for typ, rus in by_type.items():
        lines.append('- %s: %s' % (typ, '; '.join(rus)))
    return '\n'.join(lines)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    for n in [int(x) for x in sys.argv[1:]] or [14]:
        fp = os.path.join(ROOT, 'final', '%03d.md' % n)
        txt = open(fp, encoding='utf-8').read() if os.path.exists(fp) else ''
        print('=== глава %d ===' % n)
        print(canon_block(n, txt))

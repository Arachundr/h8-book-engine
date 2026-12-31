# -*- coding: utf-8 -*-
"""Шаг 3 движка H8: автопроверка результата главы.
Использование: python check_chapter.py --chapter 13 --result путь.md [--facts путь] [--ref путь] [--title "Глава 13. ..."]
Выход: work/NNN/report.json, work/NNN/report.md; код возврата 1 при жёстких ошибках.
"""
import os, re, sys, json, argparse, statistics
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h8_canon
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ENG, 'work')

CJK = re.compile(r'[\u4e00-\u9fff]')
LAT = re.compile(r'[A-Za-z]{2,}')
NUM = re.compile(r'\d+(?:[./]\d+)?')
ALLOW_LAT = re.compile(r'^(S\d+|L\d+|H\d+|JS|ZPT\d+|BMP|RPG|G\d*|II|III|IV)$')
HEAD_KILL = re.compile(
    r'(?:(?:снёс|снес|сносит|снесла|снесла|срубил|срубила|срезал|срезала|отрубил|отрубила|отсёк|отсек|проломил|раскроил|разнёс|разнес|разрубил|пробил)[^.!?\n]{0,45}голов)'
    r'|(?:голов(?:а|у|ы|ой|е)\s+[^,.;:!?\n]{0,20}(?:слетел|скатил|покатил|отлетел|полетел|отвалил|отделил|упал|брызнул))'
    r'|(?:голову\s+за\s+головой)|(?:обезглав\w*)'
    r'|(?:(?:снёс|снес|сносит|раскроил|проломил|разнёс|разрубил|вогнал)[^.!?\n]{0,35}череп)', re.I)
HEAD = re.compile(r'голов(?:а|у|ы|ой|е|ам|ами|ах|к|ки|ке|ку|кой)?\b', re.I)
PROF = re.compile(r'(?<![а-яёa-z])(бляд\w*|блят\w*|сук(?:а|и|у|е|ой|ам|ами|ах|ою)\b|ху[йяёе]\w*|пизд\w*|ёб\w*|еб(?:ал|ат|ет|ёт|ут|у|ан|аный|ать|ись)\w*|нахуй\w*|нихуя|охуе\w*|хуйн\w*|пиздец\w*|заеб\w*|отъеб\w*|хрен\w*|хер\w*|твою\s+мать)', re.I)
NAME_PAIR = re.compile(r'\b([А-ЯЁ][а-яё]+)\s+([А-ЯЁ][а-яё]+)\b')
CLICHE_PHRASES = ['холодок пробежал', 'сердце ёкнуло', 'сердце ушло в пятки', 'не просто', 'повисло в воздухе', 'в воздухе повисло', 'время остановилось', 'мир сузился', 'будто', 'словно']
BAD_TOKENS = ['assistant:', 'user:', '```']


def paras(t):
    return [p.strip() for p in t.split('\n\n') if p.strip() and not p.strip().startswith('#')]


def sents(t):
    out = []
    for p in paras(t):
        for s in re.split(r'(?<=[.!?…])\s+', p.replace('\n', ' ')):
            if s.strip():
                out.append(s.strip())
    return out


def _norm_sys(s):
    s = s.lower().replace('ё', 'е')
    s = re.sub(r'[\*`«»"“”„\']', '', s)
    s = re.sub(r'[.,;:!?—–-]+', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'^система\s+', '', s)
    return s


def sys_section(facts):
    """Сырой текст раздела «СИСТЕМА (дословно)» факт-листа (или пустая строка)."""
    lines = facts.splitlines()
    for i, l in enumerate(lines):
        if re.search(r'СИСТЕМА\s*\(дословно\)', l, re.I):
            head = l.split(':', 1)[1].strip() if ':' in l else ''
            body = ([head] if head else []) + lines[i + 1:]
            out = []
            for b in body:
                if b.strip().startswith('#'):
                    break
                out.append(b)
            return '\n'.join(out)
    return ''


def parse_text_sys(text):
    """Блоки «Система» из текста главы: строка > с **Система:**/**Статус:** начинает блок, продолжения приклеиваются."""
    blocks = []
    for l in text.splitlines():
        s = l.strip()
        if not s.startswith('>'):
            continue
        body = s.lstrip('>').strip()
        m = re.match(r'\*\*(?:Система|Статус):\*\*\s*(.*)$', body)
        if m:
            blocks.append(m.group(1))
        elif blocks:
            blocks[-1] += ' ' + body
        else:
            blocks.append(body)
    return blocks


def parse_fact_sys(facts):
    """Сообщения из блока «СИСТЕМА (дословно)» факт-листа или None, если блока нет."""
    lines = facts.splitlines()
    idx = None
    for i, l in enumerate(lines):
        if re.search(r'СИСТЕМА\s*\(дословно\)', l, re.I):
            idx = i
            break
    if idx is None:
        return None
    head = lines[idx]
    after = head.split(':', 1)[1].strip() if ':' in head else ''
    body = ([after] if after else []) + lines[idx + 1:]
    body = [b for b in body if b.strip()]
    if body and any(b.strip().startswith('>') for b in body):
        return parse_text_sys('\n'.join(body))
    msgs = []
    for l in body:
        s = l.strip()
        if s.startswith('#'):
            break
        m = re.match(r'^(?:[-*•]|\d+[.)、])\s+(.*)$', s)
        if m:
            msgs.append(m.group(1).strip())
        elif msgs and not re.search(r'[.!?»"\']$', msgs[-1].strip()):
            msgs[-1] += ' ' + s
        else:
            msgs.append(s)
    if len(msgs) == 1 and (re.search(r'(нет|отсутств)', msgs[0], re.I) or re.fullmatch(r'[-—–\s.]+', msgs[0])):
        return []
    return msgs


def strip_list_numbers(t):
    return '\n'.join(re.sub(r'^\s*\d+[.)]\s*', '', l) for l in t.splitlines())


def looks_like_name_pair(a, b):
    # отсечь частые не-имена
    stop = {'В', 'На', 'Он', 'Она', 'Его', 'Её', 'Это', 'Так', 'Как', 'Что', 'Когда', 'Потом', 'Вдруг', 'Если', 'Но', 'И', 'А'}
    return a not in stop and b not in stop


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', type=int, required=True)
    ap.add_argument('--result', required=True)
    ap.add_argument('--facts', default='')
    ap.add_argument('--ref', default='')
    ap.add_argument('--title', default='')
    a = ap.parse_args()
    n = a.chapter; nn = '%03d' % n
    wd = os.path.join(WORK, nn); os.makedirs(wd, exist_ok=True)
    res = open(a.result, encoding='utf-8').read().strip()

    facts_p = a.facts or os.path.join(wd, 'facts.txt')
    if not os.path.exists(facts_p):
        cf = os.path.join(wd, 'out_facts', 'facts_%s.md' % nn)
        facts_p = cf if os.path.exists(cf) else ''
    ref_p = a.ref or os.path.join(ROOT, 'final', '%03d.md' % n)
    facts = open(facts_p, encoding='utf-8').read() if facts_p else ''
    ref = open(ref_p, encoding='utf-8').read() if os.path.exists(ref_p) else ''

    errors, warnings, infos = [], [], []

    # заголовок
    expected_title = a.title
    if not expected_title and ref:
        expected_title = ref.splitlines()[0].strip()
    if not expected_title and facts:
        m = re.search(r'Заголовок главы:\s*`?([^`\n]+)', facts)
        if m:
            expected_title = '# ' + m.group(1).strip()
    if expected_title:
        got = res.splitlines()[0].strip() if res else ''
        if got.lstrip('# ').strip() != expected_title.lstrip('# ').strip():
            errors.append('заголовок: ожидался «%s», получен «%s»' % (expected_title, got))

    # система: сверяем содержимое сообщений; порядок, склейка и префиксы допустимы
    fact_sys = parse_fact_sys(facts)
    fact_sec = sys_section(facts)
    ref_sys = parse_text_sys(ref)
    got_sys = parse_text_sys(res)
    got_norm = [_norm_sys(x) for x in got_sys if _norm_sys(x)]
    got_text = ' '.join(got_norm)
    src_pool = ' '.join([_norm_sys(fact_sec)] + [_norm_sys(x) for x in ref_sys])
    bad = [b for b in got_norm if b not in src_pool]
    if bad:
        errors.append('блоки «Система» не совпадают с факт-листом/эталоном: %s' % '; '.join(x[:60] for x in bad[:3]))
    expected = fact_sys if fact_sys else ref_sys
    miss_sys = [_norm_sys(x) for x in expected if _norm_sys(x) and _norm_sys(x) not in got_text]
    if miss_sys:
        errors.append('в тексте не найдены сообщения «Системы» (ожидалось %d, получено блоков %d): %s' % (len(expected), len(got_sys), '; '.join(x[:60] for x in miss_sys[:2])))

    # cjk / latin
    cjk = CJK.findall(res)
    if cjk:
        errors.append('иероглифы в тексте: %d' % len(cjk))
    lat = sorted(set(LAT.findall(res)))
    ref_lat = set(LAT.findall(ref)) | set(LAT.findall(facts))
    bad_lat = [x for x in lat if x not in ref_lat and not ALLOW_LAT.match(x)]
    if bad_lat:
        errors.append('посторонняя латиница: %s' % ', '.join(bad_lat))
    for b in BAD_TOKENS:
        if b in res:
            errors.append('служебный мусор: %s' % b)

    # числа
    ref_nums = set(NUM.findall(strip_list_numbers(facts))) | set(NUM.findall(ref))
    res_nums = set(NUM.findall(res))
    missing = sorted(ref_nums - res_nums)
    extra = sorted(res_nums - ref_nums)
    if missing:
        warnings.append('числа из эталона не найдены цифрами: %s' % ', '.join(missing[:20]))
    if extra:
        warnings.append('числа, которых нет в эталоне: %s' % ', '.join(extra[:20]))

    # объём против прежнего финала и канонические написания
    ref_chars = len(ref.strip())
    ratio = round(len(res) / ref_chars, 2) if ref_chars else 0
    if ref_chars and ratio < 0.85:
        warnings.append('объём меньше прежнего финала на %d%% (было %d, стало %d) — разверни сцены и верни детали по факт-листу' % (round((1 - ratio) * 100), ref_chars, len(res)))
    if ref:
        miss_terms = h8_canon.missing_terms(n, ref, res)
        if miss_terms:
            warnings.append('канонические написания из прежнего финала не найдены: %s' % ', '.join(miss_terms[:12]))

    # головы и клише
    res_body = '\n'.join(res.splitlines()[1:]) if res.startswith('# ') else res
    hk = [m.group(0) for m in HEAD_KILL.finditer(res_body)]
    heads = [m.group(0) for m in HEAD.finditer(res_body)]
    if hk:
        warnings.append('боевые «головы»/черепа: %d — %s' % (len(hk), '; '.join(x.strip()[:60] for x in hk[:6])))
    if len(heads) > 2:
        warnings.append('слово «голов*» встречается %d раз' % len(heads))
    budto = len(re.findall(r'будто', res, re.I)); slovno = len(re.findall(r'словно', res, re.I))
    if budto + slovno > 3:
        warnings.append('сравнений «будто/словно» много: %d (будто %d, словно %d)' % (budto + slovno, budto, slovno))
    for c in CLICHE_PHRASES:
        if c in ('будто', 'словно'):
            continue
        if c in res.lower():
            warnings.append('штамп: «%s»' % c)

    # имена
    pairs = Counter(a1 + ' ' + a2 for a1, a2 in NAME_PAIR.findall(res) if looks_like_name_pair(a1, a2))
    top = pairs.most_common(6)
    body_len = max(1, len(res))
    if top:
        top_name, top_n = top[0]
        if top_n >= 12 or top_n * 1000 / body_len > 3.0:
            warnings.append('частые имена: %s (%d раз, %.2f на 1000 знаков)' % (top_name, top_n, top_n * 1000 / body_len))
    # ритм
    ss = sents(res)
    lens = [len(re.findall(r'[А-Яа-яЁёA-Za-z]+', s)) for s in ss] or [0]
    avg = round(statistics.mean(lens), 1); sd = round(statistics.pstdev(lens), 1)
    long_pct = round(sum(1 for x in lens if x >= 20) * 100 / max(1, len(lens)))
    short_pct = round(sum(1 for x in lens if x <= 5) * 100 / max(1, len(lens)))
    if sd < 4.5:
        warnings.append('ритм однообразный: разброс длины %.1f' % sd)
    # мат
    prof = [m.group(0).lower() for m in PROF.finditer(res)]
    bляд = sum(1 for x in prof if x.startswith('бляд'))
    if len(prof) > 6:
        warnings.append('много мата/брани: %d вставок' % len(prof))
    if bляд > 1:
        warnings.append('«блядь» повторяется: %d раз' % bляд)
    if '***' in res:
        warnings.append('есть разделители *** (нужны абзацные переходы)')
    # повторы в начале предложений
    starts = Counter(re.sub(r'[^А-Яа-яЁёA-Za-z].*$', '', s).lower() for s in ss if s)
    for w, c in starts.most_common(3):
        if w in ('он', 'она', 'юэ', 'бай', 'но', 'и') and c >= max(8, len(ss) // 8):
            warnings.append('частые зачины предложений: «%s…» — %d раз' % (w, c))

    report = {
        'chapter': n, 'result': os.path.abspath(a.result), 'chars': len(res), 'ref_chars': ref_chars, 'ratio': ratio, 'paras': len(paras(res)),
        'title_ok': not any(e.startswith('заголовок') for e in errors),
        'sys_ok': not any(e.startswith('блоки') for e in errors),
        'names_top': top, 'head_kill': len(hk), 'head_words': len(heads), 'budto': budto, 'slovno': slovno,
        'avg_sent': avg, 'sd_sent': sd, 'long_pct': long_pct, 'short_pct': short_pct,
        'prof_n': len(prof), 'prof': prof, 'latin': lat, 'bad_latin': bad_lat,
        'numbers_missing': missing, 'numbers_extra': extra,
        'errors': errors, 'warnings': warnings,
        'status': 'FAIL' if errors else ('WARN' if warnings else 'PASS'),
    }
    open(os.path.join(wd, 'report.json'), 'w', encoding='utf-8').write(json.dumps(report, ensure_ascii=False, indent=2))
    lines = ['# Проверка главы %d: %s' % (n, report['status'])]
    if errors:
        lines.append('\n## Ошибки (обязательно исправить)')
        lines += ['- ' + e for e in errors]
    if warnings:
        lines.append('\n## Предупреждения (на второй проход)')
        lines += ['- ' + w for w in warnings]
    lines += ['', '## Метрики', 'знаков %d, абзацев %d, ср. фраза %.1f, разброс %.1f, длинных %d%%, коротких %d%%' % (len(res), len(paras(res)), avg, sd, long_pct, short_pct),
              'имена: %s' % ', '.join('%s×%d' % x for x in top), '«голов*» %d, боевых голов/черепов %d, будто %d, словно %d, мат/брань %d' % (len(heads), len(hk), budto, slovno, len(prof))]
    open(os.path.join(wd, 'report.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()

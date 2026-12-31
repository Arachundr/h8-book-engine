# -*- coding: utf-8 -*-
"""Шаг 2 движка H8: собрать H8-промт из базовых принципов, факт-листа, паспорта оружия (опц.) и канона.
Использование: python make_h8_prompt.py --chapter 13 [--facts путь] [--arms путь] [--canon путь] [--title "Глава N. ..."]
Выход: work/NNN/h8_prompt.txt, jobs_h8_NNN.json (Iceman).
"""
import os, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h8_canon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ENG, 'work')
BASE = os.path.join(ENG, 'templates', 'base.txt')
TITLES = os.path.join(ROOT, 'titles_51_250.json')

GENERIC_ARMS = '''ПАСПОРТ ОРУЖИЯ И СИЛ (универсальный; уточняй по факт-листу, если в главе есть конкретное):
- Тяжёлое рубящее (топор/секира/молот): короткий замах, падает сверху или сбоку, входит в плечо/грудную клетку/кость и застревает; выдёргивают рывком, поставив ногу на тело.
- Лёгкий клинок (тан-дао/меч/нож): короткие экономные дуги, порезы и уколы, входит в плоть и кость, застревает — выдёргивают рывком.
- Выстрел: толчок в плечо, отдача, пуля пробивает/выбивает щепки, рана, тело крутит или отбрасывает.
- Сила/магия/способность: показывает, что именно она делает с телом, вещью, воздухом (жжёт, сковывает, отбрасывает, глушит, рвёт); у каждого — свой след.
- Зверь: вес, зубы, когти, рывок, запах.
- Смерть и ранение — через следствие: подкосились ноги, перехватило дыхание, ушла кровь, разжалась хватка, тело потеряло опору.
- У каждого вида действия — свой звук, вес и след; один и тот же исход в разных местах главы виден по-разному.
'''


def resolve_title(n, final_p, arg_title):
    if arg_title:
        return arg_title if arg_title.startswith('Глава') else 'Глава %d. %s' % (n, arg_title)
    if os.path.exists(final_p):
        return open(final_p, encoding='utf-8').read().splitlines()[0].lstrip('# ').strip()
    if os.path.exists(TITLES):
        t = (json.load(open(TITLES, encoding='utf-8')).get(str(n)) or '').strip()
        if t:
            return 'Глава %d. %s' % (n, t)
    return 'Глава %d. Без названия' % n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', type=int, required=True)
    ap.add_argument('--facts', default='')
    ap.add_argument('--arms', default='')
    ap.add_argument('--canon', default='')
    ap.add_argument('--title', default='')
    ap.add_argument('--temperature', type=float, default=0.65)
    a = ap.parse_args()
    n = a.chapter; nn = '%03d' % n
    wd = os.path.join(WORK, nn); os.makedirs(wd, exist_ok=True)

    facts_p = a.facts or os.path.join(wd, 'facts.txt')
    if not os.path.exists(facts_p):
        # если факт-лист ещё не сохранён, пробуем готовый ответ модели
        cand = os.path.join(wd, 'out_facts', 'facts_%s.md' % nn)
        if os.path.exists(cand):
            facts_p = cand
        else:
            raise SystemExit('Нет факт-листа: %s (сначала шаг 1 и сохрани work/%s/facts.txt)' % (facts_p, nn))
    facts = open(facts_p, encoding='utf-8').read().strip()

    arms_p = a.arms or os.path.join(ENG, 'chapters', nn, 'arms.txt')
    arms = open(arms_p, encoding='utf-8').read().strip() if os.path.exists(arms_p) else GENERIC_ARMS

    ref_p = os.path.join(ROOT, 'final', '%03d.md' % n)
    ref_text = open(ref_p, encoding='utf-8').read() if os.path.exists(ref_p) else ''
    canon_auto = h8_canon.canon_block(n, facts + '\n' + ref_text)
    canon_p = a.canon or os.path.join(ENG, 'chapters', nn, 'canon.txt')
    if os.path.exists(canon_p) and not a.title:
        canon = open(canon_p, encoding='utf-8').read().strip()
    else:
        title_line = resolve_title(n, ref_p, a.title)
        canon = ((canon_auto + '\n\n') if canon_auto else '') + '''КАНОН:
- Заголовок: `# %s`.
- Имена, названия, титулы и написания — дословно как в блоке КАНОН выше и в факт-листе (блок КАНОН главнее).
- Блоки `> **Система:** ...` переносятся из факт-листа дословно (если в факт-листе есть блок «СИСТЕМА (дословно)»).
- Верни только готовый текст главы, без пояснений и без markdown-заборов.
''' % title_line

    prompt = open(BASE, encoding='utf-8').read().rstrip() + '\n\n=== ' + facts + '\n\n=== ' + arms + '\n\n=== ' + canon + '\n'
    p = os.path.join(wd, 'h8_prompt.txt')
    open(p, 'w', encoding='utf-8').write(prompt)
    job = {'out_dir': 'out_h8', 'jobs': [
        {'name': 'h8_%s' % nn, 'model': 'iceman', 'effort': 'low', 'max_tokens': 24000,
         'temperature': a.temperature, 'prompt_file': 'h8_prompt.txt'}]}
    jp = os.path.join(wd, 'jobs_h8_%s.json' % nn)
    open(jp, 'w', encoding='utf-8').write(json.dumps(job, ensure_ascii=False, indent=2))
    print('H8 prompt:', p, '(%d chars)' % len(prompt))
    print('job:', jp, '| Iceman, temp', a.temperature)


if __name__ == '__main__':
    main()

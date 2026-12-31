# -*- coding: utf-8 -*-
"""Шаг 1 движка H8: промт для сухого факт-листа главы (без литературных клише).
Использование: python make_facts_prompt.py --chapter 13 [--mode auto|rewrite|translate] [--model beam|iceman]
Выход: work/NNN/facts_prompt.txt и jobs_facts_NNN.json.
"""
import os, re, sys, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import h8_canon

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(ENG, 'work')
TITLES = os.path.join(ROOT, 'titles_51_250.json')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--chapter', type=int, required=True)
    ap.add_argument('--mode', choices=['auto', 'rewrite', 'translate'], default='auto')
    ap.add_argument('--model', default='beam')
    ap.add_argument('--title', default='')
    a = ap.parse_args()
    n = a.chapter
    nn = '%03d' % n
    wd = os.path.join(WORK, nn); os.makedirs(wd, exist_ok=True)

    final_p = os.path.join(ROOT, 'final', '%03d.md' % n)
    has_final = os.path.exists(final_p)
    mode = a.mode
    if mode == 'auto':
        mode = 'rewrite' if has_final else 'translate'

    # оригинал
    if n <= 50 and os.path.exists(os.path.join(ROOT, 'source', 'zh', '%03d.txt' % n)):
        raw = open(os.path.join(ROOT, 'source', 'zh', '%03d.txt' % n), encoding='utf-8').read().splitlines()
        src = '\n'.join(l for l in raw[1:] if not l.startswith('本章概说')).strip()
    else:
        raw = open(os.path.join(ROOT, 'source', 'full', 'chapters', '%03d.txt' % n), encoding='utf-8').read().splitlines()
        src = '\n'.join(raw[1:]).strip()

    lore_p = None
    for cand in (os.path.join(ROOT, 'lore', '%03d.md' % n), os.path.join(ROOT, 'lore_ru', '%03d.md' % n)):
        if os.path.exists(cand):
            lore_p = cand; break
    lore = open(lore_p, encoding='utf-8').read().strip() if lore_p else ''

    title = a.title
    if not title and has_final:
        title = open(final_p, encoding='utf-8').read().splitlines()[0][2:].strip()
    if not title and os.path.exists(TITLES):
        title = (json.load(open(TITLES, encoding='utf-8')).get(str(n)) or '')
    if not title:
        title = 'Без названия'
    title_line = title if title.startswith('Глава') else 'Глава %d. %s' % (n, title)

    cur = open(final_p, encoding='utf-8').read().strip() if has_final else ''
    cur_block = ('\n=== ТЕКУЩИЙ РУССКИЙ ПЕРЕВОД (только как источник фактов; его обороты не переписывай) ===\n' + cur) if cur else ''

    prompt = '''Ты — секретарь-протоколист. Твоя задача — составить СУХОЙ ФАКТ-ЛИСТ главы по китайскому оригиналу%s. Это не проза и не пересказ «красиво», а точный протокол событий.

Правила:
- Перечисли события по порядку, 20–50 пунктов, каждый — 1–3 коротких предложения. Не сокращай сцены: каждая сцена, реплика и деталь из оригинала и текущего перевода должна быть отражена; объём факт-листа — примерно как объём главы.
- Только факты: кто что сделал, кто кого убил/ранил/свалил, что сломалось, кто куда пошёл, что нашли, какие числа и уровни, чем закончилась сцена.
- Про смерть и раны пиши нейтрально: «убил», «ранил», «свалил», «добил», «тело упало». Никаких литературных формул, сравнений, метафор, эпитетов, сенсорики, «кровь брызнула», «голова слетела» и т. п.
- Имена, названия, термины — строго в написании из блока КАНОН (он обязателен); лор-выборка может быть неточной, при расхождении главнее КАНОН. Не перефразируй и не придумывай свои варианты (например, 仿制唐刀 — «копия тан-дао», а не «имитация»).
- Системные сообщения (сообщения Системы, описания предметов/навыков) выпиши ОТДЕЛЬНЫМ блоком дословно, как в оригинале, по-русски.
- Ключевые реплики и финальный диалог передай точно по смыслу; вопросы и ответы не подменяй.
- Ничего не выдумывай; если чего-то нет в оригинале — не добавляй.

Верни только факт-лист в виде нумерованных пунктов и блок «СИСТЕМА (дословно):» с системными сообщениями. Заголовок главы: `%s`.

=== КАНОН (написания из глоссария, обязательны) ===
%s

=== ЛОР-ВЫБОРКА ===
%s

=== КИТАЙСКИЙ ОРИГИНАЛ ===
%s
%s''' % ((' и текущему русскому переводу' if has_final else ''), title_line, h8_canon.canon_block(n, cur) or '(нет)', lore or '(нет)', src, cur_block)

    p = os.path.join(wd, 'facts_prompt.txt')
    open(p, 'w', encoding='utf-8').write(prompt)
    job = {'out_dir': 'out_facts', 'jobs': [
        {'name': 'facts_%s' % nn, 'model': a.model, 'effort': 'low', 'max_tokens': 16000,
         'temperature': 0.1, 'prompt_file': '../work/%s/facts_prompt.txt' % nn}]}
    # пути в job относительны папке jobs-файла (h8_engine/work/NNN), prompt_file кладём рядом
    jp = os.path.join(wd, 'jobs_facts_%s.json' % nn)
    job['out_dir'] = 'out_facts'
    open(jp, 'w', encoding='utf-8').write(json.dumps(job, ensure_ascii=False, indent=2))
    # call_models разрешает prompt_file относительно папки jobs-файла → исправим на имя файла
    job['jobs'][0]['prompt_file'] = 'facts_prompt.txt'
    open(jp, 'w', encoding='utf-8').write(json.dumps(job, ensure_ascii=False, indent=2))
    print('mode=%s | title=%s | lore=%s | final=%s' % (mode, title_line, bool(lore), has_final))
    print('prompt:', p, '(%d chars)' % len(prompt))
    print('job:', jp, '| model:', a.model)
    # подсказка про title/lore для 251+
    if not os.path.exists(TITLES):
        pass
    if n > 250 and title == 'Без названия':
        print('ВНИМАНИЕ: название для главы %d не найдено (titles_51_250.json только до 250) — расширь titles до 251+.' % n)
    if n > 50 and lore_p is None:
        print('ВНИМАНИЕ: lore_ru/%03d.md отсутствует — сделай make_lore_brief.py или добавь лор вручную.' % n)


if __name__ == '__main__':
    main()

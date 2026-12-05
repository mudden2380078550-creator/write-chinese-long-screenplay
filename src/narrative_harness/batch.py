"""Batch planning: which units can be drafted in parallel by writer agents.

Drafting may run in parallel; extraction, checking and acceptance stay serial
because each unit's canon state depends on the previous accepted unit.
A unit may be drafted alongside an earlier unaccepted unit in the batch only if
every shared entity is covered by that earlier unit's `state_hint`, i.e. the
outline already fixes how the shared state ends.
"""
from uuid import uuid4

from . import brief, policy, project
from .errors import require
from .storage import inside, atomic_text, write_json


def _touched(unit, entities):
    ids = set(unit.get('entity_ids', [])) | set(unit.get('state_hint', {}))
    if unit.get('pov_id'):
        ids.add(unit['pov_id'])
    # Owning a character implies its abilities and resources.
    ids |= {k for k, e in entities.items() if e.get('owner_id') in ids}
    return ids


def plan(root, start=None, size=5, write_briefs=True):
    require(type(size) is int and 1 <= size <= 20, 'size必须是1到20的整数')
    current = project.load(root)
    meta = current['metadata']
    order = meta['units']
    pending = [u for u in order if u not in meta['accepted']]
    require(pending, '没有待写章节')
    if start is not None:
        require(start in pending, '起始章节不存在或已接受')
        pending = pending[pending.index(start):]
    batch_ids = pending[:size]
    units = {u['id']: u for u in current['units']}
    entities = current['entities']

    items, waves = [], {}
    for index, uid in enumerate(batch_ids):
        unit = units[uid]
        touched = _touched(unit, entities)
        waits = []
        for earlier in batch_ids[:index]:
            shared = touched & _touched(units[earlier], entities)
            uncovered = shared - set(units[earlier].get('state_hint', {}))
            if uncovered:
                waits.append({'unit_id': earlier, 'uncovered_entities': sorted(uncovered)})
        waves[uid] = 1 + max((waves[w['unit_id']] for w in waits), default=0)
        items.append({'unit_id': uid, 'title': unit['title'], 'wave': waves[uid], 'waits_for': waits})

    result = {'units': items, 'waves': max(waves.values()),
              'mode': 'parallel' if max(waves.values()) == 1 else 'mixed' if max(waves.values()) < len(batch_ids) else 'serial',
              'note': '同一波次可交给多个写手子代理同时写；提取、check、accept 必须按章节顺序串行。'}
    if not write_briefs:
        return result

    batch_id = 'batch-' + uuid4().hex[:12]
    folder = f'runs/{batch_id}'
    for index, item in enumerate(items):
        unit = units[item['unit_id']]
        selected = {k: entities[k] for k in sorted(_touched(unit, entities)) if k in entities}
        active = policy.applicable(current['policies'], unit['id'], order)
        position = order.index(unit['id'])
        tail = ''
        if position and order[position - 1] in meta['accepted']:
            tail = inside(root, meta['accepted'][order[position - 1]]['file']).read_text(encoding='utf-8')[-2000:]
        prior = []
        for earlier in batch_ids[:index]:
            e = units[earlier]
            prior.append({'title': e['title'], 'outline': e['outline'], 'hook': e.get('hook'),
                          'state': {entities[k]['name'] if k in entities else k: v for k, v in e.get('state_hint', {}).items()}})
        text = brief.render(meta['format'], meta['title'], unit, selected, active, tail, prior, number=position + 1)
        relative = f"{folder}/{unit['id']}.md"
        atomic_text(inside(root, relative), text)
        item['writer_brief_file'] = relative
    result['batch_id'] = batch_id
    write_json(inside(root, f'{folder}/plan.json'), result)
    return result

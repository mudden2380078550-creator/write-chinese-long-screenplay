"""Writer briefs: creative-only material for the drafting agent.

The brief deliberately omits run IDs, entity IDs, JSON fields and checking
rules, so the writer spends attention on the scene rather than the protocol.
"""
from .models import SCREEN_FORMATS

FORMAT_NAMES = {'novel': '小说', 'feature': '电影', 'series': '剧集', 'short-drama': '短剧', 'animation': '动画'}

FORMAT_NOTES = {
    'feature': '场景标头写作“场号 地点 日/夜 内/外”，例如“18 旧港七号仓库 夜 内”。',
    'series': '场景标头写作“集-场 地点 日/夜 内/外”，例如“3-1 市一院急诊走廊 夜 内”。',
    'short-drama': '场景标头写作“集-场 地点 日/夜 内/外”，例如“3-1 出租屋 夜 内”。',
    'animation': '场景标头写作“集-场 地点 日/夜 内/外”，例如“3-1 山门广场 日 外”。',
}


def _entity_line(entity, entities):
    name = entity['name']
    if entity.get('aliases'):
        name += '（又称' + '、'.join(entity['aliases']) + '）'
    parts = []
    owner = entities.get(entity.get('owner_id', ''), {})
    if owner and entity['type'] != 'character':
        parts.append('属于' + owner['name'])
    if entity.get('description'):
        parts.append(entity['description'])
    if 'quantity' in entity:
        parts.append(f"目前剩余{entity['quantity']:g}")
    if entity.get('cost') and entity['cost']['resource_id'] in entities:
        parts.append(f"每次使用消耗{entities[entity['cost']['resource_id']]['name']}{entity['cost']['amount']:g}")
    if entity.get('lifecycle') in {'lost', 'consumed', 'retired', 'locked'}:
        parts.append({'lost': '已失去', 'consumed': '已用掉', 'retired': '已不再使用', 'locked': '尚未解锁'}[entity['lifecycle']])
    return f"- {name}：" + '；'.join(parts) if parts else f"- {name}"


def _policy_lines(policies, entities):
    lines = []
    for item in policies.values():
        names = '、'.join(entities[t]['name'] for t in item.get('target_ids', []) if t in entities)
        effect = item.get('effect', {})
        if names and effect.get('allow_use') is False:
            lines.append(f'- 本集不能让{names}发挥作用。')
        if names and effect.get('allow_mention') is False:
            lines.append(f'- 本集不要提及{names}。')
        lines.append('- ' + item['author_note'])
    return lines


def render(format_name, book_title, unit, entities, policies, previous_tail='', prior=None, number=None):
    """Return markdown. `prior` lists earlier units drafted in the same batch; `number` is the 1-based position."""
    kind = FORMAT_NAMES.get(format_name, format_name)
    out = [f'# 写作简报：{book_title} · {unit["title"]}', '', f'载体：{kind}', '', '## 本单元要发生的事', '', unit['outline']]
    if unit.get('beats'):
        out += ['', '### 节拍', ''] + [f'{i}. {beat}' for i, beat in enumerate(unit['beats'], 1)]
    if unit.get('hook'):
        out += ['', '### 结尾停在', '', unit['hook']]
    if unit.get('state_hint'):
        out += ['', '### 写完后应达到的局面', '']
        out += [f"- {entities[k]['name'] if k in entities else k}：{v}" for k, v in unit['state_hint'].items()]
    people = [e for e in entities.values() if e['type'] == 'character']
    others = [e for e in entities.values() if e['type'] != 'character']
    if people:
        out += ['', '## 人物', ''] + [_entity_line(e, entities) for e in people]
    if others:
        out += ['', '## 相关设定', ''] + [_entity_line(e, entities) for e in others]
    rules = _policy_lines(policies, entities)
    if rules:
        out += ['', '## 作者要求', ''] + rules
    if prior:
        out += ['', '## 前情（同批前几集按集纲应已发生）', '']
        for item in prior:
            out.append(f"- {item['title']}：{item['outline']}")
            for name, note in item.get('state', {}).items():
                out.append(f'  - {name}：{note}')
            if item.get('hook'):
                out.append(f"  - 上一集停在：{item['hook']}")
    if previous_tail.strip():
        out += ['', '## 上一单元结尾', '', previous_tail.strip()]
    out += ['', '## 交稿方式', '']
    if format_name in SCREEN_FORMATS:
        out += [FORMAT_NOTES[format_name]]
        if number and format_name != 'feature':
            out += [f'本单元是第{number}集，场号依次写 {number}-1、{number}-2……']
        out += ['每场标头下一行写“人物：甲、乙”；动作段以“△”开头；对白写作“人物名：台词”，必要时“人物名（画外）：台词”。',
                '只交剧本正文，不写说明、总结或创作思路。']
    else:
        out += ['只交小说正文，不写说明、总结或创作思路。']
    return '\n'.join(out) + '\n'

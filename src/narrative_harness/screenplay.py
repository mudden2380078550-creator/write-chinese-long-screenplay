"""Deterministic screenplay structure lint.

Only checks what can be checked mechanically: scene headings, action/dialogue
lines, unfilmable inner-state wording in action lines, and author-configured
length. It never imposes a platform standard; dramatic quality is reviewed by
the reviewer agent or the author.
"""
import re

from .errors import require
from .models import FORMATS, SCREEN_FORMATS

HEADING = re.compile(r'^(?:场景标头[:：]\s*)?(?P<num>\d+(?:-\d+)?)\s+(?P<rest>.+)$')
TIME = re.compile(r'清晨|黄昏|傍晚|午后|凌晨|连续|日|夜|晨|昏')
PLACE = re.compile(r'内外|内|外')
EPISODE = re.compile(r'^(?:#+\s*)?第[〇零一二三四五六七八九十百千万\d]+[集场幕]\s*$')
CAST = re.compile(r'^(?:出场)?人物[:：]\s*(?P<names>.+)$')
DIALOGUE = re.compile(r'^(?P<name>[^\s△：:（(]{1,12})(?:[（(](?P<note>[^）)]{0,20})[）)])?[:：]\s*(?P<line>.+)$')
# Inner-state verbs that a camera cannot see; a hint, not a ban.
INNER = re.compile(r'心想|暗想|心里(?:想|觉得|明白)|内心|意识到|感到|觉得|回忆起|心中')
NUMBERED_SCENE = {'series', 'short-drama', 'animation'}


def _heading(line, format_name):
    match = HEADING.match(line)
    if not match:
        return None
    rest = match.group('rest')
    if not (TIME.search(rest) and PLACE.search(rest)):
        return None
    if format_name in NUMBERED_SCENE and '-' not in match.group('num'):
        return None
    return match.group('num')


def lint(draft, format_name, unit=None, characters=None):
    """Return {status, findings, stats}. status: clean / warnings / errors."""
    require(format_name in FORMATS, '未知载体')
    require(isinstance(draft, str), 'draft必须是字符串')
    unit = unit or {}
    findings = []

    def add(code, severity, message, line_no=None):
        item = {'code': code, 'severity': severity, 'message': message}
        if line_no is not None:
            item['line'] = line_no
        findings.append(item)

    body = draft.strip()
    length = len(re.sub(r'\s', '', body))
    target = unit.get('target_length') or {}
    if 'min' in target and length < target['min']:
        add('LENGTH_BELOW_TARGET', 'error', f"正文{length}字符，低于作者设定下限{target['min']}")
    if 'max' in target and length > target['max']:
        add('LENGTH_ABOVE_TARGET', 'error', f"正文{length}字符，超过作者设定上限{target['max']}")

    stats = {'characters': length, 'scenes': 0, 'action_lines': 0, 'dialogue_lines': 0}
    if format_name not in SCREEN_FORMATS:
        stats['format'] = format_name
        return _result(findings, stats)

    known = set(characters or [])
    scenes = []
    current = None
    first_content = True
    unknown_speakers = set()
    for no, raw in enumerate(body.splitlines(), 1):
        line = raw.strip()
        if not line or EPISODE.match(line):
            continue
        number = _heading(line, format_name)
        if number:
            current = {'number': number, 'line': no, 'cast': False, 'action': 0, 'dialogue': 0}
            scenes.append(current)
            first_content = False
            continue
        if first_content:
            add('CONTENT_BEFORE_HEADING', 'warning', '第一个场景标头之前已有正文内容', no)
            first_content = False
        if CAST.match(line):
            if current:
                current['cast'] = True
            continue
        if line.startswith('△'):
            stats['action_lines'] += 1
            if current:
                current['action'] += 1
            hit = INNER.search(line)
            if hit:
                add('UNFILMABLE_ACTION', 'warning', f'动作段含不可直接拍摄的内心描述“{hit.group(0)}”，考虑改为可观察的动作或反应', no)
            continue
        dialogue = DIALOGUE.match(line)
        if dialogue:
            stats['dialogue_lines'] += 1
            if current:
                current['dialogue'] += 1
            name = dialogue.group('name')
            if known and name not in known:
                unknown_speakers.add(name)
            if re.search(r'[“”"]', dialogue.group('line')):
                add('QUOTED_DIALOGUE', 'warning', '剧本对白不加小说式引号', no)
            continue
        add('UNCLASSIFIED_LINE', 'warning', '无法识别为场景标头、人物、△动作或对白的行', no)

    stats['scenes'] = len(scenes)
    if not scenes:
        example = '1-1 地点 日 内' if format_name in NUMBERED_SCENE else '1 地点 日 内'
        add('NO_SCENE_HEADING', 'error', f'没有可识别的场景标头，格式示例：{example}')
    seen = set()
    for scene in scenes:
        if scene['number'] in seen:
            add('DUPLICATE_SCENE_NUMBER', 'error', f"场号重复：{scene['number']}", scene['line'])
        seen.add(scene['number'])
        if not scene['cast']:
            add('MISSING_CAST_LINE', 'warning', f"场景{scene['number']}缺少“人物：”行", scene['line'])
        if not scene['action'] and not scene['dialogue']:
            add('EMPTY_SCENE', 'error', f"场景{scene['number']}没有动作或对白", scene['line'])
    if stats['action_lines'] == 0 and scenes:
        add('NO_ACTION_LINE', 'error', '剧本正文至少需要一个△动作段')
    if unknown_speakers:
        add('UNKNOWN_SPEAKER', 'warning', '对白人物不在本集已知人物中（群演可忽略）：' + '、'.join(sorted(unknown_speakers)))
    return _result(findings, stats)


def _result(findings, stats):
    status = 'errors' if any(f['severity'] == 'error' for f in findings) else 'warnings' if findings else 'clean'
    return {'status': status, 'findings': findings, 'stats': stats}

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from narrative_harness import project, workflow, batch, screenplay, cli
from narrative_harness.errors import HarnessError
from narrative_harness.storage import read_json

GOOD = """第一集
1-1 市一院急诊走廊 夜 内
人物：周岚、护士
△ 周岚攥着一张过期的家属证，挡住护士。
周岚：我只进去一分钟。
护士（压低声音）：证上的姓对不上。
"""

ENTITIES = [
    {'id': 'zhou', 'type': 'character', 'name': '周岚', 'description': '隐瞒与病人的关系。'},
    {'id': 'nurse', 'type': 'character', 'name': '护士'},
    {'id': 'lin', 'type': 'character', 'name': '林乔', 'description': '周岚的同事。'},
    {'id': 'card', 'type': 'item', 'name': '家属证', 'owner_id': 'zhou', 'description': '过期，姓氏不符。'},
]


def units(hints=True):
    e1 = {'id': 'e1', 'title': '第一集', 'outline': '周岚想进病房，被护士拦下。', 'entity_ids': ['zhou', 'nurse'],
          'beats': ['周岚出示证件', '护士指出姓氏不符'], 'hook': '林乔在电梯口听见了。'}
    if hints:
        e1['state_hint'] = {'zhou': '身份秘密开始暴露', 'card': '仍在周岚手里'}
    e2 = {'id': 'e2', 'title': '第二集', 'outline': '林乔追问周岚。', 'entity_ids': ['zhou', 'lin']}
    e3 = {'id': 'e3', 'title': '第三集', 'outline': '护士交班。', 'entity_ids': ['nurse']}
    return [e1, e2, e3]


class LintTests(unittest.TestCase):
    def test_clean_series_draft(self):
        result = screenplay.lint(GOOD, 'series', {}, {'周岚', '护士'})
        self.assertEqual(result['status'], 'clean', result)
        self.assertEqual(result['stats']['scenes'], 1)
        self.assertEqual(result['stats']['dialogue_lines'], 2)

    def test_missing_heading_is_error(self):
        result = screenplay.lint('△ 门开了。\n周岚：走。', 'short-drama')
        self.assertEqual(result['status'], 'errors')
        self.assertIn('NO_SCENE_HEADING', [f['code'] for f in result['findings']])

    def test_series_requires_episode_scene_number(self):
        draft = GOOD.replace('1-1 ', '1 ')
        self.assertIn('NO_SCENE_HEADING', [f['code'] for f in screenplay.lint(draft, 'series')['findings']])
        self.assertNotIn('NO_SCENE_HEADING', [f['code'] for f in screenplay.lint(draft, 'feature')['findings']])

    def test_warnings_for_inner_state_cast_and_unknown_speaker(self):
        draft = '1-1 天台 日 外\n△ 周岚感到一阵羞耻。\n路人：喂！\n'
        codes = {f['code'] for f in screenplay.lint(draft, 'series', {}, {'周岚'})['findings']}
        self.assertTrue({'UNFILMABLE_ACTION', 'MISSING_CAST_LINE', 'UNKNOWN_SPEAKER'} <= codes, codes)

    def test_duplicate_and_empty_scene(self):
        draft = GOOD + '1-1 天台 日 外\n人物：周岚\n'
        codes = {f['code'] for f in screenplay.lint(draft, 'series')['findings']}
        self.assertTrue({'DUPLICATE_SCENE_NUMBER', 'EMPTY_SCENE'} <= codes, codes)

    def test_length_only_when_author_configures_it(self):
        self.assertEqual(screenplay.lint(GOOD, 'series', {})['status'], 'clean')
        codes = [f['code'] for f in screenplay.lint(GOOD, 'series', {'target_length': {'min': 500}})['findings']]
        self.assertEqual(codes, ['LENGTH_BELOW_TARGET'])

    def test_novel_skips_screen_rules(self):
        self.assertEqual(screenplay.lint('她感到羞耻。“走吧。”', 'novel')['status'], 'clean')


class FlowTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / '剧'
        project.create(self.root, '急诊', 'series')

    def configure(self, hints=True):
        project.configure(self.root, entities=ENTITIES, units=units(hints))

    def test_unit_craft_fields_validated(self):
        bad = units()
        bad[0]['state_hint'] = {'ghost': 'x'}
        with self.assertRaises(HarnessError):
            project.configure(self.root, entities=ENTITIES, units=bad)
        bad = units()
        bad[0]['target_length'] = {'min': 900, 'max': 800}
        with self.assertRaises(HarnessError):
            project.configure(self.root, entities=ENTITIES, units=bad)

    def test_writer_brief_is_creative_only(self):
        self.configure()
        run = workflow.prepare(self.root, 'e1')
        text = (self.root / 'runs' / run['id'] / 'writer_brief.md').read_text(encoding='utf-8')
        for needle in ('周岚', '护士指出姓氏不符', '林乔在电梯口听见了', '身份秘密开始暴露', '1-1'):
            self.assertIn(needle, text)
        for leak in (run['id'], run['base_revision'], 'uses', 'state_changes', 'new_facts', 'entity_id', 'JSON', '"zhou"', 'zhou：'):
            self.assertNotIn(leak, text)

    def test_policy_rendered_as_plain_instruction(self):
        self.configure()
        project.configure(self.root, policies=[{'id': 'no-card', 'target_ids': ['card'], 'strength': 'hard',
                                                'effect': {'allow_use': False, 'allow_mention': False},
                                                'author_note': '证件这条线暂时收起。'}])
        run = workflow.prepare(self.root, 'e1')
        text = (self.root / 'runs' / run['id'] / 'writer_brief.md').read_text(encoding='utf-8')
        self.assertIn('本集不能让家属证发挥作用', text)
        self.assertIn('证件这条线暂时收起。', text)

    def test_check_blocks_unformatted_screenplay(self):
        self.configure()
        run = workflow.prepare(self.root, 'e1')
        workflow.submit(self.root, run['id'], {'run_id': run['id'], 'base_revision': run['base_revision'],
                                               'draft': '△ 周岚挡住护士。', 'uses': [], 'state_changes': [], 'new_facts': []})
        report = workflow.check(self.root, run['id'], {'verdict': 'pass', 'notes': '测试'})
        self.assertEqual(report['status'], 'blocked')
        self.assertIn('NO_SCENE_HEADING', [f['code'] for f in report['findings']])

    def test_formatted_screenplay_accepts_with_warnings(self):
        self.configure()
        run = workflow.prepare(self.root, 'e1')
        draft = GOOD + '路人：让一让。\n'
        workflow.submit(self.root, run['id'], {'run_id': run['id'], 'base_revision': run['base_revision'],
                                               'draft': draft, 'uses': [], 'state_changes': [], 'new_facts': []})
        report = workflow.check(self.root, run['id'], {'verdict': 'pass', 'notes': '路人为群演，保留。'})
        self.assertEqual(report['status'], 'passed', report)
        self.assertIn('UNKNOWN_SPEAKER', [f['code'] for f in report['findings']])
        workflow.accept(self.root, run['id'])
        self.assertEqual(project.doctor(self.root)['accepted'], 1)

    def test_lint_draft_uses_project_characters(self):
        self.configure()
        result = workflow.lint_draft(self.root, 'e1', GOOD)
        self.assertEqual(result['status'], 'clean', result)

    def test_batch_waves_follow_state_hints(self):
        self.configure(hints=True)
        result = batch.plan(self.root)
        waves = {u['unit_id']: u['wave'] for u in result['units']}
        # e2 shares zhou with e1, covered by e1.state_hint -> parallel.
        # e3 shares nurse with e1, not covered -> waits.
        self.assertEqual(waves, {'e1': 1, 'e2': 1, 'e3': 2})
        self.assertEqual(result['mode'], 'mixed')
        brief = (self.root / result['units'][1]['writer_brief_file']).read_text(encoding='utf-8')
        self.assertIn('前情', brief)
        self.assertIn('身份秘密开始暴露', brief)
        self.assertTrue(read_json(self.root / 'runs' / result['batch_id'] / 'plan.json'))
        # Batch planning must not touch canon.
        project.doctor(self.root)

    def test_batch_serial_without_hints(self):
        self.configure(hints=False)
        result = batch.plan(self.root, write_briefs=False)
        self.assertEqual([u['wave'] for u in result['units']], [1, 2, 2])
        self.assertNotIn('batch_id', result)

    def test_cli_lint_batch_and_prepare_brief(self):
        import contextlib, io
        self.configure()

        def run(*args):
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = cli.main([str(a) for a in args])
            return code, json.loads(buffer.getvalue())

        draft = Path(self.tmp.name) / 'e1.txt'
        draft.write_text(GOOD, encoding='utf-8')
        code, out = run('unit', 'lint', '--project', self.root, '--unit', 'e1', '--draft', draft)
        self.assertEqual((code, out['data']['status']), (0, 'clean'))
        draft.write_text('△ 只有动作。', encoding='utf-8')
        code, out = run('unit', 'lint', '--project', self.root, '--unit', 'e1', '--draft', draft)
        self.assertEqual((code, out['data']['status']), (1, 'errors'))
        code, out = run('batch', 'plan', '--project', self.root, '--size', '2')
        self.assertEqual(code, 0)
        self.assertEqual(len(out['data']['units']), 2)
        code, out = run('unit', 'prepare', '--project', self.root, '--unit', 'e1')
        self.assertTrue((self.root / out['data']['writer_brief_file']).is_file())

    def test_old_lock_version_still_opens(self):
        lock = self.root / 'harness.lock.json'
        data = read_json(lock)
        self.assertEqual(data['version'], '0.5.0')
        meta = read_json(self.root / 'project.json')
        from narrative_harness.storage import encode, digest, atomic_text, write_json
        old = encode(dict(data, version='0.4.0'))
        atomic_text(lock, old)
        meta['files']['harness.lock.json'] = digest(old)
        write_json(self.root / 'project.json', meta)
        project.doctor(self.root)


if __name__ == '__main__':
    unittest.main()

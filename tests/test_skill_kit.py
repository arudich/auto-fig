"""The portable skill: its generated files are current, and its own copy of the renderer draws every example."""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from browser_runtime import browser_executable, browser_unavailable
import drawing_command
import skill_kit

SKILL = skill_kit.SKILL
TOOL = SKILL / 'scripts' / 'autofig.py'
BROWSER = browser_executable()
PANEL = {'op': 'panel', 'id': 'main', 'kind': 'vector', 'headline': 'Two Stations Split the Plane', 'height': 300,
         'program': "fig.circle(300,150,8,colors.blue); fig.text(300,190,'Station A',18,colors.blue)"}


def run(*args):
    """The skill's own tool, which imports the renderer from its engine folder."""
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True, timeout=120)


class GeneratedFiles(unittest.TestCase):
    def test_the_generated_files_match_their_sources(self):
        differ, extra = skill_kit.stale()
        self.assertEqual((differ, extra), ([], []), 'Run: .venv/bin/python skill_kit.py build')

    def test_the_engine_holds_every_module_the_tool_imports(self):
        names = {p.stem for p in (SKILL / 'scripts' / 'engine').glob('*.py')}
        self.assertTrue({'vector_panel', 'layout_audit', 'figures', 'export_trial', 'drawing_command'} <= names)
        self.assertTrue((SKILL / 'scripts' / 'engine' / 'vector_tools.js').is_file())
        self.assertTrue((SKILL / 'scripts' / 'engine' / 'web' / 'plates.js').is_file())


class Documents(unittest.TestCase):
    TEXTS = [p for p in SKILL.rglob('*.md')]

    def test_the_skill_holds_no_pictures(self):
        pictures = [p for p in SKILL.rglob('*') if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.svg')]
        self.assertEqual(pictures, [])
        for path in self.TEXTS:
            self.assertNotRegex(path.read_text(), r'!\[[^\]]*\]\(', path.name)

    def test_the_instructions_name_no_drawing_model(self):
        for path in self.TEXTS:
            if path.name == 'README.md':
                continue   # Install notes may name an agent tool.
            self.assertNotRegex(path.read_text(), r'\b(Sol|GPT|Opus|Sonnet|Haiku|Fable|Gemini|OpenAI|Anthropic|Claude|Codex)\b', path.name)

    def test_every_link_between_the_documents_resolves(self):
        for path in self.TEXTS:
            for target in re.findall(r'\]\(([^)#]+)\)', path.read_text()):
                if not target.startswith('http'):
                    self.assertTrue((path.parent / target).exists(), f'{path.name} links to {target}')

    def test_skill_front_matter_names_the_skill(self):
        front = SKILL.joinpath('SKILL.md').read_text().split('---')[1]
        self.assertIn('name: auto-fig', front)
        self.assertRegex(front, r'description: .{80,}')


class ReadAnswer(unittest.TestCase):
    def test_an_answer_in_a_code_fence_is_read(self):
        text = '```json\n' + json.dumps(PANEL) + '\n```\n'
        self.assertEqual(drawing_command.read_answer(text), [PANEL])

    def test_a_program_string_followed_by_a_replace_call_is_read(self):
        text = '{"op":"panel","id":"main","kind":"vector","height":300,"program":"fig.text(1,1,\'Station A\')".replace("A","B")}'
        self.assertEqual(drawing_command.read_answer(text)[0]['program'], "fig.text(1,1,'Station B')")

    def test_text_that_is_not_a_command_is_named(self):
        with self.assertRaisesRegex(ValueError, 'Expected a JSON drawing command'):
            drawing_command.read_answer('Here is the figure: {}')
        with self.assertRaisesRegex(ValueError, 'not complete JSON'):
            drawing_command.read_answer('{"op":"panel","program":"fig')

    def test_a_bare_program_object_is_a_vector_panel(self):
        panel = drawing_command.as_panel({'headline': 'H', 'height': 300, 'program': 'fig.text(1,1,"a")'})
        self.assertEqual((panel['op'], panel['kind'], panel['id']), ('panel', 'vector', 'main'))


class Tool(unittest.TestCase):
    def test_every_example_draws_with_nothing_found(self):
        for path in sorted((SKILL / 'examples').glob('*.json')):
            done = run('check', path)
            self.assertEqual(done.returncode, 0, path.name + done.stdout + done.stderr)
            self.assertIn('Machine check: 0 hard, 0 softer.', done.stdout)

    def test_a_program_in_its_own_file_and_a_failing_program(self):
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            (folder / 'figure.js').write_text("fig.text(500,150,'$\\\\frac{a}{b}$ is typeset',18)")
            spec = {k: v for k, v in PANEL.items() if k != 'program'}
            (folder / 'figure.json').write_text(json.dumps(dict(spec, programFile='figure.js')))
            done = run('check', folder / 'figure.json', '--json')
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertTrue(json.loads(done.stdout)['drawn'])
            (folder / 'broken.json').write_text(json.dumps(dict(PANEL, program='fig.text(1,1,missing)')))
            done = run('check', folder / 'broken.json')
            self.assertEqual(done.returncode, 2)
            self.assertIn("'missing' is not defined", done.stdout)
            done = run('keep', folder / 'figure.json', folder / 'broken.json')
            self.assertIn('Keep ' + str(folder / 'figure.json'), done.stdout)
            self.assertIn('the second was not drawn', done.stdout)

    def test_the_tool_reports_softer_defects_with_their_measurements(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'long.json'
            path.write_text(json.dumps(dict(PANEL, headline='A Headline That Runs Far Longer Than One Line Can Hold')))
            done = run('check', path)
            self.assertEqual(done.returncode, 1)
            self.assertIn('The headline has 54 characters. One line holds 50.', done.stdout)

    @unittest.skipUnless(BROWSER, browser_unavailable())
    def test_render_writes_the_png(self):
        with TemporaryDirectory() as folder:
            out = Path(folder) / 'figure.png'
            done = run('render', SKILL / 'examples' / 'voronoi-boundary-geometry.json', '-o', out)
            self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
            self.assertEqual(out.read_bytes()[:8], b'\x89PNG\r\n\x1a\n')


if __name__ == '__main__':
    unittest.main()

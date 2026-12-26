"""Check the read-only inventory on files a regular-file-only walk silently misses."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'neat-freak/scripts/audit-inventory.sh'


@unittest.skipUnless(os.name == 'posix' and shutil.which('bash'), 'requires Bash and POSIX symlinks')
class InventoryTest(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as work:
            home = Path(work).resolve()
            project = home / 'site'
            for rel in ['sub/CLAUDE.md', 'docs/line\nbreak.mdx', 'tests/fixtures/AGENTS.md',
                        'archive/old.md', '资料/正文/历史 记录.md', '.github/workflows/check.yml', 'node_modules/ignored.md']:
                file = project / rel
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text('NOT_FOR_OUTPUT', encoding='utf-8')
            outside = home / 'outside'
            outside.mkdir()
            (outside / 'private.md').touch()
            (project / 'sub/AGENTS.md').symlink_to('CLAUDE.md')
            (project / 'sub/SKILL.md').symlink_to('gone')
            (project / 'linked').symlink_to(outside, target_is_directory=True)
            subprocess.run(['git', 'init', '-q', str(project)], check=True)
            env = dict(os.environ, HOME=str(home))
            out = subprocess.check_output(['bash', str(SCRIPT), str(project)], env=env, text=True)
            self.assertIn('head=unborn', out)
            self.assertIn('## project-markdown-count\n7\n', out)
            self.assertIn('sub/AGENTS.md\tsymlink=CLAUDE.md\tstate=valid', out)
            self.assertIn('sub/SKILL.md\tsymlink=gone\tstate=broken', out)
            self.assertRegex(out, r'(?m)^fixture\t.*tests/fixtures/AGENTS\.md$')
            self.assertRegex(out, r'(?m)^archive\t.*archive/old\.md$')
            self.assertRegex(out, r'(?m)^rule\t.*\.github/workflows/check\.yml$')
            self.assertRegex(out, r'(?m)^document\t.*line\\nbreak\.mdx')
            self.assertIn('资料/正文/历史 记录.md', out)
            self.assertNotIn('ignored.md', out)
            self.assertNotIn('private.md', out)
            self.assertNotIn('NOT_FOR_OUTPUT', out)
            self.assertFalse((project / '.git/index').exists())
            self.assertTrue((project / 'sub/SKILL.md').is_symlink())

    def test_empty(self):
        with tempfile.TemporaryDirectory() as work:
            out = subprocess.check_output(['bash', str(SCRIPT), work],
                                          env=dict(os.environ, HOME=work), text=True)
            self.assertIn('## project-markdown-count\n0\n', out)
            self.assertNotIn('/*', out)

"""Validate shipped resources, frontmatter, marketplace paths, repo hygiene and AIHOT hashes."""
import hashlib
import json
from pathlib import Path
import re
import yaml

ROOT = Path(__file__).resolve().parents[1]
LOCAL_MAC_PATH_RE = re.compile(r'/Users/[A-Za-z0-9._-]+/')
EXTERNAL_MIRROR_SKILLS = {'aihot'}

skills = list(ROOT.glob('*/SKILL.md'))
for entry in skills:
    skill_dir = entry.parent
    content = entry.read_text(encoding='utf-8')
    meta = yaml.safe_load(content.split('---', 2)[1])
    # Agent Skills specification: https://agentskills.io/specification
    assert meta['name'] == skill_dir.name, entry
    assert re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', meta['name']) and len(meta['name']) <= 64, entry
    assert 0 < len(meta['description']) <= 1024, entry
    assert len(meta.get('compatibility', '')) <= 500, entry
    assert all(isinstance(v, str) for v in (meta.get('metadata') or {}).values()), entry
    for link in re.findall(r'\]\(((?:references|scripts|assets)/[^)#]+)', content):
        assert (skill_dir / link).is_file(), (entry, link)
    # Keep shipped skill folders free of dev test/eval suites and redundant root files.
    for forbidden_dir in ('tests', 'evals'):
        assert not (skill_dir / forbidden_dir).exists(), f'{skill_dir.name}/{forbidden_dir} must live under tests/'
    if skill_dir.name not in EXTERNAL_MIRROR_SKILLS:
        for redundant_file in ('LICENSE', '.gitignore'):
            assert not (skill_dir / redundant_file).exists(), f'{skill_dir.name}/{redundant_file} duplicates repo root'
for line in (ROOT / 'aihot/manifest.sha256').read_text(encoding='utf-8').splitlines():
    checksum, name = line.split()
    assert hashlib.sha256((ROOT / 'aihot' / name).read_bytes()).hexdigest() == checksum, name
plugin = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text(encoding='utf-8'))['plugins'][0]
assert plugin['source'] == './'
assert {Path(p).name for p in plugin['skills']} == {p.parent.name for p in skills}
for path in ROOT.glob('*/references/*.json'):
    json.loads(path.read_text(encoding='utf-8'))
gitattributes = (ROOT / '.gitattributes').read_text(encoding='utf-8')
for ignored in ('/.github', '/AGENTS.md', '/STATES.md', '/scripts', '/tests'):
    assert f'{ignored} export-ignore' in gitattributes, f'.gitattributes missing export-ignore for {ignored}'
for path in ROOT.rglob('*'):
    if '.git' in path.parts or not path.is_file() or path.is_symlink():
        continue
    if path.suffix in {'.md', '.json', '.py', '.sh', '.yml', '.yaml', '.html', '.txt'}:
        text = path.read_text(encoding='utf-8', errors='ignore')
        assert not LOCAL_MAC_PATH_RE.search(text), f'local user path leaked in {path.relative_to(ROOT)}'
print(f'Package validated: {len(skills)} skills and their supporting resources')

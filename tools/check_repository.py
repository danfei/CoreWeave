"""Check published recipes, ISA CSV, and local documentation links; no hardware."""
import csv
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'simulator'))
from isa_v2 import DEMOS, FIXED, FAMILIES

recipes = json.loads((ROOT / 'examples/programs.json').read_text())
assert recipes['isa'] == '2.0'
assert set(recipes['examples']) == set(DEMOS)
for name, demo in DEMOS.items():
    item = recipes['examples'][name]
    assert bytes.fromhex(item['program_hex']) == bytes(demo.program), name
    assert bytes.fromhex(item['data_hex']) == bytes(demo.data), name
    assert item['expected_decimal'] == list(demo.expected), name
    assert item['terminal'] == demo.terminal, name
with (ROOT / 'hardware/INSTRUCTION_SET.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
expected = {f'{code:02X}': op for code, op in FIXED.items()}
expected.update({f'{base:02X}-{base+7:02X}': op+' n (n=0..7)' for base, op in FAMILIES.items()})
assert {r['Code (hex)']: r['Instruction'] for r in rows} == expected
assert all(r['ISA'] == '2.0' for r in rows)
errors = []
for path in ROOT.rglob('*.md'):
    if '.git' in path.parts or 'archive' in path.parts:
        continue
    for link in re.findall(r'\]\(([^)]+)\)', path.read_text()):
        if '://' in link or link.startswith(('mailto:', '#')):
            continue
        target = unquote(link.split('#', 1)[0])
        if not (path.parent / target).exists():
            errors.append(f'{path.relative_to(ROOT)}: {target}')
if errors:
    raise SystemExit('\n'.join(errors))
print('PASS: 6 demo recipes, 34 ISA entries (104 opcodes), current-document local links')

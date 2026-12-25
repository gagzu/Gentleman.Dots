#!/usr/bin/env python3
"""Check the profile alias without running fzf or user startup files."""
from pathlib import Path
import shutil
import subprocess
import tempfile

fish = shutil.which('fish')
if fish is None:
    raise SystemExit('Fish is required on PATH')
root = Path(__file__).resolve().parents[2]
snippet = root / 'fish/conf.d/zz-gentle-gagzu-fzfbat.fish'
with tempfile.TemporaryDirectory(prefix='gagzu-fzfbat-') as home:
    env = {'HOME': home, 'TERM': 'xterm-256color', 'PATH': '/usr/bin:/bin'}
    setup = 'source "$argv[1]"; or exit 90; '
    cases = [
        ('interactive alias uses Gruvbox and forwards arguments', ['-i'],
         setup + 'function fzf; printf "%s\\n" $argv; end; fzfbat --query "two words"',
         '--preview=bat --theme=gruvbox-dark --color=always {}\n--query\ntwo words\n'),
        ('noninteractive alias is not defined', [],
         setup + 'not functions -q fzfbat', ''),
    ]
    failed = False
    for name, flags, code, stdout in cases:
        result = subprocess.run([fish, '--no-config', *flags, '-c', code, '--', str(snippet)],
                                env=env, text=True, capture_output=True)
        actual = (result.returncode, result.stdout, result.stderr)
        passed = actual == (0, stdout, '')
        print(('PASS ' if passed else 'FAIL ') + name)
        if not passed:
            print(repr(actual))
        failed |= not passed
    raise SystemExit(failed)

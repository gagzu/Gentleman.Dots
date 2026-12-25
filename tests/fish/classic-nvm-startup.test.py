#!/usr/bin/env python3
"""Exercise only the NVM startup file, never the user's full Fish startup."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FISH = '/opt/homebrew/bin/fish'
with tempfile.TemporaryDirectory(prefix='nvm-startup-') as scratch:
    home = Path(scratch)
    (home / '.nvm').mkdir()
    binary = home / '.nvm/versions/node/default/bin'
    binary.mkdir(parents=True)
    node = binary / 'node'
    node.write_text('#!/bin/sh\nprintf "fixture-node\\n"\n')
    node.chmod(0o700)
    (home / '.nvm/nvm.sh').write_text('''nvm() {
    if [ "$1" = use ] && [ "$2" = --silent ] && [ "$3" = default ]; then
        export PATH="$HOME/.nvm/versions/node/default/bin:$PATH"
    else
        return 12
    fi
}
''')
    env = {'HOME': str(home), 'PATH': '/opt/homebrew/bin:/usr/bin:/bin',
           'TERM': 'xterm-256color', 'TMPDIR': scratch}
    setup = f'set -p fish_function_path "{ROOT}/fish/functions"; source "{ROOT}/fish/conf.d/zz-classic-nvm.fish"; '
    cases = [
        ('interactive default', ['--interactive'], 'node -v', 'fixture-node\n'),
        ('noninteractive unchanged', [], 'functions -q nvm; or exit 91; command -q node; and exit 92; exit 0', ''),
    ]
    failures = 0
    for name, flags, command, expected in cases:
        result = subprocess.run([FISH, '--no-config', *flags, '-c', setup + command],
                                env=env, text=True, capture_output=True)
        passed = (result.returncode, result.stdout, result.stderr) == (0, expected, '')
        print(('PASS ' if passed else 'FAIL ') + name)
        if not passed:
            print(repr((result.returncode, result.stdout, result.stderr)))
            failures += 1
    raise SystemExit(bool(failures))

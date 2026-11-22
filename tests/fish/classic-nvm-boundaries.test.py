#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(dir=os.environ['TMPDIR']) as directory:
    base = Path(directory)
    home = base / 'José'
    (home / '.nvm').mkdir(parents=True)
    (home / 'bin').mkdir()
    scratch = base / 'tmp'
    scratch.mkdir()
    (home / '.nvm' / 'nvm.sh').write_text('''[ "$1" = --no-use ] || return 80
nvm() { case "$1" in use) export PATH="$HOME/bin:$PATH"; echo USE ;; arg) printf '<%s>\\n' "$2" ;; esac; }
''')
    tool = home / 'bin' / 'global-tool'
    tool.write_text('#!/bin/sh\nprintf "GLOBAL\\n"\n')
    tool.chmod(0o755)
    env = {'PATH': '/opt/homebrew/bin:/usr/bin:/bin', 'HOME': str(home), 'TMPDIR': str(scratch)}
    setup = 'set -p fish_function_path "$argv[1]/fish/functions"; source "$argv[1]/fish/conf.d/zz-classic-nvm.fish"; '
    failures = 0
    for name, command, expected in [
        ('empty-argument', "nvm arg ''", '<>\n'),
        ('unicode-path', 'nvm use ok; global-tool', 'USE\nGLOBAL\n'),
        ('repeated-spaces', "nvm arg 'a  b'", '<a  b>\n'),
        ('tab', "nvm arg 'a\tb'", '<a\tb>\n'),
        ('newline', "nvm arg 'a\nb'", '<a\nb>\n'),
    ]:
        result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', '-c', setup + command, '--', str(root)], env=env, capture_output=True, text=True, timeout=5)
        if (result.returncode, result.stdout, result.stderr) == (0, expected, ''):
            print('PASS ' + name)
        else:
            print(f'FAIL {name}: exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}')
            failures += 1
    print(f'{failures} failures / 5 cases')
    raise SystemExit(bool(failures))

#!/usr/bin/env python3
import os
from pathlib import Path
import subprocess
import sys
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
        ('trailing-newline', "nvm arg 'a\n'", '<a\n>\n'),
        ('newline-only', "nvm arg '\n'", '<\n>\n'),
    ]:
        result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', '-c', setup + command, '--', str(root)], env=env, capture_output=True, text=True, timeout=5)
        if (result.returncode, result.stdout, result.stderr) == (0, expected, ''):
            print('PASS ' + name)
        else:
            print(f'FAIL {name}: exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}')
            failures += 1
    python_bin = base / 'python bin'
    python_bin.mkdir()
    (python_bin / 'python3').symlink_to(sys.executable)
    spaced_env = dict(env, PATH=f'{python_bin}:{env["PATH"]}')
    result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', '-c', setup + 'nvm arg ok', '--', str(root)], env=spaced_env, capture_output=True, text=True, timeout=5)
    if (result.returncode, result.stdout, result.stderr) == (0, '<ok>\n', ''):
        print('PASS python-path-with-space')
    else:
        print(f'FAIL python-path-with-space: exit={result.returncode}, stdout={result.stdout!r}, stderr={result.stderr!r}')
        failures += 1

    trace = (
        'set -g fish_trace 1; nvm use ok; or exit $status; '
        'test "$fish_trace" = 1; or exit 91; set -e fish_trace; global-tool'
    )
    result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', '-c', setup + trace, '--', str(root)], env=env, capture_output=True, text=True, timeout=5)
    export_traced = str(home / 'bin') in result.stderr
    cleanup_traced = 'rm -f -- ' in result.stderr
    if (result.returncode, result.stdout, export_traced, cleanup_traced) == (0, 'USE\nGLOBAL\n', False, True):
        print('PASS synchronization-not-traced')
    else:
        print(f'FAIL synchronization-not-traced: exit={result.returncode}, stdout={result.stdout!r}, exported path traced={export_traced}, cleanup traced={cleanup_traced}')
        failures += 1
    print(f'{failures} failures / 9 cases')
    raise SystemExit(bool(failures))

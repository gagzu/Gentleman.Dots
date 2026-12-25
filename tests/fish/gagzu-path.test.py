#!/usr/bin/env python3
"""Check the personal Fish PATH without executing the user's startup files."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(prefix='gagzu-path-') as home:
    env = {'HOME': home, 'TERM': 'xterm-256color', 'PATH': '/usr/bin:/bin'}
    paths = [f'{home}/.cargo/bin', f'{home}/.local/bin', f'{home}/.opencode/bin',
             f'{home}/.volta/bin', f'{home}/.bun/bin', f'{home}/.nix-profile/bin',
             '/nix/var/nix/profiles/default/bin', '/usr/local/bin']
    inherited = ['/fixture/nvm', paths[1], '/usr/bin', '/fixture/nvm', '/bin']
    setup = 'set -gx PATH ' + ' '.join(f'"{path}"' for path in inherited) + '; '
    profile = (f'source "{root}/fish/conf.d/zz-gentle-gagzu-path.fish"; or exit 90; '
               f'source "{root}/fish/conf.d/zzzz-path-dedup.fish"; or exit 91; ')
    cases = [
        ('interactive priority without duplicate or opt-in paths', ['-i'],
         setup + profile + 'printf "%s\\n" $PATH',
         paths + ['/fixture/nvm', '/usr/bin', '/bin']),
        ('noninteractive PATH left alone', [],
         setup + profile + 'printf "%s\\n" $PATH', inherited),
    ]
    failed = False
    for name, flags, code, entries in cases:
        result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', *flags, '-c', code],
                                env=env, text=True, capture_output=True)
        expected = (0, '\n'.join(entries) + '\n', '')
        actual = (result.returncode, result.stdout, result.stderr)
        passed = actual == expected
        print(('PASS ' if passed else 'FAIL ') + name)
        if not passed:
            print(repr(actual))
        failed |= not passed
    raise SystemExit(failed)

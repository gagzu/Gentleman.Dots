#!/usr/bin/env python3
"""Check stable, exact PATH deduplication without loading user startup."""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory(prefix='fish-path-dedup-') as scratch:
    env = {'HOME': scratch, 'TERM': 'xterm-256color', 'PATH': '/usr/bin:/bin'}
    paths = ['/fixture/nvm', '/opt/homebrew/bin', '/fixture/nix profile',
             '/fixture/nvm', '/usr/bin', '/fixture/nix profile', '/bin']
    setup = 'set -gx PATH ' + ' '.join("'" + p + "'" for p in paths) + '; '
    source = f'source "{root}/fish/conf.d/zzzz-path-dedup.fish"; or exit 90; '
    cases = [
        ('interactive stable precedence and idempotence', ['-i'],
         setup + source + source + 'printf "%s\\n" $PATH',
         '/fixture/nvm\n/opt/homebrew/bin\n/fixture/nix profile\n/usr/bin\n/bin\n'),
        ('duplicates added by config.fish before first prompt', ['-i'],
         setup + source + 'set -gx PATH /usr/bin $PATH /bin; emit fish_prompt; printf "%s\\n" $PATH',
         '/usr/bin\n/fixture/nvm\n/opt/homebrew/bin\n/fixture/nix profile\n/bin\n'),
        ('noninteractive unchanged', [], setup + source + 'printf "%s\\n" $PATH',
         '\n'.join(paths) + '\n'),
    ]
    failures = 0
    for name, flags, code, expected in cases:
        result = subprocess.run(['/opt/homebrew/bin/fish', '--no-config', *flags, '-c', code],
                                env=env, text=True, capture_output=True)
        passed = (result.returncode, result.stdout, result.stderr) == (0, expected, '')
        print(('PASS ' if passed else 'FAIL ') + name)
        if not passed:
            print(repr((result.returncode, result.stdout, result.stderr)))
            failures += 1
    raise SystemExit(bool(failures))

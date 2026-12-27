#!/usr/bin/env python3
"""Check the profile alias without running fzf, Neovim, or user startup files."""
from pathlib import Path
import shutil
import subprocess
import tempfile

fish = shutil.which('fish')
if fish is None:
    raise SystemExit('Fish is required on PATH')
root = Path(__file__).resolve().parents[2]
snippet = root / 'fish/conf.d/zz-gentle-gagzu-fzfnvim.fish'
with tempfile.TemporaryDirectory(prefix='gagzu-fzfnvim-') as home:
    env = {'HOME': home, 'TERM': 'xterm-256color', 'PATH': '/usr/bin:/bin'}
    setup = 'source "$argv[1]"; or exit 90; '
    command = (
        'function fzf; printf "%s\\n" $argv >"$HOME/fzf-args"; '
        'printf "%s\\n" "some file.ts"; end; '
        'function nvim; printf "<%s>\\n" $argv; end; fzfnvim'
    )
    cases = [
        ('interactive alias previews in Gruvbox and opens the selected file', ['-i'],
         setup + command, '<some file.ts>\n', '--preview=bat --theme=gruvbox-dark --color=always {}\n'),
        ('noninteractive alias is not defined', [], setup + 'not functions -q fzfnvim', '', None),
    ]
    failed = False
    log = Path(home) / 'fzf-args'
    for name, flags, code, stdout, arguments in cases:
        log.unlink(missing_ok=True)
        result = subprocess.run([fish, '--no-config', *flags, '-c', code, '--', str(snippet)],
                                env=env, text=True, capture_output=True)
        actual = (result.returncode, result.stdout, result.stderr, log.read_text() if log.exists() else None)
        passed = actual == (0, stdout, '', arguments)
        print(('PASS ' if passed else 'FAIL ') + name)
        if not passed:
            print(repr(actual))
        failed |= not passed
    raise SystemExit(failed)

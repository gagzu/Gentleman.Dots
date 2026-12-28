#!/usr/bin/env python3
"""Exercise the Nix-defined Fish startup without loading the user's config."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FISH = shutil.which('fish')
NIX_INSTANTIATE = shutil.which('nix-instantiate')
if not FISH or not NIX_INSTANTIATE:
    raise SystemExit('fish and nix-instantiate are required')
# The fixture forces the Linux branch so macOS Homebrew is never invoked.
if os.access('/home/linuxbrew/.linuxbrew/bin/brew', os.X_OK):
    raise SystemExit('startup fixture requires the Linuxbrew path to be absent or non-executable')

with tempfile.TemporaryDirectory(prefix='carapace-startup-') as scratch:
    home = Path(scratch)
    config = home / '.config/fish'
    theme = config / 'themes/gentleman-cute.fish'
    theme.parent.mkdir(parents=True)
    theme.write_text('')
    env = {'HOME': scratch, 'PATH': '/usr/bin:/bin', 'TERM': 'xterm-256color',
           'TMPDIR': scratch, 'HERDR_ENV': 'fixture'}
    init = subprocess.run(
        [NIX_INSTANTIATE, '--eval', '--strict', '--json', '--expr',
         '((import ./fish.nix) { pkgs = {}; }).programs.fish.interactiveShellInit'],
        cwd=ROOT, env=env, text=True, capture_output=True,
    )
    if init.returncode or init.stderr:
        raise SystemExit(f'Nix evaluation: {(init.returncode, init.stdout, init.stderr)!r}')

    setup = '''
function fisher; end
function uname; echo Linux; end
function tty; end
function starship; echo true; end
function zoxide; echo true; end
function atuin; echo true; end
function fzf; echo true; end
function fish_vi_key_bindings; end
function clear; end
function carapace
    switch $argv
        case --list
            echo 'example: fixture listing'
        case _carapace
            echo 'complete -c carapace-startup-fixture -l fixture-option'
        case '*'
            return 1
    end
end
'''
    probe = '''
complete --do-complete 'carapace-startup-fixture --f'
printenv CARAPACE_BRIDGES
'''
    result = subprocess.run([FISH, '--no-config', '--interactive', '-c',
                             setup + json.loads(init.stdout) + probe],
                            env=env, text=True, capture_output=True)
    expected = ('⚠️  Homebrew not found. Install it with:\n'
                '   /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"\n'
                '--fixture-option\nzsh,fish,bash,inshellisense\n')
    observed = (result.returncode, result.stdout, result.stderr)
    hook_ok = observed == (0, expected, '')
    completions = config / 'completions'
    artifacts = sorted(p.name for p in completions.iterdir()) if completions.exists() else []
    print(('PASS' if hook_ok else 'FAIL') + ' Carapace hook registers a completion and exports bridges')
    if not hook_ok:
        print(repr(observed))
    print(('FAIL' if artifacts else 'PASS') + ' no generated Fish completion files or marker')
    if artifacts:
        print(f'Generated: {artifacts!r}')
    raise SystemExit(not hook_ok or bool(artifacts))

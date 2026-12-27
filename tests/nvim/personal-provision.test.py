#!/usr/bin/env python3
"""Run with `python3 tests/nvim/personal-provision.test.py` on Apple Silicon.

Evaluate the real Home Manager DAG entry (path: includes untracked worktree
files before commit), then run only that entry with activation's Bash flags and
DRY_RUN convention. Never switch profiles or run the rest of the DAG.
"""
import json
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SKIP = 'Skipping Neovim bootstrap: ~/.config/nvim already exists.\n'
COPY = 'Bootstrapped Neovim configuration at ~/.config/nvim.\n'
DRY = 'Would bootstrap Neovim configuration at ~/.config/nvim.\n'


evaluated = json.loads(subprocess.check_output([
    'nix', '--extra-experimental-features', 'nix-command flakes', 'eval',
    '--offline', '--json', 'path:.#homeConfigurations', '--apply', '''cs:
      let h = cs.gentle-gagzu;
      in {
        entry = h.config.home.activation.provisionPersonalNvim or null;
        bash = "${h.pkgs.bash}/bin/bash";
        mv = "${h.pkgs.coreutils}/bin/mv";
        profiles = builtins.mapAttrs (_: profile: {
          personal = profile.config.home.activation ? provisionPersonalNvim;
          legacy = profile.config.home.activation ? copyNvim;
        }) cs;
      }
    ''',
], cwd=ROOT, text=True))
assert evaluated['entry'] is not None, 'gentle-gagzu is missing the Neovim bootstrap'
assert evaluated['entry']['after'] == ['writeBoundary']
assert evaluated['profiles'] == {
    'gentle-gagzu': {'personal': True, 'legacy': False},
    'gentleman': {'personal': False, 'legacy': False},
    **{name: {'personal': False, 'legacy': True} for name in (
        'gentleman-full', 'gentleman-macos-arm', 'gentleman-macos-intel')},
}
print('PASS profile isolation and write boundary')

tracked = set(subprocess.check_output(['git', 'ls-files', 'nvim'], cwd=ROOT,
                                      text=True).splitlines())
with tempfile.TemporaryDirectory(prefix='personal-nvim-') as scratch:
    def activate(home, expected, dry=False):
        env = {'HOME': str(home), 'PATH': '/usr/bin:/bin', 'TMPDIR': scratch}
        if dry:
            env['DRY_RUN'] = ''  # Set, even though its value is empty.
        result = subprocess.run([evaluated['bash'], '--noprofile', '--norc',
                                 '-eu', '-c', evaluated['entry']['data']],
                                env=env, text=True, capture_output=True)
        observed = (result.returncode, result.stdout, result.stderr)
        assert observed == (0, expected, ''), observed

    home = Path(scratch) / 'fresh'
    home.mkdir()
    target = home / '.config/nvim'
    activate(home, DRY, dry=True)
    assert not list(home.iterdir())
    print('PASS dry run leaves fresh HOME unchanged')

    activate(home, COPY)
    assert not target.is_symlink()
    files = {f'nvim/{path.relative_to(target)}' for path in target.rglob('*') if path.is_file()}
    assert files == tracked, (files - tracked, tracked - files)
    assert list(target.parent.iterdir()) == [target]
    for path in files:
        assert not (home / '.config' / path).is_symlink()
        assert (home / '.config' / path).read_bytes() == (ROOT / path).read_bytes(), path
    editable = [target / name for name in ('lazy-lock.json', 'lazyvim.json')]
    for path in editable:
        path.write_text('{}\n')
    print('PASS fresh copy contains only tracked files; lock and LazyVim config are writable')
    activate(home, SKIP)
    assert all(path.read_text() == '{}\n' for path in editable)
    assert list(target.parent.iterdir()) == [target]
    print('PASS repeat preserves edits')

    for kind in ('empty-directory', 'regular-file', 'dangling-symlink'):
        home = Path(scratch) / kind
        target = home / '.config/nvim'
        target.parent.mkdir(parents=True)
        if kind == 'empty-directory':
            target.mkdir()
        elif kind == 'regular-file':
            target.write_text('keep')
        else:
            target.symlink_to('missing')
        before = target.lstat()
        activate(home, SKIP)
        assert target.lstat() == before
        assert list(target.parent.iterdir()) == [target]
        if kind == 'empty-directory':
            assert not list(target.iterdir())
        elif kind == 'regular-file':
            assert target.read_text() == 'keep'
        else:
            assert target.readlink() == Path('missing') and not target.exists()
        print(f'PASS preserves existing {kind}')

        # Model a destination created after the entry's initial existence check.
        staged = home / '.config/staged'
        staged.mkdir()
        (staged / 'init.lua').touch()
        result = subprocess.run([evaluated['mv'], '--update=none', '--no-target-directory',
                                 '--', staged, target], text=True, capture_output=True)
        observed = (result.returncode, result.stdout, result.stderr)
        assert observed == (0, '', ''), observed
        assert target.lstat() == before and list(staged.iterdir()) == [staged / 'init.lua']
    print('PASS pinned mv leaves staged copy and destination intact on publish collision')

    home = Path(scratch) / 'failed-copy'
    home.mkdir()
    startup = Path(scratch) / 'limit-copy.sh'
    startup.write_text("trap '' XFSZ\nulimit -f 2\n")
    result = subprocess.run(
        [evaluated['bash'], '--noprofile', '--norc', '-eu', '-c',
         evaluated['entry']['data']],
        env={'HOME': str(home), 'PATH': '/usr/bin:/bin', 'TMPDIR': scratch,
             'BASH_ENV': str(startup), 'LC_ALL': 'C'},
        text=True, capture_output=True,
    )
    assert result.returncode == 1 and result.stdout == '', result
    config = home / '.config'
    assert not list(config.iterdir()), result.stderr
    errors = result.stderr.splitlines()
    assert errors and all(line.startswith('cp: ') and 'File too large' in line
                          for line in errors), result.stderr
    print('PASS failed copy leaves neither a published tree nor staging residue')

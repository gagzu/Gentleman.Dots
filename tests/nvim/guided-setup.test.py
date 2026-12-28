#!/usr/bin/env python3
"""Exercise the gentle-gagzu guided setup with a stub home-manager only."""
import os, pty, re, stat, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/setup-gentle-gagzu.sh'
ARGS = ['switch', '--flake', f'{ROOT}#gentle-gagzu']
ORIGINAL = "return 'original'\n"
MENU = (
    '~/.config/nvim already exists. Choose how to continue:\n'
    '  1) Back up ~/.config/nvim and install the repository configuration\n'
    '  2) Preserve ~/.config/nvim and continue Home Manager activation\n'
    '  3) Cancel (default)\nChoice [1/2/3, blank cancels]: \n')
NO_TTY = (
    'Error: ~/.config/nvim already exists and no interactive terminal is available to choose an action.\n'
    "Run this script from an interactive terminal, or move ~/.config/nvim aside before running 'home-manager switch --flake .#gentle-gagzu'.\n")
NO_HM = 'Error: home-manager is not available on PATH.\nInstall Home Manager or add it to PATH before running this setup.\n'
INVALID = 'Error: invalid choice. Enter 1, 2, or 3 (blank cancels).\n'
CANCELLED = 'Cancelled. No changes were made to ~/.config/nvim.\n'
PRESERVING = 'Preserving ~/.config/nvim and continuing Home Manager activation.\n'
MOVE_ERROR = 'Error: could not move ~/.config/nvim into the backup directory; Home Manager was not run.\n'
HM_STUB = r'''#!/bin/sh
[ -n "${STUB_LOG:-}" ] && printf '%s\n' "$@" > "$STUB_LOG"
[ -n "${STUB_OUT:-}" ] && printf '%s' "$STUB_OUT"
[ -n "${STUB_ERR:-}" ] && printf '%s' "$STUB_ERR" >&2
[ -n "${STUB_ABSENT:-}" ] && { [ -e "$STUB_ABSENT" ] || [ -L "$STUB_ABSENT" ]; } && { printf 'stub: target exists at activation\n' >&2; exit 97; }
[ -n "${STUB_CREATE:-}" ] && { /bin/mkdir -p "$STUB_CREATE"; printf 'installed\n' > "$STUB_CREATE/init.lua"; }
exit "${STUB_STATUS:-0}"
'''


def setup(scratch, name, *, existing=True, hm=True, mv_fails=False, **extra):
    base = scratch / name
    home = base / 'home'
    home.mkdir(parents=True)
    target = keep = inode = None
    if existing is True:
        target = home / '.config/nvim'; (target / 'lua').mkdir(parents=True)
        keep = target / 'lua/keep.lua'; keep.write_text(ORIGINAL); inode = target.stat().st_ino
    elif existing == 'symlink':
        target = home / '.config/nvim'; target.parent.mkdir(); target.symlink_to('missing-target')
    bin_dir = base / 'bin'; bin_dir.mkdir()
    if hm:
        (bin_dir / 'home-manager').write_text(HM_STUB); (bin_dir / 'home-manager').chmod(0o700)
    if mv_fails:
        (bin_dir / 'mv').write_text("#!/bin/sh\nprintf 'stub mv failure\\n' >&2\nexit 7\n"); (bin_dir / 'mv').chmod(0o700)
    log = base / 'activation.log'
    env = {'HOME': str(home), 'PATH': f'{bin_dir}:/usr/bin:/bin:/usr/sbin:/sbin',
           'TMPDIR': str(base), 'LC_ALL': 'C', 'STUB_LOG': str(log), **extra}
    return home, target, keep, inode, log, env


def run_script(env, cwd, answer=None):
    if answer is None:
        return subprocess.run([str(SCRIPT)], env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                              text=True, capture_output=True, timeout=15)
    master, slave = pty.openpty()
    proc = None
    try:
        proc = subprocess.Popen([str(SCRIPT)], env=env, cwd=cwd, stdin=slave,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        os.close(slave); slave = None
        os.write(master, answer)
        out, err = proc.communicate(timeout=15)
        return subprocess.CompletedProcess([str(SCRIPT)], proc.returncode, out, err)
    finally:
        if slave is not None: os.close(slave)
        os.close(master)
        if proc is not None and proc.poll() is None: proc.kill(); proc.wait()


def assert_untouched(target, keep, inode):
    assert (target.stat().st_ino, keep.read_text(),
            sorted(p.name for p in target.parent.iterdir())) == (inode, ORIGINAL, ['nvim'])


def read_args(log):
    return log.read_text().splitlines() if log.exists() else None


def one_backup(config):
    backups = [p for p in config.iterdir()
               if p.name.startswith('nvim-backup.') and p.name != 'nvim-backup.keep']
    assert len(backups) == 1, backups
    return backups[0] / 'nvim'


failures = []


def expect(name, result, expected):
    actual = (result.returncode, result.stdout, result.stderr)
    if actual == expected:
        print('PASS ' + name)
    else:
        failures.append(name); print('FAIL ' + name)
        print('  observed:', repr(actual)); print('  expected:', repr(expected))


with tempfile.TemporaryDirectory(prefix='guided-setup-') as scratch_dir:
    scratch = Path(scratch_dir)

    home, _, _, _, log, env = setup(scratch, 'fresh', existing=False, STUB_OUT='activated fresh\n')
    result = run_script(env, scratch)
    assert list(home.iterdir()) == [] and read_args(log) == ARGS
    expect('fresh home activates directly with absolute flake ref', result, (0, 'activated fresh\n', ''))

    home, target, keep, inode, log, env = setup(scratch, 'backup', STUB_OUT='stub activation\n')
    config = target.parent
    decoy = config / 'nvim-backup.keep'; decoy.mkdir(); (decoy / 'sentinel').write_text('existing backup\n')
    env.update(STUB_ABSENT=str(target), STUB_CREATE=str(target))
    result = run_script(env, scratch, b'1\n')
    backup = one_backup(config)
    assert backup.parent.parent == config and stat.S_IMODE(backup.parent.stat().st_mode) == 0o700
    assert sorted(p.name for p in backup.parent.iterdir()) == ['nvim']
    assert (decoy / 'sentinel').read_text() == 'existing backup\n'
    assert backup.stat().st_ino == inode and (backup / 'lua/keep.lua').read_text() == ORIGINAL
    assert (target / 'init.lua').read_text() == 'installed\n' and read_args(log) == ARGS
    expect('backup+install moves entry away before activation and keeps private backup', result,
           (0, MENU + f'Backing up ~/.config/nvim to {backup}\n' 'stub activation\n'
            f'Activation completed. Backup kept at {backup}.\n', ''))

    home, target, keep, inode, log, env = setup(scratch, 'preserve', STUB_OUT='stub skip existing\n')
    result = run_script(env, scratch, b'2\n')
    assert_untouched(target, keep, inode); assert read_args(log) == ARGS
    expect('preserve continues activation with existing path untouched', result,
           (0, MENU + PRESERVING + 'stub skip existing\n', ''))

    rejected = [
        ('cancel-explicit', True, b'3\n', (0, MENU + CANCELLED, '')),
        ('cancel-blank', True, b'\n', (0, MENU + CANCELLED, '')),
        ('cancel-eof', True, b'\x04', (0, MENU + CANCELLED, '')),
        ('unexpected-input', True, b'backup\n', (2, MENU, INVALID)),
        ('missing-home-manager', False, b'1\n', (1, MENU, NO_HM)),
    ]
    for name, hm, answer, expected in rejected:
        home, target, keep, inode, log, env = setup(scratch, name, hm=hm)
        result = run_script(env, scratch, answer)
        assert_untouched(target, keep, inode); assert not log.exists()
        expect(name + ' rejects safely without changes or activation', result, expected)

    home, target, _, _, log, env = setup(scratch, 'non-tty', existing='symlink')
    result = run_script(env, scratch)
    assert target.is_symlink() and target.readlink() == Path('missing-target')
    assert sorted(target.parent.iterdir()) == [target] and not log.exists()
    expect('non-tty symlink collision stops with guidance and no changes', result, (2, '', NO_TTY))

    home, target, keep, inode, log, env = setup(scratch, 'backup-failure', mv_fails=True)
    config = target.parent
    result = run_script(env, scratch, b'1\n')
    match = re.search(r'^Backing up ~/\.config/nvim to (.+)$', result.stdout, re.M)
    assert match is not None, result.stdout
    backup = Path(match.group(1))
    assert backup.name == 'nvim' and backup.parent.parent == config
    assert backup.parent.name.startswith('nvim-backup.') and len(backup.parent.name) == len('nvim-backup.') + 8
    assert_untouched(target, keep, inode); assert not log.exists()
    expect('backup move failure keeps original without empty backup residue', result,
           (1, MENU + f'Backing up ~/.config/nvim to {backup}\n', 'stub mv failure\n' + MOVE_ERROR))

    home, target, keep, inode, log, env = setup(scratch, 'activation-failure', STUB_OUT='stub activation output\n',
                                                STUB_ERR='stub activation error\n', STUB_STATUS='23')
    config = target.parent; env['STUB_CREATE'] = str(target)
    result = run_script(env, scratch, b'1\n')
    backup = one_backup(config)
    assert backup.stat().st_ino == inode and (backup / 'lua/keep.lua').read_text() == ORIGINAL
    assert (target / 'init.lua').read_text() == 'installed\n' and read_args(log) == ARGS
    failure = (f'Activation failed with exit status 23. Backup kept at {backup}. '
               'Move any newly created ~/.config/nvim aside before restoring it.\n')
    expect('activation failure propagates status, keeps backup, leaves new path', result,
           (23, MENU + f'Backing up ~/.config/nvim to {backup}\n' 'stub activation output\n',
            'stub activation error\n' + failure))

raise SystemExit(bool(failures))

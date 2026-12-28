#!/usr/bin/env python3
"""Exercise the guided gentle-gagzu Fish setup and Home Manager migration guard."""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/setup-gentle-gagzu-fish.sh'
BASH = shutil.which('bash') or '/bin/bash'
NIX_BUILD = shutil.which('nix-build')
NIX = shutil.which('nix')
LEGACY_LINKS = [
    '.config/fish/conf.d/zz-gentle-gagzu-fzfbat.fish',
    '.config/fish/conf.d/zz-gentle-gagzu-fzfnvim.fish',
    '.config/fish/conf.d/zz-gentle-gagzu-path.fish',
    '.config/fish/conf.d/zzzz-path-dedup.fish',
]
HELP = '''Usage: scripts/setup-gentle-gagzu-fish.sh [OPTIONS]

Guided standalone installer for the personal gentle-gagzu Fish tree.
Builds the pinned bundle from fish/gentle-gagzu-bundle.nix and copies it as
one writable directory to "$HOME/.config/fish". It performs no Home Manager
activation, does not start Fish, and does not install NVM, Node LTS, or
Gentle Shell.

If "$HOME/.config/fish" is absent, the full bundle is installed.
If it already exists, the default is to skip without changes.
Use --backup-and-install to copy the existing directory into a private backup
under "$HOME/.local/state/gentleman-backups/" and then install the full tree.
A failed backup leaves the existing destination unchanged and installs nothing.

Migration from earlier gentle-gagzu Home Manager generations:
Older generations linked four Fish files under "$HOME/.config/fish/conf.d".
A normal Home Manager switch can remove those old links through cleanOldGen.
The gentle-gagzu activation guard stops before cleanup if those managed links
still exist. Run this script with --backup-and-install first, then switch again.

Options:
  --backup-and-install  Opt in to backing up an existing destination and replacing it.
  -h, --help            Show this help and exit.

Exit status: 0 success or default skip; 1 refusal or failure; 2 usage error.
'''

if not NIX_BUILD:
    raise SystemExit('nix-build is required')
if not NIX:
    raise SystemExit('nix is required')

failures = []


def check(name, condition, detail=''):
    if condition:
        print('PASS ' + name)
    else:
        print('FAIL ' + name + (': ' + detail if detail else ''))
        failures.append(name)


def snapshot(path):
    root = Path(path)
    if not os.path.lexists(root):
        return None
    out = {}

    def visit(current, rel):
        info = os.lstat(current)
        mode = stat.S_IMODE(info.st_mode)
        if stat.S_ISLNK(info.st_mode):
            out[rel] = ('link', mode, os.readlink(current))
        elif stat.S_ISDIR(info.st_mode):
            out[rel] = ('dir', mode, None)
            for child in sorted(current.iterdir(), key=lambda item: item.name):
                visit(child, rel + '/' + child.name if rel else child.name)
        elif stat.S_ISREG(info.st_mode):
            digest = hashlib.sha256(current.read_bytes()).hexdigest()
            out[rel] = ('file', mode, digest)
        else:
            out[rel] = ('other', mode, None)

    visit(root, '.')
    return out


def content_only(manifest):
    return {key: (value[0], value[2]) for key, value in manifest.items()}


def workdirs_in(config_dir):
    if not config_dir.exists():
        return []
    return sorted(path.name for path in config_dir.iterdir()
                  if path.name.startswith('.gentle-gagzu-fish.'))


def backup_dirs(home):
    root = home / '.local/state/gentleman-backups'
    if not root.exists():
        return []
    return sorted(root.iterdir(), key=lambda path: path.name)


def build_bundle(scratch):
    env = os.environ.copy()
    env['TMPDIR'] = str(scratch)
    env['XDG_CACHE_HOME'] = str(scratch / 'bundle-cache')
    result = subprocess.run(
        [NIX_BUILD, '--no-out-link', 'fish/gentle-gagzu-bundle.nix'],
        cwd=ROOT, env=env, text=True, capture_output=True, timeout=300,
    )
    if result.returncode != 0:
        print('FAIL bundle fixture builds: exit=%d' % result.returncode)
        print(result.stderr)
        raise SystemExit(1)
    paths = [line.strip() for line in result.stdout.splitlines()
             if line.strip().startswith('/nix/store/')]
    if not paths:
        print('FAIL bundle fixture builds: no store path')
        raise SystemExit(1)
    return Path(paths[-1])


def new_case(scratch):
    case = Path(tempfile.mkdtemp(dir=scratch))
    home = case / 'home'
    home.mkdir()
    (case / 'tmp').mkdir()
    return case, home


def run_script(case, home, args=(), stubs=None, env_extra=None):
    env = os.environ.copy()
    env['HOME'] = str(home)
    env['TMPDIR'] = str(case / 'tmp')
    env['XDG_CACHE_HOME'] = str(case.parent / 'script-cache')
    env['REAL_PYTHON'] = sys.executable
    if stubs is not None:
        env['PATH'] = str(stubs) + os.pathsep + env.get('PATH', '')
    if env_extra:
        env.update(env_extra)
    if not SCRIPT.exists():
        return 127, '', 'script missing'
    try:
        result = subprocess.run(
            [str(SCRIPT), *args], cwd=ROOT, env=env, text=True,
            capture_output=True, timeout=240,
        )
    except PermissionError:
        return 126, '', 'script is not executable'
    except OSError as exc:
        return 127, '', str(exc)
    return result.returncode, result.stdout, result.stderr


def install_stub(case, name, body):
    stubs = case / 'stubs'
    stubs.mkdir(exist_ok=True)
    path = stubs / name
    path.write_text(body)
    path.chmod(0o755)
    return stubs


def python_stub(case, hook):
    return install_stub(case, 'python3', '#!/bin/sh\n' + hook + '\nexec "$REAL_PYTHON" "$@"\n')


def make_sentinel_tree(dest):
    (dest / 'conf.d').mkdir(parents=True)
    (dest / 'functions').mkdir()
    config = dest / 'config.fish'
    config.write_text('set -gx SENTINEL "original user config"\n')
    config.chmod(0o600)
    (dest / 'conf.d/custom.fish').write_text('# user custom\n')
    (dest / 'functions/user.fish').write_text('function user; echo user; end\n')
    os.symlink('../config.fish', dest / 'conf.d/user-link')


def test_help():
    print('PASS script exists and is executable' if SCRIPT.is_file() and os.access(SCRIPT, os.X_OK)
          else 'FAIL script exists and is executable')
    if not (SCRIPT.is_file() and os.access(SCRIPT, os.X_OK)):
        failures.append('script exists and is executable')
    with tempfile.TemporaryDirectory(prefix='gagzu-help-') as raw:
        case = Path(raw)
        home = case / 'home'
        home.mkdir()
        (case / 'tmp').mkdir()
        before = snapshot(home)
        rc, out, err = run_script(case, home, ['--help'])
        check('help prints usage and documents skip, backup, migration, standalone scope',
              (rc, out, err) == (0, HELP, ''), repr((rc, out, err)))
        check('help leaves a synthetic home untouched', snapshot(home) == before)
        rc, out, err = run_script(case, home, ['--bogus'])
        check('unknown option reports exact usage error',
              (rc, out, err) == (2, '', 'error: unknown option: --bogus\n'),
              repr((rc, out, err)))


def test_default_skip(scratch):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    before = snapshot(home)
    log = case / 'nix-build.log'
    stubs = install_stub(case, 'nix-build',
                         '#!/bin/sh\nprintf "called\\n" >> "$STUB_LOG"\nexit 99\n')
    rc, out, err = run_script(case, home, stubs=stubs, env_extra={'STUB_LOG': str(log)})
    expected_out = (f'skip: {dest} already exists; no changes made '
                    f'(use --backup-and-install to back it up and replace it)\n')
    check('existing destination defaults to exact skip output',
          (rc, out, err) == (0, expected_out, ''), repr((rc, out, err)))
    check('default skip leaves the complete synthetic home manifest unchanged',
          snapshot(home) == before)
    check('default skip does not build the bundle or create backups',
          not log.exists() and backup_dirs(home) == []
          and workdirs_in(home / '.config') == [])


def test_absent_install(scratch, expected_bundle):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    rc, out, err = run_script(case, home)
    check('absent destination installs with exact stdout',
          (rc, out, err) == (0, f'installed: {dest}\n', ''),
          repr((rc, out, err)))
    installed = snapshot(dest)
    check('absent install copies the exact pinned bundle tree',
          installed is not None and content_only(installed) == expected_bundle,
          repr(installed))
    writable = (installed is not None
                and all((value[1] & 0o200) != 0 for value in installed.values()))
    check('installed Fish tree is a real writable directory tree',
          writable and dest.is_dir() and not dest.is_symlink(), repr(installed))
    top = sorted(path.name for path in home.iterdir())
    config_dir = home / '.config'
    config_entries = (sorted(path.name for path in config_dir.iterdir())
                      if config_dir.exists() else [])
    check('absent install creates no backup, workdir, or provisioning state',
          top == ['.config'] and config_entries == ['fish']
          and workdirs_in(home / '.config') == [] and backup_dirs(home) == []
          and not (home / '.nvm').exists()
          and not (home / '.local/share/gentle-shell').exists(),
          repr((top, config_entries)))


def test_backup_and_install(scratch, expected_bundle):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    unrelated = home / 'unrelated.txt'
    unrelated.write_text('keep me\n')
    before_dest = snapshot(dest)
    rc, out, err = run_script(case, home, ['--backup-and-install'])
    backups = backup_dirs(home)
    expected_backup = backups[0] / 'fish' if len(backups) == 1 else None
    expected_out = (f'backup: {expected_backup}\ninstalled: {dest}\n'
                    if expected_backup else None)
    check('explicit backup+install reports exact backup and install lines',
          (rc, out, err) == (0, expected_out, ''), repr((rc, out, err)))
    check('explicit backup keeps one private backup directory',
          len(backups) == 1
          and backups[0].name.startswith('gentle-gagzu-fish.')
          and (stat.S_IMODE(backups[0].stat().st_mode) == 0o700)
          and sorted(path.name for path in backups[0].iterdir()) == ['fish'],
          repr(backups))
    check('backup preserves the original tree content, modes, and symlinks exactly',
          expected_backup is not None
          and snapshot(expected_backup) == before_dest,
          repr((snapshot(expected_backup) if expected_backup else None, before_dest)))
    installed = snapshot(dest)
    check('backup+install replaces destination with the exact writable bundle',
          installed is not None
          and content_only(installed) == expected_bundle
          and all((value[1] & 0o200) != 0 for value in installed.values()),
          repr(installed))
    check('backup+install leaves unrelated home files and no workdir',
          unrelated.read_text() == 'keep me\n'
          and workdirs_in(home / '.config') == []
          and sorted(path.name for path in (home / '.config').iterdir()) == ['fish'],
          repr(sorted(path.name for path in (home / '.config').iterdir())))


def test_backup_failure(scratch):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    backups_root = home / '.local/state/gentleman-backups'
    backups_root.mkdir(parents=True)
    backups_root.chmod(0o500)
    before = snapshot(dest)
    try:
        rc, out, err = run_script(case, home, ['--backup-and-install'])
        check('unwritable backup root fails with exact unchanged error',
              (rc, out, err) == (1, '', f'error: backup failed; destination unchanged: {dest}\n'),
              repr((rc, out, err)))
        check('backup permission failure leaves original and no staging behind',
              snapshot(dest) == before
              and sorted(path.name for path in (home / '.config').iterdir()) == ['fish']
              and list(backups_root.iterdir()) == []
              and workdirs_in(home / '.config') == [],
              repr((snapshot(dest), list(backups_root.iterdir()))))
    finally:
        backups_root.chmod(0o700)

    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    before = snapshot(dest)
    stubs = python_stub(case, '''for arg in "$@"; do
  case "$arg" in
    */gentleman-backups/*) exit 1;;
  esac
done''')
    rc, out, err = run_script(case, home, ['--backup-and-install'], stubs=stubs)
    check('backup move failure fails with exact unchanged error',
          (rc, out, err) == (1, '', f'error: backup failed; destination unchanged: {dest}\n'),
          repr((rc, out, err)))
    check('backup move failure removes partial backup and installs nothing',
          snapshot(dest) == before and backup_dirs(home) == []
          and workdirs_in(home / '.config') == [],
          repr((snapshot(dest), backup_dirs(home))))


def test_commit_failure_rollback(scratch):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    before = snapshot(dest)
    stubs = python_stub(case, '''for arg in "$@"; do
  case "$arg" in
    */.gentle-gagzu-fish.*/new) exit 1;;
  esac
done''')
    rc, out, err = run_script(case, home, ['--backup-and-install'], stubs=stubs)
    backups = backup_dirs(home)
    backup_fish = backups[0] / 'fish' if len(backups) == 1 else None
    expected_err = (f'error: install failed; original restored: {dest}\n'
                    f'backup: {backup_fish}\n') if backup_fish else None
    check('commit failure after backup restores original with exact error',
          (rc, out, err) == (1, '', expected_err), repr((rc, out, err)))
    check('commit failure restores original manifest and preserves backup copy',
          backup_fish is not None
          and snapshot(dest) == before
          and snapshot(backup_fish) == before
          and sorted(path.name for path in (home / '.config').iterdir()) == ['fish']
          and workdirs_in(home / '.config') == [],
          repr((snapshot(dest), snapshot(backup_fish) if backup_fish else None)))

    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    before = snapshot(dest)
    stubs = python_stub(case, '''for arg in "$@"; do
  case "$arg" in
    */.gentle-gagzu-fish.*/new)
      mkdir -p "$HOME/.config/fish"
      printf 'intruder\\n' > "$HOME/.config/fish/intruder.txt"
      ;;
  esac
done''')
    rc, out, err = run_script(case, home, ['--backup-and-install'], stubs=stubs)
    backups = backup_dirs(home)
    backup_fish = backups[0] / 'fish' if len(backups) == 1 else None
    expected_err = (f'error: install failed; destination not clobbered: {dest}\n'
                    f'backup: {backup_fish}\n') if backup_fish else None
    check('commit failure with destination collision reports exact refusal',
          (rc, out, err) == (1, '', expected_err), repr((rc, out, err)))
    check('collision is not clobbered and original stays in the private backup',
          backup_fish is not None
          and sorted(path.name for path in dest.iterdir()) == ['intruder.txt']
          and (dest / 'intruder.txt').read_text() == 'intruder\n'
          and snapshot(backup_fish) == before
          and workdirs_in(home / '.config') == [],
          repr((sorted(dest.iterdir()), snapshot(backup_fish) if backup_fish else None)))


def test_destination_appears_during_build(scratch):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    stubs = install_stub(case, 'nix-build', f'''#!/bin/sh
mkdir -p "$HOME/.config/fish"
printf 'appeared\\n' > "$HOME/.config/fish/config.fish"
exec "{NIX_BUILD}" "$@"
''')
    rc, out, err = run_script(case, home, stubs=stubs)
    expected = (f'skip: {dest} already exists; no changes made '
                f'(use --backup-and-install to back it up and replace it)\n')
    check('destination appearing during build defaults to exact skip unchanged',
          (rc, out, err) == (0, expected, '')
          and (dest / 'config.fish').read_text() == 'appeared\n'
          and backup_dirs(home) == [] and workdirs_in(home / '.config') == [],
          repr((rc, out, err, backup_dirs(home))))


def test_late_write_durable_backup(scratch):
    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    late = '''for arg in "$@"; do
  case "$arg" in */gentleman-backups/*) printf 'late write\\n' > "$HOME/.config/fish/late.txt";; esac
done'''
    stubs = install_stub(case, 'cp', '#!/bin/sh\n/bin/cp "$@"\nrc=$?\n' + late + '\nexit $rc\n')
    python_stub(case, late)
    rc, out, err = run_script(case, home, ['--backup-and-install'], stubs=stubs)
    backups = backup_dirs(home)
    backup_fish = backups[0] / 'fish' if len(backups) == 1 else None
    expected = f'backup: {backup_fish}\ninstalled: {dest}\n' if backup_fish else None
    check('late write before displacement is preserved in actual backup',
          (rc, out, err) == (0, expected, '') and backup_fish is not None
          and (backup_fish / 'late.txt').is_file()
          and (backup_fish / 'late.txt').read_text() == 'late write\n'
          and (backup_fish / 'config.fish').read_text().startswith('set -gx SENTINEL')
          and (backup_fish / 'conf.d/user-link').is_symlink()
          and workdirs_in(home / '.config') == [],
          repr((rc, out, err, snapshot(backup_fish) if backup_fish else None)))


def test_publish_and_restore_races(scratch):
    for kind in ('empty', 'nonempty'):
        comp = 'mkdir -p "$HOME/.config/fish"'
        if kind == 'nonempty': comp += '\nprintf "competitor\\n" > "$HOME/.config/fish/competitor.txt"'
        for mode in ('fresh', 'replace', 'restore'):
            case, home = new_case(scratch)
            dest = home / '.config/fish'
            if mode != 'fresh': make_sentinel_tree(dest)
            before = snapshot(dest) if mode != 'fresh' else None
            new = 'exit 1' if mode == 'restore' else comp
            tail_py = f'\n    */.gentle-gagzu-fish.*/restore) {comp};;' if mode == 'restore' else ''
            tail_mv = f'\n    */.gentle-gagzu-fish.*/old) {comp};;' if mode == 'restore' else ''
            py = f'for arg in "$@"; do\n  case "$arg" in\n    */.gentle-gagzu-fish.*/new) {new};;{tail_py}\n  esac\ndone\n'
            mv = ('#!/bin/sh\nfor arg in "$@"; do\n  case "$arg" in\n'
                  f'    */.gentle-gagzu-fish.*/new) {new};;{tail_mv}\n  esac\ndone\nexec /bin/mv "$@"\n')
            stubs = python_stub(case, py)
            install_stub(case, 'mv', mv)
            args = () if mode == 'fresh' else ('--backup-and-install',)
            rc, out, err = run_script(case, home, args, stubs=stubs)
            backups = backup_dirs(home)
            backup_fish = backups[0] / 'fish' if len(backups) == 1 else None
            comp_ok = (dest.is_dir() and list(dest.iterdir()) == []) if kind == 'empty' else (
                [p.name for p in dest.iterdir()] == ['competitor.txt']
                and (dest / 'competitor.txt').read_text() == 'competitor\n')
            if mode == 'fresh':
                contract = ((rc, out, err) == (1, '', f'error: install failed; destination not clobbered: {dest}\n')
                            and backups == [])
            else:
                contract = (backup_fish is not None
                            and (rc, out, err) == (1, '', f'error: install failed; destination not clobbered: {dest}\nbackup: {backup_fish}\n')
                            and snapshot(backup_fish) == before)
            check(f'{mode} race with {kind} competitor directory',
                  contract and comp_ok
                  and [p.name for p in (home / '.config').iterdir()] == ['fish']
                  and workdirs_in(home / '.config') == [],
                  repr((rc, out, err, comp_ok, backups)))


def test_atomic_primitive_required(scratch):
    case, home = new_case(scratch)
    make_sentinel_tree(home / '.config/fish')
    before = snapshot(home)
    stubs = python_stub(case, 'exit 2')
    rc, out, err = run_script(case, home, ['--backup-and-install'], stubs=stubs)
    check('unsupported atomic rename fails closed before mutation',
          (rc, out, err) == (1, '', 'error: atomic no-replace rename is unavailable\n')
          and snapshot(home) == before, repr((rc, out, err, snapshot(home) == before)))


def test_rejected_inputs(scratch):
    case, home = new_case(scratch)
    config_dir = home / '.config'
    config_dir.mkdir()
    external = case / 'external'
    external.mkdir()
    (external / 'keep.txt').write_text('external keep\n')
    dest = config_dir / 'fish'
    dest.symlink_to(external)
    before_home = snapshot(home)
    before_external = snapshot(external)
    for args in ((), ('--backup-and-install',)):
        rc, out, err = run_script(case, home, args)
        check(f'symlink destination is rejected for args={args}',
              (rc, out, err) == (1, '', f'error: refusing symlink destination: {dest}\n'),
              repr((rc, out, err)))
    check('symlink rejection leaves link, external target, and backups untouched',
          snapshot(home) == before_home and snapshot(external) == before_external
          and backup_dirs(home) == [], repr(snapshot(home)))

    case, home = new_case(scratch)
    config_dir = home / '.config'
    config_dir.mkdir()
    dest = config_dir / 'fish'
    dest.symlink_to(case / 'missing-target')
    before = snapshot(home)
    rc, out, err = run_script(case, home)
    check('broken symlink destination is rejected without changes',
          (rc, out, err) == (1, '', f'error: refusing symlink destination: {dest}\n')
          and snapshot(home) == before, repr((rc, out, err, snapshot(home))))

    case, home = new_case(scratch)
    config_dir = home / '.config'
    config_dir.mkdir()
    dest = config_dir / 'fish'
    dest.write_text('not a directory\n')
    before = snapshot(home)
    rc, out, err = run_script(case, home)
    check('non-directory destination is rejected without changes',
          (rc, out, err) == (1, '', f'error: refusing non-directory destination: {dest}\n')
          and snapshot(home) == before, repr((rc, out, err)))

    case, home = new_case(scratch)
    target = case / 'config-target'
    target.mkdir()
    (target / 'keep.txt').write_text('keep\n')
    (home / '.config').symlink_to(target)
    before = snapshot(home)
    before_target = snapshot(target)
    rc, out, err = run_script(case, home)
    check('symlinked parent .config is refused without crossing it',
          (rc, out, err) == (1, '', f'error: refusing unsafe path component: {home / ".config"}\n')
          and snapshot(home) == before and snapshot(target) == before_target,
          repr((rc, out, err)))

    case, home = new_case(scratch)
    dest = home / '.config/fish'
    make_sentinel_tree(dest)
    target = case / 'local-target'
    target.mkdir()
    (home / '.local').symlink_to(target)
    before = snapshot(home)
    before_target = snapshot(target)
    rc, out, err = run_script(case, home, ['--backup-and-install'])
    check('symlinked backup parent is refused without installing',
          (rc, out, err) == (1, '', f'error: refusing unsafe path component: {home / ".local"}\n')
          and snapshot(home) == before and snapshot(target) == before_target,
          repr((rc, out, err)))


def nix_eval_json(profile, attr, apply_expr, scratch):
    env = os.environ.copy()
    home = scratch / 'nix-eval-home'
    home.mkdir(exist_ok=True)
    env['HOME'] = str(home)
    env['XDG_CACHE_HOME'] = str(scratch / 'nix-eval-cache')
    result = subprocess.run(
        [NIX, '--extra-experimental-features', 'nix-command flakes',
         'eval', '--raw', f'.#homeConfigurations.{profile}.config.{attr}',
         '--apply', apply_expr],
        cwd=ROOT, env=env, text=True, capture_output=True, timeout=180,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return json.loads(result.stdout)


def nix_eval_raw(profile, attr, scratch):
    env = os.environ.copy()
    home = scratch / 'nix-eval-home'
    home.mkdir(exist_ok=True)
    env['HOME'] = str(home)
    env['XDG_CACHE_HOME'] = str(scratch / 'nix-eval-cache')
    result = subprocess.run(
        [NIX, '--extra-experimental-features', 'nix-command flakes',
         'eval', '--raw', f'.#homeConfigurations.{profile}.config.{attr}'],
        cwd=ROOT, env=env, text=True, capture_output=True, timeout=180,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)
    return result.stdout


def run_guard(guard, home, scratch):
    env = os.environ.copy()
    env['HOME'] = str(home)
    env['PATH'] = '/usr/bin:/bin:/sbin:/usr/sbin:' + env.get('PATH', '')
    result = subprocess.run(['/bin/bash', '-c', guard], env=env, cwd=ROOT,
                            text=True, capture_output=True, timeout=30)
    return result.returncode, result.stdout, result.stderr


def test_home_manager_migration_guard(scratch, expected_bundle):
    try:
        files = nix_eval_json(
            'gentle-gagzu', 'home.file',
            'f: builtins.toJSON (builtins.attrNames f)', scratch)
        dag = nix_eval_json(
            'gentle-gagzu', 'home.activation',
            'a: builtins.toJSON { guard = a ? gentleGagzuFishLegacyLinks; '
            'before = a.gentleGagzuFishLegacyLinks.before or []; '
            'linkAfter = a.linkGeneration.after or []; }', scratch)
        guard = nix_eval_raw(
            'gentle-gagzu', 'home.activation.gentleGagzuFishLegacyLinks.data', scratch)
    except Exception as exc:
        check('gentle-gagzu Nix configuration exposes Home Manager migration guard',
              False, str(exc))
        return
    check('gentle-gagzu no longer maps any direct Fish home.file entries',
          not any(path.startswith('.config/fish') for path in files), repr(files))
    check('gentle-gagzu guard runs before writeBoundary and linkGeneration cleanup',
          dag['guard'] is True
          and 'writeBoundary' in dag['before']
          and 'writeBoundary' in dag['linkAfter'], repr(dag))

    case, home = new_case(scratch)
    rc, out, err = run_guard(guard, home, scratch)
    check('migration guard allows a home without legacy links',
          (rc, out, err) == (0, '', ''), repr((rc, out, err)))

    user_file = home / LEGACY_LINKS[2]
    user_file.parent.mkdir(parents=True)
    user_file.write_text('user owned fish config\n')
    user_link = home / LEGACY_LINKS[0]
    target = case / 'user-target.fish'
    target.write_text('user link target\n')
    user_link.symlink_to(target)
    before = snapshot(home)
    rc, out, err = run_guard(guard, home, scratch)
    check('migration guard allows user-owned files and non-manager symlinks',
          (rc, out, err) == (0, '', '') and snapshot(home) == before,
          repr((rc, out, err)))

    case, home = new_case(scratch)
    fish = home / '.config/fish'
    (fish / 'conf.d').mkdir(parents=True)
    for relative in LEGACY_LINKS:
        path = home / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to('/nix/store/'
                        '00000000000000000000000000000000-fixture-home-manager-files/'
                        + relative)
    sentinel = fish / 'config.fish'
    sentinel.write_text('# prior user config\n')
    before = snapshot(home)
    before_fish = snapshot(fish)
    rc, out, err = run_guard(guard, home, scratch)
    expected_err = (
        'error: refusing Home Manager activation: legacy gentle-gagzu Fish links '
        'would be removed by cleanOldGen:\n'
        + ''.join(f'  {relative}\n' for relative in LEGACY_LINKS)
        + 'Run scripts/setup-gentle-gagzu-fish.sh --backup-and-install before switching.\n'
    )
    check('migration guard fails closed with exact stderr for prior HM links',
          (rc, out, err) == (1, '', expected_err), repr((rc, out, err)))
    check('migration guard refusal leaves every legacy symlink untouched',
          snapshot(home) == before)

    rc, out, err = run_script(case, home)
    expected_skip = (f'skip: {fish} already exists; no changes made '
                     f'(use --backup-and-install to back it up and replace it)\n')
    check('default skip leaves a legacy Home Manager link tree untouched',
          (rc, out, err) == (0, expected_skip, '') and snapshot(home) == before,
          repr((rc, out, err)))
    rc, out, err = run_script(case, home, ['--backup-and-install'])
    backups = backup_dirs(home)
    backup_fish = backups[0] / 'fish' if len(backups) == 1 else None
    expected_out = (f'backup: {backup_fish}\ninstalled: {fish}\n'
                    if backup_fish else None)
    check('explicit backup+install migrates the legacy tree and preserves links',
          (rc, out, err) == (0, expected_out, '')
          and backup_fish is not None
          and snapshot(backup_fish) == before_fish
          and content_only(snapshot(fish)) == expected_bundle,
          repr((rc, out, err, snapshot(fish))))
    rc, out, err = run_guard(guard, home, scratch)
    check('migration guard passes after the explicit backup+install',
          (rc, out, err) == (0, '', ''), repr((rc, out, err)))


def test_non_personal_profiles_unchanged(scratch):
    expected_basic_files = [
        '/Users/gagzu/.cache/.keep', '/Users/gagzu/.local/state/.keep',
        'Applications/Home Manager Apps',
        'Library/Fonts/.home-manager-fonts-version',
    ]
    expected_basic_activation = [
        'checkFilesChanged', 'checkLinkTargets', 'installPackages',
        'linkGeneration', 'onFilesChange', 'setupLaunchAgents', 'writeBoundary',
    ]
    expected_full_files = [
        '.config/atuin/themes/gentleman-cute.toml',
        '.config/atuin/themes/gentleman.toml',
        '.config/fish/conf.d/gentle-shell.fish',
        '.config/fish/conf.d/zz-classic-nvm.fish',
        '.config/fish/conf.d/zzzz-path-dedup.fish',
        '.config/fish/functions/__bass.py',
        '.config/fish/functions/bass.fish',
        '.config/fish/functions/fish-theme.fish',
        '.config/fish/themes/gentleman-cute.fish',
        '.config/fish/themes/gentleman.fish',
        '.config/herdr/config-base.toml',
        '.config/herdr/profiles/gentleman-cute.toml',
        '.config/herdr/profiles/gentleman.toml',
        '.config/starship.toml',
        '.config/starship/gentleman-cute.toml',
        '.config/starship/gentleman.toml',
        '.local/bin/herdr-theme',
        '.manpath',
        '/Users/gagzu/.cache/.keep',
        '/Users/gagzu/.config/fish/conf.d/plugin-catppuccin.fish',
        '/Users/gagzu/.config/fish/conf.d/plugin-fisher.fish',
        '/Users/gagzu/.config/fish/config.fish',
        '/Users/gagzu/.config/gh/config.yml',
        '/Users/gagzu/.config/git/config',
        '/Users/gagzu/.local/share/fish/home-manager/generated_completions',
        '/Users/gagzu/.local/state/.keep',
        'Applications/Home Manager Apps',
        'Library/Fonts/.home-manager-fonts-version',
    ]
    expected_full_activation = [
        'checkFilesChanged', 'checkLinkTargets', 'checkOmniWM', 'copyGhostty',
        'copyNvim', 'copyOilMinimal', 'copyTelevision', 'copyZed', 'installHerdr',
        'installPackages', 'linkGeneration', 'migrateGhAccounts', 'onFilesChange',
        'setupLaunchAgents', 'setupOmniWM', 'writeBoundary',
    ]
    try:
        for profile, files, activation in (
            ('gentleman', expected_basic_files, expected_basic_activation),
            ('gentleman-full', expected_full_files, expected_full_activation),
            ('gentleman-macos-arm', expected_full_files, expected_full_activation),
            ('gentleman-macos-intel', expected_full_files, expected_full_activation),
        ):
            actual = nix_eval_json(
                profile, 'home.file',
                'f: builtins.toJSON (builtins.sort builtins.lessThan (builtins.attrNames f))',
                scratch)
            acts = nix_eval_json(
                profile, 'home.activation',
                'a: builtins.toJSON (builtins.sort builtins.lessThan (builtins.attrNames a))',
                scratch)
            check(f'{profile} home.file targets stay unchanged',
                  actual == files, repr(actual))
            check(f'{profile} activation entries stay unchanged',
                  acts == activation, repr(acts))
    except Exception as exc:
        check('non-personal profile Nix evaluation succeeds', False, str(exc))


def test_flake_exposes_bundle(scratch):
    env = os.environ.copy()
    home = scratch / 'nix-package-home'
    home.mkdir(exist_ok=True)
    env['HOME'] = str(home)
    env['XDG_CACHE_HOME'] = str(scratch / 'nix-package-cache')
    result = subprocess.run(
        [NIX, '--extra-experimental-features', 'nix-command flakes',
         'eval', '--raw', '.#packages.aarch64-darwin.gentle-gagzu-fish-bundle.name'],
        cwd=ROOT, env=env, text=True, capture_output=True, timeout=180,
    )
    check('flake exposes the pinned gentle-gagzu Fish bundle package',
          (result.returncode, result.stdout) == (0, 'gentle-gagzu-fish-bundle'),
          repr((result.returncode, result.stdout, result.stderr)))


def test_readme_documents_guided_setup():
    text = (ROOT / 'README.md').read_text()
    required = [
        'scripts/setup-gentle-gagzu-fish.sh',
        '--backup-and-install',
        'skip',
        '~/.local/state/gentleman-backups',
        'cleanOldGen',
        'standalone',
        'NVM',
        'Gentle Shell',
    ]
    check('README documents guided setup skip, backup, migration, and standalone scope',
          all(token in text for token in required),
          repr([token for token in required if token not in text]))


with tempfile.TemporaryDirectory(prefix='gagzu-guided-') as raw_scratch:
    scratch = Path(raw_scratch)
    bundle_path = build_bundle(scratch)
    expected_bundle = content_only(snapshot(bundle_path))
    test_help()
    test_default_skip(scratch)
    test_absent_install(scratch, expected_bundle)
    test_backup_and_install(scratch, expected_bundle)
    test_backup_failure(scratch)
    test_commit_failure_rollback(scratch)
    test_destination_appears_during_build(scratch)
    test_late_write_durable_backup(scratch)
    test_publish_and_restore_races(scratch)
    test_atomic_primitive_required(scratch)
    test_rejected_inputs(scratch)
    test_home_manager_migration_guard(scratch, expected_bundle)
    test_non_personal_profiles_unchanged(scratch)
    test_flake_exposes_bundle(scratch)
    test_readme_documents_guided_setup()

print(f'{len(failures)} failures')
raise SystemExit(bool(failures))

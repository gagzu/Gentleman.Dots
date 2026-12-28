#!/usr/bin/env python3
"""Exercise the opt-in guided Gentle Shell and classic NVM/LTS setup."""
import base64
import gzip
import hashlib
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / 'scripts/setup-gentle-gagzu-tools.sh'
BASH = shutil.which('bash') or '/bin/bash'
NVM_URL = 'https://raw.githubusercontent.com/nvm-sh/nvm/v0.42.0/install.sh'
NVM_SHA256 = '0c41bdc6d7fb9aa87d07a6e2dbac8584bc0ef76d59a2bfab625a83fe36917b80'
GS_URL = ('https://github.com/Gentleman-Programming/gentle-shell/releases/'
          'latest/download/gentle-shell-installer-macos.zip')
GS_SUMS = ('https://github.com/Gentleman-Programming/gentle-shell/releases/'
           'latest/download/gentle-shell-installers-SHA256SUMS.txt')
GS_DOCS = ('https://github.com/Gentleman-Programming/gentle-shell/'
           'blob/main/docs/install-wizard.md')

HELP = '''Usage: scripts/setup-gentle-gagzu-tools.sh [OPTIONS]

Opt-in guided setup for separately managed tools outside Nix and the personal
Fish bundle. With no options it makes no changes. Existing Gentle Shell and
classic NVM installations are preserved, including ones not on PATH.

Options:
  --gentle-shell  Verify an existing standalone Gentle Shell installation, or
                  show the official user-confirmed macOS installer handoff.
  --nvm-lts       Install fresh classic NVM v0.42.0 from its checksum-verified
                  pinned bootstrap and install the current Node.js LTS as the
                  default, only when no existing NVM is present.
  -h, --help      Show this help and exit.

Gentle Shell is the standalone self-contained tool under "$HOME/.gentle-shell"
(not gentle-ai). Its official macOS installer is an unsigned browser wizard
that installs nothing until you confirm, and has no documented headless flag:
  https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installer-macos.zip
Checksums:
  https://github.com/Gentleman-Programming/gentle-shell/releases/latest/download/gentle-shell-installers-SHA256SUMS.txt

NVM setup requires bash, curl, env, mktemp, chmod, mkdir, mv, rm, python3, and
shasum or sha256sum. It stages the verified official install.sh with PROFILE=/dev/null
in isolated Bash without profile edits, runs "nvm install --lts" at execution time,
verifies the default Node, and publishes atomically without replacing existing paths.

The script never installs through npm, never starts the Gentle Shell
installer automatically, and performs no Home Manager activation.

Exit status: 0 success or safe skip; 1 refusal or failure; 2 usage error.
'''

GS_HANDOFF = f'''Gentle Shell is not installed. No files were changed and no installer was started.
Complete the official macOS installer in your browser:
  1. Download: {GS_URL}
  2. Open the zip and double-click "Install Gentle Shell.command" in the Gentle Shell Installer folder.
  3. If macOS blocks the unsigned installer, choose Done, then System Settings -> Privacy & Security -> Open Anyway.
  4. In the browser wizard, review the plan and confirm the installation yourself; it installs nothing until you confirm.
  5. Keep the small window open until the wizard reports completion.
  6. Optional checksum: {GS_SUMS}
  7. Rerun this script with --gentle-shell to verify presence and availability.
Docs: {GS_DOCS}
'''

# Official nvm v0.42.0 install.sh (public upstream bootstrap, gzip+base64 for
# deterministic offline hash verification tests). Decompressed SHA-256 is pinned.
# Source: https://raw.githubusercontent.com/nvm-sh/nvm/v0.42.0/install.sh
# License from the same pinned nvm v0.42.0 source (LICENSE.md):
#
# The MIT License (MIT)
#
# Copyright (c) 2010 Tim Caswell
#
# Copyright (c) 2014 Jordan Harband
#
# Permission is hereby granted, free of charge, to any person obtaining a copy of
# this software and associated documentation files (the "Software"), to deal in
# the Software without restriction, including without limitation the rights to
# use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
# the Software, and to permit persons to whom the Software is furnished to do so,
# subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
# FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
# COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER
# IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN
# CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
INSTALL_SH_GZIP_B64 = (
    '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'
    'VQAA'
)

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
            out[rel] = ('file', mode, hashlib.sha256(current.read_bytes()).hexdigest())
        else:
            out[rel] = ('other', mode, None)

    visit(root, '.')
    return out


def new_case(scratch):
    case = Path(tempfile.mkdtemp(dir=scratch))
    home = case / 'home'
    home.mkdir()
    (case / 'tmp').mkdir()
    return case, home


def base_env(case, home, path=None):
    env = {
        'HOME': str(home),
        'TMPDIR': str(case / 'tmp'),
        'PATH': path if path is not None else '/usr/bin:/bin',
        'LC_ALL': 'C',
    }
    return env


def run_script(case, home, args=(), path=None, env_extra=None):
    env = base_env(case, home, path)
    if env_extra:
        env.update(env_extra)
    if not SCRIPT.exists():
        return 127, '', 'script missing', env
    try:
        result = subprocess.run(
            [str(SCRIPT), *args], cwd=ROOT, env=env, text=True,
            capture_output=True, timeout=60,
        )
    except PermissionError:
        return 126, '', 'script is not executable', env
    except OSError as exc:
        return 127, '', str(exc), env
    return result.returncode, result.stdout, result.stderr, env


def write_install_fixture(case):
    data = gzip.decompress(base64.b64decode(INSTALL_SH_GZIP_B64))
    digest = hashlib.sha256(data).hexdigest()
    if digest != NVM_SHA256:
        raise SystemExit(f'official install fixture hash mismatch: {digest}')
    fixture = case / 'fixtures'
    fixture.mkdir()
    path = fixture / 'install.sh'
    path.write_bytes(data)
    return fixture, path


def write_fake_nvm(case, fixture, *, auto_default=True, fail_install=False,
                   fail_alias=False, fail_use_default=False):
    fake_node = fixture / 'fake-node'
    fake_node.write_text("#!/bin/sh\nprintf 'v24.0.0\\n'\n")
    fake_node.chmod(0o755)
    nvm_log = case / 'nvm.log'
    env_log = case / 'nvm-env.log'
    nvm_script = fixture / 'nvm.sh'
    nvm_script.write_text(f'''# controlled classic nvm stub for tests
__fake_node={shlex.quote(str(fake_node))}
printf 'SOURCE PROFILE=%s METHOD=%s NVM_INSTALL_VERSION=%s NVM_DIR=%s SECRET=%s BASH_ENV=%s\\n' \\
  "${{PROFILE-<unset>}}" "${{METHOD-<unset>}}" "${{NVM_INSTALL_VERSION-<unset>}}" \\
  "${{NVM_DIR-<unset>}}" "${{SECRET_SENTINEL-<unset>}}" "${{BASH_ENV-<unset>}}" \\
  >> {shlex.quote(str(env_log))}
nvm() {{
  printf '%s\\n' "$*" >> {shlex.quote(str(nvm_log))}
  printf 'CALL PROFILE=%s METHOD=%s NVM_INSTALL_VERSION=%s NVM_DIR=%s SECRET=%s BASH_ENV=%s\\n' \\
    "${{PROFILE-<unset>}}" "${{METHOD-<unset>}}" "${{NVM_INSTALL_VERSION-<unset>}}" \\
    "${{NVM_DIR-<unset>}}" "${{SECRET_SENTINEL-<unset>}}" "${{BASH_ENV-<unset>}}" \\
    >> {shlex.quote(str(env_log))}
  case "$1" in
    install)
      [ "$2" = "--lts" ] || return 64
      [ {1 if fail_install else 0} -eq 1 ] && return 1
      mkdir -p "$NVM_DIR/versions/node/v24.0.0/bin"
      cp "$__fake_node" "$NVM_DIR/versions/node/v24.0.0/bin/node"
      chmod +x "$NVM_DIR/versions/node/v24.0.0/bin/node"
      if [ {1 if auto_default else 0} -eq 1 ]; then
        mkdir -p "$NVM_DIR/alias"
        printf 'lts/krypton\\n' > "$NVM_DIR/alias/default"
      fi
      return 0
      ;;
    alias)
      if [ "$2" = "default" ]; then
        if [ "$#" -ge 3 ]; then
          [ {1 if fail_alias else 0} -eq 1 ] && return 1
          mkdir -p "$NVM_DIR/alias"
          printf '%s\\n' "$3" > "$NVM_DIR/alias/default"
          return 0
        fi
        [ -f "$NVM_DIR/alias/default" ] || return 2
        cat "$NVM_DIR/alias/default"
        return 0
      fi
      return 0
      ;;
    use)
      for __fake_arg in "$@"; do __fake_last="$__fake_arg"; done
      if [ {1 if fail_use_default else 0} -eq 1 ] && [ "$__fake_last" = "default" ]; then
        return 1
      fi
      PATH="$NVM_DIR/versions/node/v24.0.0/bin:$PATH"
      export PATH
      return 0
      ;;
  esac
  return 0
}}
''')
    return nvm_log, env_log, nvm_script


def install_network_stubs(case, fixture, install_fixture, nvm_script,
                          fail_download=False, fail_url_substr='',
                          corrupt_bootstrap=False, concurrent_target=None):
    stubs = case / 'stubs'
    stubs.mkdir()
    log = case / 'curl.log'
    envlog = case / 'curl-env.log'
    concurrent = ''
    if concurrent_target is not None:
        concurrent = f'mkdir -p {shlex.quote(str(concurrent_target))}; printf "competitor\\n" > {shlex.quote(str(concurrent_target / "sentinel"))};'
    body = f'''#!/bin/sh
out=""
url=""
while [ "$#" -gt 0 ]; do
  case "$1" in
    -o) shift; out="$1" ;;
    -*) ;;
    *) case "$1" in http*) url="$1" ;; esac ;;
  esac
  shift
done
printf 'curl %s\\n' "$url" >> {shlex.quote(str(log))}
printf 'SECRET=%s BASH_ENV=%s PROFILE=%s\\n' "${{SECRET_SENTINEL-<unset>}}" "${{BASH_ENV-<unset>}}" "${{PROFILE-<unset>}}" >> {shlex.quote(str(envlog))}
if [ {1 if fail_download else 0} -eq 1 ]; then exit 22; fi
case "$url" in
  *{fail_url_substr}*) [ -n {shlex.quote(fail_url_substr)} ] && exit 22 ;;
esac
case "$url" in
  {NVM_URL})
    if [ {1 if corrupt_bootstrap else 0} -eq 1 ]; then
      printf 'unexpected bootstrap content\\n' > "$out"
    else
      cp {shlex.quote(str(install_fixture))} "$out"
    fi
    ;;
  */nvm.sh) {concurrent} cp {shlex.quote(str(nvm_script))} "$out" ;;
  */nvm-exec) printf '#!/bin/sh\\nexit 0\\n' > "$out" ;;
  */bash_completion) printf '# controlled stub\\n' > "$out" ;;
  *) exit 22 ;;
esac
exit 0
'''
    path = stubs / 'curl'
    path.write_text(body)
    path.chmod(0o755)
    return stubs, log, envlog


def install_logging_stub(case, name):
    stubs = case / 'stubs'
    stubs.mkdir(exist_ok=True)
    log = case / f'{name}.log'
    path = stubs / name
    path.write_text(f'''#!/bin/sh
printf '%s\\n' "{name} $*" >> {shlex.quote(str(log))}
exit 99
''')
    path.chmod(0o755)
    return stubs, log


def test_help_defaults_and_usage_errors():
    check('script exists and is executable',
          SCRIPT.is_file() and os.access(SCRIPT, os.X_OK))
    if not (SCRIPT.is_file() and os.access(SCRIPT, os.X_OK)):
        return
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-help-') as raw:
        case, home = new_case(Path(raw))
        before = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--help'])
        check('help prints exact usage and documents opt-in, handoff, NVM pins and scope',
              (rc, out, err) == (0, HELP, ''), repr((rc, out, err)))
        check('help leaves synthetic home untouched', snapshot(home) == before)
        rc, out, err, _ = run_script(case, home)
        check('no options defaults to exact safe skip',
              (rc, out, err) == (0, 'skip: no options selected; no changes made '
                                 '(pass --gentle-shell or --nvm-lts to opt in)\n', ''),
              repr((rc, out, err)))
        check('no options leaves synthetic home untouched', snapshot(home) == before)
        rc, out, err, _ = run_script(case, home, ['--bogus'])
        check('unknown option reports exact usage error',
              (rc, out, err) == (2, '', 'error: unknown option: --bogus\n'),
              repr((rc, out, err)))
        rc, out, err, _ = run_script(case, home, ['unexpected'])
        check('unexpected argument reports exact usage error',
              (rc, out, err) == (2, '', 'error: unexpected argument: unexpected\n'),
              repr((rc, out, err)))
        env = base_env(case, home)
        env.pop('HOME')
        result = subprocess.run([str(SCRIPT), '--nvm-lts'], cwd=ROOT, env=env,
                                text=True, capture_output=True, timeout=30)
        check('missing HOME fails closed with explicit error',
              (result.returncode, result.stdout, result.stderr)
              == (1, '', 'error: HOME is not set\n'),
              repr((result.returncode, result.stdout, result.stderr)))
        check('usage errors leave synthetic home untouched', snapshot(home) == before)


def test_gentle_shell_handoff_does_not_execute_or_network():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-gs-handoff-') as raw:
        case, home = new_case(Path(raw))
        stubs, curl_log = install_logging_stub(case, 'curl')
        for name in ('npm', 'pnpm', 'open', 'git'):
            install_logging_stub(case, name)
        path = str(stubs) + ':/usr/bin:/bin'
        before = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--gentle-shell'], path=path)
        check('absent Gentle Shell shows exact primary link and manual wizard handoff',
              (rc, out, err) == (1, GS_HANDOFF,
                                 'error: Gentle Shell is not installed; complete the '
                                 'official browser installer and rerun with --gentle-shell\n'),
              repr((rc, out, err)))
        check('Gentle Shell handoff changes nothing and invokes no network or package tool',
              snapshot(home) == before
              and all(not (case / f'{name}.log').exists()
                      for name in ('curl', 'npm', 'pnpm', 'open', 'git')))
        rc, out, err, _ = run_script(case, home, ['--gentle-shell', '--nvm-lts'], path=path)
        check('incomplete Gentle Shell handoff does not continue to NVM setup',
              (rc, out, err) == (1, GS_HANDOFF,
                                 'error: Gentle Shell is not installed; complete the '
                                 'official browser installer and rerun with --gentle-shell\n')
              and not (home / '.nvm').exists() and not curl_log.exists(),
              repr((rc, out, err)))


def test_gentle_shell_existing_is_preserved():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-gs-existing-') as raw:
        case, home = new_case(Path(raw))
        launcher = home / '.gentle-shell/bin/gentle-shell'
        launcher.parent.mkdir(parents=True)
        launcher.write_text('#!/bin/sh\nprintf sentinel > "' + str(case / 'ran') + '"\nexit 99\n')
        launcher.chmod(0o755)
        (home / '.gentle-shell/agent').mkdir()
        (home / '.gentle-shell/agent/settings.json').write_text('{"sentinel": true}\n')
        before = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--gentle-shell'])
        expected = (f'ok: Gentle Shell present at {launcher}\n'
                    f'ok: Gentle Shell available in Fish through the bundle hook '
                    f'({home}/.gentle-shell/bin)\n')
        check('existing Gentle Shell off PATH is preserved and verified for the Fish hook',
              (rc, out, err) == (0, expected, ''), repr((rc, out, err)))
        check('Gentle Shell verification does not execute or modify the installation',
              snapshot(home) == before and not (case / 'ran').exists())

        bad = home / '.gentle-shell/bin/gentle-shell'
        bad.chmod(0o644)
        before_bad = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--gentle-shell'])
        check('present but non-executable Gentle Shell fails closed',
              (rc, out, err) == (1, '',
                                 f'error: Gentle Shell is present but not executable: {bad}\n')
              and snapshot(home) == before_bad,
              repr((rc, out, err)))

        case3, home3 = new_case(Path(raw))
        dir_launcher = home3 / '.gentle-shell/bin/gentle-shell'
        dir_launcher.mkdir(parents=True)
        dir_launcher.chmod(0o755)
        logs3 = []
        for name in ('curl', 'npm', 'pnpm', 'open', 'git'):
            stubs3, log3 = install_logging_stub(case3, name)
            logs3.append(log3)
        before3 = snapshot(home3)
        rc, out, err, _ = run_script(case3, home3, ['--gentle-shell'],
                                     path=str(stubs3) + ':/usr/bin:/bin')
        check('searchable directory at off-PATH Gentle Shell launcher fails closed',
              (rc, out, err) == (1, '',
                                 f'error: Gentle Shell is present but not executable: {dir_launcher}\n')
              and snapshot(home3) == before3
              and all(not log.exists() for log in logs3),
              repr((rc, out, err)))

        case4, home4 = new_case(Path(raw))
        target4 = case4 / 'launcher-target'
        target4.mkdir()
        dir_link = home4 / '.gentle-shell/bin/gentle-shell'
        dir_link.parent.mkdir(parents=True)
        os.symlink(target4, dir_link)
        logs4 = []
        for name in ('curl', 'npm', 'pnpm', 'open', 'git'):
            stubs4, log4 = install_logging_stub(case4, name)
            logs4.append(log4)
        before4 = snapshot(home4)
        rc, out, err, _ = run_script(case4, home4, ['--gentle-shell'],
                                     path=str(stubs4) + ':/usr/bin:/bin')
        check('symlink to directory at off-PATH Gentle Shell launcher fails closed',
              (rc, out, err) == (1, '',
                                 f'error: Gentle Shell is present but not executable: {dir_link}\n')
              and snapshot(home4) == before4
              and all(not log.exists() for log in logs4),
              repr((rc, out, err)))

        case5, home5 = new_case(Path(raw))
        target5 = case5 / 'real-launcher'
        target5.write_text('#!/bin/sh\nprintf ran > "' + str(case5 / 'ran') + '"\nexit 99\n')
        target5.chmod(0o755)
        file_link = home5 / '.gentle-shell/bin/gentle-shell'
        file_link.parent.mkdir(parents=True)
        os.symlink(target5, file_link)
        logs5 = []
        for name in ('curl', 'npm', 'pnpm', 'open', 'git'):
            stubs5, log5 = install_logging_stub(case5, name)
            logs5.append(log5)
        before5 = snapshot(home5)
        rc, out, err, _ = run_script(case5, home5, ['--gentle-shell'],
                                     path=str(stubs5) + ':/usr/bin:/bin')
        expected5 = (f'ok: Gentle Shell present at {file_link}\n'
                     f'ok: Gentle Shell available in Fish through the bundle hook '
                     f'({home5}/.gentle-shell/bin)\n')
        check('symlink to executable Gentle Shell launcher is accepted without execution',
              (rc, out, err) == (0, expected5, '')
              and snapshot(home5) == before5 and not (case5 / 'ran').exists()
              and all(not log.exists() for log in logs5),
              repr((rc, out, err)))

        case2, home2 = new_case(Path(raw))
        pathbin = case2 / 'pathbin'
        pathbin.mkdir()
        stub = pathbin / 'gentle-shell'
        stub.write_text('#!/bin/sh\nprintf ran > "' + str(case2 / 'ran') + '"\nexit 99\n')
        stub.chmod(0o755)
        before2 = snapshot(home2)
        rc, out, err, _ = run_script(case2, home2, ['--gentle-shell'],
                                     path=str(pathbin) + ':/usr/bin:/bin')
        expected2 = f'ok: Gentle Shell present at {stub}\nok: Gentle Shell available on PATH\n'
        check('existing Gentle Shell on PATH is preserved and verified',
              (rc, out, err) == (0, expected2, '')
              and snapshot(home2) == before2 and not (case2 / 'ran').exists(),
              repr((rc, out, err)))


def test_nvm_existing_installations_skip_unchanged():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-nvm-skip-') as raw:
        case, home = new_case(Path(raw))
        nvm_dir = home / '.nvm'
        (nvm_dir / 'alias').mkdir(parents=True)
        (nvm_dir / 'nvm.sh').write_text('# sentinel nvm\n')
        (nvm_dir / 'alias/default').write_text('v20.11.0\n')
        (nvm_dir / 'settings').write_text('sentinel-preference\n')
        stubs, curl_log = install_logging_stub(case, 'curl')
        path = str(stubs) + ':/usr/bin:/bin'
        before = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--nvm-lts'], path=path)
        check('existing default NVM installation skips with exact output and no network',
              (rc, out, err) == (0, f'skip: existing NVM installation at {nvm_dir}; '
                                 f'no changes made\n', '')
              and snapshot(home) == before and not curl_log.exists(),
              repr((rc, out, err)))

        case2, home2 = new_case(Path(raw))
        custom = home2 / '.custom-nvm'
        (custom / 'alias').mkdir(parents=True)
        (custom / 'alias/default').write_text('v18.19.0\n')
        stubs2, curl_log2 = install_logging_stub(case2, 'curl')
        before2 = snapshot(home2)
        rc, out, err, _ = run_script(
            case2, home2, ['--nvm-lts'], path=str(stubs2) + ':/usr/bin:/bin',
            env_extra={'NVM_DIR': str(custom)})
        check('custom NVM_DIR skips without creating a second NVM or touching it',
              (rc, out, err) == (0, f'skip: NVM_DIR is set to {custom}; no changes made\n', '')
              and snapshot(home2) == before2 and not curl_log2.exists()
              and not (home2 / '.nvm').exists(),
              repr((rc, out, err)))

        case3, home3 = new_case(Path(raw))
        xdg = home3 / '.config'
        (xdg / 'nvm').mkdir(parents=True)
        (xdg / 'nvm/nvm.sh').write_text('# xdg sentinel\n')
        stubs3, curl_log3 = install_logging_stub(case3, 'curl')
        before3 = snapshot(home3)
        rc, out, err, _ = run_script(
            case3, home3, ['--nvm-lts'], path=str(stubs3) + ':/usr/bin:/bin',
            env_extra={'XDG_CONFIG_HOME': str(xdg)})
        check('XDG NVM installation is preserved instead of adding a second NVM',
              (rc, out, err) == (0, f'skip: existing NVM installation at {xdg}/nvm; '
                                 f'no changes made\n', '')
              and snapshot(home3) == before3 and not curl_log3.exists(),
              repr((rc, out, err)))

        for label, xdg_name in [('XDG unset', None), ('XDG pointing elsewhere', 'other-xdg')]:
            case4, home4 = new_case(Path(raw))
            nvm4 = home4 / '.config/nvm'
            (nvm4 / 'alias').mkdir(parents=True)
            (nvm4 / 'nvm.sh').write_text('# home .config sentinel\n')
            stubs4, curl_log4 = install_logging_stub(case4, 'curl')
            before4 = snapshot(home4)
            extra = {'XDG_CONFIG_HOME': str(home4 / xdg_name)} if xdg_name else {}
            rc, out, err, _ = run_script(case4, home4, ['--nvm-lts'],
                                         path=str(stubs4) + ':/usr/bin:/bin', env_extra=extra)
            check(f'home .config NVM with {label} is preserved without a second NVM',
                  (rc, out, err) == (0, f'skip: existing NVM installation at {nvm4}; no changes made\n', '')
                  and snapshot(home4) == before4 and not curl_log4.exists(), repr((rc, out, err)))


def minimal_path_without(case, omitted):
    bindir = case / 'minbin'
    bindir.mkdir()
    for name in ('bash', 'env', 'mktemp', 'chmod', 'mkdir', 'mv', 'rm', 'shasum', 'python3'):
        if name == omitted:
            continue
        found = sys.executable if name == 'python3' else (shutil.which(name, path='/usr/bin:/bin') or shutil.which(name))
        if not found:
            continue
        os.symlink(found, bindir / name)
    return str(bindir)


def test_nvm_prerequisites_and_network_fail_closed():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-nvm-reject-') as raw:
        case, home = new_case(Path(raw))
        before = snapshot(home)
        rc, out, err, _ = run_script(
            case, home, ['--nvm-lts'], path=minimal_path_without(case, 'curl'))
        check('missing curl prerequisite fails before changes with exact error',
              (rc, out, err) == (1, '', 'error: missing required utility: curl\n')
              and snapshot(home) == before and not (home / '.nvm').exists(),
              repr((rc, out, err)))

        case2, home2 = new_case(Path(raw))
        fixture, install_fixture = write_install_fixture(case2)
        _, _, nvm_script = write_fake_nvm(case2, fixture)
        stubs, curl_log, _ = install_network_stubs(
            case2, fixture, install_fixture, nvm_script, fail_download=True)
        before2 = snapshot(home2)
        rc, out, err, _ = run_script(case2, home2, ['--nvm-lts'],
                                     path=str(stubs) + ':/usr/bin:/bin')
        check('download failure fails closed before bootstrap execution or writes',
              (rc, out, err) == (1, '', 'error: failed to download NVM bootstrap\n')
              and snapshot(home2) == before2 and not (home2 / '.nvm').exists()
              and (case2 / 'tmp').exists() and list((case2 / 'tmp').iterdir()) == [],
              repr((rc, out, err)))

        case3, home3 = new_case(Path(raw))
        fixture3, install_fixture3 = write_install_fixture(case3)
        _, _, nvm_script3 = write_fake_nvm(case3, fixture3)
        stubs3, curl_log3, curl_env3 = install_network_stubs(
            case3, fixture3, install_fixture3, nvm_script3, corrupt_bootstrap=True)
        before3 = snapshot(home3)
        rc, out, err, _ = run_script(case3, home3, ['--nvm-lts'],
                                     path=str(stubs3) + ':/usr/bin:/bin')
        expected_err = (f'error: NVM bootstrap checksum mismatch '
                        f'(expected sha256 {NVM_SHA256})\n')
        check('checksum mismatch refuses unverified bootstrap with no home changes',
              (rc, out, err) == (1, '', expected_err)
              and snapshot(home3) == before3 and not (home3 / '.nvm').exists()
              and list((case3 / 'tmp').iterdir()) == [],
              repr((rc, out, err)))
        check('bootstrap download requests the exact pinned nvm URL and clears ambient env',
              curl_log3.read_text().splitlines()[0] == f'curl {NVM_URL}'
              and all('SECRET=<unset>' in line and 'BASH_ENV=<unset>' in line
                      for line in curl_env3.read_text().splitlines()),
              repr((curl_log3.read_text(), curl_env3.read_text())))

        case4, home4 = new_case(Path(raw))
        fixture4, install4 = write_install_fixture(case4)
        _, _, nvm_script4 = write_fake_nvm(case4, fixture4)
        competitor = home4 / '.nvm'
        stubs4, _, _ = install_network_stubs(case4, fixture4, install4, nvm_script4, concurrent_target=competitor)
        rc, out, err, _ = run_script(case4, home4, ['--nvm-lts'], path=str(stubs4) + ':/usr/bin:/bin')
        check('concurrent NVM target appearing during bootstrap is left untouched',
              (rc, out, err) == (1, '', f'error: NVM installation appeared during setup: {competitor}\n')
              and sorted(p.name for p in competitor.iterdir()) == ['sentinel']
              and (competitor / 'sentinel').read_text() == 'competitor\n' and sorted(p.name for p in home4.iterdir()) == ['.nvm']
              and f'NVM_DIR={competitor}' not in (case4 / 'nvm-env.log').read_text() and list((case4 / 'tmp').iterdir()) == [],
              repr((rc, out, err, sorted(p.name for p in home4.iterdir()))))

        case5, home5 = new_case(Path(raw))
        stubs5, py_log = install_logging_stub(case5, 'python3')
        _, curl_log5 = install_logging_stub(case5, 'curl')
        before5 = snapshot(home5)
        rc, out, err, _ = run_script(case5, home5, ['--nvm-lts'], path=str(stubs5) + ':/usr/bin:/bin')
        check('unavailable atomic no-replace primitive fails closed before setup',
              (rc, out, err) == (1, '', 'error: atomic no-replace rename is unavailable\n')
              and snapshot(home5) == before5 and py_log.exists() and not curl_log5.exists(), repr((rc, out, err)))


def test_nvm_fresh_lts_default_and_idempotency():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-nvm-fresh-') as raw:
        case, home = new_case(Path(raw))
        profiles = {
            '.bashrc': 'export SENTINEL=1\n',
            '.bash_profile': 'export SENTINEL=2\n',
            '.profile': 'export SENTINEL=3\n',
            '.zshrc': 'export SENTINEL=4\n',
            '.config/fish/config.fish': '# sentinel fish\n',
        }
        for rel, content in profiles.items():
            path = home / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
            path.chmod(0o640)
        fixture, install_fixture = write_install_fixture(case)
        nvm_log, env_log, nvm_script = write_fake_nvm(case, fixture, auto_default=False)
        stubs, curl_log, curl_env = install_network_stubs(
            case, fixture, install_fixture, nvm_script)
        stubs_git, git_log = install_logging_stub(case, 'git')
        before_profiles = {rel: snapshot(home / rel) for rel in profiles}
        rc, out, err, _ = run_script(
            case, home, ['--nvm-lts'], path=str(stubs) + ':/usr/bin:/bin',
            env_extra={'SECRET_SENTINEL': 'private-sentinel'})
        expected = (f'installed: NVM v0.42.0 at {home}/.nvm\n'
                    f'installed: Node v24.0.0 (default)\n')
        check('fresh opt-in installs pinned classic NVM and executes nvm install --lts',
              (rc, out, err) == (0, expected, '')
              and (home / '.nvm/nvm.sh').is_file()
              and (home / '.nvm/versions/node/v24.0.0/bin/node').is_file(),
              repr((rc, out, err)))
        nvm_calls = nvm_log.read_text().splitlines()
        check('first installed LTS Node is set as the default without prior alias',
              (home / '.nvm/alias/default').read_text() == 'v24.0.0\n'
              and nvm_calls[0] == 'install --lts'
              and 'alias default v24.0.0' in nvm_calls
              and nvm_calls[-1] == 'use --silent default',
              repr(nvm_calls))
        env_lines = env_log.read_text().splitlines()
        check('bootstrap runs isolated Bash with PROFILE=/dev/null and no ambient secret',
              any('PROFILE=/dev/null' in line and 'METHOD=script' in line
                  and 'NVM_INSTALL_VERSION=v0.42.0' in line
                  and f'NVM_DIR={home}/.gentle-gagzu-tools.' in line for line in env_lines)
              and all('SECRET=<unset>' in line and 'BASH_ENV=<unset>' in line
                      for line in env_lines),
              repr(env_lines))
        check('NVM bootstrap downloads only the pinned official inputs and never calls git',
              curl_log.read_text().splitlines()[0] == f'curl {NVM_URL}'
              and all(line.startswith(f'curl https://raw.githubusercontent.com/nvm-sh/nvm/v0.42.0/')
                      for line in curl_log.read_text().splitlines())
              and not git_log.exists(),
              repr((curl_log.read_text(), git_log.exists())))
        check('shell profiles stay byte-for-byte unchanged and no unrelated state appears',
              all(snapshot(home / rel) == before_profiles[rel] for rel in profiles)
              and not (home / '.gentle-shell').exists()
              and not (home / 'nvm.log').exists()
              and sorted(p.name for p in home.iterdir())
              == ['.bash_profile', '.bashrc', '.config', '.nvm', '.profile', '.zshrc']
              and list((case / 'tmp').iterdir()) == [],
              repr(sorted(p.name for p in home.iterdir())))
        curl_env_lines = curl_env.read_text().splitlines()
        check('all curl calls strip ambient secret sentinel',
              all('SECRET=<unset>' in line and 'BASH_ENV=<unset>' in line
                  and ('PROFILE=<unset>' in line or 'PROFILE=/dev/null' in line)
                  for line in curl_env_lines)
              and curl_env_lines[0].endswith('SECRET=<unset> BASH_ENV=<unset> PROFILE=<unset>'),
              repr(curl_env_lines))

        before_rerun = snapshot(home)
        curl_count = len(curl_log.read_text().splitlines())
        rc, out, err, _ = run_script(
            case, home, ['--nvm-lts'], path=str(stubs) + ':/usr/bin:/bin')
        check('rerun after fresh install skips idempotently without network or mutations',
              (rc, out, err) == (0, f'skip: existing NVM installation at {home}/.nvm; '
                                 f'no changes made\n', '')
              and snapshot(home) == before_rerun
              and len(curl_log.read_text().splitlines()) == curl_count,
              repr((rc, out, err)))


def test_nvm_preserves_installer_provided_default_alias():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-nvm-default-') as raw:
        case, home = new_case(Path(raw))
        fixture, install_fixture = write_install_fixture(case)
        nvm_log, env_log, nvm_script = write_fake_nvm(case, fixture, auto_default=True)
        stubs, _, _ = install_network_stubs(case, fixture, install_fixture, nvm_script)
        rc, out, err, _ = run_script(case, home, ['--nvm-lts'],
                                     path=str(stubs) + ':/usr/bin:/bin')
        nvm_calls = nvm_log.read_text().splitlines()
        check('installer-created default alias is preserved without overwrite',
              (rc, out, err) == (0, f'installed: NVM v0.42.0 at {home}/.nvm\n'
                                 f'installed: Node v24.0.0 (default)\n', '')
              and (home / '.nvm/alias/default').read_text() == 'lts/krypton\n'
              and not any(line.startswith('alias default ') for line in nvm_calls)
              and nvm_calls == ['install --lts', 'use --silent default'],
              repr((nvm_calls, rc, out, err)))


def test_nvm_failures_report_explicit_state_without_success():
    def retry_success(case_x, home_x, fixture_x, stubs_x):
        write_fake_nvm(case_x, fixture_x, auto_default=False)
        rc, out, err, _ = run_script(case_x, home_x, ['--nvm-lts'], path=str(stubs_x) + ':/usr/bin:/bin')
        return ((rc, out, err) == (0, f'installed: NVM v0.42.0 at {home_x}/.nvm\ninstalled: Node v24.0.0 (default)\n', '')
                and (home_x / '.nvm/alias/default').read_text() == 'v24.0.0\n'
                and not any(p.name.startswith('.gentle-gagzu-tools.') for p in home_x.iterdir()))

    with tempfile.TemporaryDirectory(prefix='gagzu-tools-nvm-fail-') as raw:
        # Bootstrap extraction fails after verified bootstrap starts.
        case, home = new_case(Path(raw))
        fixture, install_fixture = write_install_fixture(case)
        nvm_log, env_log, nvm_script = write_fake_nvm(case, fixture)
        stubs, _, _ = install_network_stubs(
            case, fixture, install_fixture, nvm_script, fail_url_substr='/nvm.sh')
        before = snapshot(home)
        rc, out, err, _ = run_script(case, home, ['--nvm-lts'],
                                     path=str(stubs) + ':/usr/bin:/bin')
        check('bootstrap download failure reports explicit failure and leaves HOME unchanged',
              (rc, out, err) == (1, '', 'error: NVM bootstrap failed\n')
              and snapshot(home) == before and list((case / 'tmp').iterdir()) == [],
              repr((rc, out, err)))

        # nvm install --lts fails; corrected retry must succeed.
        case2, home2 = new_case(Path(raw))
        fixture2, install2 = write_install_fixture(case2)
        _, _, nvm_script2 = write_fake_nvm(case2, fixture2, fail_install=True)
        stubs2, _, _ = install_network_stubs(case2, fixture2, install2, nvm_script2)
        before2 = snapshot(home2)
        rc, out, err, _ = run_script(case2, home2, ['--nvm-lts'],
                                     path=str(stubs2) + ':/usr/bin:/bin')
        check('nvm install --lts failure reports explicit failure and leaves HOME unchanged',
              (rc, out, err) == (1, '', 'error: nvm install --lts failed\n')
              and snapshot(home2) == before2 and list((case2 / 'tmp').iterdir()) == []
              and retry_success(case2, home2, fixture2, stubs2),
              repr((rc, out, err)))

        # Default alias creation fails.
        case3, home3 = new_case(Path(raw))
        fixture3, install3 = write_install_fixture(case3)
        _, _, nvm_script3 = write_fake_nvm(
            case3, fixture3, auto_default=False, fail_alias=True)
        stubs3, _, _ = install_network_stubs(case3, fixture3, install3, nvm_script3)
        before3 = snapshot(home3)
        rc, out, err, _ = run_script(case3, home3, ['--nvm-lts'],
                                     path=str(stubs3) + ':/usr/bin:/bin')
        check('default alias failure reports explicit failure and leaves HOME unchanged',
              (rc, out, err) == (1, '', 'error: failed to set NVM default alias\n')
              and snapshot(home3) == before3 and list((case3 / 'tmp').iterdir()) == [],
              repr((rc, out, err)))

        # Final verification fails; corrected retry must succeed.
        case4, home4 = new_case(Path(raw))
        fixture4, install4 = write_install_fixture(case4)
        _, _, nvm_script4 = write_fake_nvm(
            case4, fixture4, auto_default=False, fail_use_default=True)
        stubs4, _, _ = install_network_stubs(case4, fixture4, install4, nvm_script4)
        before4 = snapshot(home4)
        rc, out, err, _ = run_script(case4, home4, ['--nvm-lts'],
                                     path=str(stubs4) + ':/usr/bin:/bin')
        check('postinstall verification failure reports explicit failure and leaves HOME unchanged',
              (rc, out, err) == (1, '', 'error: NVM postinstall verification failed\n')
              and snapshot(home4) == before4 and list((case4 / 'tmp').iterdir()) == []
              and retry_success(case4, home4, fixture4, stubs4),
              repr((rc, out, err)))


def test_combined_existing_shell_and_fresh_nvm():
    with tempfile.TemporaryDirectory(prefix='gagzu-tools-combined-') as raw:
        case, home = new_case(Path(raw))
        launcher = home / '.gentle-shell/bin/gentle-shell'
        launcher.parent.mkdir(parents=True)
        launcher.write_text('#!/bin/sh\nexit 0\n')
        launcher.chmod(0o755)
        fixture, install_fixture = write_install_fixture(case)
        _, _, nvm_script = write_fake_nvm(case, fixture)
        stubs, _, _ = install_network_stubs(case, fixture, install_fixture, nvm_script)
        before_launcher = snapshot(launcher)
        rc, out, err, _ = run_script(case, home, ['--gentle-shell', '--nvm-lts'],
                                     path=str(stubs) + ':/usr/bin:/bin')
        expected = (f'ok: Gentle Shell present at {launcher}\n'
                    f'ok: Gentle Shell available in Fish through the bundle hook '
                    f'({home}/.gentle-shell/bin)\n'
                    f'installed: NVM v0.42.0 at {home}/.nvm\n'
                    f'installed: Node v24.0.0 (default)\n')
        check('combined opt-in verifies existing Shell and installs fresh NVM/LTS',
              (rc, out, err) == (0, expected, '')
              and snapshot(launcher) == before_launcher,
              repr((rc, out, err)))


def test_readme_documents_opt_in_tools_setup():
    text = (ROOT / 'README.md').read_text()
    required = [
        'scripts/setup-gentle-gagzu-tools.sh',
        '--gentle-shell',
        '--nvm-lts',
        GS_URL,
        GS_SUMS,
        GS_DOCS,
        'PROFILE=/dev/null',
        'v0.42.0',
        NVM_SHA256,
        'not gentle-ai',
        'no documented headless flag',
        'user-confirmed',
        'opt-in',
        'npm',
    ]
    missing = [token for token in required if token not in text]
    check('README links the opt-in tools script from Fish setup with exact pins and handoff',
          not missing, repr(missing))


with tempfile.TemporaryDirectory(prefix='gagzu-tools-') as raw_scratch:
    scratch = Path(raw_scratch)
    test_help_defaults_and_usage_errors()
    test_gentle_shell_handoff_does_not_execute_or_network()
    test_gentle_shell_existing_is_preserved()
    test_nvm_existing_installations_skip_unchanged()
    test_nvm_prerequisites_and_network_fail_closed()
    test_nvm_fresh_lts_default_and_idempotency()
    test_nvm_preserves_installer_provided_default_alias()
    test_nvm_failures_report_explicit_state_without_success()
    test_combined_existing_shell_and_fresh_nvm()
    test_readme_documents_opt_in_tools_setup()

print(f'{len(failures)} failures')
raise SystemExit(bool(failures))

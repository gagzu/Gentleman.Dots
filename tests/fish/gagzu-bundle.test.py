#!/usr/bin/env python3
"""Exercise the standalone gentle-gagzu Fish bundle in isolated state."""
import os
from pathlib import Path
import pty
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
FISH = shutil.which('fish') or '/opt/homebrew/bin/fish'
NIX_BUILD = shutil.which('nix-build')
if not NIX_BUILD:
    raise SystemExit('nix-build is required')
if not Path(FISH).exists():
    raise SystemExit('Fish is required')

failures = []
ANSI_RE = re.compile(r'\x1b\][^\x07]*(?:\x07|\x1b\\)|\x1b\[[0-9;?]*[ -/]*[@-~]')


def check(name, condition, detail=''):
    if condition:
        print('PASS ' + name)
    else:
        print('FAIL ' + name + (': ' + detail if detail else ''))
        failures.append(name)


def strip_ansi(text):
    return ANSI_RE.sub('', text)


def build_bundle(scratch):
    env = os.environ.copy()
    env['TMPDIR'] = scratch
    result = subprocess.run(
        [NIX_BUILD, '--no-out-link', 'fish/gentle-gagzu-bundle.nix'],
        cwd=ROOT, env=env, text=True, capture_output=True, timeout=300,
    )
    if result.returncode != 0:
        print('FAIL bundle builds through Nix')
        print(f'exit={result.returncode}')
        print(result.stdout)
        print(result.stderr)
        raise SystemExit(1)
    paths = [line.strip() for line in result.stdout.splitlines()
             if line.strip().startswith('/nix/store/')]
    if not paths:
        print('FAIL bundle builds through Nix: no store path in stdout')
        print(result.stdout)
        print(result.stderr)
        raise SystemExit(1)
    print('PASS bundle builds through Nix')
    return Path(paths[-1])


def make_stubs(work, prefix):
    bindir = prefix / 'bin'
    bindir.mkdir(parents=True)
    scripts = {
        'starship': '#!/bin/sh\nexit 0\n',
        'zoxide': '#!/bin/sh\nexit 0\n',
        'atuin': '#!/bin/sh\nexit 0\n',
        'clear': '#!/usr/bin/env python3\nimport os, sys\nwith open(os.environ["STUB_LOG"], "a") as log:\n    log.write("clear\\n")\nif not os.environ.get("TERM"):\n    sys.stderr.write("clear: TERM is unset\\n")\n    sys.exit(1)\nsys.stdout.write("\\x1b[2J\\x1b[HCLEAR_INVOKED\\n")\n',
        'fzf': '#!/bin/sh\n[ "$1" = --fish ] && printf "%s\\n" "fzf --fish" >> "$STUB_LOG"\nexit 0\n',
        'carapace': '#!/bin/sh\nprintf "carapace %s\\n" "$*" >> "$STUB_LOG"\nexit 0\n',
        'curl': '#!/bin/sh\nprintf "curl %s\\n" "$*" >> "$STUB_LOG"\nexit 1\n',
        'git': '#!/bin/sh\nprintf "git %s\\n" "$*" >> "$STUB_LOG"\nexit 1\n',
        'herdr': '#!/bin/sh\nprintf "herdr\\n" >> "$STUB_LOG"\nprintf "HERDR_STARTED\\n"\n',
        'tmux': '#!/bin/sh\nprintf "tmux %s\\n" "$*" >> "$STUB_LOG"\nexit 1\n',
    }
    for name, body in scripts.items():
        path = bindir / name
        path.write_text(body)
        path.chmod(0o755)
    (bindir / 'python3').symlink_to(sys.executable)


def copy_bundle(bundle, home):
    config = home / '.config/fish'
    config.parent.mkdir(parents=True)
    shutil.copytree(bundle, config)
    config.chmod(0o755)
    for path in config.rglob('*'):
        path.chmod(0o755 if path.is_dir() else 0o644)
    return config


def prepare_case(work, bundle, name):
    case = Path(tempfile.mkdtemp(dir=work))
    home = case / 'home'
    home.mkdir()
    config = copy_bundle(bundle, home)
    prefix = case / 'prefix'
    make_stubs(case, prefix)
    tmp = case / 'tmp'
    tmp.mkdir()
    log = case / 'stub.log'
    log.write_text('')
    env = {
        'HOME': str(home),
        'XDG_CONFIG_HOME': str(home / '.config'),
        'XDG_DATA_HOME': str(home / '.local/share'),
        'XDG_CACHE_HOME': str(home / '.cache'),
        'XDG_STATE_HOME': str(home / '.local/state'),
        'TMPDIR': str(tmp),
        'PATH': f'{prefix}/bin:/usr/bin:/bin',
        'TERM': 'xterm-256color',
        'TERMUX_VERSION': 'fixture',
        'PREFIX': str(prefix),
        'STUB_LOG': str(log),
    }
    return case, home, config, prefix, tmp, log, env


def run_fish(env, args, timeout=15):
    return subprocess.run([FISH, *args], env=env, text=True,
                          capture_output=True, timeout=timeout)


def run_fish_pty(env, args):
    master, slave = pty.openpty()
    proc = subprocess.Popen([FISH, *args], env=env, stdin=slave,
                            stdout=slave, stderr=subprocess.PIPE, close_fds=True)
    os.close(slave)
    chunks = []
    try:
        while True:
            try:
                data = os.read(master, 4096)
            except OSError:
                break
            if not data:
                break
            chunks.append(data)
    finally:
        os.close(master)
    stderr = proc.communicate(timeout=15)[1]
    return proc.returncode, b''.join(chunks), stderr


def test_contents(bundle):
    files = {str(p.relative_to(bundle)) for p in bundle.rglob('*') if p.is_file()}
    expected = {
        'config.fish', 'fish_plugins', 'fish_variables',
        'completions/bun.fish', 'completions/fisher.fish', 'completions/pj.fish',
        'conf.d/gentle-shell.fish', 'conf.d/zz-classic-nvm.fish',
        'conf.d/zz-gentle-gagzu-fzfbat.fish', 'conf.d/zz-gentle-gagzu-fzfnvim.fish',
        'conf.d/zz-gentle-gagzu-path.fish', 'conf.d/zzzz-path-dedup.fish',
        'functions/__bass.py', 'functions/bass.fish',
        'functions/fish_user_key_bindings.fish', 'functions/fisher.fish',
        'functions/pj.fish', 'functions/tmux.fish',
        'themes/Everforest.theme', 'themes/Kagawa.theme', 'themes/Kanagawa.theme',
        'vendor/bass-LICENSE', 'vendor/bass-provenance.md',
        'vendor/upstream-provenance.md',
    }
    check('bundle has the complete adapted public tree', files == expected,
          f'missing={sorted(expected - files)} extra={sorted(files - expected)}')
    for forbidden in (
        'completions/nvm.fish', 'conf.d/nvm.fish', 'functions/nvm.fish',
        'functions/_nvm_index_update.fish', 'functions/_nvm_list.fish',
        'functions/_nvm_version_activate.fish', 'functions/_nvm_version_deactivate.fish',
        'completions/.initialized',
    ):
        check(f'bundle omits inactive fish-native NVM or stub {forbidden}',
              forbidden not in files)

    text_files = {}
    for path in sorted(bundle.rglob('*')):
        if path.is_file():
            text_files[str(path.relative_to(bundle))] = path.read_text()
    config = text_files['config.fish']
    herdr_guard = ('if status is-interactive; and command -q herdr; and not set -q HERDR_ENV; '
                   'and not set -q TMUX; and not set -q ZELLIJ')
    check('config replaces tmux autostart with guarded Herdr startup',
          herdr_guard in config and 'herdr; or echo' in config
          and 'tmux new-session' not in config and 'command -q tmux' not in config)
    check('config omits the legacy Carapace generator and marker',
          all(token not in config for token in (
              'carapace --list', '.initialized', 'touch ~/.config/fish/completions')),
          'legacy Carapace generator token remains')
    check('config keeps Neovim editor, vi bindings, and fzf initialization',
          all(token in config for token in (
              'set -gx EDITOR nvim', 'set -gx VISUAL nvim',
              'fish_vi_key_bindings', 'fzf --fish | source')))

    alias_matches = []
    for rel, text in text_files.items():
        for match in re.finditer(r'^\s*alias\s+(fzfbat|fzfnvim)=', text, re.MULTILINE):
            alias_matches.append((match.group(1), rel))
    check('each personal fzf alias has exactly one definition',
          sorted(alias_matches) == [
              ('fzfbat', 'conf.d/zz-gentle-gagzu-fzfbat.fish'),
              ('fzfnvim', 'conf.d/zz-gentle-gagzu-fzfnvim.fish'),
          ], repr(alias_matches))
    check('personal aliases keep the reviewed Gruvbox preview',
          'bat --theme=gruvbox-dark --color=always {}' in
          text_files['conf.d/zz-gentle-gagzu-fzfbat.fish'] and
          'bat --theme=gruvbox-dark --color=always {}' in
          text_files['conf.d/zz-gentle-gagzu-fzfnvim.fish'])

    plugins = text_files['fish_plugins'].splitlines()
    check('fish_plugins drops the inactive fish-native NVM registry entry',
          plugins == ['jorgebucaran/fisher', 'patrickf1/fzf.fish',
                      'oh-my-fish/plugin-pj'], repr(plugins))
    variables = text_files['fish_variables']
    check('fish_variables drops NVM registry and legacy frozen theme overrides',
          '_fisher_jorgebucaran_2F_nvm_2E_fish_files' not in variables
          and 'nvm' not in variables.lower()
          and 'SETUVAR _fisher_plugins:jorgebucaran/fisher' in variables
          and 'SETUVAR FZF_DEFAULT_OPTS:' in variables
          and not any(line.startswith(('SETUVAR fish_color_',
                                       'SETUVAR fish_pager_color_',
                                       'SETUVAR fish_key_bindings:'))
                      for line in variables.splitlines()))

    combined = '\n'.join(text_files.values())
    check('bundle contains no live personal paths or secret markers',
          '/Users/' not in combined and 'gagzu' not in combined
          and 'SECRET_SENTINEL' not in combined)
    check('Bass upstream attribution is preserved',
          'MIT License' in text_files['vendor/bass-LICENSE']
          and 'Eddie Cao' in text_files['vendor/bass-LICENSE']
          and 'edc/bass' in text_files['vendor/bass-provenance.md']
          and '79b62958ecf4e87334f24d6743e5766475bcf4d0' in text_files['vendor/bass-provenance.md'])
    check('public Fish attribution records the pinned upstream source',
          'Gentleman-Programming/Gentleman.Dots' in text_files['vendor/upstream-provenance.md']
          and 'GentlemanFish/fish' in text_files['vendor/upstream-provenance.md']
          and 'e400c608c643823d7236132852d424ee928aaf04' in text_files['vendor/upstream-provenance.md'])
    check('binding function retains the reviewed default and vi layering',
          'fish_default_key_bindings -M insert' in text_files['functions/fish_user_key_bindings.fish']
          and 'fish_vi_key_bindings --no-erase insert' in text_files['functions/fish_user_key_bindings.fish'])

    bad = []
    for rel in sorted(files):
        if not rel.endswith('.fish'):
            continue
        result = run_fish({
            'HOME': str(bundle), 'XDG_CONFIG_HOME': str(bundle), 'TMPDIR': '/tmp',
            'PATH': '/usr/bin:/bin', 'TERM': 'xterm-256color',
        }, ['--no-config', '--no-execute', str(bundle / rel)])
        if result.returncode != 0:
            bad.append((rel, result.returncode, result.stderr))
    check('all bundled Fish files parse', not bad, repr(bad))


def test_themes(bundle, scratch):
    expected = {
        'Everforest.theme': 'd3c6aa',
        'Kagawa.theme': 'DCD7BA',
        'Kanagawa.theme': 'DCD7BA',
    }
    for name, color in expected.items():
        lines = (bundle / 'themes' / name).read_text().splitlines()
        values = [line.split(None, 1)[1].strip() for line in lines
                  if line.startswith('fish_color_normal ')]
        check(f'{name} keeps its upstream theme palette',
              values == [color] and lines[0].startswith('# name: '),
              repr((lines[:3], values)))


def test_fresh_startup(work, bundle):
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'fresh')
    probe = r'''
printf 'EDITOR=%s;VISUAL=%s\n' $EDITOR $VISUAL
functions -q fzfbat; and echo alias-fzfbat; or echo missing-fzfbat
functions -q fzfnvim; and echo alias-fzfnvim; or echo missing-fzfnvim
functions -q nvm; and echo nvm-present; or echo nvm-absent
functions -q pj; and echo pj-present; or echo missing-pj
functions -q fish_user_key_bindings; and echo bindings-present; or echo missing-bindings
printf 'CARAPACE=%s\n' $CARAPACE_BRIDGES
function fzf
    printf 'FZF:%s\n' (string join '|' -- $argv)
end
fzfbat --query "two words"
function fzf
    echo 'some file.ts'
end
function nvim
    printf 'NVIM:%s\n' (string join '|' -- $argv)
end
fzfnvim
'''
    result = run_fish(env, ['--interactive', '-c', probe])
    stdout = strip_ansi(result.stdout)
    expected_lines = [
        'HERDR_STARTED',
        'EDITOR=nvim;VISUAL=nvim',
        'alias-fzfbat',
        'alias-fzfnvim',
        'nvm-absent',
        'pj-present',
        'bindings-present',
        'CARAPACE=zsh,fish,bash,inshellisense',
        'FZF:--preview=bat --theme=gruvbox-dark --color=always {}|--query|two words',
        'NVIM:some file.ts',
    ]
    check('fresh isolated interactive startup loads reviewed integrations',
          result.returncode == 0 and result.stderr == ''
          and stdout.splitlines() == expected_lines,
          repr((result.returncode, stdout, result.stderr)))
    log_lines = log.read_text().splitlines()
    check('startup runs Herdr once and skips tmux, curl, git, and Carapace generator',
          log_lines.count('herdr') == 1 and 'carapace _carapace' in log_lines
          and 'fzf --fish' in log_lines
          and not any(line.startswith('carapace --list') for line in log_lines)
          and not any(line.startswith(('tmux', 'curl', 'git ')) for line in log_lines),
          repr(log_lines))
    completions = sorted(p.name for p in (config / 'completions').iterdir())
    check('startup creates no Carapace marker or completion stubs',
          completions == ['bun.fish', 'fisher.fish', 'pj.fish'],
          repr(completions))
    conf_d = sorted(p.name for p in (config / 'conf.d').iterdir())
    check('startup creates no Fish frozen theme or key-binding overrides',
          conf_d == ['gentle-shell.fish', 'zz-classic-nvm.fish',
                     'zz-gentle-gagzu-fzfbat.fish', 'zz-gentle-gagzu-fzfnvim.fish',
                     'zz-gentle-gagzu-path.fish', 'zzzz-path-dedup.fish'],
          repr(conf_d))

    projects = home / 'projects'
    (projects / 'alpha').mkdir(parents=True)
    (projects / 'beta').mkdir()
    pj_probe = r'''
set -gx PROJECT_PATHS $argv[1]
pj alpha
printf 'PWD=%s\n' $PWD
complete -C 'pj al'
'''
    pj_result = run_fish(env, ['--interactive', '-c', pj_probe, '--', str(projects)])
    check('public pj function and completion work from the bundle',
          pj_result.returncode == 0 and pj_result.stderr == ''
          and f'PWD={projects / "alpha"}\n' in pj_result.stdout
          and 'alpha' in pj_result.stdout.split(f'PWD={projects / "alpha"}\n')[-1],
          repr((pj_result.returncode, pj_result.stdout, pj_result.stderr)))


def test_herdr_guards(work, bundle):
    for name, key in (('HERDR_ENV', 'HERDR_ENV'), ('TMUX', 'TMUX'), ('ZELLIJ', 'ZELLIJ')):
        case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, name)
        env[key] = '1'
        result = run_fish(env, ['--interactive', '-c', 'echo PROBE'])
        log_lines = log.read_text().splitlines()
        check(f'{name} blocks Herdr autostart',
              result.returncode == 0 and result.stderr == ''
              and strip_ansi(result.stdout) == 'PROBE\n' and 'herdr' not in log_lines,
              repr((result.returncode, strip_ansi(result.stdout), result.stderr, log_lines)))
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'noninteractive')
    result = run_fish(env, ['-c', 'echo PROBE'])
    log_lines = log.read_text().splitlines()
    check('noninteractive shell does not start Herdr or define personal aliases',
          result.returncode == 0 and result.stderr == ''
          and strip_ansi(result.stdout) == 'PROBE\n'
          and 'herdr' not in log_lines
          and not any(line.startswith('tmux') for line in log_lines),
          repr((result.returncode, strip_ansi(result.stdout), result.stderr, log_lines)))
    noninteractive_probe = run_fish(env, ['-c', 'functions -q fzfbat; and echo present; or echo absent'])
    check('personal aliases stay interactive-only',
          noninteractive_probe.stdout == 'absent\n', repr(noninteractive_probe.stdout))


def test_clear_guard(work, bundle):
    cases = [
        ('noninteractive-term', ['-c', 'echo PROBE'], True),
        ('noninteractive-no-term', ['-c', 'echo PROBE'], False),
        ('interactive-nontty-term', ['--interactive', '-c', 'echo PROBE'], True),
        ('interactive-nontty-no-term', ['--interactive', '-c', 'echo PROBE'], False),
    ]
    for name, args, has_term in cases:
        case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, name)
        env['HERDR_ENV'] = 'fixture'
        if not has_term:
            env.pop('TERM', None)
        result = run_fish(env, args)
        log_lines = log.read_text().splitlines()
        stdout = result.stdout if args[0] == '-c' else strip_ansi(result.stdout)
        passed = ((result.returncode, stdout, result.stderr) == (0, 'PROBE\n', '')
                  and 'clear' not in log_lines and 'CLEAR_INVOKED' not in result.stdout
                  and '\x1b[2J' not in result.stdout)
        check(f'{name} skips clear when stdout is not an interactive tty', passed,
              repr((result.returncode, stdout, result.stderr, result.stdout, log_lines)))


def test_clear_tty(work, bundle):
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'clear-tty')
    env['HERDR_ENV'] = 'fixture'
    code, stdout, stderr = run_fish_pty(env, ['--interactive', '-c', 'echo PROBE'])
    log_lines = log.read_text().splitlines()
    check('interactive tty keeps clear startup behavior',
          code == 0 and stderr == b'' and b'CLEAR_INVOKED' in stdout
          and b'PROBE' in stdout and 'clear' in log_lines,
          repr((code, stdout, stderr, log_lines)))


def test_nvm_and_paths(work, bundle):
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'nvm')
    (home / '.nvm').mkdir()
    (home / 'bin').mkdir()
    script = home / '.nvm/nvm.sh'
    script.write_text('''[ "$1" = --no-use ] || return 80
nvm() { case "$1" in use) export PATH="$HOME/bin:$PATH"; echo USE ;; arg) printf '<%s>\\n' "$2" ;; esac; }
''')
    tool = home / 'bin/global-tool'
    tool.write_text('#!/bin/sh\nprintf "GLOBAL\\n"\n')
    tool.chmod(0o755)
    probe = (
        'echo READY\n'
        'global-tool\n'
        "nvm arg ''\n"
        "nvm arg 'a  b'\n"
        "nvm arg 'a\n'\n"
    )
    env['HERDR_ENV'] = 'fixture'
    result = run_fish(env, ['--interactive', '-c', probe])
    stdout = strip_ansi(result.stdout)
    expected = 'USE\nREADY\nGLOBAL\n<>\n<a  b>\n<a\n>\n'
    check('classic NVM startup bridge preserves arguments and boundaries',
          (result.returncode, stdout, result.stderr) == (0, expected, ''),
          repr((result.returncode, stdout, result.stderr)))
    check('classic NVM bridge cleans temporary synchronization files',
          list(tmp.iterdir()) == [], repr(list(tmp.iterdir())))

    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'paths')
    gentle_bin = home / '.gentle-shell/bin'
    gentle_bin.mkdir(parents=True)
    gentle = gentle_bin / 'gentle-shell'
    gentle.write_text('#!/bin/sh\nprintf "GENTLE\\n"\n')
    gentle.chmod(0o755)
    other = case / 'other'
    other.mkdir()
    other_tool = other / 'other-tool'
    other_tool.write_text('#!/bin/sh\nprintf "OTHER\\n"\n')
    other_tool.chmod(0o755)
    env['PATH'] = f'{prefix}/bin:{other}:/usr/bin:/bin:/usr/bin'
    probe = r'''
printf 'DEDUP=%s\n' (string join '|' -- $PATH)
functions -q __gentleman_dedup_path; and __gentleman_dedup_path
printf 'AFTER=%s\n' (string join '|' -- $PATH)
command -q gentle-shell; and gentle-shell
command -q other-tool; and other-tool
'''
    env['HERDR_ENV'] = 'fixture'
    result = run_fish(env, ['--interactive', '-c', probe])
    stdout = strip_ansi(result.stdout)
    lines = stdout.splitlines()
    after_line = next((line for line in lines if line.startswith('AFTER=')), '')
    after = after_line.removeprefix('AFTER=').split('|') if after_line else []
    check('isolated startup exposes Gentle Shell and preserves PATH deduplication',
          result.returncode == 0 and result.stderr == ''
          and len(after) == len(set(after))
          and str(gentle_bin) in after
          and 'GENTLE' in lines and 'OTHER' in lines,
          repr((result.returncode, stdout, result.stderr)))


with tempfile.TemporaryDirectory(prefix='gagzu-bundle-') as scratch:
    scratch_path = Path(scratch)
    bundle = build_bundle(scratch)
    test_contents(bundle)
    test_themes(bundle, scratch)
    test_fresh_startup(scratch_path, bundle)
    test_herdr_guards(scratch_path, bundle)
    test_clear_guard(scratch_path, bundle)
    test_clear_tty(scratch_path, bundle)
    test_nvm_and_paths(scratch_path, bundle)

print(f'{len(failures)} failures')
raise SystemExit(bool(failures))

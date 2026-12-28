#!/usr/bin/env python3
"""Exercise the standalone gentle-gagzu Fish bundle in isolated state."""
import json
import os
from pathlib import Path
import pty
import re
import select
import shlex
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
FISH = shutil.which('fish') or '/opt/homebrew/bin/fish'
NIX_BUILD = shutil.which('nix-build')
if not NIX_BUILD:
    raise SystemExit('nix-build is required')
if not Path(FISH).exists():
    raise SystemExit('Fish is required')
NODE = shutil.which('node')
if not NODE:
    raise SystemExit('Node.js is required for gs-ai tests')

failures = []
ANSI_RE = re.compile(r'\x1b\][^\x07]*(?:\x07|\x1b\\)|\x1b\[[0-9;?<=>]*[ -/]*[@-~]|\x1b[=>]')

THEME_PALETTE = [
    ('fish_color_autosuggestion', ['585858']),
    ('fish_color_cancel', ['-r']),
    ('fish_color_command', ['a1b56c']),
    ('fish_color_comment', ['f7ca88']),
    ('fish_color_cwd', ['green']),
    ('fish_color_cwd_root', ['red']),
    ('fish_color_end', ['ba8baf']),
    ('fish_color_error', ['ab4642']),
    ('fish_color_escape', ['86c1b9']),
    ('fish_color_history_current', ['--bold']),
    ('fish_color_host', ['normal']),
    ('fish_color_host_remote', ['yellow']),
    ('fish_color_match', ['7cafc2']),
    ('fish_color_normal', ['normal']),
    ('fish_color_operator', ['7cafc2']),
    ('fish_color_param', ['d8d8d8']),
    ('fish_color_quote', ['f7ca88']),
    ('fish_color_redirection', ['d8d8d8']),
    ('fish_color_search_match', ['bryellow', '--background=brblack']),
    ('fish_color_selection', ['white', '--bold', '--background=brblack']),
    ('fish_color_status', ['red']),
    ('fish_color_user', ['brgreen']),
    ('fish_color_valid_path', ['--underline']),
    ('fish_pager_color_completion', ['normal']),
    ('fish_pager_color_description', ['B3A06D', 'yellow']),
    ('fish_pager_color_prefix', ['normal', '--bold', '--underline']),
    ('fish_pager_color_progress', ['brwhite', '--background=cyan']),
    ('fish_pager_color_selected_background', ['-r']),
]


def check(name, condition, detail=''):
    if condition:
        print('PASS ' + name)
    else:
        print('FAIL ' + name + (': ' + detail if detail else ''))
        failures.append(name)


def strip_ansi(text):
    return ANSI_RE.sub('', text)


def clean_pty_lines(raw, echoes=()):
    text = strip_ansi(raw.decode(errors='replace')).replace('\r\n', '\n').replace('\r', '\n')
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line == 'CLEAR_INVOKED' or line in echoes:
            continue
        if re.match(r'^\[[NIRV]\](?:\s.*)?$', line):
            continue
        lines.append(line)
    return lines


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
        'conf.d/gentle-gagzu-theme.fish', 'conf.d/gentle-shell.fish',
        'conf.d/zz-classic-nvm.fish',
        'conf.d/zz-gentle-gagzu-fzfbat.fish', 'conf.d/zz-gentle-gagzu-fzfnvim.fish',
        'conf.d/zz-gentle-gagzu-path.fish', 'conf.d/zzzz-path-dedup.fish',
        'functions/__bass.py', 'functions/bass.fish', 'functions/btd.fish',
        'functions/fish_user_key_bindings.fish', 'functions/fisher.fish',
        'functions/gs-ai.fish', 'functions/gs.fish', 'functions/ll.fish',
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
          conf_d == ['gentle-gagzu-theme.fish', 'gentle-shell.fish',
                     'zz-classic-nvm.fish', 'zz-gentle-gagzu-fzfbat.fish',
                     'zz-gentle-gagzu-fzfnvim.fish',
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


def test_theme(work, bundle):
    theme_path = bundle / 'conf.d/gentle-gagzu-theme.fish'
    theme = theme_path.read_text() if theme_path.exists() else ''
    assignments = []
    for line in theme.splitlines():
        match = re.match(r'^\s*set -g (\S+) (.*)$', line)
        if match:
            assignments.append((match.group(1), match.group(2).split()))
    check('theme file declares the exact ordered global palette',
          assignments == THEME_PALETTE and 'set -U' not in theme,
          repr(assignments))
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'theme')
    env['HERDR_ENV'] = 'fixture'
    probe = '\n'.join(
        f"printf '{var}=%s\\n' (string join '|' -- ${var})"
        for var, _ in THEME_PALETTE
    )
    result = run_fish(env, ['--interactive', '-c', probe])
    expected = [f'{var}={"|".join(values)}' for var, values in THEME_PALETTE]
    check('interactive startup applies the portable global palette',
          (result.returncode, strip_ansi(result.stdout).splitlines(), result.stderr)
          == (0, expected, ''),
          repr((result.returncode, result.stdout, result.stderr)))
    variables = (config / 'fish_variables').read_text()
    check('theme startup leaves no frozen universal theme or key overrides',
          not any(line.startswith(('SETUVAR fish_color_',
                                   'SETUVAR fish_pager_color_',
                                   'SETUVAR fish_key_bindings:'))
                  for line in variables.splitlines()),
          variables)


def test_personal_functions(work, bundle):
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, 'functions')
    env['HERDR_ENV'] = 'fixture'
    gentle_bin = home / '.gentle-shell/bin'
    gentle_bin.mkdir(parents=True)
    gentle = gentle_bin / 'gentle-shell'
    gentle.write_text('#!/bin/sh\nprintf "GS_OUT"\nfor arg in "$@"; do printf "<%s>" "$arg"; done\nprintf "\\n"\n')
    gentle.chmod(0o755)
    (config / 'completions/gentle-shell.fish').write_text(
        "complete -c gentle-shell -f -a 'alpha beta'\n")
    ls_stub = prefix / 'bin/ls'
    ls_stub.write_text('#!/bin/sh\nprintf "LS_OUT"\nfor arg in "$@"; do printf "<%s>" "$arg"; done\nprintf "\\n"\n')
    ls_stub.chmod(0o755)
    probe = 'gs one "two words"\nll -A "two words"\n'
    result = run_fish(env, ['--interactive', '-c', probe])
    alias_arg = '-G' if os.uname().sysname == 'Darwin' else '--color=auto'
    expected = (f'GS_OUT<one><two words>\n'
                f'LS_OUT<{alias_arg}><-laF><-A><two words>\n')
    check('gs and ll delegate through Fish resolution',
          (result.returncode, strip_ansi(result.stdout), result.stderr)
          == (0, expected, ''),
          repr((result.returncode, result.stdout, result.stderr)))
    completion = run_fish(env, ['--interactive', '-c', "complete -C 'gs '"])
    check('gs wraps gentle-shell completions',
          (completion.returncode, strip_ansi(completion.stdout).splitlines(), completion.stderr)
          == (0, ['alpha', 'beta'], ''),
          repr((completion.returncode, completion.stdout, completion.stderr)))


def make_fake_git(prefix, refs_text, list_status=0, branch_status=0):
    git = prefix / 'bin/git'
    script = f'''#!/bin/sh
printf 'GIT' >> "$STUB_LOG"
for arg in "$@"; do printf ' <%s>' "$arg" >> "$STUB_LOG"; done
printf ' LC_ALL=%s\\n' "$LC_ALL" >> "$STUB_LOG"
if [ "$1" = for-each-ref ]; then
    if [ {list_status} -ne 0 ]; then
        exit {list_status}
    fi
    printf '%s' {shlex.quote(refs_text)}
    exit 0
fi
if [ "$1" = branch ]; then
    exit {branch_status}
fi
exit 99
'''
    git.write_text(script)
    git.chmod(0o755)


def git_calls(log):
    return [line for line in log.read_text().splitlines()
            if line.startswith('GIT ')]


def run_fish_pty_session(env, args, input_text='', timeout=15):
    r_err, w_err = os.pipe()
    pid, master = pty.fork()
    if pid == 0:
        os.close(r_err)
        os.dup2(w_err, 2)
        os.close(w_err)
        os.execve(FISH, [FISH, *args], env)
    os.close(w_err)
    if input_text:
        try:
            os.write(master, input_text.encode())
        except OSError:
            pass
    out = bytearray()
    err = bytearray()
    open_fds = {master: out, r_err: err}
    status = None
    deadline = time.time() + timeout
    while open_fds or status is None:
        if time.time() > deadline:
            raise TimeoutError('Fish PTY session timed out')
        if open_fds:
            ready, _, _ = select.select(list(open_fds), [], [], 0.05)
            for fd in ready:
                try:
                    data = os.read(fd, 4096)
                except OSError:
                    data = b''
                if data:
                    open_fds[fd].extend(data)
                else:
                    os.close(fd)
                    del open_fds[fd]
        else:
            time.sleep(0.02)
        if status is None:
            done, raw = os.waitpid(pid, os.WNOHANG)
            if done:
                status = raw
    if os.WIFEXITED(status):
        code = os.WEXITSTATUS(status)
    elif os.WIFSIGNALED(status):
        code = -os.WTERMSIG(status)
    else:
        code = -1
    return code, bytes(out), bytes(err)


def prepare_btd_case(work, bundle, name):
    case, home, config, prefix, tmp, log, env = prepare_case(work, bundle, name)
    env['HERDR_ENV'] = 'fixture'
    env['TERM'] = 'dumb'
    clear = prefix / 'bin/clear'
    clear.write_text('#!/bin/sh\nexit 0\n')
    clear.chmod(0o755)
    return case, home, config, prefix, tmp, log, env


def test_btd(work, bundle):
    refs = ('refs/heads/main\t\n'
            'refs/heads/feature-gone\t[gone]\n'
            'refs/heads/feature-ahead\t[ahead 2]\n'
            'refs/heads/gone-looking\t[ahead 1]\n'
            'refs/heads/heads/topic\t[gone]\n'
            'refs/tags/not-local\t[gone]\n'
            'refs/heads/\t[gone]\n'
            'refs/heads/other-gone\t[gone]\n')
    expected = ['feature-gone', 'heads/topic', 'other-gone']
    excluded = ['main', 'feature-ahead', 'gone-looking', 'not-local']

    for label, command in (
        ('flag', 'btd --help'),
        ('branch', 'btd feature-gone'),
        ('empty', "btd ''"),
    ):
        case, home, config, prefix, tmp, log, env = prepare_btd_case(
            work, bundle, 'btd-arg-' + label)
        make_fake_git(prefix, refs)
        result = run_fish(env, ['--interactive', '-c', command])
        check(f'btd rejects unexpected argument {label} before TTY or Git',
              (result.returncode, strip_ansi(result.stdout), result.stderr)
              == (2, '', 'btd: unexpected arguments\nusage: btd\n')
              and git_calls(log) == [],
              repr((result.returncode, result.stdout, result.stderr,
                    git_calls(log))))

    for label, stdin_tty, stdout_tty in (
        ('both', False, False),
        ('non-tty-stdout', True, False),
        ('non-tty-stdin', False, True),
    ):
        case, home, config, prefix, tmp, log, env = prepare_btd_case(
            work, bundle, 'btd-' + label)
        make_fake_git(prefix, refs)
        if stdin_tty or stdout_tty:
            master, slave = pty.openpty()
            if stdin_tty:
                proc = subprocess.Popen(
                    [FISH, '--interactive', '-c', 'btd'], env=env,
                    stdin=slave, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    close_fds=True)
                os.close(slave)
                out, err = proc.communicate(timeout=15)
                code = proc.returncode
                os.close(master)
            else:
                proc = subprocess.Popen(
                    [FISH, '--interactive', '-c', 'btd'], env=env,
                    stdin=subprocess.DEVNULL, stdout=slave,
                    stderr=subprocess.PIPE, close_fds=True)
                os.close(slave)
                chunks = []
                while True:
                    try:
                        data = os.read(master, 4096)
                    except OSError:
                        break
                    if not data:
                        break
                    chunks.append(data)
                os.close(master)
                err = proc.communicate(timeout=15)[1]
                code = proc.returncode
                out = b''.join(chunks)
            stdout = out.decode(errors='replace')
            stderr = err.decode(errors='replace')
        else:
            result = run_fish(env, ['--interactive', '-c', 'btd'])
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        check(f'btd requires interactive terminal {label} without deletion',
              code != 0 and 'btd:' in stderr
              and git_calls(log) == []
              and not any(name in stdout for name in expected),
              repr((code, stdout, stderr, git_calls(log))))

    case, home, config, prefix, tmp, log, env = prepare_btd_case(work, bundle, 'btd-none')
    make_fake_git(prefix, 'main\t\nfeature-ahead\t[ahead 2]\n')
    code, out, err = run_fish_pty_session(env, ['--interactive', '-c', 'btd'])
    calls = git_calls(log)
    check('btd with no gone branches performs no deletion',
          code == 0 and clean_pty_lines(out) == [] and len(calls) == 1
          and calls[0].startswith('GIT <for-each-ref>')
          and calls[0].endswith('LC_ALL=C'),
          repr((code, out, err, calls)))

    case, home, config, prefix, tmp, log, env = prepare_btd_case(work, bundle, 'btd-cancel')
    make_fake_git(prefix, refs)
    code, out, err = run_fish_pty_session(
        env, ['--interactive', '-c', 'btd'], 'n\r')
    calls = git_calls(log)
    lines = clean_pty_lines(out, ('n',))
    stdout = '\n'.join(lines)
    check('btd displays only candidates and cancels without deletion',
          code != 0 and lines == expected
          and not any(name in stdout for name in excluded)
          and len(calls) == 1
          and calls[0].startswith('GIT <for-each-ref>')
          and '<--format=%(refname)%09%(upstream:track)>' in calls[0]
          and calls[0].endswith('LC_ALL=C'),
          repr((code, lines, err.decode(errors='replace'), calls)))

    case, home, config, prefix, tmp, log, env = prepare_btd_case(work, bundle, 'btd-confirm')
    make_fake_git(prefix, refs)
    code, out, err = run_fish_pty_session(
        env, ['--interactive', '-c', 'btd'], 'y\r')
    calls = git_calls(log)
    expected_branch = 'GIT <branch> <-d> <--> <feature-gone> <heads/topic> <other-gone>'
    check('btd deletes confirmed candidates with safe branch -d only',
          code == 0 and len(calls) == 2
          and calls[0].startswith('GIT <for-each-ref>')
          and calls[1].startswith(expected_branch)
          and '<-D>' not in '\n'.join(calls)
          and '<fetch>' not in '\n'.join(calls)
          and '<push>' not in '\n'.join(calls)
          and '<remote>' not in '\n'.join(calls),
          repr((code, out, err.decode(errors='replace'), calls)))

    case, home, config, prefix, tmp, log, env = prepare_btd_case(work, bundle, 'btd-list-fail')
    make_fake_git(prefix, refs, list_status=128)
    code, out, err = run_fish_pty_session(env, ['--interactive', '-c', 'btd'])
    calls = git_calls(log)
    check('btd listing failure returns nonzero without deletion',
          code != 0 and len(calls) == 1
          and calls[0].startswith('GIT <for-each-ref>')
          and not any('<branch>' in call for call in calls),
          repr((code, out, err.decode(errors='replace'), calls)))

    case, home, config, prefix, tmp, log, env = prepare_btd_case(work, bundle, 'btd-delete-fail')
    make_fake_git(prefix, refs, branch_status=1)
    code, out, err = run_fish_pty_session(
        env, ['--interactive', '-c', 'btd'], 'YES\r')
    calls = git_calls(log)
    check('btd affirmative confirmation and branch -d failure stay non-destructive',
          code != 0 and len(calls) == 2
          and calls[0].startswith('GIT <for-each-ref>')
          and calls[1].startswith(expected_branch)
          and '<-D>' not in '\n'.join(calls)
          and '<fetch>' not in '\n'.join(calls)
          and '<remote>' not in '\n'.join(calls),
          repr((code, out, err.decode(errors='replace'), calls)))


def synthetic_binary_script(exit_code=0, signal=False):
    if signal:
        return '#!/bin/sh\nprintf "SIGNALED\\n" >> "$GS_AI_LOG"\nkill -TERM $$\n'
    return f'''#!/bin/sh
{{
printf 'ARGV'
for arg in "$@"; do printf ' <%s>' "$arg"; done
printf '\\n'
printf 'SHELL_PREFIX=%s\\n' "$GENTLE_SHELL_PREFIX"
printf 'NO_SELF_UPDATE=%s\\n' "$GENTLE_AI_NO_SELF_UPDATE"
printf 'ENGRAM_BIN=%s\\n' "$GENTLE_AI_ENGRAM_BIN"
printf 'AI_HOME=%s\\n' "$GENTLE_AI_HOME"
printf 'PI_CONFIG_DIR=%s\\n' "$GENTLE_AI_PI_CONFIG_DIR"
printf 'PI_CONFIG_HOME=%s\\n' "$GENTLE_PI_CONFIG_HOME"
}} >> "$GS_AI_LOG"
cat "$GS_AI_LOG"
exit {exit_code}
'''


def make_gs_ai_runtime(home, mode='ok', binary_exit=0, signal=False):
    ai_prefix = home / '.gentle-shell'
    package = ai_prefix / 'current/node_modules/gentle-pi'
    runtime = package / 'runtime'
    runtime.mkdir(parents=True)
    binary = package / '.gentle-ai/v-synthetic/gentle-ai'
    binary.parent.mkdir(parents=True)
    engram = ai_prefix / 'runtime/engram-synthetic/engram'
    engram.parent.mkdir(parents=True)
    engram.write_text('#!/bin/sh\nexit 0\n')
    engram.chmod(0o755)
    if mode != 'missing-binary':
        binary.write_text(synthetic_binary_script(binary_exit, signal))
        binary.chmod(0o755)
    if mode == 'missing-module':
        return ai_prefix, binary, engram
    binary_js = json.dumps(str(binary))
    engram_js = json.dumps(str(engram))
    ok_isolation = f'''
export function gentleAiBinaryPath() {{ return {binary_js}; }}
export function gentleAiIsolationEnv(env) {{
    const prefix = env.GENTLE_SHELL_PREFIX;
    return {{
        ...env,
        GENTLE_AI_HOME: prefix + "/gentle-ai",
        GENTLE_AI_PI_CONFIG_DIR: prefix + "/config/gentle-ai",
        GENTLE_AI_ENGRAM_BIN: {engram_js},
        GENTLE_AI_NO_SELF_UPDATE: "1",
        GENTLE_PI_CONFIG_HOME: prefix + "/config",
    }};
}}
'''
    if mode == 'bad-exports':
        body = 'export const gentleAiBinaryPath = "not callable";\nexport function gentleAiIsolationEnv(env) { return env; }\n'
    elif mode == 'isolation-unchanged':
        body = f'''export function gentleAiBinaryPath() {{ return {binary_js}; }}
export function gentleAiIsolationEnv(env) {{ return {{ ...env }}; }}
'''
    elif mode == 'isolation-wrong-prefix':
        body = f'''export function gentleAiBinaryPath() {{ return {binary_js}; }}
export function gentleAiIsolationEnv(env) {{
    return {{
        ...env,
        GENTLE_SHELL_PREFIX: "/tmp/other-prefix",
        GENTLE_AI_NO_SELF_UPDATE: "1",
        GENTLE_AI_ENGRAM_BIN: {engram_js},
    }};
}}
'''
    elif mode == 'missing-binary':
        missing = package / '.gentle-ai/v-synthetic/missing'
        body = ok_isolation.replace(binary_js, json.dumps(str(missing)))
    else:
        body = ok_isolation
    (runtime / 'gentle-ai-binary.mjs').write_text(body)
    return ai_prefix, binary, engram


def prepare_gs_ai_case(work, bundle, name, mode='ok', binary_exit=0,
                       signal=False, node=True):
    case, home, config, stub_prefix, tmp, log, env = prepare_case(
        work, bundle, 'gs-ai-' + name)
    env['HERDR_ENV'] = 'fixture'
    ai_log = case / 'gs-ai.log'
    env['GS_AI_LOG'] = str(ai_log)
    if node:
        (stub_prefix / 'bin/node').symlink_to(NODE)
    fallback = stub_prefix / 'bin/gentle-ai'
    fallback.write_text('#!/bin/sh\nprintf "GLOBAL_FALLBACK\\n" >> "$GS_AI_LOG"\nexit 99\n')
    fallback.chmod(0o755)
    ai_prefix, binary, engram = make_gs_ai_runtime(
        home, mode=mode, binary_exit=binary_exit, signal=signal)
    return case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log


def gs_ai_log_lines(path):
    return path.read_text().splitlines() if path.exists() else []


def test_gs_ai(work, bundle):
    case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log = (
        prepare_gs_ai_case(work, bundle, 'ok'))
    probe = "gs-ai --flag \"two words\" '' '*' '$HOME' \"quote's\""
    result = run_fish(env, ['--interactive', '-c', probe])
    expected_lines = [
        "ARGV <--flag> <two words> <> <*> <$HOME> <quote's>",
        f'SHELL_PREFIX={ai_prefix}',
        'NO_SELF_UPDATE=1',
        f'ENGRAM_BIN={engram}',
        f'AI_HOME={ai_prefix}/gentle-ai',
        f'PI_CONFIG_DIR={ai_prefix}/config/gentle-ai',
        f'PI_CONFIG_HOME={ai_prefix}/config',
    ]
    check('gs-ai launches the bundled binary with literal argv and isolation',
          (result.returncode, strip_ansi(result.stdout).splitlines(), result.stderr)
          == (0, expected_lines, '')
          and gs_ai_log_lines(ai_log) == expected_lines
          and 'GLOBAL_FALLBACK' not in '\n'.join(gs_ai_log_lines(ai_log)),
          repr((result.returncode, result.stdout, result.stderr,
                gs_ai_log_lines(ai_log))))

    case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log = (
        prepare_gs_ai_case(work, bundle, 'missing-node', node=False))
    result = run_fish(env, ['--interactive', '-c', 'gs-ai probe'])
    check('gs-ai fails clearly without invoking when Node is missing',
          result.returncode != 0 and 'gs-ai:' in result.stderr
          and 'node' in result.stderr.lower().split('\n')[0].lower()
          and gs_ai_log_lines(ai_log) == [],
          repr((result.returncode, result.stdout, result.stderr,
                gs_ai_log_lines(ai_log))))

    for name, mode, keyword in (
        ('missing-module', 'missing-module', 'module'),
        ('bad-exports', 'bad-exports', 'export'),
        ('isolation-unchanged', 'isolation-unchanged', 'isolation'),
        ('isolation-wrong-prefix', 'isolation-wrong-prefix', 'isolation'),
        ('missing-binary', 'missing-binary', 'binary'),
    ):
        case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log = (
            prepare_gs_ai_case(work, bundle, name, mode=mode))
        result = run_fish(env, ['--interactive', '-c', 'gs-ai probe'])
        check(f'gs-ai fails clearly without invoking on {name}',
              result.returncode != 0 and 'gs-ai:' in result.stderr
              and keyword in result.stderr.lower()
              and gs_ai_log_lines(ai_log) == [],
              repr((result.returncode, result.stdout, result.stderr,
                    gs_ai_log_lines(ai_log))))

    case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log = (
        prepare_gs_ai_case(work, bundle, 'exit-code', binary_exit=7))
    result = run_fish(env, ['--interactive', '-c', 'gs-ai probe'])
    check('gs-ai propagates the bundled binary exit code',
          result.returncode == 7 and result.stderr == ''
          and gs_ai_log_lines(ai_log)[0] == 'ARGV <probe>'
          and 'GLOBAL_FALLBACK' not in '\n'.join(gs_ai_log_lines(ai_log)),
          repr((result.returncode, result.stdout, result.stderr,
                gs_ai_log_lines(ai_log))))

    case, home, config, stub_prefix, tmp, log, env, ai_prefix, binary, engram, ai_log = (
        prepare_gs_ai_case(work, bundle, 'signal', signal=True))
    result = run_fish(env, ['--interactive', '-c', 'gs-ai probe'])
    check('gs-ai propagates a bundled binary signal as failure',
          result.returncode != 0
          and gs_ai_log_lines(ai_log) == ['SIGNALED'],
          repr((result.returncode, result.stdout, result.stderr,
                gs_ai_log_lines(ai_log))))


with tempfile.TemporaryDirectory(prefix='gagzu-bundle-') as scratch:
    scratch_path = Path(scratch)
    bundle = build_bundle(scratch)
    test_contents(bundle)
    test_themes(bundle, scratch)
    test_theme(scratch_path, bundle)
    test_fresh_startup(scratch_path, bundle)
    test_herdr_guards(scratch_path, bundle)
    test_clear_guard(scratch_path, bundle)
    test_clear_tty(scratch_path, bundle)
    test_nvm_and_paths(scratch_path, bundle)
    test_personal_functions(scratch_path, bundle)
    test_btd(scratch_path, bundle)
    test_gs_ai(scratch_path, bundle)

print(f'{len(failures)} failures')
raise SystemExit(bool(failures))

# macOS configuration v1
Objective: complete the approved v1 plan while preserving the working Mac. Branch: personal/mac; local work-unit commits only; delivery: ask-on-risk, no publishing.
Checks: isolated deterministic config checks, relevant runtime probes and a real project workflow once safely selected. Initial forecast: 200–400 authored lines, revise after exploration; historical context: odd/tasks/mac-nix-personal.md.

## Specs
S1. Authorization: "perfecto me gusta ese plan para v1 adelante con todo". Approved outcome: "un entorno estable para trabajar, respaldado y reproducible"; "no necesariamente todo administrado por Nix".
S2. Approved Neovim step: "Comparar tu configuración actual con el repositorio y ajustar solo lo necesario." / "Abre tus proyectos, funcionan autocompletado, diagnósticos, formato y portapapeles."
S3. Approved development-tools step: "Comprobar las que realmente usás: Node/npm, pnpm, Git y dependencias del editor." / "Un proyecto real puede instalar dependencias, ejecutar pruebas y compilar."
S4. Approved consolidation step: "Revisar que los ajustes que hicimos en la Mac estén representados en el repositorio, preservando configuraciones locales." / "No dependemos de cambios manuales que después no sepamos reconstruir."
S5. Approved ownership step: "Documentar quién administra cada herramienta y corregir duplicaciones de `PATH` sin alterar prioridades accidentalmente." / "Cada comando usa la versión esperada, también en una terminal nueva."
S6. Approved closure step: "Actualizar respaldos, dejar instrucciones breves de recuperación y cerrar verificaciones pendientes." / "Tenemos una configuración comprobada y una forma clara de recuperarla."
S7. "ok lo de start at login dejemoslo apra luego." Approved exclusions: "dominar todos los atajos de OmniWM, activar el perfil completo de Nix, eliminar Homebrew o incorporar herramientas opcionales como Zed/Television sin una necesidad concreta."
S8. Approved preservation: "Arrancamos por Neovim comparando, no reemplazando." / "El módulo actual `nvim.nix` borra `~/.config/nvim` antes de copiar: no vamos a ejecutarlo directamente sobre tu configuración."

## Tasks
T1 | S1,S2,S7,S8 | explorer map, inline narrow fixes; independent verify if named risk | in_progress | source map mx52vgax-4-puxe running; no live Neovim startup or edits yet | commit pending
T2 | S1,S3 | parent runtime probes and isolated real-project checks | pending | clean-env Node26.13.1/npm11.20.0 pass; pnpm --version timed out after4s (failure, no retry); Git/Neovim probes not reached | commit pending
T3 | S1,S4,S7,S8 | inline consolidate only necessary config differences | pending | preserve pre-existing NVM change/test/README edits | commit pending
T4 | S1,S5 | inline evidence-led PATH dedup preserving precedence, Risk5 verification if changed | pending | actual user Fish resolves Brew Fish/Git/Neovim, classic NVM Node/npm, official Nix | commit pending
T5 | S1,S6,S7 | parent backup/recovery/docs and final checks | pending | NVM independent verification preparation failed previously(0tests); no automatic retry authorized by this plan; source native assessment unavailable for untracked scope; OmniWM app independently verified, Start at Login deferred | commit pending

## Log
L1. User request verbatim: "perfecto me gusta ese plan para v1 adelante con todo". Previous scope request: "ok lo de start at login dejemoslo apra luego. sigamos con neovim pero antes dame un plan de que otras cosas más qeudan faltando para dar por temrinada toda esta configuración, al menos una primera v1". Accepted five-step plan is quoted in S2–S6.
L2. New compact canonical v1 document supersedes active planning in historical mac-nix-personal.md, whose very large mirror cannot hold new complete content. Keep old file/evidence intact; v1 uses a separate bounded mirror odd/macos-v1/tasks. No reset of earlier verification/native budgets. Pre-existing uncommitted changes belong to this session: README.md, fish/conf.d/zz-classic-nvm.fish, tests/fish/classic-nvm-startup.test.py and historical task log. No publish.
L3. Runtime baseline used temporary HOME/npm configs/cache and explicit known classic Node bin without reading private config. Node26.13.1/npm11.20.0 exit0. pnpm --version subprocess timed out at4s; script exit1, subsequent Git/Neovim checks unrun. Treat as failure; do not retry/restart or migrate that command to background. Diagnose separately before any new probe hypothesis. No source/live config edits.

L4. T1 explorer compared36Lua +2JSON:33Lua identical, differences Obsidian quick-switch vs quick_switch, theme cute_blur, whitespace and lock versions. Preserve those differences until functional evidence warrants change; Gemini disabled both. Installed LazyVim lacks extras/lang/typescript/biome.lua but has lang/typescript.lua + formatting/biome.lua. Parent captured lazy.setup with mocked bootstrap/no plugin execution: RED invalid nested import exit1; separated TypeScript/Biome imports GREEN exit0, all declared imports exist against installed LazyVim; existing Prettier/ESLint/plugin imports retained. No live edits. Installed Biome extra requires cwd; Prettier conditional permits projects without config by default: formatter-selection functional checks still pending, not silently changed. Git2.56.1/Neovim0.12.6 version probes exit0.

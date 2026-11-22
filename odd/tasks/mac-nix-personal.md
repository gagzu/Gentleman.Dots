# Personal macOS Nix migration
Objective: migrate incrementally after inventory and package review; preserve the current Brew environment. Branch: personal/mac, based on nix-migration.
Delivery: ask-on-risk, local work-unit commits only; initial slice <200 authored lines. Checks: focused structural/Lua checks, then applicable build/runtime checks when available.

## Specs
S1. "ok te piedo crees mi rama personal a aprtir de nix-migrate y que configures el upstream de alan"
S2. "en shell uso fish, pero actualmente tengo que por cada tab que abro abrir fish ejecutando ese comando, necesiot que quede por defecto como tengo en ubuntu"
S3. "en temrinal uso herdr"; "de terminal uso gostthy"
S4. "para desarrollo uso todos los que mencionas menos volta que entiendo es un  manejador de versiones de node cierto? ahì yo uso NVM que ahora que lo menciono es algo que tenemos que ajsutar tambièn porque recuerdo quecon fish en ubuntu no lo reconocìa por el path o algo asì y que tuvimos que ajustarlo en los ficheros de config de fish"
S5. "te pido deactivar el plugin gemini."
S6. "respecto a que flake solo esta para mac no es problema, acà nos enfocaremos en la mac por ahora"
S7. "respecto a tu punto 5 de como seguimos, vamos con esos pasos"
S8. "Tenemos que hacer una pasada por todas las cosas que se van a instalar para validar realmente cuáles sí necesito y cuáles no."
S9. "home manager es de apple o es codigo abierto?"; "que es omniWM?"; "que es raycast?"

## Tasks
T1 | S1,S5 | inline, understood isolated plugin setting | done | branch/upstream verified; Gemini RED exit 1 then GREEN exit 0 for repo and installed Lua specs; commit pending
T2 | S2,S3,S4,S6 | explore (evidence budget), inline fixes after diagnosis | in_progress | Brew inventory checked; shell/NVM cause not reproduced; awaiting affected-shell evidence and NVM backend decision
T3 | S7,S8,S9 | parent + human package decisions | pending | Home Manager/Volta/OmniWM/Raycast explained; remaining catalog decisions before installation
T4 | S7 | parent, scoped backups after destinations reviewed | pending | independent backup and restoration plan before activation
T5 | S6,S7 | parent, installation/environment high risk requires verification | pending | install Nix and validate/build without activation after T3-T4
T6 | S2,S3,S4,S6,S7 | parent, gradual migration after validation | pending | migration and public checks pending

## Log
L1. Original implementation request, verbatim:
- home manager es de apple o es codigo abierto?
- ok te piedo crees mi rama personal a aprtir de nix-migrate y que configures el upstream de alan 

te doys mis comentarios respecto al mapa inicial que me presentaste como tabla:
- en shell uso fish, pero actualmente tengo que por cada tab que abro abrir fish ejecutando ese comando, necesiot que quede por defecto como tengo en ubuntu
- en temrinal uso herdr
- para desarrollo uso todos los que mencionas menos volta que entiendo es un  manejador de versiones de node cierto? ahì yo uso NVM que ahora que lo menciono es algo que tenemos que ajsutar tambièn porque recuerdo quecon fish en ubuntu no lo reconocìa por el path o algo asì y que tuvimos que ajustarlo en los ficheros de config de fish
- de terminal uso gostthy
- que es omniWM?
- que es raycast?
- respecto a que flake solo esta para mac no es problema, acà nos enfocaremos en la mac por ahora
- te pido deactivar el plugin gemini.

respecto a tu punto 5 de como seguimos, vamos con esos pasos

L2. Accepted sequence from previous proposal: inventory; tool catalog/ownership review; personal branch/modules; independent backup/restore; install Nix and build without activation; gradual migration. No package removal or activation is authorized before resolving catalog choices. No publishing planned.
L3. Preflight: clean nix-migration; created personal/mac from it; configured upstream https://github.com/Gentleman-Programming/Gentleman.Dots.git. No fetch yet. arm64, macOS 27.2.1; login shell already /opt/homebrew/bin/fish. Nix/Home Manager not found on current PATH (not proof of absence). Node/npm resolve under ~/.nvm/versions/node/v26.13.1/bin. Never execute shell startup during investigation without checking install side effects.
L4. Historical evidence read in full: agents-config Engram 4094 and 4234. Ubuntu used nvm.fish with a distinct Node store from classic ~/.nvm; a later CodeGraph issue came from globally installed packages existing only in classic NVM. Do not reproduce two backends blindly. Gemini historical fix: enabled=false in plugin spec. Existing nvim.nix destroys and copies ~/.config/nvim; do not activate as a shortcut to disabling a plugin.
L5. User explicitly approved editing /Users/gagzu/.config/nvim/lua/plugins/gemini.lua through ask_user_choice. Backup: /Users/gagzu/.config/nvim/lua/plugins/gemini.lua.before-personal-mac-20261122020231. Added only enabled=false there and in repo. Clean Neovim (-u NONE -i NONE) dofile assertions: RED exit 1 before change, GREEN exit 0 for both specs afterward; plugin identifier and config callback preserved. git diff --check passed. Full interactive startup intentionally not run because it can install plugins; no claim that the user's tab issue is fixed.
L6. Review-mode shell check failed exit 127 (gentle-ai not on PATH). Native assess available but candidate unassessable due untracked tracking file; explicit intendedUntracked assessment rejected as unsupported. No review started and no approval claimed. Commit-range assessment will avoid untracked ambiguity.
L7. Explorer confirmed no active shell override in Ghostty config and no supported Herdr shell key established. Fish startup auto-starts Herdr and can install Fisher, so no new interactive shell was launched. Installed Fisher declares nvm.fish, whose store differs from classic NVM. Need evidence from an already-open affected tab/pane before fixes; preserve classic NVM/global tools unless human chooses otherwise. Inventory brew list formulas/casks exited 0: Fish 4.9.3, Herdr 0.9.5, Ghostty 1.4.0, Neovim 0.12.6; casks are Ghostty and Iosevka font. Agent bash ancestry only shows Pi, not the user's affected tab; not reproduction.
L8. Risk: none for isolated Gemini plugin disable (no shared helper/API change). Installation, backup scopes, shell/NVM edits and all Nix activation remain pending.

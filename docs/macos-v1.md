# macOS personal v1: uso y recuperación

Esta Mac combina Homebrew, un perfil de Nix que solo agrega herramientas y NVM clásico. Para mantener la configuración actual, **no actives `gentleman-full` como atajo para sincronizar archivos**: algunos módulos de ese perfil reemplazan directorios existentes o cambian servicios.

## Quién administra cada herramienta

| Herramienta | De dónde viene la versión que se usa |
|---|---|
| Fish, Git y Neovim | Homebrew (`/opt/homebrew/bin`) |
| Node y npm | NVM clásico (`~/.nvm/versions/node/<version>/bin`) |
| Nix | Instalación oficial (`/nix/var/nix/profiles/default/bin`) |
| pnpm | Perfil de Nix de solo herramientas (`~/.nix-profile/bin`). El ejecutable de pnpm usa su propio Node con versión fijada; los scripts de proyecto encuentran Node en `PATH`. |
| Ghostty, Herdr y Gentle Shell | Instalaciones y configuraciones preexistentes, fuera del perfil activo de Nix |
| Docker Desktop y OmniWM | Aplicaciones de macOS instaladas por separado |

Nix también ofrece Fish, Git y Neovim, pero Homebrew tiene prioridad en `PATH`. Que haya dos ejecutables disponibles no es motivo para desinstalar uno de los gestores.

## Qué configura el repositorio y qué queda local

- **Nix.** El perfil activo `gentleman` agrega paquetes. No reemplaza las configuraciones completas de Fish, Ghostty, Herdr o Neovim.
- **Fish.** En `fish/conf.d/` están `gentle-shell.fish`, `zz-classic-nvm.fish` y `zzzz-path-dedup.fish`. En una sesión interactiva, NVM selecciona `default` y el último archivo elimina rutas idénticas de `PATH`, conservando la primera aparición incluso si `config.fish` vuelve a agregarlas. No afecta las sesiones no interactivas. Podés cambiar de versión con `nvm use <version>`. No se migraron versiones de Node ni paquetes globales. Las asignaciones de `fish.nix` corresponden al perfil completo, no al perfil activo.
- **Neovim.** TypeScript y Biome se cargan como extras separados. Obsidian obtiene el identificador de Snacks de `Picker.snacks` en la versión instalada del plugin. Se conservaron las diferencias locales del archivo de bloqueo de plugins, el tema y los atajos. No apliques `nvim.nix` sobre la configuración en uso: primero borra `~/.config/nvim`.
- **OmniWM.** Sus ajustes se manejan desde la interfaz de la app y dependen de la Mac. `Ctrl+Option+Enter` quedó asignado a pantalla completa no nativa. *Start at Login* quedó habilitado manualmente; no se verificó tras reiniciar. No importes identificadores de ventanas o pantallas de otro equipo.

## Cómo comprobar que todo sigue funcionando

En una terminal nueva de Fish:

```fish
type -a fish nix node npm git nvim
node -v
npm -v
```

Las primeras coincidencias deben ser Homebrew para Fish, Git y Neovim; NVM clásico para Node y npm; y la instalación oficial para Nix. En una sesión nueva se comprobó que ya no aparecen rutas idénticas repetidas; si aparecen alternativas en directorios distintos, eso es normal.

Se comprobó que Neovim abre sin el error de Obsidian, que Prettier formatea al guardar y que el portapapeles de macOS funciona con el registro `+`. También se verificaron el autocompletado y los diagnósticos de TypeScript. Las comprobaciones del editor se documentan en [las pruebas de Neovim](../tests/nvim/README.md).

El proyecto temporal `/Users/gagzu/work/gentleman-v1-check-jhsjgogl` se usó para verificar la instalación de dependencias, la compilación y las pruebas con npm y, en `pnpm-workflow`, con pnpm. No es un proyecto de producción ni una dependencia del entorno.

## Respaldo privado y recuperación

El respaldo verificado está en `~/.local/state/gentleman-backups/macos-v1-20261201-203847/`:

| Archivo | Contenido |
|---|---|
| `configs.tar` | Archivos regulares de los cinco destinos aprobados: Fish, Ghostty, Herdr, Neovim y OmniWM. |
| `manifest.json` | Sumas de comprobación de los archivos y resumen de exclusiones. Mantenelo privado. |
| `configs.tar.sha256` | Suma de comprobación del archivo comprimido. |

El directorio tiene permisos `0700` y los archivos `0600`. Se excluyeron historiales, cachés, registros, sockets, enlaces simbólicos y nombres conocidos de archivos de entorno o credenciales. No es un respaldo completo de tu carpeta personal ni de los datos de las aplicaciones.

Para verificar la integridad del respaldo sin extraerlo:

```sh
cd ~/.local/state/gentleman-backups/macos-v1-20261201-203847
shasum -a 256 -c configs.tar.sha256
```

El respaldo general es anterior a las correcciones de Obsidian y del orden de inicio de Fish. Los archivos `.before-picker-fix-*` y `.before-prompt-fix-*` conservan el estado inmediatamente anterior a esos cambios.

No se hizo una restauración de prueba. Si alguna vez necesitás recuperar algo, primero preservá los cambios más recientes, extraé el respaldo en un directorio privado, compará los archivos y restaurá solo los que elegiste. No lo descomprimas sobre `HOME` ni reemplaces directorios completos a ciegas. Volver a una generación anterior de Home Manager no deshace cambios manuales, instalaciones de aplicaciones ni todos los cambios de servicios. No desinstales Nix o Homebrew como atajo para recuperar la configuración.

## Límites de esta v1

La configuración funciona en esta Mac. **No se probó reconstruirla desde cero en otra Mac**: los ajustes de interfaz, algunos archivos locales y las instalaciones hechas por separado no se reproducen solo con clonar el repositorio. La verificación independiente del código tampoco pudo ejecutarse porque su herramienta de aislamiento rechazó enlaces del repositorio; las pruebas funcionales anteriores son evidencia distinta.

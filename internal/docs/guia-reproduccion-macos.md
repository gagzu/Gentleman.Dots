# Guía para entender y reproducir la configuración de macOS

Esta guía personal explica qué controla este repositorio, dónde vive la configuración activa y cómo prepararíamos otra Mac. Primero entendemos el flujo; después decidimos los cambios para la v1.1.

**Estado:** guía explicativa, no receta de instalación validada en una Mac limpia. No ejecutes activaciones del perfil completo siguiendo este documento.

## Cómo leerla

1. Entendé las tres partes del entorno y los perfiles de Nix.
2. Recorré los archivos principales y sus destinos.
3. Revisá el orden de reproducción y sus límites antes de instalar algo.

Esta carpeta, `internal/docs/`, reúne documentación personal del fork, separada de la documentación del proyecto original. Separarla reduce cruces con upstream, pero no la vuelve privada ni la excluye de Git o de una publicación.

## 1. Las tres partes del entorno

| Parte | Dónde está | Qué contiene |
|---|---|---|
| La receta | Este repositorio | Herramientas declaradas, configuraciones y scripts |
| La configuración activa | Principalmente `~/.config/` | Lo que Fish, Neovim y Ghostty usan realmente |
| Las herramientas instaladas | Nix, Homebrew, NVM y aplicaciones | Los ejecutables que usás |

`~` significa tu carpeta de usuario: actualmente `/Users/gagzu`.

**Clonar el repo solo trae la receta.** No instala automáticamente las herramientas ni activa sus configuraciones. Algunos archivos activos tienen diferencias respecto del repo: todavía no alcanza con clonarlo para obtener una réplica exacta.

## 2. El punto de entrada: `flake.nix`

[`flake.nix`](../../flake.nix) define:

- De dónde obtiene Nix sus paquetes.
- Para qué arquitectura prepara el entorno.
- Qué usuario y carpeta personal utiliza.
- Qué herramientas instala.
- Qué módulos de configuración activa.

### Usuario y arquitectura

Actualmente contiene:

```nix
username = "gagzu";
```

Y construye la carpeta personal así:

```nix
home.homeDirectory = "/Users/${username}";
```

En otra Mac habría que comprobar el nombre de usuario; no debemos asumir que también será `gagzu`.

Las arquitecturas son:

- `aarch64-darwin`: Mac con Apple Silicon.
- `x86_64-darwin`: Mac Intel.

### Los perfiles no hacen lo mismo

| Perfil | Arquitectura | Alcance |
|---|---|---|
| `gentleman` | Apple Silicon | Paquetes, sin los módulos de configuración |
| `gentleman-full` | Apple Silicon | Paquetes y módulos |
| `gentleman-macos-arm` | Apple Silicon | Completo |
| `gentleman-macos-intel` | Intel | Completo, con limitaciones como OmniWM |

La preparación actual usa el enfoque inicial, no la activación del perfil completo. El script de OmniWM rechaza Intel: la existencia de un perfil Intel no garantiza que todos sus componentes sean compatibles.

“Solo paquetes” no significa “sin efectos”: activar el perfil instala herramientas y modifica el entorno administrado por Home Manager.

### Qué herramientas declara

Dentro de `home.packages` vas a encontrar, entre otras:

- Fish, Neovim, pnpm y Bun.
- Go, Cargo y herramientas de compilación.
- Git y GitHub CLI en el perfil inicial.
- `jq`, `ripgrep`, `fd`, `fzf`, `bat`, `lazygit` y Yazi.
- Starship y una fuente Nerd Font.

Eso describe lo que Nix incorpora; no garantiza que cada comando sea el que tu terminal elige primero.

## 3. `flake.lock`: fijar las entradas de Nix

[`flake.lock`](../../flake.lock) registra revisiones y hashes de las entradas de la flake.

- `flake.nix`: qué queremos usar.
- `flake.lock`: qué revisiones concretas de esas fuentes quedaron seleccionadas.

Conservarlo permite reconstruir la parte declarada por Nix con las mismas entradas, sujeto a disponibilidad y compatibilidad.

**No fija** las versiones de Homebrew, tus instalaciones de NVM ni los ajustes de las aplicaciones. No conviene actualizarlo durante una reproducción: actualizar y reproducir son objetivos distintos.

## 4. Quién administra cada herramienta en esta Mac

El entorno actual es mixto, deliberadamente:

| Herramienta | Procedencia que se usa actualmente |
|---|---|
| Fish, Git y Neovim | Homebrew, por prioridad en el `PATH` |
| Node y npm | NVM clásico |
| pnpm | Nix |
| Otras herramientas declaradas | Nix, según el paquete y la prioridad efectiva |
| OmniWM | Aplicación instalada mediante su cask de Homebrew |

El `PATH` es la lista ordenada de carpetas donde la terminal busca comandos. **La primera coincidencia gana.**

Podés tener Neovim instalado por Nix y Homebrew, pero estar usando el de Homebrew. No implica automáticamente que haya que desinstalar uno.

Una particularidad comprobada: pnpm de Nix utiliza su Node interno para arrancar, mientras los scripts del proyecto pueden resolver el Node de NVM mediante el `PATH`.

## 5. Dónde están las configuraciones

| Componente | Origen en el repo | Configuración activa o destino previsto |
|---|---|---|
| Fish | `fish/` y `fish.nix` | `~/.config/fish/` |
| Neovim | `nvim/` y `nvim.nix` | `~/.config/nvim/` |
| Ghostty | `ghostty/` y `ghostty.nix` | `~/.config/ghostty/` |
| Starship | `starship.nix` | Revisar el módulo para conocer su despliegue |
| OmniWM | `omniwm.nix` y `scripts/omniwm/` | Instalación e integración; ajustes también desde la GUI |
| Herdr | `herdr.nix` | Instalación y configuración inicial según el módulo |

**Las carpetas guardan contenido; los módulos `.nix` explican cómo se aplica.** Hay que mirar ambos. El destino previsto no significa que el módulo completo se haya activado en esta Mac.

### Fish

Dos archivos relevantes:

- [`fish/conf.d/zz-classic-nvm.fish`](../../fish/conf.d/zz-classic-nvm.fish): integra una instalación existente de NVM y selecciona su versión `default` en sesiones interactivas.
- [`fish/conf.d/zzzz-path-dedup.fish`](../../fish/conf.d/zzzz-path-dedup.fish): elimina rutas idénticas repetidas conservando la primera.

El primero no reemplaza la instalación de NVM ni instala automáticamente todos tus Node y paquetes globales. El módulo `fish.nix` despliega sus archivos cuando se usa el perfil completo; no hay que asumir que copia todo el Fish local.

### Neovim

Empezá por:

- [`nvim/lua/config/lazy.lua`](../../nvim/lua/config/lazy.lua): carga el gestor de plugins y las integraciones.
- [`nvim/lua/plugins/`](../../nvim/lua/plugins/): configuración específica de plugins.
- [`nvim/lazy-lock.json`](../../nvim/lazy-lock.json): versiones fijadas de los plugins.

Hay dos locks distintos: `flake.lock` fija entradas de Nix y `nvim/lazy-lock.json` fija plugins de Neovim.

El lock activo de Neovim, el tema y algunos atajos pueden diferir del repo. Esas diferencias deben reconciliarse para reproducir tu editor exactamente.

### OmniWM

No todo está representado como archivos del repo. Hay ajustes gestionados desde la aplicación y permisos propios de cada Mac. No hay que trasladar identificadores de ventanas o pantallas como si fueran universales.

Activaste **Start at Login**, pero todavía no comprobamos su comportamiento después de reiniciar o iniciar sesión.

## 6. Por qué no activar el perfil completo a ciegas

El perfil completo no es simplemente “el inicial con más paquetes”. Incluye módulos con acciones sobre configuraciones existentes:

- [`nvim.nix`](../../nvim.nix) elimina `~/.config/nvim` antes de copiar la configuración del repo.
- [`ghostty.nix`](../../ghostty.nix) hace algo equivalente con su destino.
- Otros módulos pueden instalar aplicaciones o modificar servicios.

**No ejecutes todavía `home-manager switch` con un perfil completo.** Primero debemos revisar sus efectos y preservar cualquier configuración existente.

El perfil completo también incluye módulos de Zed y Television, aunque incorporarlos a tu flujo no era un objetivo de esta etapa.

## 7. El orden para preparar otra Mac

Este es el recorrido conceptual, no una receta ejecutable cerrada:

1. **Identificar el equipo:** arquitectura, versión de macOS, usuario y carpeta personal.
2. **Preservar lo existente:** respaldar configuraciones si no es una Mac vacía.
3. **Obtener el repo:** elegir la revisión que queremos reproducir. Al preparar esta guía, los cambios seguían locales; no hay que asumir que están disponibles en el remoto.
4. **Preparar los gestores necesarios:** Nix, Homebrew y NVM, según la propiedad acordada de cada herramienta.
5. **Adaptar los datos del equipo:** revisar especialmente el usuario fijado en `flake.nix`.
6. **Preparar las herramientas:** comenzar por el perfil adecuado, sin activar módulos destructivos.
7. **Preparar Node:** instalar las versiones necesarias con NVM y establecer `default`; identificar los paquetes globales realmente necesarios.
8. **Desplegar configuraciones revisadas:** Fish, Neovim y Ghostty, preservando cualquier diferencia local.
9. **Completar aplicaciones y permisos:** OmniWM, inicio automático y ajustes específicos del equipo.
10. **Verificar el resultado:** terminal nueva, resolución de comandos y un proyecto de prueba.

Los comandos exactos de instalación y activación se definirán después de cerrar esas decisiones. Esta guía no autoriza ejecutarlos.

Las credenciales y secretos se preparan por separado: **no deben incorporarse al repo como parte de la reproducción**.

## 8. Cómo sabemos que quedó bien

No alcanza con que una instalación termine sin errores. Hay que comprobar:

- Que cada comando provenga del gestor esperado.
- Que Fish arranque con las prioridades correctas y sin duplicados idénticos.
- Que un proyecto pueda instalar dependencias, probarse y compilar.
- Que Neovim abra sin errores, complete, diagnostique, formatee y use el portapapeles.
- Que las aplicaciones tengan sus permisos y arranquen cuando corresponde.

En esta Mac comprobamos el flujo de desarrollo y esos comportamientos del editor y Fish. **No probamos una instalación limpia, una restauración ni el arranque de OmniWM tras reiniciar.** Sigue faltando la verificación independiente de código que el verificador no pudo preparar; las pruebas funcionales no sustituyen esa evidencia.

Existen respaldos comprobados, pero no una restauración probada. El respaldo general se hizo antes de las últimas correcciones; los respaldos individuales preservan los archivos previos a esas correcciones.

## Próximo paso: comprender antes de cambiar

La v1.1 busca cerrar la distancia entre “esta Mac funciona” y “sabemos reconstruirla”.

El recorrido es **`flake.nix` → módulos `.nix` → carpetas de configuración**: qué se instala, cómo se aplica y qué permanece manual. La prueba en otra Mac queda para cuando dispongas de ella.

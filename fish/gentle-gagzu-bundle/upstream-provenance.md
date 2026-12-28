# Upstream Fish baseline provenance

Source: Gentleman-Programming/Gentleman.Dots, path `GentlemanFish/fish`, commit
`e400c608c643823d7236132852d424ee928aaf04` (public Fish installer payload).

Deliberate adaptations: guarded Herdr auto-start replaces tmux auto-start;
the Carapace completion-stub generator and marker are removed; the
inactive fish-native NVM runtime, completions and Fisher registry entries are
omitted; public fish_variables drops NVM state and legacy universal
theme/key-binding overrides that would generate Fish 4 frozen override files;
personal reviewed conf.d/functions (Gentle Shell, classic NVM/Bass, PATH
deduplication and fzf aliases) are installed alongside the public files.

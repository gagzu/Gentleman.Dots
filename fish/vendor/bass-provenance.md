# Bass provenance

Source: https://github.com/edc/bass, commit `79b62958ecf4e87334f24d6743e5766475bcf4d0`.
License: MIT, see `bass-LICENSE`.

Vendored `functions/bass.fish` and `functions/__bass.py`. Local changes to
`bass.fish` reject debug mode and remove the synchronization file on both
success and failure while preserving status. `__bass.py` uses non-ASCII JSON
output when escaping Fish strings, preserving Unicode environment values. It
also quotes the Bash eval operand to preserve whitespace in arguments.

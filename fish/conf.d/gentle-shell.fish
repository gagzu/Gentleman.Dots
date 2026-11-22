# Keep existing command precedence and avoid persistent universal variables.
begin
    set -l gentle_shell_bin "$HOME/.gentle-shell/bin"
    if test -d "$gentle_shell_bin"; and not contains -- "$gentle_shell_bin" $PATH
        set -gx PATH $PATH "$gentle_shell_bin"
    end
end

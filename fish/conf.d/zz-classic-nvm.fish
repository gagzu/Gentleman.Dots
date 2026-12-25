# Use the existing classic NVM installation; select default only in interactive shells.
if test -r "$HOME/.nvm/nvm.sh"
    # Remove event handlers registered by the incompatible nvm.fish plugin.
    functions -e _nvm_install _nvm_update _nvm_uninstall
    function nvm --description 'Classic NVM through Bass'
        set -l arguments
        for argument in $argv
            if test -z "$argument"
                set -a arguments "''"
            else
                # A sentinel keeps argument newlines away from the end of the substitution.
                set -l escaped (string replace -a -- "'" "'\\''" "$argument." | string collect --allow-empty)
                set -a arguments (string replace -r -- '\.\z' "'" "'$escaped" | string collect --allow-empty)
            end
        end
        bass 'source "$HOME/.nvm/nvm.sh" --no-use; nvm' (string join ' ' -- $arguments | string collect --allow-empty)
    end

    if status is-interactive
        nvm use --silent default
    end
end

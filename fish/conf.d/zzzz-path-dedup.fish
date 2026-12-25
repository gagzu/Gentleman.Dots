# Run after NVM initialization; preserve the first occurrence of every exact PATH entry.
if status is-interactive
    set -l unique_path
    for entry in $PATH
        if not contains -- "$entry" $unique_path
            set -a unique_path "$entry"
        end
    end
    set -gx PATH $unique_path
end

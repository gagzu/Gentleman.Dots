# config.fish runs after conf.d and may add paths again. Normalize before each prompt.
if status is-interactive
    function __gentleman_dedup_path --on-event fish_prompt
        set -l unique_path
        for entry in $PATH
            if not contains -- "$entry" $unique_path
                set -a unique_path "$entry"
            end
        end
        if test (count $PATH) -ne (count $unique_path)
            set -gx PATH $unique_path
        end
    end
    __gentleman_dedup_path
end

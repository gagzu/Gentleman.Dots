function gs --description 'Run Gentle Shell'
    gentle-shell $argv
end

complete -c gs -w gentle-shell

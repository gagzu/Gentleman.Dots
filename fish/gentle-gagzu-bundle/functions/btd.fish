function btd --description 'Delete local Git branches whose configured upstream is gone'
    if test (count $argv) -ne 0
        printf '%s\n' 'btd: unexpected arguments' 'usage: btd' >&2
        return 2
    end
    if not isatty stdin; or not isatty stdout
        printf '%s\n' 'btd: requires interactive terminal stdin and stdout.' >&2
        return 1
    end
    if not command -q git
        printf '%s\n' 'btd: git is not available.' >&2
        return 1
    end

    set -l refs (env LC_ALL=C git for-each-ref --format='%(refname)%09%(upstream:track)' refs/heads)
    set -l refs_status $status
    if test $refs_status -ne 0
        printf '%s\n' 'btd: unable to list local branches.' >&2
        return $refs_status
    end

    set -l branches
    for line in $refs
        set -l parts (string split -m 1 \t -- $line)
        if test (count $parts) -eq 2; and test "$parts[2]" = '[gone]'; and string match -qr '^refs/heads/.+$' -- "$parts[1]"
            set -a branches (string replace -r '^refs/heads/' '' -- "$parts[1]")
        end
    end

    if test (count $branches) -eq 0
        printf '%s\n' 'btd: no local branches with a gone upstream.' >&2
        return 0
    end

    printf '%s\n' $branches
    printf '%s' 'Delete these local branches with git branch -d? [y/N] ' >&2
    read -l -P '' response
    set -l read_status $status
    if test $read_status -ne 0
        printf '\n%s\n' 'btd: canceled; no branches deleted.' >&2
        return 1
    end
    set -l answer (string trim -- (string lower -- "$response"))
    switch "$answer"
        case y yes
            git branch -d -- $branches
            set -l branch_status $status
            return $branch_status
        case '*'
            printf '\n%s\n' 'btd: canceled; no branches deleted.' >&2
            return 1
    end
end

function bass
  set -l bash_args $argv
  if test "$bash_args[1]_" = '-d_'
    echo 'bass: debug mode is disabled' >&2
    return 2
  end

  set -l script_file (mktemp); or return 1
  if command -v python3 >/dev/null 2>&1
    command python3 -sS (dirname (status -f))/__bass.py $bash_args 3>$script_file
  else
    command python -sS (dirname (status -f))/__bass.py $bash_args 3>$script_file
  end
  set -l bass_status $status
  if test $bass_status -ne 0
    command rm -f -- $script_file
    return $bass_status
  end

  source $script_file
  set -l source_status $status
  command rm -f -- $script_file
  return $source_status
end

function __bass_usage
  echo "Usage: bass [-d] <bash-command>"
end

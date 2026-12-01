# zsh completion for az-vm (enveda/azure-vm-tools) and the az-ssh / az-scp wrappers
# in bin/work. The commands themselves are standalone; this file only adds completion.

# az-vm's name cache (written by any az-vm command that lists VMs). Reading it needs no
# network call, so completion stays instant.
_az_vm_cache_file="${XDG_CACHE_HOME:-$HOME/.cache}/az-vm/vms.json"

_az_vm_names() {
  [[ -f "$_az_vm_cache_file" ]] || return 0
  python3 -c 'import json,sys; print("\n".join(sorted({v["name"] for v in json.load(open(sys.argv[1]))["vms"]})))' \
    "$_az_vm_cache_file" 2>/dev/null
}

# Host completion for az-ssh/az-scp comes from the cache -- these VMs are in neither
# ~/.ssh/config nor known_hosts. The path is _ssh_hosts -> _combination -> _hosts, and
# _hosts honours the `hosts` style set below, so scp keeps its host: suffix and remote
# path completion. Assigns `reply` for `zstyle -e`, so it must not declare it local.
_az_vm_complete_hosts() {
  reply=(${(f)"$(_az_vm_names)"})
}

# `-e` re-evaluates per completion, so a rebuilt cache needs no shell reload.
zstyle -e ':completion:*:(az-ssh|az-scp):*' hosts '_az_vm_complete_hosts'

# Remote path completion (`az-scp host:<TAB>`) goes through _remote_files, which shells
# out to plain `ssh` -- there is no generated config for these VMs in ~/.ssh/config, so it
# silently returns nothing. Re-dispatch it through az-ssh instead.
#
# _remote_files passes the glob as a backslash-escaped `\*` that only survives because
# _call_program evals its argv, so the replacement has to keep that eval: hence the
# style's `-prefix` form, which prepends to the eval'd command rather than replacing it.
# The shim then drops the leading `ssh`.
_az_scp_remote_shim() {
  shift  # discard the literal `ssh` that _remote_files passes as the command

  # That same eval also expands a leading `~` against the *local* home, so a remote
  # `~/...` is sent as /Users/<me>/... and matches nothing. When the word being completed
  # really did start with `~`, put it back and let the remote shell expand it. Guarding on
  # $PREFIX keeps genuine local-looking remote paths untouched.
  if [[ $PREFIX == '~/'* && ${argv[-1]} == ${HOME}/* ]]; then
    argv[-1]="~/${argv[-1]#${HOME}/}"
  fi

  az-ssh "$@"
}
zstyle ':completion:*:az-scp:*:files' command '-_az_scp_remote_shim'

# az-vm: subcommands, then VM names where a command takes one.
_az_vm() {
  local -a commands job_commands
  commands=(
    'ls:your VMs with state and price'
    'status:power state, load, memory, jobs'
    'start:start a VM and wait for ssh'
    'stop:deallocate a VM'
    'doctor:check a running VM'
    'run:run a command or script'
    'job:start, follow and stop jobs'
    'ssh:interactive ssh'
    'scp:copy files'
    'rsync:rsync files'
  )
  job_commands=(start status tail wait kill)
  if (( CURRENT == 2 )); then
    _describe 'az-vm command' commands
    return
  fi
  case $words[2] in
    status|start|stop|doctor|run|ssh)
      (( CURRENT == 3 )) && compadd -- ${(f)"$(_az_vm_names)"}
      ;;
    job)
      if (( CURRENT == 3 )); then
        compadd -- $job_commands
      elif (( CURRENT == 4 )); then
        compadd -- ${(f)"$(_az_vm_names)"}
      fi
      ;;
    scp|rsync)
      compadd -S ':' -- ${(f)"$(_az_vm_names)"}
      _files
      ;;
  esac
}

# compinit is centralized in sheldon plugins.toml `__init_completion`. (Standalone users:
# source this file after compinit.) _ssh dispatches entirely on $service, so both wrappers
# need an explicit service name -- a bare `compdef _ssh az-ssh` matches no branch and
# completes nothing. There is no _scp function either; scp completion is a service inside
# _ssh.
compdef _ssh az-ssh=ssh
compdef _ssh az-scp=scp
compdef _az_vm az-vm

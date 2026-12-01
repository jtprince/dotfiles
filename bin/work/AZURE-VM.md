# Command-line tools for an Azure VM

The scripts that used to live here (`az-ssh`, `az-scp`, `vm-manage`) became the `az-vm`
command in [enveda/azure-vm-tools](https://github.com/enveda/azure-vm-tools). Its README
covers installation, daily use and troubleshooting. Install it with:

```sh
uv tool install azure-vm-tools --index-url https://pypi.enveda.io/simple/
az extension add --name ssh
az login
```

`az-ssh`, `az-scp` and `vm-manage` remain here as thin wrappers, so the old command names
still work:

| Old command | Runs |
| --- | --- |
| `az-ssh <vm> [cmd]` | `az-vm ssh <vm> [cmd]` (kitty's ssh kitten inside an interactive kitty window) |
| `az-scp <src> <vm>:<path>` | `az-vm scp <src> <vm>:<path>` |
| `vm-manage list` | `az-vm ls` (your VMs; `--all` for every VM) |
| `vm-manage start\|stop\|status [vm]` | `az-vm start\|stop\|status [vm]` (`stop` deallocates) |

`az-login`, which signs in and selects the dev or prod subscription, is unchanged.

`az-vm` also runs commands (`az-vm run`), copies with rsync (`az-vm rsync`), checks a VM's
readiness (`az-vm doctor`), and runs long jobs that survive a dropped connection
(`az-vm job start|status|tail|wait|kill`). The `enveda-azure-vm` plugin teaches Claude Code
to use it.

The default VM is `AZ_VM_DEFAULT`; `VM_MANAGE_DEFAULT_VM` still works through `vm-manage`.
Tab completion of VM names for `az-vm`, `az-ssh` and `az-scp` is in
[`az-ssh.zsh`](../../config/zsh/plugins/az-ssh.zsh).

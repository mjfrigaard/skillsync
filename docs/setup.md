# Run on a cloud VM (optional)

`skillsync` runs on your own machine by default, and [Get started](getting-started.md) covers that case. This page is for when your agent work runs on a cloud virtual machine (VM) instead, reached over SSH, such as an AWS EC2 instance or an Azure VM. `skillsync` needs three things on that machine: Python 3.10 or later, `git`, and read access to the hub repository. Nothing in the tool is specific to AWS or Azure, so the steps are the same on both.

This hub is public, so a VM can install it over HTTPS with no key: `uv tool install --python 3.12 "git+https://github.com/mjfrigaard/skillsync.git#subdirectory=tools/skillsync"`. The SSH steps below are for a hub kept in a private repository, such as an organization's copy.

## How the VM reaches the hub

Your GitHub key stays on your laptop. The VM borrows it through the forwarded SSH agent to read the hub, as the diagram below shows:

```mermaid
%%{init: {'theme': 'base', 'themeVariables': { 'fontFamily': 'monospace', 'darkMode':false}}}%%

flowchart TD
    dev(["Your laptop<br>SSH key"]) -->|"i. ssh -A"| vm["Cloud VM<br>AWS or Azure"]
    vm -->|"ii. git over SSH"| gh[("Hub repo<br>on GitHub")]
    vm -->|"iii. run"| sync("<code>skillsync sync</code>")
    sync --> proj[\"Project on the VM<br><code>.agents/</code> + lockfile"\]

    style dev fill:#dfdfde,color:#000000
    style vm fill:#FFFFFF,color:#000000,stroke:#333
    style gh fill:#b3cde0,color:#000000
    style sync fill:#4CBB9D,color:#FFFFFF
    style proj fill:#FFFFFF,color:#000000,stroke:#333
```

## Steps

1. Connect with agent forwarding, then confirm GitHub sees your key:

    ```bash
    ssh -A user@vm-host
    ssh -T git@github.com
    ```

2. Install `uv` on the VM, then install `skillsync` as a tool in its own environment:

    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    uv tool install --python 3.12 \
      "git+ssh://git@github.com/mjfrigaard/skillsync.git#subdirectory=tools/skillsync"
    ```

    To use pyenv instead, build a virtual environment from a pyenv Python:

    ```bash
    pyenv install 3.12
    pyenv shell 3.12
    python -m venv ~/.venvs/skillsync
    ~/.venvs/skillsync/bin/pip install \
      "git+ssh://git@github.com/mjfrigaard/skillsync.git#subdirectory=tools/skillsync"
    ```

3. Point the project's manifest at the hub over SSH with `source: git@github.com:mjfrigaard/skillsync.git`.
4. Export each model endpoint the manifest names (for example `CODER_ENDPOINT`) in the shell profile or from the cloud's secret store. Keep endpoints out of the manifest.
5. Run `skillsync sync`, then `skillsync status` to confirm the project reports `Synced`.

## Shared VMs and open questions

Agent forwarding suits a VM you use alone. On a shared VM, anyone with root can use a forwarded agent, so give the hub a read only deploy key for that VM instead.

Two questions remain open:

* Should VMs be reached through AWS Systems Manager Session Manager or Azure Bastion rather than an open SSH port?
* Should the VM image ship with `skillsync` installed?

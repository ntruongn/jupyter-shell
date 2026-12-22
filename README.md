# jupyter-shell

[Tiếng Việt](README.vi.md) · Version 0.2.1 · Python 3.10+

Run a shell command or resume an interactive terminal on a Jupyter server from your local command line. The client uses Jupyter’s Terminal API and WebSocket connection. You do not need SSH access or a separate service on the remote machine.

```sh
jupyter-shell -url https://jupyter.example.com whoami
jupyter-shell -url https://jupyter.example.com -c 'pwd && ls -lah'
jupyter-shell -url https://jupyter.example.com -term 1
```

Replace the example host with your server. Enter your API token at the hidden prompt. The last example assumes terminal `1` already exists.

## Requirements

- **Local machine** — Python 3.10 or later and pip. Installation pulls in `websockets>=16,<17`.
- **Remote server** — a running Jupyter Server with terminals enabled, a valid token authorized for terminals, and a POSIX shell with `sh` and `stty` for single commands.
- **Network** — the server and any reverse proxy must accept REST requests and WebSocket upgrades. Browser-only SSO and password login are unsupported.

Commands run under the Jupyter terminal account. On systems with remote kernels, that may be a different machine or environment from the notebook kernel.

## Installation

Install Git and make sure `git --version` works in your terminal. If you use a virtual environment, activate it before running the commands below.

### Install directly from GitHub (recommended)

**Windows (PowerShell)**

```powershell
py -m pip install git+https://github.com/ntruongn/jupyter-shell.git
```

**Linux and macOS**

```bash
python3 -m pip install git+https://github.com/ntruongn/jupyter-shell.git
```

### Update to the latest version

Run this command in the same Python environment you used for installation. It reinstalls the latest code from GitHub even if the package version has stayed the same.

```bash
pip install --upgrade --force-reinstall git+https://github.com/ntruongn/jupyter-shell.git
```

### Install from source

```bash
git clone https://github.com/ntruongn/jupyter-shell.git
cd jupyter-shell
pip install .
```

### Development installation

If you plan to edit the code, use an editable install in the cloned `jupyter-shell` directory in place of `pip install .`. Changes to `jupyter_shell.py` take effect the next time you run the command.

```bash
pip install -e .
```

### Verify installation

```bash
jupyter-shell --help
```

If the command is missing from your PATH, run the module with the same Python interpreter you used for installation.

**Windows (PowerShell)**

```powershell
py -m jupyter_shell --help
```

**Linux and macOS**

```bash
python3 -m jupyter_shell --help
```

## Choose the server URL

| Browser address | Value for `-url` |
| --- | --- |
| `https://jupyter.example.com/lab` | `https://jupyter.example.com` |
| `https://hub.example.com/user/alex/lab/tree/demo.ipynb` | `https://hub.example.com/user/alex/` |
| `https://example.com/research/lab` | `https://example.com/research/` |
| `http://localhost:8888/lab` | `http://localhost:8888` |

Keep the deployment prefix, including the user server path on JupyterHub. A trailing `/lab` is removed automatically. Remove notebook paths, credentials, query strings and fragments. Do not paste a login link containing a token.

Set the URL for the current shell to avoid repeating it.

**PowerShell**

```powershell
$env:JUPYTER_URL = "https://jupyter.example.com"
```

**Bash or Zsh**

```sh
export JUPYTER_URL="https://jupyter.example.com"
```

## Run commands

### Run once and return

```sh
jupyter-shell whoami
jupyter-shell ls -lah
jupyter-shell -c 'cd /tmp && pwd'
jupyter-shell -c 'printf "%s\\n" "$HOME"'
```

Put client options before the command. Use `-c` with single quotes for pipelines, wildcards and remote variables so the local shell leaves them intact.

Each invocation creates a fresh terminal, runs `sh -c` with standard input closed, and requests terminal cleanup. The terminal merges remote stdout and stderr. The client returns the remote exit code. Check `$LASTEXITCODE` in PowerShell or `$?` in Bash immediately after the command.

### Keep a session

```sh
jupyter-shell
```

Note the terminal name printed at startup. Change directories or activate an environment in that shell. Press **Ctrl+]** to detach. From your local prompt, list sessions and reconnect using the actual name.

```sh
jupyter-shell --list
jupyter-shell -term 1
```

Type `exit` in the remote shell to close it for all attached clients. Server idle policies and sandbox restarts can end detached sessions. Use interactive mode for programs that need keyboard input. A terminal session does not share notebook variables or write cells to an ipynb file.

## CLI reference

| Option | Purpose |
| --- | --- |
| `-url`, `--url` | Server base URL. Falls back to `JUPYTER_URL`, then a prompt. |
| `-token`, `--token` | API token. Prefer the hidden prompt to avoid shell history exposure. |
| `--list` | List terminal names and activity as JSON. |
| `-term NAME`, `--term NAME`, `--attach NAME` | Connect to an existing terminal. |
| `-c CODE`, `--command CODE` | Run a shell expression once. |
| `--allow-http-lan` | Permit unencrypted HTTP to an RFC 1918 IPv4 address or a hostname whose IPv4 addresses are all private (e.g. `master.iec`). |
| `-h`, `--help` | Show usage. |

Choose one mode per invocation. Omit the mode and command to open a new interactive terminal.

## Protect your token

- Use HTTPS with a trusted certificate. The client then uses WSS for terminal traffic. HTTP is allowed by default only for loopback. The LAN override leaves the token, commands and output readable on the network.
- Token precedence is command-line option, then `JUPYTER_TOKEN`, then a hidden prompt. For automation, inject the variable through a secret manager. Check the destination before switching servers with a token set.
- Keep tokens out of source files, command history, screenshots and issue reports. Revoke exposed tokens. The client does not load .env files automatically.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Command not found | Use the full executable path above. The Python module uses an underscore, `jupyter_shell`. |
| HTTP 302 or HTML login page | Check the user server URL and whether the proxy permits token authentication. The client does not follow login redirects. |
| HTTP 401 or 403 | Check token validity and terminal permissions. |
| HTTP 404 | Verify the URL prefix, terminal extension and terminal name. |
| TLS certificate error | Use the hostname on the certificate and a trusted CA. |
| Terminal created but no prompt | Check the proxy’s WebSocket support. Use `--list` before opening another session. |

When reporting a problem, include the client version, local OS, Python version and sanitized error output. Replace internal hosts, ports, user paths and credentials with placeholders.

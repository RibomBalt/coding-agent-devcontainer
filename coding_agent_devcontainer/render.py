import re
from pathlib import Path

from .constants import BASE_IMAGE, MANAGED_CONTAINER_LABEL
from .features import get_feature
from .ports import BASE_PORTS

_COMMON_ENV = {
    "NODE_OPTIONS": "--max-old-space-size=4096",
    "POWERLEVEL9K_DISABLE_GITSTATUS": "true",
    "HTTP_PROXY": "http://host.docker.internal:7890",
    "HTTPS_PROXY": "http://host.docker.internal:7890",
    "NO_PROXY": "localhost,127.0.0.1,host.docker.internal",
    "http_proxy": "http://host.docker.internal:7890",
    "https_proxy": "http://host.docker.internal:7890",
    "no_proxy": "localhost,127.0.0.1,host.docker.internal",
}

# Runtime-injected environment (not baked into the image). Keep secrets and
# non-static values here to avoid buildkit lint warnings (SecretsUsedInArgOrEnv).
_REMOTE_ENV = {
    "OPENCODE_SERVER_USERNAME": "${localEnv:OPENCODE_SERVER_USERNAME}",
    "OPENCODE_SERVER_PASSWORD": "${localEnv:OPENCODE_SERVER_PASSWORD}",
    "DEVCONTAINER_OPCD_PORT": "${localEnv:DEVCONTAINER_OPCD_PORT}",
}

_GPU_ENV = {
    "NVIDIA_VISIBLE_DEVICES": "all",
    "NVIDIA_DRIVER_CAPABILITIES": "compute,utility",
}

_PLAYWRIGHT_ENV = {
    "PLAYWRIGHT_BROWSERS_PATH": "/ms-playwright",
}

_CUSTOMIZATIONS = {
    "vscode": {
        "extensions": [
            "dbaeumer.vscode-eslint",
            "esbenp.prettier-vscode",
            "eamodio.gitlens",
            "charliermarsh.ruff",
            "ms-python.python",
            "ms-python.vscode-pylance",
        ],
        "settings": {
            "editor.formatOnSave": True,
            "[python]": {
                "editor.defaultFormatter": "charliermarsh.ruff",
            },
            "editor.defaultFormatter": "esbenp.prettier-vscode",
            "editor.codeActionsOnSave": {
                "source.fixAll.eslint": "explicit",
            },
            "terminal.integrated.defaultProfile.linux": "zsh",
            "terminal.integrated.profiles.linux": {
                "bash": {
                    "path": "bash",
                    "icon": "terminal-bash",
                },
                "zsh": {
                    "path": "zsh",
                },
            },
        },
    }
}

_MOUNTS = [
    "source=devcontainer-bashhistory-${devcontainerId},target=/commandhistory,type=volume",
    "source=${env:HOME}/.ssh/id_ed25519.pub,target=/ssh-auth-key.pub,type=bind,readonly",
    "source=devcontainer-ssh-hostkey,target=/home/node/.ssh/host_ssh_key,type=volume",
    "source=devcontainer-pnpm-home,target=/usr/local/share/pnpm-global,type=volume",
    "source=devcontainer-uv-cache,target=/home/node/.cache/uv,type=volume",
]

_POST_START_COMMAND = "/home/node/.local/bin/init-ssh.sh"
_POST_CREATE_COMMAND = (
    "if [ -f \"$HOME/.zshrc\" ]; then "
    "sed -i 's/^export TERM=xterm$/export TERM=\"${TERM:-xterm}\"/' \"$HOME/.zshrc\"; "
    "fi"
)

_LARK_CHANNEL_VOLUME_PREFIX = "lark-channel-"
_LARK_CHANNEL_VOLUME_MAX_LENGTH = 255


def _lark_channel_volume_source(workspace_basename: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", workspace_basename.lower()).strip("-")
    if not slug:
        slug = "workspace"
    max_slug_length = _LARK_CHANNEL_VOLUME_MAX_LENGTH - len(
        _LARK_CHANNEL_VOLUME_PREFIX
    )
    slug = slug[:max_slug_length].rstrip("-") or "workspace"
    return f"{_LARK_CHANNEL_VOLUME_PREFIX}{slug}"


def _port_mappings(selected: list[str]):
    mappings = list(BASE_PORTS)
    for feature_id in selected:
        feature = get_feature(feature_id)
        if feature is not None:
            mappings.extend(feature.ports)
    seen_envs = set()
    for mapping in mappings:
        if mapping.env in seen_envs:
            raise ValueError(f"duplicate port environment name: {mapping.env}")
        seen_envs.add(mapping.env)
    return mappings


def _remote_env(selected: list[str]) -> dict[str, str]:
    remote_env = dict(_REMOTE_ENV)
    if "opencode" not in selected:
        remote_env.pop("DEVCONTAINER_OPCD_PORT", None)
    return remote_env


def workspace_mount_spec(target: str) -> str:
    """Build the bind-mount specification for a workspace target."""
    if not target.startswith("/") or target == "/" or "," in target:
        raise ValueError(
            "workspace mount target must be an absolute path other than / without commas"
        )
    return (
        f"source=${{localWorkspaceFolder}},target={target},"
        "type=bind,consistency=delegated"
    )


def render_devcontainer(
    selected: list[str],
    gpu: bool,
    feature_options: dict[str, dict] | None = None,
    workspace_path: str | Path | None = None,
) -> dict:
    """Build the full devcontainer.json dict for a project.

    Args:
        selected: ids of the optional features to enable.
        gpu: whether to enable GPU support.
        feature_options: optional feature option values keyed by feature id.
        workspace_path: host project path used to derive the default container path.
    """
    features: dict[str, dict] = {}
    for feature_id in selected:
        feature = get_feature(feature_id)
        if feature is not None:
            features[feature.reference] = dict((feature_options or {}).get(feature_id, {}))

    run_args = [
        "--cap-add=NET_ADMIN",
        "--cap-add=NET_RAW",
        f"--label={MANAGED_CONTAINER_LABEL}=true",
    ]
    if gpu:
        run_args.append("--gpus=all")

    container_env = dict(_COMMON_ENV)
    if gpu:
        container_env.update(_GPU_ENV)
    if "playwright" in selected:
        container_env.update(_PLAYWRIGHT_ENV)

    project_path = Path(workspace_path or Path.cwd()).resolve()
    project_basename = project_path.name or "workspace"
    workspace_folder = f"/workspace/{project_basename}"
    workspace_mount = workspace_mount_spec(workspace_folder)
    mounts = list(_MOUNTS)
    if "lark-channel" in selected:
        volume_source = _lark_channel_volume_source(project_basename)
        mounts.append(
            f"source={volume_source},target=/home/node/.lark-channel,type=volume"
        )

    return {
        "name": "OpenCode Sandbox",
        "image": BASE_IMAGE,
        "features": features,
        "runArgs": run_args,
        "customizations": _CUSTOMIZATIONS,
        "appPort": [mapping.render() for mapping in _port_mappings(selected)],
        "remoteUser": "node",
        "mounts": mounts,
        "containerEnv": container_env,
        "remoteEnv": _remote_env(selected),
        "workspaceMount": workspace_mount,
        "workspaceFolder": workspace_folder,
        "postCreateCommand": _POST_CREATE_COMMAND,
        "postStartCommand": _POST_START_COMMAND,
        "waitFor": "postStartCommand",
    }

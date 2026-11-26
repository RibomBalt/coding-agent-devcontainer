from pathlib import Path

from coding_agent_devcontainer.render import render_devcontainer


def test_render_adds_normalized_lark_channel_volume(tmp_path: Path) -> None:
    workspace = tmp_path / "My Project__API"

    rendered = render_devcontainer(
        ["lark-channel"], gpu=False, workspace_path=workspace
    )

    assert (
        "source=lark-channel-my-project-api,target=/home/node/.lark-channel,type=volume"
        in rendered["mounts"]
    )


def test_render_omits_lark_channel_volume_when_unselected(tmp_path: Path) -> None:
    rendered = render_devcontainer([], gpu=False, workspace_path=tmp_path / "sample")

    assert not any("lark-channel-" in mount for mount in rendered["mounts"])


def test_lark_channel_volume_name_falls_back_for_empty_slug() -> None:
    rendered = render_devcontainer(["lark-channel"], gpu=False, workspace_path="/")

    assert (
        "source=lark-channel-workspace,target=/home/node/.lark-channel,type=volume"
        in rendered["mounts"]
    )


def test_lark_channel_volume_name_respects_docker_limit(tmp_path: Path) -> None:
    workspace = tmp_path / ("a" * 300)

    rendered = render_devcontainer(
        ["lark-channel"], gpu=False, workspace_path=workspace
    )
    mount = next(mount for mount in rendered["mounts"] if "lark-channel-" in mount)
    source = mount.removeprefix("source=").split(",", maxsplit=1)[0]

    assert len(source) <= 255


def test_lark_channel_volume_name_reuses_same_basename(tmp_path: Path) -> None:
    first = render_devcontainer(
        ["lark-channel"], gpu=False, workspace_path=tmp_path / "one" / "Shared Project"
    )
    second = render_devcontainer(
        ["lark-channel"], gpu=False, workspace_path=tmp_path / "two" / "Shared Project"
    )

    first_mount = next(mount for mount in first["mounts"] if "lark-channel-" in mount)
    second_mount = next(mount for mount in second["mounts"] if "lark-channel-" in mount)
    assert first_mount == second_mount

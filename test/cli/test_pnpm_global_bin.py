from pathlib import Path

GLOBAL_BIN_CONFIG = "PNPM_CONFIG_GLOBAL_BIN_DIR"


def test_base_image_pins_pnpm_global_bin_directory() -> None:
    dockerfile = Path("image/Dockerfile-base").read_text()

    assert "ENV PNPM_CONFIG_GLOBAL_BIN_DIR=$PNPM_HOME/bin" in dockerfile
    assert "ENV PATH=$PNPM_HOME/bin:$NPM_CONFIG_PREFIX/bin:$PATH" in dockerfile


def test_every_pnpm_global_install_overrides_persisted_bin_directory() -> None:
    source_files = [*Path("src").rglob("*.json"), *Path("src").rglob("*.sh")]
    install_sites = []

    for path in source_files:
        content = path.read_text()
        install_index = content.find("pnpm add -g")
        if install_index == -1:
            continue

        install_sites.append(path)
        assert GLOBAL_BIN_CONFIG in content[:install_index], (
            f"{path} must set {GLOBAL_BIN_CONFIG} before pnpm add -g"
        )

    assert install_sites, "expected to find at least one pnpm global install"

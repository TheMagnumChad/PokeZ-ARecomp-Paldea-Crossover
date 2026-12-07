"""Use the launcher's read-only game folder checks in local staging scripts."""
import argparse
import importlib.util
import json
from pathlib import Path


def load_game_paths(config_path, launcher_root):
    """Return validated (ZaGame, SvGame) records without opening or building a game."""
    launcher_root = Path(launcher_root).resolve()
    validator = launcher_root / 'tools/crossover_game_paths.py'
    spec = importlib.util.spec_from_file_location('_ay_crossover_game_paths', validator)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config = json.loads(Path(config_path).read_text(encoding='utf-8-sig'))
    if not isinstance(config, dict):
        raise ValueError('The launcher configuration must contain a JSON object.')
    data_root = module.configured_path(config, 'data_root')
    return module.validate_pair(config, data_root, launcher_root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--launcher-root', type=Path, required=True)
    args = parser.parse_args()
    try:
        _, sv = load_game_paths(args.config, args.launcher_root)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(1, f'Game folders: {error}\n')
    print(f'Validated Z-A 2.0.2 and {sv.edition.title()} 4.0.0 with their DLC.')


if __name__ == '__main__':
    main()

"""Entry point: launch GUI or CLI."""

from __future__ import annotations

import sys

from .cli import main as cli_main


def launch_gui() -> int:
    from .gui import main as gui_main
    gui_main()
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if "--gui" in argv or not argv:
        # Default to GUI when no subcommand given
        return launch_gui()
    return cli_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())

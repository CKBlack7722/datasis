from __future__ import annotations

import sys
from pathlib import Path
from typing import Sequence


def is_cli_invocation(argv: Sequence[str] | None = None, executable: str | None = None) -> bool:
    arguments = list(sys.argv[1:] if argv is None else argv)
    executable_name = Path(executable or sys.executable).stem.casefold()
    return executable_name == "datasis-cli" or "--cli" in arguments


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    if is_cli_invocation(arguments):
        arguments = [argument for argument in arguments if argument != "--cli"]
        from run_checks import main as cli_main

        return cli_main(arguments)

    from datasis_app import main as app_main

    return app_main()


if __name__ == "__main__":
    raise SystemExit(main())

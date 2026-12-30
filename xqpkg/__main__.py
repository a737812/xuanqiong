"""xqpkg 的包装入口：python3 -m xqpkg ..."""

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())

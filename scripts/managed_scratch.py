"""Print the managed scratch parent for the Makefile."""

import sys

from sovereign_agent.managed_paths import scratch_directory

if __name__ == "__main__":
    try:
        print(scratch_directory())
    except (OSError, ValueError) as error:
        sys.exit(f"Sovereign Agent scratch: {error}")

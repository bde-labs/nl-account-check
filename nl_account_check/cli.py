"""Command line interface."""

import json
import os
import sys

from nl_account_check.account import judge

HELP = "nl-account-check checks one saved Dutch account number.\n\nusage: nl-account-check <file>\n"
USAGE = "usage: nl-account-check <file>"


def main():
    args = sys.argv[1:]
    if args in (["-h"], ["--help"]):
        sys.stdout.write(HELP)
        return 0
    if len(args) != 1 or (args[0].startswith("-") and args[0] != "-"):
        suffix = " " + json.dumps(" ".join(args))[1:-1] if args else ""
        sys.stderr.write(USAGE + suffix + "\n")
        return 2
    try:
        fd = os.open(args[0], os.O_RDONLY)
        try:
            data = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        sys.stdout.write("error unreadable\n")
        return 1
    status, output = judge(data)
    sys.stdout.write(output)
    return status


if __name__ == "__main__":
    sys.exit(main())

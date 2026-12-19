"""Check one saved Australian Business Number."""

import errno
import os
import stat
import sys

USAGE = "usage: abn-check <file>\n"
HELP = USAGE + "Check one saved Australian Business Number.\n"
WEIGHTS = (10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19)


def error(code: str) -> tuple[int, str, str]:
    return 1, "error " + code + "\n", ""


def is_multiple_of_89(total: int) -> bool:
    if total < 0:
        total = -total
    return total % 89 == 0


def is_no_follow_error(exc: OSError) -> bool:
    return exc.errno == errno.ELOOP


def evaluate(raw: bytes) -> tuple[int, str, str]:
    if len(raw) > 64:
        return error("too-large")
    if raw.endswith(b"\n"):
        raw = raw[:-1]
    if any(byte != 32 and not 48 <= byte <= 57 for byte in raw):
        return error("bad-char")
    if b" " in raw:
        groups = raw.split(b" ")
        if [len(group) for group in groups] != [2, 3, 3, 3]:
            return error("bad-char")
        raw = b"".join(groups)
    if len(raw) != 11:
        return error("bad-length")
    digits = raw.decode("ascii")
    values = [int(digit) for digit in digits]
    values[0] -= 1
    if not is_multiple_of_89(sum(value * weight for value, weight in zip(values, WEIGHTS))):
        return error("bad-check")
    return 0, "abn " + digits + "\n", ""


def read_file(path: str) -> tuple[int, str, str]:
    try:
        mode = os.lstat(path).st_mode
        if stat.S_ISLNK(mode):
            return error("symlink")
        if not stat.S_ISREG(mode):
            return error("unreadable")
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        except OSError as exc:
            if is_no_follow_error(exc):
                return error("symlink")
            raise
        try:
            raw = os.read(fd, 65)
        finally:
            os.close(fd)
    except OSError:
        return error("unreadable")
    return evaluate(raw)


def main(argv: "list[str] | None" = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if len(argv) == 1 and argv[0] in ("-h", "--help"):
        result = (0, HELP, "")
    elif len(argv) != 1 or (argv[0].startswith("-") and argv[0] != "-"):
        result = (2, "", USAGE)
    else:
        result = read_file(argv[0])
    code, stdout, stderr = result
    sys.stdout.write(stdout)
    sys.stderr.write(stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())

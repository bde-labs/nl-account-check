"""Judge a saved account number without accessing the filesystem."""


def judge(data: bytes):
    if len(data) > 64:
        return 1, "error too-large\n"
    if data.endswith(b"\n"):
        data = data[:-1]
    if any(not (48 <= byte <= 57 or byte in (32, 45, 46)) for byte in data):
        return 1, "error bad-char\n"
    digits = bytes(byte for byte in data if 48 <= byte <= 57)
    if not digits or len(digits) > 10:
        return 1, "error bad-length\n"
    if len(digits) <= 7:
        return 1, "error bad-type\n"
    digits = digits.rjust(10, b"0")
    if digits.startswith(b"000"):
        return 1, "error bad-type\n"
    if sum((byte - 48) * weight for weight, byte in enumerate(reversed(digits), 1)) % 11:
        return 1, "error bad-check\n"
    return 0, "nl-account-check " + digits.decode("ascii") + "\n"

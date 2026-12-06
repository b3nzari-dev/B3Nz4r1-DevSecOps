"""Escape terminal control and format characters in untrusted output."""

import sys
import unicodedata

MAX_OUTPUT_BYTES = 1024 * 1024


def sanitize(text: str) -> str:
    output = []
    for char in text:
        if char in ("\n", "\t"):
            output.append(char)
            continue

        if unicodedata.category(char) in {"Cc", "Cf", "Cs", "Zl", "Zp"}:
            code = ord(char)
            if code <= 0xFF:
                output.append(f"\\x{code:02x}")
            elif code <= 0xFFFF:
                output.append(f"\\u{code:04x}")
            else:
                output.append(f"\\U{code:08x}")
        else:
            output.append(char)
    return "".join(output)


def main() -> int:
    data = bytearray()
    truncated = False

    while True:
        chunk = sys.stdin.buffer.read(65536)
        if not chunk:
            break
        remaining = MAX_OUTPUT_BYTES - len(data)
        if remaining > 0:
            data.extend(chunk[:remaining])
        if len(chunk) > remaining:
            truncated = True

    sys.stdout.write(sanitize(data.decode("utf-8", errors="replace")))
    if truncated:
        sys.stdout.write("\n[HOF-DST: output truncated after 1 MiB]\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

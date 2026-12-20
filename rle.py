"""A small, dependency-free, byte-oriented run-length codec."""
import argparse
import sys
from pathlib import Path

MAGIC = b"RLE1"
CHUNK = 64 * 1024


def compress(source, target):
    """Read a binary stream and emit (count, byte) pairs."""
    target.write(MAGIC)
    last = None
    count = 0
    pairs = bytearray()
    while block := source.read(CHUNK):
        for value in block:
            if value == last and count < 255:
                count += 1
            else:
                if count:
                    pairs.extend((count, last))
                last, count = value, 1
        target.write(pairs)
        pairs.clear()
    if count:
        target.write(bytes((count, last)))


def decompress(source, target, max_output=None):
    """Restore a binary stream; reject malformed pairs and excess output."""
    if source.read(len(MAGIC)) != MAGIC:
        raise ValueError("RLE1 헤더가 올바르지 않습니다.")
    total = 0
    carry = b""
    while block := source.read(CHUNK):
        pairs = carry + block
        end = len(pairs) & ~1
        carry = pairs[end:]
        output = bytearray()
        for offset in range(0, end, 2):
            count, value = pairs[offset:offset + 2]
            if count == 0:
                raise ValueError("반복 횟수는 1 이상이어야 합니다.")
            total += count
            if max_output is not None and total > max_output:
                raise ValueError("설정한 복원 크기 한도를 넘었습니다.")
            output.extend(bytes((value,)) * count)
            if len(output) >= CHUNK:
                target.write(output)
                output.clear()
        target.write(output)
    if carry:
        raise ValueError("마지막 반복 쌍이 잘렸습니다.")


def main(argv=None):
    parser = argparse.ArgumentParser(description="파일을 RLE1 형식으로 압축하거나 복원합니다.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("compress", "압축"), ("decompress", "복원")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("source", type=Path)
        command.add_argument("target", type=Path)
        if name == "decompress":
            command.add_argument("--max-output", type=int, metavar="BYTES", help="최대 복원 바이트 수")
    args = parser.parse_args(argv)
    limit = getattr(args, "max_output", None)
    if limit is not None and limit < 0:
        parser.error("--max-output은 0 이상이어야 합니다.")
    created = False
    try:
        with args.source.open("rb") as source:
            # 'xb' refuses to overwrite any existing file, including the input.
            with args.target.open("xb") as target:
                created = True
                if args.command == "compress":
                    compress(source, target)
                else:
                    decompress(source, target, max_output=limit)
    except (OSError, ValueError, KeyboardInterrupt) as error:
        if created:
            try:
                args.target.unlink()
            except OSError as cleanup_error:
                print(f"불완전한 출력 파일을 지우지 못했습니다: {cleanup_error}", file=sys.stderr)
        print(f"오류: {error or '작업이 중단되었습니다.'}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

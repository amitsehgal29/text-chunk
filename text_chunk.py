#!/usr/bin/env python3
"""text-chunk: split a document into overlapping chunks for indexing.

Standard library only. Words are the unit. Each chunk holds up to --size
words and shares --overlap words with the previous chunk. With
--snap sentence or --snap paragraph, a cut that falls mid-unit is moved
back to the last boundary inside the chunk, as long as the chunk keeps
at least half of --size words. A JSON summary is printed to stderr.
"""
import argparse
import json
import re
import sys


SENTENCE_END = re.compile(r"[.!?]$")


def split_words(text):
    return text.split()


def paragraph_spans(text):
    """Return (start_word, end_word) spans for blank-line separated paragraphs."""
    spans = []
    word_index = 0
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        count = len(block.split())
        if count == 0:
            continue
        spans.append((word_index, word_index + count))
        word_index += count
    return spans


def sentence_end_indexes(words):
    """Word indexes (exclusive ends) where a sentence finishes."""
    ends = []
    for index, word in enumerate(words):
        stripped = word.rstrip("\"')")
        if SENTENCE_END.search(stripped):
            ends.append(index + 1)
    return ends


def paragraph_end_indexes(text, words):
    ends = [end for _start, end in paragraph_spans(text)]
    if words and (not ends or ends[-1] != len(words)):
        ends.append(len(words))
    return ends


def snap_end(start, tentative_end, boundaries, size, total):
    if tentative_end >= total:
        return total
    floor = start + max(1, size // 2)
    candidates = [b for b in boundaries if floor <= b < tentative_end and b > start]
    if not candidates:
        return tentative_end
    return candidates[-1]


def chunk_words(words, size, overlap, boundaries=None):
    if size < 1:
        raise ValueError("--size must be >= 1")
    if overlap < 0:
        raise ValueError("--overlap must be >= 0")
    if overlap >= size:
        raise ValueError("--overlap must be smaller than --size")
    total = len(words)
    chunks = []
    start = 0
    previous_end = 0
    while start < total:
        tentative_end = min(start + size, total)
        if boundaries:
            end = snap_end(start, tentative_end, boundaries, size, total)
        else:
            end = tentative_end
        if end <= start:
            end = min(start + size, total)
        piece = words[start:end]
        if chunks:
            shared = max(0, previous_end - start)
        else:
            shared = 0
        chunks.append({
            "chunk": len(chunks) + 1,
            "start_word": start,
            "end_word": end,
            "words": len(piece),
            "chars": len(" ".join(piece)),
            "overlap_words": shared,
            "text": " ".join(piece),
        })
        previous_end = end
        if end >= total:
            break
        next_start = end - overlap
        if next_start <= start:
            next_start = start + 1
        start = next_start
    return chunks


def preview(text, width=48):
    flat = " ".join(text.split())
    if len(flat) <= width:
        return flat
    return flat[: width - 3].rstrip() + "..."


def load_text(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def render_table(rows, columns):
    if not rows:
        return ""
    labels = [col[0] for col in columns]
    getters = [col[1] for col in columns]
    str_rows = []
    widths = [len(label) for label in labels]
    for row in rows:
        values = [str(getter(row)) for getter in getters]
        str_rows.append(values)
        for index, value in enumerate(values):
            if len(value) > widths[index]:
                widths[index] = len(value)
    header = "  ".join(label.ljust(widths[i]) for i, label in enumerate(labels))
    lines = [header]
    for values in str_rows:
        lines.append("  ".join(value.ljust(widths[i]) for i, value in enumerate(values)))
    return "\n".join(lines)


def table_columns():
    return [
        ("chunk", lambda r: str(r["chunk"])),
        ("start_word", lambda r: str(r["start_word"])),
        ("end_word", lambda r: str(r["end_word"])),
        ("words", lambda r: str(r["words"])),
        ("chars", lambda r: str(r["chars"])),
        ("overlap_words", lambda r: str(r["overlap_words"])),
        ("preview", lambda r: preview(r["text"])),
    ]


def build_parser():
    parser = argparse.ArgumentParser(
        description="Split a document into overlapping chunks for indexing."
    )
    parser.add_argument("document", help="text or markdown file to split")
    parser.add_argument(
        "--size",
        type=int,
        default=80,
        help="maximum words per chunk (default: 80)",
    )
    parser.add_argument(
        "--overlap",
        type=int,
        default=15,
        help="words shared with the previous chunk (default: 15)",
    )
    parser.add_argument(
        "--snap",
        choices=("none", "sentence", "paragraph"),
        default="none",
        help="move a mid-unit cut back to a sentence or paragraph boundary",
    )
    parser.add_argument(
        "--jsonl",
        action="store_true",
        help="write one JSON object per chunk instead of a table",
    )
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        text = load_text(args.document)
        words = split_words(text)
        if args.snap == "sentence":
            boundaries = sentence_end_indexes(words)
        elif args.snap == "paragraph":
            boundaries = paragraph_end_indexes(text, words)
        else:
            boundaries = None
        chunks = chunk_words(words, args.size, args.overlap, boundaries)
    except (OSError, ValueError) as exc:
        sys.stderr.write("error: %s\n" % exc)
        return 2

    summary = {
        "document": args.document,
        "words": len(words),
        "chars": len(text),
        "size": args.size,
        "overlap": args.overlap,
        "snap": args.snap,
        "chunks": len(chunks),
        "ok": True,
    }
    sys.stderr.write(json.dumps(summary, indent=2) + "\n")

    if not chunks:
        sys.stdout.write("no text found\n")
    elif args.jsonl:
        for chunk in chunks:
            record = {
                "chunk": chunk["chunk"],
                "start_word": chunk["start_word"],
                "end_word": chunk["end_word"],
                "words": chunk["words"],
                "chars": chunk["chars"],
                "overlap_words": chunk["overlap_words"],
                "text": chunk["text"],
            }
            sys.stdout.write(json.dumps(record, ensure_ascii=False) + "\n")
    else:
        table = render_table(chunks, table_columns())
        sys.stdout.write(table + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

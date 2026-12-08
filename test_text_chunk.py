#!/usr/bin/env python3
import io
import json
import os
import tempfile
import unittest

import text_chunk as tc


SAMPLES = os.path.join(os.path.dirname(__file__), "samples")
DOC = os.path.join(SAMPLES, "handbook.md")


def run_main(argv):
    stdout = io.StringIO()
    stderr = io.StringIO()
    old_out, old_err = tc.sys.stdout, tc.sys.stderr
    tc.sys.stdout, tc.sys.stderr = stdout, stderr
    try:
        code = tc.main(argv)
    finally:
        tc.sys.stdout, tc.sys.stderr = old_out, old_err
    err = stderr.getvalue()
    out = stdout.getvalue()
    summary = json.loads(err) if err.strip().startswith("{") else None
    return code, summary, out, err


class ChunkTests(unittest.TestCase):
    def test_fixed_windows_overlap(self):
        words = ["w%02d" % i for i in range(20)]
        chunks = tc.chunk_words(words, size=8, overlap=2)
        ranges = [(c["start_word"], c["end_word"], c["overlap_words"]) for c in chunks]
        self.assertEqual(
            ranges,
            [
                (0, 8, 0),
                (6, 14, 2),
                (12, 20, 2),
            ],
        )

    def test_overlap_must_be_smaller_than_size(self):
        with self.assertRaises(ValueError):
            tc.chunk_words(["a", "b"], size=4, overlap=4)

    def test_paragraph_snap_lands_on_paragraph_ends(self):
        with open(DOC, encoding="utf-8") as handle:
            text = handle.read()
        words = tc.split_words(text)
        boundaries = tc.paragraph_end_indexes(text, words)
        chunks = tc.chunk_words(words, size=60, overlap=12, boundaries=boundaries)
        ends = [c["end_word"] for c in chunks]
        # Every chunk except possibly none should end on a paragraph boundary
        # when a boundary exists in the allowed window.
        for end in ends:
            self.assertIn(end, boundaries)
        self.assertEqual(ends, [54, 102, 150, 195, 238])
        self.assertEqual(chunks[1]["overlap_words"], 12)
        self.assertEqual(chunks[0]["start_word"], 0)
        self.assertEqual(chunks[-1]["end_word"], len(words))

    def test_sentence_snap(self):
        text = "One two three. Four five six seven. Eight nine ten eleven twelve."
        words = tc.split_words(text)
        boundaries = tc.sentence_end_indexes(words)
        self.assertEqual(boundaries, [3, 7, 12])
        chunks = tc.chunk_words(words, size=6, overlap=1, boundaries=boundaries)
        # First cut at 6 snaps back to sentence end 3.
        self.assertEqual(chunks[0]["end_word"], 3)
        self.assertEqual(" ".join(words[chunks[0]["start_word"]:chunks[0]["end_word"]]), "One two three.")

    def test_empty_text(self):
        self.assertEqual(tc.chunk_words([], size=10, overlap=2), [])


class CliTests(unittest.TestCase):
    def test_sample_paragraph_table(self):
        code, summary, out, _err = run_main(
            [DOC, "--size", "60", "--overlap", "12", "--snap", "paragraph"]
        )
        self.assertEqual(code, 0)
        self.assertTrue(summary["ok"])
        self.assertEqual(summary["words"], 238)
        self.assertEqual(summary["chunks"], 5)
        self.assertEqual(summary["snap"], "paragraph")
        self.assertIn("Orders pipeline handbook", out)
        self.assertIn("overlap_words", out)

    def test_jsonl_output(self):
        code, summary, out, _err = run_main(
            [DOC, "--size", "60", "--overlap", "12", "--snap", "paragraph", "--jsonl"]
        )
        self.assertEqual(code, 0)
        lines = [json.loads(line) for line in out.splitlines() if line.strip()]
        self.assertEqual(len(lines), summary["chunks"])
        self.assertEqual(lines[0]["chunk"], 1)
        self.assertIn("text", lines[0])
        self.assertTrue(lines[0]["text"].startswith("Orders pipeline handbook"))

    def test_bad_overlap_exits_two(self):
        code, summary, _out, err = run_main([DOC, "--size", "10", "--overlap", "10"])
        self.assertEqual(code, 2)
        self.assertIsNone(summary)
        self.assertIn("error:", err)

    def test_missing_file_exits_two(self):
        code, summary, _out, err = run_main(["/tmp/text-chunk-missing-no-such-file.md"])
        self.assertEqual(code, 2)
        self.assertIsNone(summary)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()

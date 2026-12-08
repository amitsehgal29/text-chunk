# text-chunk

Split a document into overlapping chunks for indexing.

Words are the unit. Each chunk holds up to `--size` words and shares
`--overlap` words with the previous chunk, so a passage that sits on a
cut still appears in both neighboring chunks. With `--snap sentence` or
`--snap paragraph`, a cut that falls mid-unit is moved back to the last
boundary inside the chunk, as long as the chunk keeps at least half of
`--size` words. The default table lists each chunk's word range, size,
overlap, and a short preview. Pass `--jsonl` to write the chunk text
itself, one JSON object per line. A JSON summary is printed to stderr.

Standard library only. Requires Python 3. Sentence ends are words that
end in `.`, `!`, or `?`. Paragraphs are blocks separated by a blank line.

## How to run

Split a handbook into overlapping chunks, snapping cuts to paragraphs:

```bash
python3 text_chunk.py samples/handbook.md --size 60 --overlap 12 --snap paragraph
```

Write the chunks as JSONL, or snap to sentences instead:

```bash
python3 text_chunk.py samples/handbook.md --size 60 --overlap 12 --snap paragraph --jsonl
python3 text_chunk.py samples/handbook.md --size 60 --overlap 12 --snap sentence
```

Run the tests:

```bash
python3 -m unittest -v
```

## Example output

From a real run of

`python3 text_chunk.py samples/handbook.md --size 60 --overlap 12 --snap paragraph`.

The JSON summary is written to stderr; the chunk table is written to
stdout. The handbook is 238 words and becomes 5 chunks. Each chunk after
the first shares 12 words with the previous one, and each chunk ends on
a paragraph boundary.

```
{
  "document": "samples/handbook.md",
  "words": 238,
  "chars": 1383,
  "size": 60,
  "overlap": 12,
  "snap": "paragraph",
  "chunks": 5,
  "ok": true
}
chunk  start_word  end_word  words  chars  overlap_words  preview                                         
1      0           54        54     291    0              Orders pipeline handbook The orders-ingest jo...
2      42          102       60     363    12             day, the job stops and leaves a note for the... 
3      90          150       60     369    12             dimension has not been refreshed yet, so chec...
4      138         195       57     332    12             same station and hour are dropped, keeping th...
5      183         238       55     306    12             the rollup for the affected hours rather than...
```

# Blocks Template

Single-responsibility Python CLI blocks that chain via stdin/stdout.

Quick start:

```bash
# Optional: make executable
chmod +x blocks/block_template.py

# Pipe usage
printf "hello\nworld\n" | python blocks/block_template.py --mode upper

# File I/O usage
python blocks/block_template.py --input input.txt --output output.txt --mode title
```

Create your own block:
- Copy `block_template.py` and implement your logic in `transform`
- Add/adjust CLI flags in `parse_args`

Chaining example:

```bash
cat data.txt \
  | python blocks/block_template.py --mode lower \
  | python blocks/block_template.py --mode title \
  > result.txt
```

Exit codes:
- 0: success
- 1: unexpected error
- 2: empty input with `--fail-on-empty`

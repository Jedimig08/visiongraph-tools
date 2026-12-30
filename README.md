# VisionGraph tools (scratch)

Untested measuring tools, made quickly. Keep VisionGraph repo clean.
Nothing here is source of truth. Promote only after measurement method is proven.

Rules:
- Encoded fps, decoded fps, recording fps, detection fps are different.
- Discard warmup/backlog before measuring decoded fps.
- Decoded fps above encoded fps means backlog/timing bug, mark invalid.
- End machine runs up to ~5 hours with other programs: burst results are not defaults.
- Tables for results.

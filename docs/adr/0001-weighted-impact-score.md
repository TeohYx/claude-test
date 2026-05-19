# Replace recency-only ranking with weighted impact score

The original ranking sorted articles purely by publish timestamp, meaning the most recently posted article always won regardless of content. This caused Reuters (a high-frequency wire service) to dominate and buried genuinely important stories that broke slightly earlier. We replaced it with a weighted additive score: `(recency × 0.3) + (impact_keywords × 0.4) + (category_weight × 0.2) + (source_weight × 0.1)`, where impact keywords are the strongest signal of "stunning / heavy real-world impact".

## Considered Options

- **Pure recency** (previous): simple but rewards frequency over importance
- **Multiplicative boost** (rejected): recency as base with other signals as multipliers — too aggressive; a 20h-old breakthrough would score near zero regardless of keywords
- **Weighted additive** (chosen): each signal contributes independently, so a high-impact story can outrank a fresh but trivial one

## Consequences

Score and score breakdown are persisted to SQLite so historical rankings remain stable after the scoring weights change. Changing weights will not retroactively re-rank stored articles; a refresh is required.

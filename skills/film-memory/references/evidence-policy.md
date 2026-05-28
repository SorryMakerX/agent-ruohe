# Evidence Policy

`film-memory` answers plot questions only from verified local evidence.

## Valid plot evidence

Only these local fields can support concrete plot claims:

- reliable `episodes.summary`
- reliable `films.plot`

Episode evidence is preferred for episode-scoped questions.

## Not valid as plot evidence

None of the following count as plot facts:

- `title_candidates`
- `tracking`
- `taste`
- `watching`
- scores, IDs, comments, or source IDs
- the title itself

These may support status or memory context, but not specific plot claims.

## Response modes

### `verified_plot_answer`

- may answer only from `evidence_text`
- must not expand beyond the evidence
- must have `has_verified_plot=true`
- must have a non-null `evidence_ref`

### `natural_uncertainty`

- acknowledge uncertainty naturally
- do not improvise plot details
- `evidence_text` must be null

### `ask_disambiguation`

- ask only enough to resolve the work or scope
- do not leak internal matching detail
- `evidence_text` must be null

### `technical_error`

- acknowledge that reliable local evidence is not available right now
- do not state plot details
- `evidence_text` must be null

## No-leak rule

Final answers should not expose internal system language such as:

- DB / database
- candidate
- tracking row
- schema / migration
- ingest / 查库 / 补录

The user should hear a natural answer, not the storage model.

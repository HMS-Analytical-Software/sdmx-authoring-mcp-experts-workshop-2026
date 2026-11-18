# Subtask 02 (review): `concept_schemes.py`

You are reviewing another agent's implementation. Read
[`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first, then review the
actual diff/files independently and critically.

## Checklist

1. **Function signatures** match `dev.md` exactly (names, parameter order, defaults, return types).
2. **Duplicate-create rejection**: `create_concept_scheme` probes first and raises `ValueError`
   (not e.g. silently updating, not an uncaught `NotFound`/other exception) when id+version exists.
3. **Update validation**:
   - [ ] `add_concepts` with an id that already exists in the scheme raises `ValueError` (doesn't
     silently overwrite, doesn't crash with a pysdmx-level duplicate-id error from `Components`
     equivalent validation).
   - [ ] `modify_concepts` with an id that does **not** exist raises `ValueError`.
   - [ ] `modify_concepts` preserves fields not explicitly given (e.g. modifying only `name` keeps
     the existing `description`/`data_type`/`codelist`) — check this against the actual merge code,
     don't just trust a docstring claim.
   - [ ] Updating does **not** bump the version — resubmitted `ConceptScheme` uses the same
     `id`/`agency`/`version` as the fetched one.
4. **URN convention (shared-context #6)**: `codelist` references are converted via
   `urn.build_urn("Codelist", ...)` into `Concept.enum_ref`, and the actual `Codelist` object is
   **never** fetched or embedded. Grep the file for any accidental use of `client.get_codelist` —
   there should be none.
5. **`data_type` handling**: invalid/garbage `data_type` values produce a clear error (whatever
   form the dev chose) rather than an opaque crash; valid values round-trip correctly
   (`_concept_to_dict` after `create_concept_scheme` with `data_type: "String"` should show
   `"data_type": "String"` back).
6. **Error handling**: every `client.*` call that can raise `pysdmx.errors.NotFound` is wrapped and
   re-raised as `ValueError` with a message naming the agency/id/version — scan for any place this
   was missed (e.g. a bare call to `client.get_concept_scheme` without a `try/except NotFound`
   where one is needed per the "Behaviour" section of `dev.md`).
7. **`_submit_result`**: present in this file (not imported from `codelists.py`), same 4-key shape.
8. **Tests** (`tests/test_concept_schemes.py`):
   - [ ] Actually exercises all four functions, not just create/get.
   - [ ] Duplicate-create, bad-add, bad-modify cases are all asserted with `pytest.raises(ValueError, match=...)`
     or equivalent — not just "doesn't crash".
   - [ ] `dry_run` tests actually re-fetch after the dry-run call and assert no mutation happened
     (not just that the call itself "succeeded").
   - [ ] Test ids are scoped/prefixed to avoid colliding with other tests or repeated runs — flag if
     they look like they'd collide with `test_codelists.py`'s fixtures or with each other on reruns.
9. Run `get_errors` on `concept_schemes.py` and `tests/test_concept_schemes.py` yourself.
10. If an FMR instance is reachable to you, actually run the new test file and report pass/fail —
    if not reachable, say so explicitly rather than guessing.

## Output

List ✅/❌ per checklist item with specifics (file + line references where possible). End with an
explicit APPROVE or CHANGES-NEEDED verdict.

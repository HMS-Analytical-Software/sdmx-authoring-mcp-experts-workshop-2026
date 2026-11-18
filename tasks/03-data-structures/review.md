# Subtask 03 (review): `data_structures.py`

Read [`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first. This is the
most complex module in the whole effort — review carefully, don't rubber-stamp.

## Checklist

1. **`ItemReference` field names**: confirm the dev actually checked the installed pysdmx's real
   constructor kwargs (per `dev.md` Step 0) rather than guessing. If `item_id` turns out to be
   wrong for the installed version, this would fail at runtime/test time — check the test run
   output, not just the source code, to confirm this actually works.
2. **Role mapping**: `"dimension"/"attribute"/"measure"` strings map correctly to
   `Role.DIMENSION`/`Role.ATTRIBUTE`/`Role.MEASURE`; an invalid role string raises `ValueError`
   (not a `KeyError` from an unguarded dict lookup).
3. **`attachment_level` validation — this is the trickiest part, check it carefully**:
   - [ ] `role == "attribute"` + missing `attachment_level` -> `ValueError` raised by *our* code
     (not by pysdmx's `Invalid`, which would have a confusing message and wouldn't match the
     "always raise ValueError" convention).
   - [ ] `role != "attribute"` + `attachment_level` present -> `ValueError`.
   - [ ] A correct attribute (role=attribute + attachment_level set) round-trips through
     create -> get correctly.
4. **Duplicate component ids**: rejected with a clear `ValueError` before constructing `Components`,
   not left to surface as a raw pysdmx exception. Check the exact exception type/message that
   would occur if this validation were missing, and confirm it's not what a user would see.
5. **URN convention (#6)**: `codelist` -> `local_enum_ref` via `build_urn("Codelist", ...)`;
   `concept_scheme`+`concept_id` -> `ItemReference`, never an embedded `Concept`/`Codelist` object.
   Grep for any accidental `client.get_codelist`/`client.get_concept_scheme` calls inside
   `_dict_to_component` — there should be none (resolution is purely string-based, no need to fetch
   anything over the wire at this layer).
6. **Create/update semantics**: duplicate-create rejected; update validates add/modify/remove ids
   correctly (adds must be new, modifies/removes must exist); version not bumped on update.
7. **`_dsd_to_dict`/`_component_to_dict` round-trip**: after `create_data_structure`, does
   `get_data_structure` return a dict whose `components` match what was sent in (same ids, roles,
   `attachment_level` presence/absence)? Check this is actually asserted in the tests, not just
   assumed.
8. **Groups**: if `groups` support was implemented, confirm `Group(id=..., dimensions=...)` is built
   correctly and serialized back; if the dev skipped groups entirely, flag it — it was in scope per
   `dev.md`'s function signature (`groups: list[dict] | None = None`).
9. **Tests** (`tests/test_data_structures.py`):
   - [ ] Fully self-contained — builds its own `ConceptScheme`/`Codelist` fixtures rather than
     assuming pre-existing registry content.
   - [ ] Covers at least one dimension, one measure, one attribute.
   - [ ] Explicitly tests both `attachment_level` validation directions (missing-when-required,
     present-when-forbidden).
   - [ ] Test ids are scoped/prefixed to avoid collisions with other test files' fixtures.
10. Run `get_errors` on both files. If an FMR instance is reachable, run the test file yourself and
    report actual pass/fail (don't just trust the dev's claim) — this subtask is exactly the kind
    where a subtle `ItemReference` kwarg mismatch would only show up at runtime.

## Output

List ✅/❌ per item with specifics. End with an explicit APPROVE or CHANGES-NEEDED verdict. If you
could not reach a live FMR to actually execute the tests, say so explicitly and note it as a
residual risk rather than silently approving.

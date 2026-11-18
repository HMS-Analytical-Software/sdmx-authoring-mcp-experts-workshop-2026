# Subtask 05 (review): `representation_maps.py`

Read [`../00-shared-context.md`](../00-shared-context.md) and [`dev.md`](dev.md) first. This module
has two parallel variants (singular/multi) — make sure both got equal attention, not just the
singular one with the multi one rushed or stubbed.

## Checklist

1. **Both variants fully implemented**: `list/get/create/update_representation_map` AND
   `list/get/create/update_multi_representation_map` all present with correct signatures. Flag if
   the multi variant is missing, stubbed, or just delegates incorrectly to the singular one.
2. **`_resolve_ref` helper**: used consistently everywhere a `source`/`target`/`sources`/`targets`
   parameter is accepted; correctly handles both `str` (pass-through) and `dict` (resolve via
   `urn.build_urn`) inputs.
3. **Natural-key merge logic for updates**:
   - [ ] Singular: keyed by `ValueMap.source` (a plain string). `add` rejects existing sources;
     `modify`/`remove` require existing sources.
   - [ ] Multi: keyed by `tuple(MultiValueMap.source)` (since `.source` is itself a list) — confirm
     list-vs-tuple comparison is handled correctly (a `list == list` works fine in Python, but if the
     dev's `remove_value_maps` matching does something like `mv.source in remove_list` where
     `remove_list` is `list[list[str]]`, that still works since list equality is by value — but
     double check there's no accidental identity-comparison bug or type mismatch, e.g. comparing a
     `list` against a `tuple`).
4. **`valid_from`/`valid_to` handling**: parsed from ISO strings to `datetime` on the way in,
   serialized back to ISO strings on the way out; `None` handled gracefully both ways.
5. **Version not bumped on update**: resubmitted artefact uses the same id/agency/version/source/
   target as the one fetched.
6. **Duplicate-create rejected** for both variants.
7. **`_submit_result`** present, correct shape.
8. **Tests** (`tests/test_representation_maps.py`):
   - [ ] Covers **both** variants with equal depth (not just the singular one).
   - [ ] Builds its own throwaway `Codelist` fixtures via `codelists.create_codelist` directly.
   - [ ] add/modify/remove each have both a success case and a rejected-misuse case.
   - [ ] `dry_run` non-mutation actually verified by re-fetching.
   - [ ] Test ids scoped/prefixed.
9. Run `get_errors` on both files. If FMR is reachable, run the tests yourself and report actual
   pass/fail for both variants separately.

## Output

✅/❌ per item with specifics, called out separately for the singular vs. multi variant wherever
relevant. End with explicit APPROVE or CHANGES-NEEDED.

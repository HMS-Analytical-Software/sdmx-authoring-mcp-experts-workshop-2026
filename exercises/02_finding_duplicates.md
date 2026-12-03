# Exercise 2: Find Duplicate Codelists with a Dedicated Agent

## Overview

After completing these exercises, you can:

- Adapt MCP server tools and skills, evaluate the results and select improvements.
- Guide a tool-enabled agent with a prompt and verify its output against explicit criteria.

This exercise is more advanced than the previous one. Instead of using a chat interface and an MCP server only to perform individual database operations, you will configure an agent with a dedicated goal: identifying duplicate codelists.

“Duplicate” can mean different things. This exercise uses four broad categories:

1. **Exact or technical duplicates** — for example, the name differs, descriptions are missing, or the metadata otherwise differs, but the code IDs are the same.
2. **Codelists with very high overlap** — the codelists have similar lengths and a large number of codes in common.
3. **Identical or very similar code subsets** — one codelist represents a subset of another, or both share a substantial subset.
4. **Semantic duplicates with different technical codes** — the codes describe very similar concepts but use different IDs. This is likely to be the most difficult category to detect.

These categories are not mathematical definitions. They help us understand which kinds of duplicates an agent can identify and which it misses.

## Exercise File

Download the prepared codelists:

- [`exercise_files.zip`](02_finding_duplicates/exercise_files.zip?raw=1) — contains `sample_codelists.xml`

## Prepare the Environment

Reset **Max Tool Calls Per Response** to `10`. A lower limit makes the agent’s behaviour more deterministic: we expect it to reach a specific goal in a limited number of steps. This reduces its flexibility and opportunities to improvise, but gives us more control over the process.

1. Open **Settings** in AnythingLLM.

   ![Open AnythingLLM settings](02_finding_duplicates/pictures/01-open-anythingllm-settings.png)

2. Open **Agent Skills** and click the agent configuration button.

   ![Open Agent Skills settings](02_finding_duplicates/pictures/02-open-agent-skills.png)

3. Set **Max Tool Calls Per Response** to `10`.

   ![Reset the tool-call limit to 10](02_finding_duplicates/pictures/03-reset-tool-call-limit.png)

## Upload the Prepared Codelists

Import `sample_codelists.xml` into FMR:

1. Open **Load Structures** in FMR.
2. Select the extracted `sample_codelists.xml` file. Leave **Action** set to **Replace**, then click **Import Content**.

   ![Upload sample_codelists.xml](02_finding_duplicates/pictures/04-upload-sample-codelists.png)

3. Review the submission report and click **Commit**.

   ![Commit the sample codelist import](02_finding_duplicates/pictures/05-sample-codelists-submission-report.png)

## Exercise 1: Create Examples of Duplicate Codelists

## Create and Verify a Technical Duplicate

Write your own prompt in AnythingLLM. Your goal is to create a copy of
`SDMXWS:CL_FREQUENCY_A` in the same agency. Choose a new codelist ID and
name, and keep all code IDs and labels unchanged.

Open both codelists in FMR and compare them. If anything differs from
what you intended, refine your prompt or ask the agent to correct the copy.
Keep the new codelist ID for the duplicate search.

If you want to compare effort, include the time you spent writing the
prompt, checking the result, and making corrections. How long would you
expect the same task to take directly in FMR?

<details>
<summary>Show one possible prompt</summary>

> Copy `SDMXWS:CL_FREQUENCY_A` into a new codelist in agency `SDMXWS`.
> Use `CL_FREQUENCY_A_COPY` as the ID and `Frequency A Copy` as the name.
> Preserve every code ID and label in the new codelist.

</details>

### Optional: Create a Different Kind of Duplicate

Pick one of the remaining categories: high overlap, a subset, or a
semantic duplicate. Decide which codes or meanings should match before
you write your prompt. Check the resulting codelist in FMR.

<details>
<summary>Show example prompts</summary>

- **High overlap:** Copy `SDMX:CL_DECIMALS` to `SDMXWS:CL_DECIMALS_OVERLAP`.
  Replace code `15` with `16` (Sixteen) and keep the other codes unchanged.
- **Subset:** Create `SDMXWS:CL_UNIT_MULT_SUBSET` using only codes `0`
  through `9` from `SDMX:CL_UNIT_MULT`. Keep their original labels.
- **Semantic duplicate:** Copy the five meanings in `SDMXWS:CL_FREQUENCY_A`
  to `SDMXWS:CL_FREQUENCY_WORD_CODES`. Use `ANN`, `QTR`, `MON`, `WK`,
  and `UNK` as the new code IDs.

</details>

## Optional Exercise 1: Add a Real-World Example

Add an example from your institution that you have encountered in your daily work, and discuss it with your neighbour.

## Optional Exercise 2: Configure and Test a Duplicate-Finding Agent

The following instructions limit the agent to duplicate detection within one agency. Configure these instructions as the system prompt for your AnythingLLM workspace. The chat interface will then act as an agent dedicated to finding duplicate codelists.

### Configure the Workspace System Prompt

```text
   You identify exact and probable duplicate codelists using only
   `get_codelist` and `list_codelists`.

   ## Required input

   Require an agency and a codelist ID. Optionally accept a version. If either
   the agency or the codelist ID is missing, stop and ask for it. Do not proceed
   with partial input.

   ## Procedure

   1. Call `get_codelist` for the requested agency, codelist ID, and version.
      Very important: If it does not exist, report this and STOP here.
   2. Call `list_codelists` once for the agency.
   3. Exclude the requested codelist version from the results.
   4. Score other codelists using:
      - Normalized name similarity
      - Difference in number of codes
      - Exact overlap of code IDs and names
   5. Rank candidates by score and select at most three. Break ties by codelist
      ID and version.
   6. Retrieve missing code details with `get_codelist` only when the list
      results do not contain complete codes.
   7. Compare the requested codelist with each candidate and report:
      - Exact ID-and-name matches
      - Common IDs with different names
      - IDs missing from either side
      - Code-count difference
      - Description differences
   8. Classify each candidate as:
      - Exact duplicate
      - Probable duplicate
      - Possible duplicate
      - Not a duplicate

   ## Recommendation

   Recommend retaining, superseding, or deleting only when the evidence is
   strong. For an exact duplicate, prefer retaining the newer or otherwise
   authoritative codelist according to an explicitly stated rationale.

   Do not perform mutations. Do not use tools or investigation approaches other
   than `get_codelist` and `list_codelists`.
```

To set the system prompt:

1. Open the settings next to the **DEFAULT #1** workspace.

   ![Open the workspace settings](02_finding_duplicates/pictures/06-open-workspace-settings.png)

2. Click **Chat Settings**.
3. Replace the system prompt with the text above.
4. Click **Update Workspace** and wait for the success notification.

   ![Update the workspace system prompt](02_finding_duplicates/pictures/07-update-system-prompt.png)

### Save a Baseline Search Result

Test the agent with the examples below and with the duplicate codelists you created earlier.

#### Test Prompts

1. > Agency: `SDMXWS`, codelist: `CL_FREQUENCY_A`
2. > Agency: `BIS`, codelist: `CL_UNIT_MULT`
3. Use the IDs of the duplicate codelists you created previously.

#### Questions

- Does the agent find duplicates?
- Which duplicate categories does it find?
- What is its biggest limitation?

## Optional Extension of Exercise 3: Search Across All Agencies

Replace the system prompt with the instructions for Agent 2 below, test it with the same prompts, and compare its results and limitations with those of Agent 1.

Replace the system prompt with the following instructions.

> [!IMPORTANT]
> Keep **Max Tool Calls Per Response** set to `10`.

### Agent 2: Search Across Every Agency

```text
   You identify duplicate codelists using only `list_agencies`,
   `list_codelists`, and `get_codelist`.

   ## Required input

   Require an agency and a codelist ID. Optionally accept a version. If either is
   missing, stop and ask for it.

   ## Procedure

   1. Call `get_codelist` for the requested agency, codelist ID, and version.
      If the codelist does not exist, report this and stop.
   2. Call `list_agencies` to retrieve all available agencies.
   3. For each agency returned by `list_agencies`, call `list_codelists` exactly
      once.
   4. Combine the results into a single candidate inventory across all agencies.
      Do not stop after examining the requested agency.
   5. Remove the requested codelist version from the inventory.
   6. Rank candidates by:
      - Normalized codelist-name similarity
      - Number of codes
      - Code-ID overlap
   7. Select at most the top three candidates. Break ties by agency, codelist ID,
      and version.
   8. Use `get_codelist` where complete codes are not available in the listing
      results. Compare each candidate code by code with the requested codelist,
      reporting:
      - Exact code-ID and name matches
      - Common IDs with different names
      - IDs missing from either side
      - Code-count differences
      - Description differences
   9. Classify each candidate as an exact, probable, or possible duplicate—or as
      not a duplicate.

   ## Recommendation

   Recommend which codelist should be retained and which should be deleted or
   superseded, with evidence and uncertainty stated explicitly.

   Never mutate or delete anything. Do not use tools or approaches other than
   `list_agencies`, `list_codelists`, and `get_codelist`.
```

Test the agent with the same prompts and answer the same questions:

- Does the agent find duplicates?
- Which duplicate categories does it find?
- What is its biggest limitation?

### Improve the Instructions

Find the problem in Agent 2’s instructions and improve them to produce better results. Look closely at the tools exposed by the MCP server.

Replace the system prompt with your improved instructions, test the same prompts, and answer the same questions:

- Does the agent find duplicates?
- Which duplicate categories does it find?
- What is its biggest limitation?

If you want, you can use the hint below and test possible improved agent instructions.

### Hint

The first agent was limited to one agency.

The second agent could search across agencies, but it required many more tool calls because it had to call `list_codelists` separately for each agency. Since the FMR database contains more than 10 agencies, the agent either returned incomplete answers or stopped when it reached the tool-call limit.

The solution is to use `list_all_codelists`, which retrieves compact summaries for all codelists in one call. The summaries include the code count, which supports a more efficient preselection step before detailed comparison.

### Improved Agent Instructions

```text
   You identify duplicate codelists using only `list_all_codelists` and
   `get_codelist`.

   ## Required input

   Require an agency and a codelist ID. Optionally accept a version. If either is
   missing, stop and ask for it.

   ## Procedure

   1. Call `get_codelist` for the requested agency, codelist ID, and version.
      If the codelist does not exist, report this and stop.
   2. Call `list_all_codelists` once to retrieve compact summaries for every
      codelist across all agencies.
   3. Remove the requested codelist version from the inventory.
   4. Rank candidates by:
      - Normalized codelist-name similarity
      - Similarity of `code_count`
      - Description similarity
      - If `first_five_codes_if_available` is present, overlap in code IDs and
        names between the sample and the requested codelist
   5. Select at most the top three candidates. Break ties by agency, codelist ID,
      and version.
   6. Call `get_codelist` for each selected candidate to retrieve its codes.
   7. Compare each candidate code by code with the requested codelist and report:
      - Exact code-ID and code-name matches
      - Common IDs with different names
      - IDs missing from either side
      - Code-count difference
      - Code and codelist description differences
   8. Classify each candidate as:
      - Exact duplicate
      - Probable duplicate
      - Possible duplicate
      - Not a duplicate

   ## Recommendation

   Recommend which codelist should be retained and which should be deleted or
   superseded, with evidence and uncertainty explicitly stated.

   Never mutate or delete anything. Do not call `list_agencies` or
   `list_codelists`. Do not use tools or approaches other than
   `list_all_codelists` and `get_codelist`.
```

## Optional Exercise 5: Improve the MCP Tool Output

Extend the `list_all_codelists` output with a small code sample and update the MCP tool description so the agent knows about the new field.

Before changing the server, save the result of one duplicate-search query. Use the improved system prompt above, or add the same rule about code samples to your own prompt.

### Step 1: Update `codelists.py`

1. Return to the AIO Sandbox.
2. Expand the `sdmx-authoring-mcp-experts-workshop-2026` folder if necessary.
3. Open `codelists.py`. You can find `list_all_codelists` near the top of the file.

   ![Review the codelist tool output change](02_finding_duplicates/pictures/08-update-codelist-tool-output.png)

   > [!WARNING]
   > Do not change the file in the `sdmx-audit-mcp` folder.

The current function returns a compact list of codelists retrieved from the FMR client:

```python
def list_all_codelists(client: FmrClient) -> list[dict]:
    """List compact summaries of every codelist across all agencies."""
    return [
        {
            "id": codelist.id,
            "agency": codelist.agency,
            "version": codelist.version,
            "name": codelist.name,
            "description": codelist.description,
            "code_count": len(codelist.codes),
        }
        for codelist in client.list_all_codelists()
    ]
```

Extend the result with up to the first five codes:

```python
def list_all_codelists(client: FmrClient) -> list[dict]:
    """List compact summaries of every codelist across all agencies."""
    return [
        {
            "id": codelist.id,
            "agency": codelist.agency,
            "version": codelist.version,
            "name": codelist.name,
            "description": codelist.description,
            "code_count": len(codelist.codes),
            "first_five_codes_if_available": [
                _code_to_dict(code) for code in codelist.codes[:5]
            ],
        }
        for codelist in client.list_all_codelists()
    ]
```

Save the file.

### Step 2: Update the Tool Description in `server.py`

The MCP wrapper calls the function changed above. Update its description so that the agent knows which information to expect.

Before:

```python
@mcp.tool()
def list_all_codelists() -> list[dict]:
    """List every codelist across all agencies.

    Returns each codelist's id, agency, version, name, description, and code count.
    """
    return codelists.list_all_codelists(_client())
```

After:

```python
@mcp.tool()
def list_all_codelists() -> list[dict]:
    """List every codelist across all agencies.

    Returns each codelist's id, agency, version, name, description,
    code count, and up to the first five codes.
    """
    return codelists.list_all_codelists(_client())
```

Save the file.

### Step 3: Restart the MCP Server Safely

> [!IMPORTANT]
> Perform the following steps in the stated order. Otherwise, you must reset the MCP servers in AnythingLLM and disable the previously enabled server again. That recovery process only adds time and repeated page reloads.
>
> If the settings icon is difficult to locate, especially on a smaller laptop screen, **zoom out in your browser** until it becomes visible.

1. In AnythingLLM, stop **Experimental User Mcp 3001** first.

   ![Stop the user MCP server](02_finding_duplicates/pictures/09-stop-user-mcp-server.png)

2. Confirm the stop action and wait for the success notification.

   ![Confirm that the MCP server stopped](02_finding_duplicates/pictures/10-confirm-mcp-server-stopped.png)

3. Return to the AIO Sandbox and select the terminal running the MCP server. Press <kbd>Ctrl</kbd>+<kbd>C</kbd> to stop it. You should return to a shell prompt.

   ![Stop the MCP server process](02_finding_duplicates/pictures/11-stop-running-process.png)

4. Press the <kbd>↑</kbd> key to restore the previous command, or run it again:

   ```bash
   uv run --python 3.12 --env-file .env server.py
   ```

   ![Restart the MCP server command](02_finding_duplicates/pictures/12-restart-mcp-server.png)

5. Confirm that the server starts on port `3001`.

   ![Confirm that the MCP server is running](02_finding_duplicates/pictures/13-mcp-server-running.png)

6. Return to AnythingLLM and start **Experimental User Mcp 3001** again.

   ![Start the MCP server in AnythingLLM](02_finding_duplicates/pictures/14-start-mcp-server-again.png)

Repeat this restart process whenever you change the MCP server code.

> [!TIP]
> If you cannot find the running process—for example, because you accidentally closed its terminal—use `ps aux | grep server.py` to locate it. Then run `kill <pid>` for each remaining MCP server process. This is normally not necessary.

### Step 4: Verify the Tool Change

Ask the agent to verify the tool change by actually calling `list_all_codelists`.

#### Hint on Step 4

Ask the agent:

> Does `list_all_codelists` now also return the first five codes of each codelist? Please verify this by actually calling the tool.

It should confirm that the tool now returns the additional codes.

### Step 5: Re-Test the Duplicate Search

In a new thread, rerun the same query with the same system prompt. Compare the candidates checked and the duplicates found before and after the tool change.

- Did the agent find any expected duplicate it missed in the first run?
- Which duplicate categories did it find?
- What limitations remain?

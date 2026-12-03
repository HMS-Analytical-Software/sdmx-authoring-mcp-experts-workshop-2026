# Exercise 3: Choose Your Challenge

## Overview

After completing these exercises, you can:

- Choose AI building blocks for a use case and justify the choice based on purpose, benefits and setup effort.
- Adapt complex MCP-enabled applications and evaluate the results.

In the previous exercises, you explored MCP-enabled applications and agents for SDMx. The mapping exercise showed how AI can help you prototype mappings and explore SDMx 3.0 capabilities. The duplicate search gave you a starting point for finding similar codelists and showed how to adapt the MCP server. Now it’s your turn to take those ideas closer to everyday work.

Choose **one** challenge below. The first four can be completed without writing code, although you can extend them with code if you like. There’s no single correct answer: try an approach, check the result, and decide what to change. Focus on where AI could help in your daily work, where it falls short, and what controls you’d put in place before relying on it.

## Challenge 1: Refine the Duplicate-Finding Agent

**Your goal:** Make the duplicate-finding agent more useful for everyday work.

### Possible starting points

- Consider only the latest version of each codelist. Different versions of the same codelist are not duplicates of one another.
- Define what counts as a duplicate more precisely, or focus on a single category, such as codelists with identical code IDs.
- For a harder challenge, rethink how the agent shortlists or rules out candidates (see Challenge 3).
- Make the response shorter and easier to scan by asking for a fixed format.

### Suggested approach

Use your own duplicate-finding prompt or copy the
[agency-limited system prompt](02_finding_duplicates.md#configure-the-workspace-system-prompt). Depending on your focus, change the candidate filters, the classification rules, or the response schema. For example, a small table with codelist version, verdict, and supporting evidence could replace a long narrative. Rerun the same query to see what changed.

## Challenge 2: Find a Codelist to Reuse

**Your goal:** Decide whether an existing codelist meets a set of functional requirements.

### Possible starting points

- Think about how to express the requirement: as example data rows, as a description of the domain and purpose, or as explicit coverage criteria.
- Try this example: find a codelist for **annual, quarterly, and monthly** reporting. Weekly is optional, and extra codes are allowed.

### Solution design

Adapt the workspace system prompt so the agent uses catalogue summaries to find candidates and full codes to decide whether they fit.

```mermaid
flowchart LR
	A[Reporting requirement] --> B[Separate must-haves from preferences]
	B --> C[Shortlist codelists]
	C --> D[Verify code meanings]
	D --> E[Recommend reuse or report gaps]
```

1. **Turn the requirement into checks.** Annual, quarterly, and monthly must all be covered. Weekly can help rank candidates that pass, and extra codes are not a reason to reject a codelist.
2. **Shortlist and verify.** Call `list_all_codelists` once and use names and descriptions to find likely candidates. Fetch the most promising lists with `get_codelist` within the tool-call limit.
3. **Explain the decision.** Give the codelist ID and version, cite the matching code IDs and labels, and flag any missing requirements. If no checked candidate fits, say so without claiming none exists in the catalogue. If summaries are the bottleneck, consider how an additional MCP tool for free-text search across codes could improve the shortlist.

## Challenge 3: Search the Catalogue Without a Starting Codelist

**Your goal:** Find up to three pairs of potentially overlapping area codelists across agencies without supplying a starting codelist ID.

### Starting point

Decide what makes two codelists worth comparing before you inspect their codes. For example, grouping by topic narrows the search, but can miss codelists with different names or descriptions. Feel free to choose another codelist domain.

### Solution design

Separate shortlisting from verification. The number of possible pairs grows quickly. With 100 codelists, you have 4,950 pairs to consider before you inspect their codes.

```mermaid
flowchart LR
	A[Catalogue summaries] --> B[Filter for area codelists]
	B --> C[Rank cross-agency pairs]
	C --> D[Fetch codes for top pairs]
	D --> E[Report verified overlap]
```

1. **Filter and rank.** Call `list_all_codelists` once. Use names and descriptions to narrow the catalogue to area codelists, then compare pairs from different agencies. Use name similarity and code counts to rank them. Treat counts as a hint, not a cutoff: a short codelist might be fully contained in a much longer one.
2. **Verify the shortlist.** Use `get_codelist` to fetch the full codes for the top three pairs. That takes at most six detail calls, fewer if you reuse a codelist already fetched for another pair. Compare shared code IDs and their meanings, and note what is unique to each side.
3. **Report the search scope.** Distinguish pairs checked against the full codes from pairs only shortlisted on summary information. Which potentially overlapping pairs might your filter or ranking have missed?

## Challenge 4: Draft a Migration Map

**Your goal:** Test whether overlapping codelists can be used interchangeably in one direction.

### Starting point

Use one of your codelists as the source and another as the target. Decide what evidence would justify mapping a source code to a target code. An identical ID doesn’t necessarily mean the codes have the same meaning.

### Solution design

Fetch both lists with `get_codelist`. Ask the agent to compare code meanings using names and descriptions, then draft `source` → `target` pairs for clear matches. Keep ambiguous and unmappable codes out of the map and report them separately. Review the draft before deciding whether you could rely on it for migration.

## Challenge 5: Check References Before Recommending Retirement (Optional Coding)

**Your goal:** Give the agent evidence about what would be affected by retiring a codelist version.

### Starting point

Look for direct references to one of your codelists in FMR. Decide whether the result should identify just the DSD or also the concept that references the codelist.

### Solution design

Sketch or implement a read-only tool. Start with the existing DSD listing and retrieval methods, then compare component references against the exact versioned codelist URN. Put the MCP wrapper in [server.py](../server.py), the matching logic in [codelists.py](../codelists.py), and any new registry I/O in [fmr_client.py](../fmr_client.py). Report what was checked: finding no references in that scope does not mean the codelist is safe to retire.

## Compare Results

Share one useful result, one limitation you observed, and one control you would keep. What would you still verify yourself before acting on the agent’s recommendation?

For your chosen use case, when would a direct SDMx API call be sufficient, and what would an MCP tool or a reusable skill add?
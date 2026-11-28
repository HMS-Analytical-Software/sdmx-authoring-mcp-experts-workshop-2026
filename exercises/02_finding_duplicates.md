This exercise is more advanced as the previous one as we will not only use a chat interfance and an MCP server to steer some modifications to a database. Rather than that we will instructions for an agent with a dedicated goal. Our goal will be to find duplicates among codelists. As duplicates can mean many things, we will break it down to the following rough categories.
		a. Exakte oder technische Duplikate (Name ist anders oder bei einer Codelist fehlen die Descriptions aber die IDs sind dieselben)
		b. Sehr große Übereinstimmung von Codes und der Länge der Codelist
		c. Identische oder sehr ähnliche subsets an Codes
d. Beschreiben die gleiche Semantik aber technisch anders (d.h. die technischen Codes sind unterschiedlich, aber inhaltlich wird sehr ähnliches beschrieben) --> vermutlich die schwerste Kategorie
Of course, this are no mathematical definitions but they will help us identify which types our agent covers and which not.

Preparation: we will reset the tool call limit back to 10. The reason is that we want to have a more deterministic approach where expect to reach a certain goal after a few steps without the agent improvising and reasoning too much. This removes flexibiliby but we also get more control of the process.

[please insert here the screenshot 7-9 from the first exercise with some instructions]

Additionally, we will upload some prepared codelists from different institutions. Upload sample_codelists.xml to FMR.
[please insert the screenshots for upload to FMR like in the previous exercise inlcuding instructions. There is two screenshots with the right filename + submission report in the pictures folder]

Exercise: create examples for the four types of duplicates.

Go to the AnythingLLM chat interface and create codelist duplicates according to the four types above. Some examples are below:

Prompt 1: Please make a copy of ECB:CL_UNIT_MULT in the agency SDMXWS. The ID of the new codelist should be BACKUP_UM_2. Copy the codes but remove the original name and use the ID as name, too.
Prompt 2: Create a mixture of IMF:CL_AREA:2.0.0 and OECD:CL_AREA:1.1 which uses codes of both lists but is not identical to any of them. Choose only a subset of codes from both. Use SDMXWS as agency and CL_AREA_mixed as ID. It should have at least 300 entries.
Prompt 3: Create the union codelist of IMF:CL_AREA:2.0.0 and OECD:CL_AREA:1.1 which combines the codes of both lists.  Use SDMXWS as agency and CL_AREA_UNION as ID.
Prompt 4: Add the codelist CL_FREQUENCY_WORD_CODES to agency SDMXWS with the following codes:
ANN — Annual;
QTR — Quarterly;
MON — Monthly;
WK — Weekly;
UNK — Unknown.
Prompt 5: Randomly choose 3 codelists and add different kinds of duplicates of the selected codelists to agency SDMXWS.

Optional Exercise: Add an example from your institutions you already experienced in your daily work. Share it with your neighbor.

Attention: Be aware that some of the prompts may fail due to different technical reasons or not provide the expected results. It is up to you to check the created codelists or try it again.

creating an agent:
Have a look at the following agent instructions. It is limited to find duplicates within one agency. We will now set these agent instructions as the system prompt for your AnythingLMM workspace. This way the chat interface will act as an agent dedicated to the specific task of finding duplicate codelists.
--->
You identify exact and probable duplicate codelists using only
`get_codelist` and `list_codelists`.

## Required input

Require an agency and codelist ID. Optionally accept a version. If either
agency or codelist ID is missing, stop and ask for it. Do not proceed with
partial input.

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
<----

To set the system prompt, click next to the settings symbol of the DEFAULT #1 workspace.
[picture]
Then, click on Chat Settings, replace the system prompt by the given text above, click Update Workspace, and wait for the success badge at the bottom of the screen.

Exercise:
Try out the agent with different prompts:

Prompt 1: Agency: SDMXWS, codelist: CL_FREQUENCY_A
Prompt 2: Agency: BIS, codelist: CL_UNIT_MULT
Try your different duplicates you created in the step before.

Questions:
- Does the agent actually find duplicates?
- Which category of duplicates does the agend find?
- What is the biggest limitation?

Next Exercise:
Change the system prompt to the following instructions.

Important: Make sure your tool limit is set to 10!

<--
You identify duplicate codelists using only `list_agencies`,
`list_codelists`, and `get_codelist`.

## Required input

Require an agency and codelist ID. Optionally accept a version. If either is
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
<--
Use the prompts like before.
Answer the same questions:
- Does the agent actually find duplicates?
- Which category of duplicates does the agend find?
- What is the biggest limitation?

Challenging Exercise:
Find the problem in the instructions and improve the agent instructions so they yield better results. Tip: Have a close look at the available tools of the MCP server.

AFter improving the agent instructions, replace again the system prompt.
Use the prompts like before.
Answer the same questions:
- Does the agent actually find duplicates?
- Which category of duplicates does the agend find?
- What is the biggest limitation?

Solution:
The limitation of the first agent was the restriction to one agency. The second one was not limited to one agency but it required much more tool calls as it had to query the codelists of every agency separaetely. As we have more than 10 agencies in our FMR database, the agent could only provide incomplete answers or aborted. The solution is to use the tool call list_all_codelists which lists all codelists including their length which can become handy for more sophisticated duplicate search. Below is an example for an improved promopt:

<--
You identify duplicate codelists using only `list_all_codelists` and
`get_codelist`.

## Required input

Require an agency and codelist ID. Optionally accept a version. If either is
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
-->
If you haven'*t found the solution alone, try now:
Use the prompts like before.
Answer the same questions:
- Does the agent actually find duplicates?
- Which category of duplicates does the agend find?
- What is the biggest limitation?

FInal task: changing the mcp server code
We will know change two lines of the code of the mcp server to improve the tool ouptput and by that (hopefully) the result of our duplicate search.
Go back to the AIO sandbox, find the file codelists.py line 48. You may need to de-collapse the folder sdmx-authoring-mcp-experts-workshop.
Caution: Do not alter the file in the folder sdmx-audit-mcp!
[picture]

The python code looks like this. It retrieves all codelist from the FMR client and compiles a compact list of them.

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


We will now extend it to give back the first five codes as well:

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
            "first_five_codes_if_available": [_code_to_dict(code) for code in codelist.codes[:5]],
        }
        for codelist in client.list_all_codelists()
    ]

Save the file.

Do the same for server.py line 117. We need to update the description of the tool so the agent knows what to expect when querying the tool. The method in server.py calls the method we adapted previously.

Before:
@mcp.tool()
def list_all_codelists() -> list[dict]:
    """List every codelist across all agencies.

    Returns each codelist's id, agency, version, name, description, and code count.
    """
    return codelists.list_all_codelists(_client())

After:
@mcp.tool()
def list_all_codelists() -> list[dict]:
    """List every codelist across all agencies.

    Returns each codelist's id, agency, version, name, description,
    code count, and up to the first five codes.
    """
    return codelists.list_all_codelists(_client())

Important: The following steps need to be taken in the right order. Otherwise, you are required to reset the mcp servers in AnythingLLM and stop the previous enabled again. This is not dramatic but takes more time and more reloading of the page.
[add the warning about zooming out here again]
[picture]

Confirm the stopping and wait for the success badge.
[picture]

After that, go back to the AIO sandbox and click into the terminal window. Press [Ctrl]+[C] to stop the running MCP server. After that it should look like this and you should be able to type again in the terminal.

[picture]

Press [Arrow up] to bring up the previous command or enter it again:
uv run --python 3.12 --env-file .env server.py

It should look like before and run at port 3001:
[picture]

Now go back to AnythingLLM and start the MCP server again:
[picture]
Wait for the success badge:
[picture]

You need to repeat the steps everytime you do changes in the code of the MCP server!

Pro Tip: If you have troubles finding the running process of the MCP server or have accidently closed the terminal. YOu can use `ps aux | grep server.py`. After that use `kill <pid>` and kill all instances of running uv servers. However, most of the time this is not needed.

Ask the agent if your change was successful:
Prompt 1: Does list_all_codelists now also return the first five codes of each codelist? Please verify by actually calling the tool.
It should report success.

Final exercise: Try again if the duplicate search has improved. This concludes this exercise.


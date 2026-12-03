# Exercise 1: Explore MCP Server Capabilities and Limits

## Overview

After this exercise, you can:

- Select an MCP tool for a task and verify which claims in an agent’s response are supported by the available evidence.

In the optional mapping exercise, you can use follow-up prompts to
supply missing mapping rules and validate the resulting map in FMR.

The exercise builds on the environment created in [Exercise 0](00_set_up_environment.md) and requires the updated MCP server to be running.

## Exercise 1: Review the MCP Tools

Open the Agent Skills settings for *Experimental User Mcp 3001* again, then scroll through the tool list and examine the inputs and outputs. Answer the following questions yourself:

- Which types of artefacts are supported?
- Which operations are supported?
- Is a delete operation available?
- Which tool would you use to create the exercise agency?

## Prepare FMR for the Warm-up

### Create Agencies through the MCP Server and Prepare FMR

First, create a dedicated agency for this exercise using the MCP server.

1. Create a new thread in AnythingLLM.

   ![Create a new AnythingLLM thread](01_warmup_files/pictures/01-create-a-new-thread.png)

2. Adapt the example prompt to name the MCP tool you selected. Send it and verify in FMR that the agency was created.

   > Create an agency `DEMO_BANK` with version `1.0` under the parent agency `SDMX`.

   ![Create the DEMO_BANK agency](01_warmup_files/pictures/02-create-demo-bank-agency.png)

   ![Verify the DEMO_BANK agency in FMR](01_warmup_files/pictures/03-verify-demo-bank-agency.png)

### Import Example Structures

Download all exercise files:

- [`ECB_BSI.xml`](01_warmup_files/ECB_BSI.xml?raw=1)
- [`structures_from_demo_bank.xml`](01_warmup_files/structures_from_demo_bank.xml?raw=1)
- [`submission.csv`](01_warmup_files/submission.csv?raw=1) (for the optional mapping exercise)

Upload the exercise structures to FMR:

1. Open FMR from the SDMx lab cockpit.

   ![Open FMR from the SDMx lab cockpit](01_warmup_files/pictures/04-open-fmr.png)

2. Click **Load Structures** in the upper-right corner.

   ![Click Load Structures](01_warmup_files/pictures/05-load-structures.png)

3. Select `ECB_BSI.xml` from the exercise files. You may need to download it first (see [Import Example Structures](#import-example-structures)). Leave **Action** set to **Replace**, then click **Import Content**.

   ![Upload ECB_BSI.xml](01_warmup_files/pictures/06-import-ecb-structures.png)

4. Click **Commit** to import the valid structures. 

   ![Review the ECB import warning and commit](01_warmup_files/pictures/07-confirm-ecb-import.png)

5. Repeat the process for `structures_from_demo_bank.xml`. This import should complete without errors if you created the `DEMO_BANK` agency correctly in the first step. The submission report should resemble the following screenshot.

   ![Review the DEMO_BANK import submission report](01_warmup_files/pictures/08-import-demo-bank-structures.png)

   If the step shows an error, instruct your agent to fix the error or manually inspect and fix the problems with the agency in FMR.

## Exercise 2: Analyse the Uploaded Structures

Ask AnythingLLM to explain the structure and purpose of the uploaded data structures (`DEMO_BANK:DSD_BANK_REPORT`, `DEMO_BANK:DSD_BSI_COLLECTION_DEMO`, and `ECB:ECB_BSI1`). The exact response may differ from the example shown here.

Use this prompt:

> I have uploaded the following data structures: `DEMO_BANK:DSD_BANK_REPORT`, `DEMO_BANK:DSD_BSI_COLLECTION_DEMO`, and `ECB:ECB_BSI1`. Could you analyse their structures and infer their purpose? Answer concisely.

![Example analysis of the uploaded structures](01_warmup_files/pictures/09-analyze-uploaded-data-structures.png)

Then try a follow-up prompt such as:

> Can you explain the term “balance sheet items” so that I have enough information to understand the ECB data structure?

You should be able to answer the following questions:

- What is the relationship between the three data structure definitions? Which one is the most granular?
- What is a balance sheet item?
- What is the difference between `DEMO_BANK:DSD_BANK_REPORT` and `DEMO_BANK:DSD_BSI_COLLECTION_DEMO`?
- Pick one claim from the agent’s response and check it against an uploaded DSD. Which field or component supports it, or what evidence is missing?

## Optional Exercise 1: Create a Structure Map

The goal of this exercise is to create a structure map between `DEMO_BANK:DSD_BANK_REPORT` and `DEMO_BANK:DSD_BSI_COLLECTION_DEMO`, including the required representation maps, that allows you to upload `submission.csv` to FMR and validate the mapping.

First, follow the prompts below and inspect the outputs after each step. Analyse why the agent did what it did and which explicit information or assumption it used.

If you’re interested, you can generalise the prompt in [Generalise the Bank-Specific Mapping](#generalise-the-bank-specific-mapping) or create a mapping with your own prompts in [Optional Exercise 2](#optional-exercise-2-map-to-the-ecb-data-structure).

### Increase the Tool-Call Limit

For this exercise, we have to increase the tool-call limit.

1. Return to the agent settings using the same process as in Exercise 0.

   ![Open AnythingLLM settings](01_warmup_files/pictures/10-open-anythingllm-settings.png)

   ![Open Agent Skills settings](01_warmup_files/pictures/11-open-agent-skills.png)

2. Increase **Max Tool Calls Per Response** to `20`.

> [!IMPORTANT]
> Do not set the limit higher than `20`, because this may affect the performance of other workshop participants.

![Increase the tool-call limit to 20](01_warmup_files/pictures/12-increase-tool-call-limit.png)


### Prompt 1: Request the Mapping

> I want to create a structure map, including representation maps, which maps from the data structure definition `DEMO_BANK:DSD_BANK_REPORT` to the target DSD `DEMO_BANK:DSD_BSI_COLLECTION_DEMO`. This is an example dataset:
>
> ```csv
> bank,period,metric,customer_segment,value
> BANK_A,2026-10,LOAN_STOCK_EUR,PERSONAL,120
> BANK_A,2026-10,DEPOSIT_STOCK_EUR,PERSONAL,180
> BANK_A,2026-10,LOAN_STOCK_EUR,CORPORATE,250
> BANK_B,2026-10,LOAN_STOCK_EUR,PERSONAL,90
> BANK_B,2026-10,DEPOSIT_STOCK_EUR,PERSONAL,140
> BANK_B,2026-10,LOAN_STOCK_EUR,SME,45
> ```
>
> Try to derive the value mappings by analysing the underlying codelists.
>
> Please answer very concisely in 5–10 lines: Can you create the mapping out of the box? If not, what is the most important missing information?

### Prompt 2: Provide the Missing Information

> Fix the following values:
>
> `FREQ=M, REF_AREA=DE, ADJUSTMENT=N, MATURITY_ORIG=A, BS_SUFFIX=E, UNIT_MULT=6, COUNTERPART_AREA=U6`
>
> The value is in EUR millions.
>
> Derive the value mapping for `metric` → `BS_ITEM` from the codelists.
>
> Use a multi-component map to map `metric` to `BS_ITEM`, `DATA_TYPE`, and `CURRENCY_TRANS`.
>
> The reporting owner confirms that `BANK_B`’s SME segment contains only non-financial corporations classified in `S.11`. Sole proprietors and other household businesses are excluded.
>
> Based on these assumptions, please output only the structure and representation maps.

### Prompt 3: Make the Mapping Bank-Specific and Create It

> Please make the representation map `RM_CUSTOMER_SEGMENT_TO_BS_COUNT_SECTOR` specific to the bank so that the value `SME` is mapped to target `2240` only for `BANK_B`.
>
> Please create the structures now.

### Example Agent Responses

The following videos show the agent’s response during one run of each prompt. Actual responses may differ.

#### Prompt 1 Response

[Download the Prompt 1 response video](01_warmup_files/pictures/01-prompt-structure-map-request.mp4?raw=1)

#### Prompt 2 Response

[Download the Prompt 2 response video](01_warmup_files/pictures/02-prompt-mapping-assumptions.mp4?raw=1)

#### Prompt 3 Response

[Download the Prompt 3 response video](01_warmup_files/pictures/03-prompt-create-structures.mp4?raw=1)

### Hints

- Some values are not present in the source dataset but are required by the target structure. Use the fixed values from Prompt 2.
- A multi-component map is required to map `metric` to `BS_ITEM`, `DATA_TYPE`, and `CURRENCY_TRANS`, because the source values contain three pieces of information that must be separated.
- The mappings from `CUSTOMER_SEGMENT` to `BS_COUNT_SECTOR` must be bank-specific, at least for the value `SME`.

> [!CAUTION]
> Actual responses will differ. You can start a new chat or check the results in FMR at any time. This exercise requires some familiarity with structure maps and representation maps. If you need help, ask a neighbour, consult the [SDMx documentation](https://docs.sdmx.org/3.1/), ask **SDMx Nestor**, or ask the chat interface to explain the concepts.

![Open SDMx Nestor for assistance](01_warmup_files/pictures/13-open-sdmx-nestor.png)

### Final Acceptance Test

1. Open **Structure Maps** in FMR.
2. Select the structure map and click **Test Mapping**.

   ![Select the structure map and click Test Mapping](01_warmup_files/pictures/14-test-structure-map.png)

3. Enable **Data Validation**, select `submission.csv`, and click **Start Test**.

   ![Configure and start the mapping test](01_warmup_files/pictures/15-configure-mapping-test.png)

4. The test should pass for 6 of the 7 rows. It should identify the `OTHER` value in `CUSTOMER_SEGMENT` as invalid.

   ![Review the mapping test results](01_warmup_files/pictures/16-review-mapping-test-results.png)

### Generalise the Bank-Specific Mapping

The `CUSTOMER_SEGMENT` to `BS_COUNT_SECTOR` representation map is likely to be bank-specific even for `PERSONAL` and `CORPORATE`. Try to generalise it so that `PERSONAL` and `CORPORATE` are mapped independently of the originating bank, while `SME` still applies only to `BANK_B`.

## Optional Exercise 2: Map to the ECB Data Structure

Try to create a mapping between `DEMO_BANK:DSD_BSI_COLLECTION_DEMO` and `ECB:ECB_BSI1`. Consider the following questions:

- Is any information missing?
- Can all required operations be covered by structure maps and representation maps?
- Does it make semantic sense to perform this mapping?
- How could `DSD_BSI_COLLECTION_DEMO` be extended for this purpose?
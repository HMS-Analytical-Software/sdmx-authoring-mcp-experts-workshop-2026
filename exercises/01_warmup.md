
This exercise is about getting a feeling for the capabilities of the MCP server but also the limits when it comes to letting the AI assume too much.

This exercise based on the environment we created in the exercise before and requires the updated MCP server to run. 

As a first step, we need to create a new agency for the exercise. This will demonstrate how conveiently you can creaet SDMx artifacts now. Create a new thread:

[picture]

Enter the following prompt and ensure in FMR that the agency has been created.

Prompt: Create an agency DEMO_BANK with version 1.0 under parent agency SDMX.

[pciture]

[picture]

As a second step, we need to upload metadata to FMR. Go FMR in the SDMx lab Cockpit.
[picture]

On the right top side there is a button "Load Structures" Click on it.

[picture]

Choose the ECB_BSI.xml-file from the exercise folder (you may need to download it first). Leave Action as Replace. Click Import Content.
[picture]

You can ignore the warning about invalid structures. These are Category Schemes we don't need for that exercise. 

[picture]

Do the same for the structures_from_demo_bank.xml. This should run through with any error given that you created the agency DEMO_BANK correctly in the first step. We leave the Submission Report here for your reference:

[picture]

Exercise:
Let's switch to a more AI-style way of working. Instead of having a look in FMR about the data structures we just uploaded use the chat interface to let you explain the artifacts. Please keep in mind that your actual answer can differ.

Prompt: I have uploaded the following data structures DEMO_BANK:DSD_BANK_REPORT, DEMO_BANK:DSD_BSI_COLLECTION_DEMO and ECB:ECB_BSI1. Could you analyze the structure and infer their purpose? Answer concisely.

[picture]

Try another prompt like: Can you explain the term Balance Sheet Items so I have enough information to understand the ECB data structure?

You should be able to answer the following questions:
- What is the relationship between the three data structure definitions? Which one is more granular?
- What is a Balance Sheet Item?
- What is the difference between DEMO_BANK:DSD_BANK_REPORT and DEMO_BANK:DSD_BSI_COLLECTION_DEMO?


For the next exercise we need to increase the tool call limit.

[reuse picture from exercise one to get to settings of agent]

Increase the number to 20. Please avoid setting it higher as this might impact the performance of other workshop participants.
[picture]

Let's try to find the limits and capibilites of the agent. In the following, there is an example conversation given that led to the wished creation of a structure map between DEMO_BANK:DSD_BANK_REPORT and DEMO_BANK:DSD_BSI_COLLECTION_DEMO. The ultimate goal is to have this structure map between DEMO_BANK:DSD_BANK_REPORT and DEMO_BANK:DSD_BSI_COLLECTION_DEMO so we can upload the submission.csv file to FMR and validate it.

These are the three prompts:


## Prompt 1

I want to create a structure map, including representation maps, which maps from the data structure definition DEMO_BANK:DSD_BANK_REPORT to the target DSD DEMO_BANK:DSD_BSI_COLLECTION_DEMO. This is an example dataset:

bank,period,metric,customer_segment,value

BANK_A,2026-10,LOAN_STOCK_EUR,PERSONAL,120
BANK_A,2026-10,DEPOSIT_STOCK_EUR,PERSONAL,180
BANK_A,2026-10,LOAN_STOCK_EUR,CORPORATE,250
BANK_B,2026-10,LOAN_STOCK_EUR,PERSONAL,90
BANK_B,2026-10,DEPOSIT_STOCK_EUR,PERSONAL,140
BANK_B,2026-10,LOAN_STOCK_EUR,SME,45

Try to derive the value mappings by analyzing the underlying codelists.
Please answer very concisely in 5-10 lines: Can you create the mapping out-of-the-box? If not, which are the most important missing information?


## Prompt 2

Fix the following values:
FREQ=M, REF_AREA=DE, ADJUSTMENT=N, MATURITY_ORIG=A, BS_SUFFIX=E, UNIT_MULT=6, COUNTERPART_AREA=U6

The value is EUR millions.

Derive the value mapping for metric -> BS_ITEM from the codelists.

Use a multi-component map to map metric to BS_ITEM, DATA_TYPE, and CURRENCY_TRANS.

The reporting owner confirms that BANK_B’s SME segment contains only non-financial corporations classified in S.11. Sole proprietors and other household businesses are excluded.


Based on these assumptions, please only output the structure and representation maps.


## Prompt 3

Please make the representation map RM_CUSTOMER_SEGMENT_TO_BS_COUNT_SECTOR specific to the bank so that the value SME is only mapped to target 2240 for BANK_B.

Please create the structures now.


Here you can three videos showing the reponse of the agent in that individual run:

[videos]

Here are some additional information which might help:
- Some values are not present in the dataset but in the target structure. See the second prompt for the fixed value you need.
- A multi-component map to map metric to BS_ITEM, DATA_TYPE, and CURRENCY_TRANS is required as the values contain three information which you be split.
- The mappings from CUSTOMER_SEGMENT to BS_COUNT_SECTOR should be bank-specific (at least the value SME).

Caution: The actual responses will differ. You can alsways start a new chat or go to FMR and check the result. This exercise requires a certain amount of knowledge about structure maps and representation maps. If you have difficulties, ask your neighbor, go to https://docs.sdmx.org/3.1/ or ask SDMx NESTOR which is linked in the lab. Or ask the chat interface itself to explain it to you.

[picture sdmx nestor]

Final acceptance: Choose the structure maps in FMR:
[picture]
CLick on Test Mapping. 
[pciture]
Enable Data Validation. Choose the submission.csv. Click on Start Test
[picture]
The test should be green for 6 of 7 rows. It should catch the OTHER in CUSTOMER_SEGMENT.
[pciture]

Optional exercise: The representation map from CUSTOMER_SEGMENT to BS_COUNT_SECTOR is likely to bank-specific even for the value PERSONAL and CORPORATE. Find out if you can generalize the representation map such that PERSONAL and CORPORATE get mapped independtly of the origin bank. SME should still only apply for BANK_B.


Optional exercise: try to create a mapping between DEMO_BANK:DSD_BSI_COLLECTION_DEMO and ECB:ECB_BSI1. Are information missing? Can all required operations be covered by structure maps and representation maps? Does it semantically make sense to do that? How could we extend DSD_BSI_COLLECTION_DEMO to cover that purpose?
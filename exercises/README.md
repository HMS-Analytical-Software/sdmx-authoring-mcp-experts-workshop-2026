# Workshop exercises

`*` marks a required activity. Choose one of the five challenges on sheet 3.

```mermaid
%%{init: {"look": "classic", "diagramPadding": 28, "flowchart": {"subGraphTitleMargin": {"top": 14, "bottom": 10}}}}%%
flowchart LR
    subgraph setup["0 · Set up the environment"]
        direction TB
        s0["MCP server and lab connection<br/>Start, enable and verify a server; get to know the lab"]
        s1["Clone and start the server *"]
        s2["Enable it in AnythingLLM *"]
        s3["Verify the FMR connection *"]
        s0 ~~~ s1 ~~~ s2 ~~~ s3
    end

    subgraph warmup["1 · Explore MCP capabilities"]
        direction TB
        w0["Agencies, data structures and maps<br/>Select a tool and evaluate results"]
        w1["Review and select an MCP tool *"]
        w2["Prepare FMR and import structures *"]
        w3["Analyse the uploaded structures *"]
        w4["Create and test a structure map"]
        w5["Generalise the bank-specific map"]
        w6["Map to the ECB data structure"]
        w0 ~~~ w1 ~~~ w2 ~~~ w3 ~~~ w4 ~~~ w5 ~~~ w6
    end

    subgraph duplicates["2 · Create and find duplicates"]
        direction TB
        d0["Codelists and agent configuration<br/>Guide an agent and verify its output<br/>Compare changes to prompts and tools"]
        d1["Set the tool-call limit *"]
        d2["Import sample codelists *"]
        d3["Create and verify a duplicate *"]
        d4["Try other duplicate types"]
        d5["Add a real-world example"]
        d6["Configure and test a search agent"]
        d7["Extend search across agencies"]
        d8["Improve the MCP tool output"]
        d0 ~~~ d1 ~~~ d2 ~~~ d3 ~~~ d4 ~~~ d5 ~~~ d6 ~~~ d7 ~~~ d8
    end

    subgraph challenges["3 · Choose your challenge"]
        direction TB
        c0["Open SDMX use cases<br/>Select and improve AI building blocks"]
        c1["Choose one challenge *"]
        c2["Refine the duplicate-finding agent"]
        c3["Find a codelist to reuse"]
        c4["Search the catalogue"]
        c5["Draft a migration map"]
        c6["Check references before retirement"]
        c7["Compare results *"]
        c0 ~~~ c1 ~~~ c2 ~~~ c3 ~~~ c4 ~~~ c5 ~~~ c6 ~~~ c7
    end

    setup --> warmup --> duplicates --> challenges

    classDef overview stroke:#64748b,stroke-width:1.5px
    classDef required stroke:#287766,stroke-width:1.5px
    classDef optional stroke:#94a3b8,stroke-width:1px,stroke-dasharray:4 3
    class s0,w0,d0,c0 overview
    class s1,s2,s3,w1,w2,w3,d1,d2,d3,c1,c7 required
    class w4,w5,w6,d4,d5,d6,d7,d8,c2,c3,c4,c5,c6 optional

    click s1 href "00_set_up_environment.md#clone-and-start-the-mcp-server"
    click s2 href "00_set_up_environment.md#enable-the-new-mcp-server-in-anythingllm"
    click s3 href "00_set_up_environment.md#verify-the-connection-to-fmr"
    click w1 href "01_warmup.md#exercise-1-review-the-mcp-tools"
    click w2 href "01_warmup.md#prepare-fmr-for-the-warm-up"
    click w3 href "01_warmup.md#exercise-2-analyse-the-uploaded-structures"
    click w4 href "01_warmup.md#optional-exercise-1-create-a-structure-map"
    click w5 href "01_warmup.md#generalise-the-bank-specific-mapping"
    click w6 href "01_warmup.md#optional-exercise-2-map-to-the-ecb-data-structure"
    click d1 href "02_finding_duplicates.md#prepare-the-environment"
    click d2 href "02_finding_duplicates.md#upload-the-prepared-codelists"
    click d3 href "02_finding_duplicates.md#create-and-verify-a-technical-duplicate"
    click d4 href "02_finding_duplicates.md#optional-create-a-different-kind-of-duplicate"
    click d5 href "02_finding_duplicates.md#optional-exercise-1-add-a-real-world-example"
    click d6 href "02_finding_duplicates.md#optional-exercise-2-configure-and-test-a-duplicate-finding-agent"
    click d7 href "02_finding_duplicates.md#optional-extension-of-exercise-3-search-across-all-agencies"
    click d8 href "02_finding_duplicates.md#optional-exercise-5-improve-the-mcp-tool-output"
    click c1 href "03_open_challenges.md#overview"
    click c2 href "03_open_challenges.md#challenge-1-refine-the-duplicate-finding-agent"
    click c3 href "03_open_challenges.md#challenge-2-find-a-codelist-to-reuse"
    click c4 href "03_open_challenges.md#challenge-3-search-the-catalogue-without-a-starting-codelist"
    click c5 href "03_open_challenges.md#challenge-4-draft-a-migration-map"
    click c6 href "03_open_challenges.md#challenge-5-check-references-before-recommending-retirement-optional-coding"
    click c7 href "03_open_challenges.md#compare-results"
```

## Task links

Open an activity directly in the local exercise file:

| Worksheet | Required | Optional or choose one |
| --- | --- | --- |
| [0 · Setup](00_set_up_environment.md) | [Start the server](00_set_up_environment.md#clone-and-start-the-mcp-server) · [Enable it](00_set_up_environment.md#enable-the-new-mcp-server-in-anythingllm) · [Verify the connection](00_set_up_environment.md#verify-the-connection-to-fmr) | |
| [1 · Warm-up](01_warmup.md) | [Review and select an MCP tool](01_warmup.md#exercise-1-review-the-mcp-tools) · [Prepare FMR](01_warmup.md#prepare-fmr-for-the-warm-up) · [Analyse structures](01_warmup.md#exercise-2-analyse-the-uploaded-structures) | [Create and test a map](01_warmup.md#optional-exercise-1-create-a-structure-map) · [Generalise the map](01_warmup.md#generalise-the-bank-specific-mapping) · [Map to the ECB structure](01_warmup.md#optional-exercise-2-map-to-the-ecb-data-structure) |
| [2 · Finding duplicates](02_finding_duplicates.md) | [Set the tool-call limit](02_finding_duplicates.md#prepare-the-environment) · [Import codelists](02_finding_duplicates.md#upload-the-prepared-codelists) · [Create and verify a duplicate](02_finding_duplicates.md#create-and-verify-a-technical-duplicate) | [Try other duplicate types](02_finding_duplicates.md#optional-create-a-different-kind-of-duplicate) · [Add a real-world example](02_finding_duplicates.md#optional-exercise-1-add-a-real-world-example) · [Test a search agent](02_finding_duplicates.md#optional-exercise-2-configure-and-test-a-duplicate-finding-agent) · [Search across agencies](02_finding_duplicates.md#optional-extension-of-exercise-3-search-across-all-agencies) · [Improve the tool output](02_finding_duplicates.md#optional-exercise-5-improve-the-mcp-tool-output) |
| [3 · Open challenges](03_open_challenges.md) | [Choose one challenge](03_open_challenges.md#overview) · [Compare results](03_open_challenges.md#compare-results) | [Refine the agent](03_open_challenges.md#challenge-1-refine-the-duplicate-finding-agent) · [Find a codelist to reuse](03_open_challenges.md#challenge-2-find-a-codelist-to-reuse) · [Search the catalogue](03_open_challenges.md#challenge-3-search-the-catalogue-without-a-starting-codelist) · [Draft a migration map](03_open_challenges.md#challenge-4-draft-a-migration-map) · [Check references](03_open_challenges.md#challenge-5-check-references-before-recommending-retirement-optional-coding) |

# Exercise 0: Set Up the Environment

## Overview

The purpose of this first exercise is to set up your SDMX Lab workspace with the MCP server contained in this repository. Some manual steps are required because the current SDMX Lab uses an older version of the MCP server.

These steps show how to use the integrated AIO Sandbox to create and update MCP servers that can be activated and tested in AnythingLLM. This server is also an example of how to use `pysdmx` to connect to FMR. You will also become familiar with different settings and factors to consider when configuring an agent. These settings are specific to AnythingLLM, but they illustrate the types of decisions that may also be relevant in other applications.

## Open VS Code in the AIO Sandbox

1. Open your SDMX Lab instance and log in with your own credentials.
2. Scroll down to **AIO Sandbox** and click **Open** for **VSCode Server**.

   ![Open VS Code in the AIO Sandbox](00_set_up_environment_files/pictures/01-open-vscode-in-aio-sandbox.png)

   A new tab will open. You may need to enter your login credentials again.

## Clone the MCP Server Repository

In VS Code, open a new terminal by pressing <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>C</kbd>, or by selecting **Terminal > New Terminal** from the menu. Depending on your screen size, the menu may appear at the top or on the left side of the window.

![Open a new terminal in VS Code](00_set_up_environment_files/pictures/02-open-a-new-terminal.png)

Copy and run the following command:

```bash
git clone https://github.com/HMS-Analytical-Software/sdmx-authoring-mcp-experts-workshop-2026.git
```

![Clone the repository](00_set_up_environment_files/pictures/03-clone-repository.png)

## Configure the Environment

Copy the `.env` file from the outdated server. The old version of the MCP server is also running in the AIO Sandbox, so we can reuse its configuration. The second command changes the port to one of the ports reserved for individual user applications in AnythingLLM:

```bash
cp ./sdmx-audit-mcp/.env ./sdmx-authoring-mcp-experts-workshop-2026/.env
sed -i 's/^PORT=.*/PORT=3001/' ./sdmx-authoring-mcp-experts-workshop-2026/.env
```

![Copy the environment configuration and set port 3001](00_set_up_environment_files/pictures/04-copy-environment-configuration.png)

## Start the MCP Server

Change to the repository directory and start the MCP server. This is a simple Python application managed with `uv` and based on FastMCP.

```bash
cd sdmx-authoring-mcp-experts-workshop-2026/
uv run --python 3.12 --env-file .env server.py
```

The result should look similar to the following screenshot. Make sure that port `3001` is shown. If it is not, ask a facilitator for help.

![MCP server running on port 3001](00_set_up_environment_files/pictures/05-start-mcp-server.png)

## Open AnythingLLM

Return to the SDMX Lab cockpit and open **AnythingLLM**. You may need to enter your password again.

![Open AnythingLLM from the SDMX Lab cockpit](00_set_up_environment_files/pictures/06-open-anythingllm.png)

## Configure Agent Skills

1. Open **Settings** in AnythingLLM.

   ![Open AnythingLLM settings](00_set_up_environment_files/pictures/07-open-anythingllm-settings.png)

2. Select **Agent Skills**, then click the configuration button for the agent.

   ![Open Agent Skills settings](00_set_up_environment_files/pictures/08-open-agent-skills.png)

3. Turn off **Intelligent Skill Selection** so that the agent can access all tools provided by the MCP server at all times. In a production application, automatic skill and tool selection may be useful for reducing token usage. For this workshop, however, we will turn it off to reduce the number of factors that could cause errors.
4. Leave **Max Tool Calls Per Response** set to `10`. We may revisit this setting later to explore its consequences. For now, it means that the agent can call the MCP server up to 10 times per response—or, in simplified terms, take up to 10 steps before stopping.

   ![Disable intelligent skill selection and keep the tool-call limit at 10](00_set_up_environment_files/pictures/09-configure-agent-skill-settings.png)

5. Ensure that all other agent skills remain disabled, as we likely configured them in an earlier exercise.

   ![Verify that the other agent skills are disabled](00_set_up_environment_files/pictures/10-verify-agent-skills-disabled.png)

## Configure the User MCP Server

Scroll down to the **MCP Server Configuration** section.

> [!IMPORTANT]
> If the settings icon is not visible, especially on a smaller laptop display, **zoom out in your browser** until it appears.

Click each currently enabled MCP server and turn it off. The following servers are expected to be enabled initially, and **must be disabled**:

- **Default Sdmx Discovery**
- **Dummy Mcp Example**
- **Experimental Sdmx Audit Tools**

You may need to reload the page to see the resulting changes. **Experimental Sdmx Audit Tools** is the old version of this MCP server and contains tools only for agencies and codelists. The updated version supports additional artefacts, such as data structure definitions, concept schemes, and structure maps.

If prompted, click **OK** to confirm that you want to stop each MCP server.

![Stop the currently enabled MCP servers](00_set_up_environment_files/pictures/11-stop-existing-mcp-servers.png)

You should see a success message after each server is stopped.

![Confirm that an MCP server was stopped](00_set_up_environment_files/pictures/12-confirm-mcp-server-stopped.png)

Now select the user MCP server slot named **Experimental User Mcp 3001**. This slot is a port placeholder for your own MCP servers running in the SDMX Lab AIO Sandbox. AnythingLLM does not currently allow MCP servers to be configured dynamically, so three slots with fixed ports have been preconfigured. You can use ports `3001`, `3002`, and `3003`. In this exercise, we use `3001`, as configured when starting the server.

![Start Experimental User Mcp 3001](00_set_up_environment_files/pictures/13-start-user-mcp-3001.png)

Confirm the start if prompted. You should see a success message.

![Confirm that Experimental User Mcp 3001 was started](00_set_up_environment_files/pictures/14-confirm-user-mcp-3001-started.png)

Reload the browser page with <kbd>F5</kbd>, because AnythingLLM does not display the tools automatically. Reselect the user `3001` MCP server. You should see **31 enabled tools**.

![Review the 31 enabled MCP tools](00_set_up_environment_files/pictures/15-enabled-mcp-tools-overview.png)

You can ignore the warning about context consumption for now; it relates to the earlier discussion of tool selection.

## Exercise 1: Review the MCP Tools

> [!TIP]
> **Your task:** Scroll through the tool list and examine the inputs and outputs. Record the answers to the following questions:
>
> - Which types of artefacts are supported?
> - Which operations are supported?
> - Is a delete operation available?

## Prepare the Chat Workspace

Return to the AnythingLLM chat interface using the return icon at the bottom left.

![Return to the AnythingLLM chat interface](00_set_up_environment_files/pictures/16-return-to-anythingllm-chat.png)

Use the **DEFAULT #1** workspace for your chat experiments. The other workspaces are backups in case the background LLM reaches a rate limit. Switch only if a facilitator instructs you to do so, because the backup workspaces may be disabled.

At the top of the screen, you can see that the selected model is `gpt-5.6-luna`. It provides strong capabilities at a low cost. Do not change the model or alter its settings, as doing so may cause you to lose access to the model.

Finally, verify that the MCP server is listed under **Agent Skills**.

![Verify that the MCP server is available in the chat](00_set_up_environment_files/pictures/17-verify-mcp-server-in-chat.png)

## Create and Verify Artefacts

## Exercise 2: Create an Agency and a Codelist

> [!TIP]
> **Your task:** Use the MCP server to create an agency and a codelist with the example prompts below. Because chatbot interactions are not deterministic, a particular prompt may not produce the same result every time.

#### Prompt 1

> Create an agency `MCP_SERVER_TEST` under the parent agency `SDMX`.

![Agency creation result](00_set_up_environment_files/pictures/18-create-agency-result.png)

#### Prompt 2

> Create a codelist in agency `MCP_SERVER_TEST`. ID: `TEST_CODELIST`. Copy the codes from `SDMX:CL_CONF_STATUS`.

![Codelist creation result](00_set_up_environment_files/pictures/19-create-codelist-result.png)

### Verify the Results in FMR

Switch to FMR and check whether both actions succeeded. Confirm that the codelist contains the codes you requested. You can also open another chat and ask the agent to verify this for you.

![Verify the agency in FMR](00_set_up_environment_files/pictures/21-verify-agency-in-fmr.png)

![Verify the codelist in FMR](00_set_up_environment_files/pictures/20-verify-codelist-in-fmr.png)

This completes the environment setup and the first round of exercises.
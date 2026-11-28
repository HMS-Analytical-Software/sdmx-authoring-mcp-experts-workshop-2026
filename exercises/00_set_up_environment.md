## Overview
The purpuose of this first exercise is to set up your SDMx labspace with the MCP server contained in this repo. There are some manual steps needed as the current SDMx lab uses an old version of the MCP server. The steps here will show how you can use the integrated AIO sandbox by yourself to create and update MCP servers which can be activated and tested in AnythingLLM. This server is also a good example for using pysdmx to connect to FMR. You will also get to know the different settings and factors you have take into account when setting up an agent. Of course, they are specific to the application we are using but give a grasp of the general decisions you have take.

Open your SMDx lab instance and login with your own credentials.
Scroll down to the AIO sandbox and click on open VS code:
[picture 1]
An new tab will open you may be required to re-enter your login credentials.

In Visual Studio Code open the command line:
Press [ctrl] + [shift] + C or go to Menu > Terminal > new Terminal. Depending on your screen size the menu may also be on the top of the screen instead on the left.
[picture 2]

Copy and execute the following command:
git clone https://github.com/HMS-Analytical-Software/sdmx-authoring-mcp-experts-workshop-2026.git

[picture 3]

Copy the .env file from the outdated server. The old version of the mcp server is also running from the AIO sandbox. We will copy its configuration. The second command will change the port to own of the ports reserved for user individual applications in AnythingLLM.
cp ./sdmx-audit-mcp/.env ./sdmx-authoring-mcp-experts-workshop-2026/.env
sed -i 's/^PORT=.*/PORT=3001/' ./sdmx-authoring-mcp-experts-workshop-2026/.env

Now we can start the mcp server from the command line. The mcp server is just a simple python uv application which uses default packages like fastMCP to set up an MCP server.
cd sdmx-authoring-mcp-experts-workshop-2026/
uv run --python 3.12 --env-file .env server.py

The result should look like this. Please make sure that the port is 3001. Otherwise ask a facilitator to help you.

[picture 5]


Now go back to the cockpit of SDMx lab and open AnythingLLM. You may need to re-enter your password.

[picture]

Go to settings in AnythingLLM:

[picture]

Then go to Agent Skills and click on the configuration button for the agent.

[pciture]

Now we turn off the intelligent skill selection because we want the agent to be able access all tools of our mcp server all the time. For a productive application, it may make sense to have such a skill and tool selector to save tokens. However, we will turn this off here to have less factors for errors. Leave the Max Tool Calls Per Response at 10. We may go back later to that setting to experiment with is consequences. For now, it means that agent can only call the mcp server 10x times meaning (simplified) that it can take only 10 steps before stopping.
[pciture]

Make sure that all other agent skills are still turned off like we likely did for a previous exercise.

[pciture]

Now scroll down on that setting page to the MCP server Configuration.
Attention!: For the next step, you may need to zoom out! On small display like laptops the settings icon may not be visible otherwise.

Click on every MCP server which is currently turned on and turn it off. This should be: Default Sdmx Discovery, Dummy Mcp Example, Experimental Sdmx Audit Tools. You may need to reload the page to see the effect. Experimental Sdmx Audit Tools was is the old version of our mcp server and contains only tools for agencies and codelists. We will now see that the updated version contains a lot of more artefacts like DSDs, concept schemes and structure maps.
Press OK if you are prompted to confirm to stop the MCP server.
[picture]

You should see a success message for each MCP server:

[picture]

Now go to the mcp server slot for users which is namely: Experimental User Mcp 3001. This is just a port placeholder for your own mcp servers you run in the SDMx lab via the AIO sandbox. As AnythingLLM does not allow to configure MCP servers on the fly, we were required to preconfigure 3 slots with fixed ports. The three ports you can use are 3001, 3002, and 3003. We are using 3001 as you have seen when starting the MCP server.

[picture]

Confirm the start if prompted. You should see a success message:

[picture]

Now reload the browser page ([F5]) as AnythingLLM does not display the tools automatically. Reselect the user 3001 mcp server and you should see 31 enabled tools.

[picture]

We can ignore the warning about context consumption for now (see the previous comment).

Exercise:
Scroll through the list of tools and have a look at their inputs and outputs. Understand which different types of artifacts are supported and what operations. Note down:
Which artifacts are supported? Which operations are supported? Is a delete operation available?


Let's go back to the AnytingLLM chat inteface by clicking on the return icon on the left bottom:
[picture]

Use the DEFAULT #1 workspace for your chat experiments. The other workspace are backups if we are running into a rate limit of the llm model used in the background. The facilitator will tell you to switch if needed. Do not switch on your own as the backups may be disabled. You can see on the top of the screen that we are using gpt-5.6-luna which provides strong capabilites for a very low price. Don't change the model or alter any settings there as may lose access to the model then. Do a final check if the mcp server is listed in Agent Skills:

[picture]

Exercise:
create an agency and a codelist using the mcp server. Below you find example prompts to do that and screenshots what the answers might be. As interacting with a chatbot is not deterministic, we cannot tell before if a certain prompt works all the time. Switch to FMR and check if your actions did work out. Confirm if the codelist contains the codes you prompted for. YOu may also use another chat to exactly ask that question.

Prompt 1:
Create an agency MCP_SERVER_TEST under parent agency SDMX.

Prompt 2:
Create a codelist in agency MCP_SERVER_TEST. ID: TEST_CODELIST. Copy the codes from SDMX:CL_CONF_STATUS.


[picture]
[picture]
[picture]
[picture]

This finishes the setup of the environment and the first round of exercises.
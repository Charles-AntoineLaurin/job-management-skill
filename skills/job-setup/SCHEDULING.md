# Recurring search

A plugin cannot create a scheduled task. The person creates it in Claude Desktop; guide them.

1. Ask whether they want a recurring search (default: no) and how often (recommended: daily).
2. Check the job source. The Indeed connector must be configured, and the discovery skill must be available in this session. If the discovery skill is not available, say that the recurring search is not available yet and stop.
3. Write the text of the task, using the person's workspace path, for them to paste:

   > In this folder, run the job-discovery skill, then tailor a CV for each posting scored 1 or 2. Nobody is available to answer questions: put anything that needs an answer in the queue as questions pending. Never send or submit anything.

4. Explain how to create it: in Claude Desktop, create a scheduled task, choose the workspace as its folder, paste the text and pick the frequency. Menu names may differ between versions, so describe the steps in general terms and do not invent button names.
5. State the limits: the task only runs while the application is open and the computer is awake; it asks no question; it prepares drafts and never sends anything.
6. Record `schedule` in the configuration with `config_tool.py`.

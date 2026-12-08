# Worked examples

These examples use the user's selected folder. Replace paths with that folder;
do not copy a maintainer's profile or assume the project lives on drive D:.

## 1. Check a portable installation

Extract the official application ZIP so ProjectAura.exe, _internal, bridge,
docs, examples and licences remain together. From this skill's folder, run:

```powershell
python scripts/check_setup.py --mode portable --portable-root "C:\Projects\ProjectAura" --json
```

This optional checker needs Python to run; the portable application itself does
not. Expected result: `ready`, with each required component present. A `missing`
result identifies an incomplete extraction. No app, microphone, camera or
personal profile is opened. Then open ProjectAura.exe, use Appearance to choose
a look, close with **Menu → Quit**, and reopen to confirm the saved selection.

## 2. Try saved preferences without touching a real profile

After source setup, from the repository root:

```powershell
.\.venv\Scripts\python.exe examples/agensi/isolated_preferences.py
```

Or use the bundled example from this skill:

```powershell
python examples/isolated_preferences.py --repo-root "C:\Projects\Project-Aura"
```

Expected result: a PASS line for violet / stealth / pixie restored from a
disposable database. The bridge remains disabled. The example removes its own
temporary profile and leaves normal preferences alone. These are Studio
appearance settings, not changes to the experimental 3D mesh or outfit.

## 3. Request a visible change through MCP

Start Aura and enable its Connection option. Use **Copy MCP setup** to connect
the selected local client. Ask: “Read Aura's current appearance and propose a
violet stealth look with pixie hair.” The agent reads aura_status, then uses the
available aura_propose_appearance tool with supported choices from that result.

Expected result before approval: a request identifier and a pending review in
Aura. Approve it locally, then read aura_request_status for that identifier.
Report the returned result; a queued request alone does not establish success.
Pause or decline to stop the proposal. Tool schemas and the installed version
take precedence over example field names.

## 4. Make a first contribution

Follow contributor setup, run the read-only checker and the isolated preference
example, then the source tests. For an onboarding issue, include the route,
Windows/Python/Aura versions, failed check and expected behavior. Keep real
profiles, credentials, screenshots of private work and locally licensed assets
out of attachments. A documentation or test fix does not require Unreal or
approval of the current character design.

## 5. Bring a custom Pets creation into Aura

Request: "Use this exported pet as another model in my source Aura installation.
Keep the existing models. Use my attribution and private-use license; show me
its movement after importing it."

Follow [Pets model import](pets-as-models.md). Convert into a new folder, import
`model.json` and select the new entry. Check walking, waving, jumping and look
directions. Expected: a separate persistent model and visible motion. A malformed
export must leave the prior selection intact. Do not promise sprite imports in
an older portable build or claim structural checks prove good animation.

## 6. A private offline creative workspace

Request: "Put Aura's workspace on my data drive, connect my installed local
model and let her explore small ideas while idle. Keep freedom to try things
unrelated to my preferences."

Follow [private workspace](private-workspace.md). Verify a local generation
before enabling idle creativity and show the saved draft in Her studio. Explain
the quiet interval, daily limit and Pause. Keep cloud work disabled and describe
usage as observed activity, not a complete subscription quota. Use a disposable
demonstration profile for screenshots; never publish private drafts.

# Use a Pets creation as an Aura model

**Windows beta.11 and the current source version** include Original Aura and Anthropomorphic Aura
(formerly Catgirl Aura). Both use generated animation artwork and Aura's own
sprite player. Existing classic and jointed models remain selectable. These
additions are included in the beta.11 portable application ZIP.

The anthropomorphic example was created with the ChatGPT Work Pets skill.
Original Aura used the same reference-led animation-strip process with her
original 2D design. Neither includes ChatGPT application code, built-in pet
artwork or proprietary skill scripts. ChatGPT is needed for that authoring
route, not for playing an exported model locally in Aura.

## Choose an included model

Open **ProjectAura.exe** from the beta.11 portable ZIP, or follow
[Windows source setup](windows-setup.md) and open **Launch Aura Desktop.cmd**.
Use the tray's **Open Studio > Models**, select **Original Aura** or
**Anthropomorphic Aura**, and click **Use selected model**. **Float on desktop**
shows the companion. **Private workspace > Her studio** opens the little room.
Pause, Reduce motion and **Let animated Aura roam and explore** control movement.

## Ask GPT to make and install your own

Use a client where the Pets creation skill is actually available, attach an
original character reference you have permission to use, and try:

> Use the Pets creation skill to make an animated companion from this reference.
> Preserve the character's identity. Show me the motion previews and validate the
> finished v2 spritesheet. I also want the exported PNG or WebP for Project Aura;
> keep its provenance and explain what rights apply to the reference and output.

The skill generates and checks individual animation strips and look directions
before assembling its export. A single character picture is not an animation
pack. Follow the installed skill's validation process; do not copy its scripts
or proprietary application code into Aura. When a Pets connector is available,
request the selected custom pet's export through its supported download tool.
Keep the exported file locally; its download URL may expire.

Give a local coding agent the export and your Aura checkout:

> Add this exported Pets model to my Project Aura library using
> tools/create_sprite_pack.py. Preserve the existing models. Use my supplied
> name, attribution and license; do not invent redistribution permission.
> Validate the export, import its model.json, select it and show it walking,
> waving, jumping and looking around. Keep private reference images local.

A hosted chat needs a supported local connection or a local coding agent to
install files on your PC. The Agensi instruction pack alone does not grant
filesystem access or install the Pets skill.

## Import an export yourself

Aura supports this **specific v2 layout**: one transparent 1536 x 2288 PNG or
WebP, eight columns and eleven rows, with 192 x 208 cells. The converter refuses
other layouts instead of guessing a resize. The converter requires a source
checkout and Python; its resulting model.json works in the portable app. From
that source checkout:

```powershell
.\.venv\Scripts\python.exe tools/create_sprite_pack.py "C:\Art\my-pet.webp" "C:\Art\my-aura-model" --id my.companion --name "My companion" --author "Your chosen attribution" --license "Private use; redistribution not granted"
```

Use a new output folder. For artwork you can and want to share, supply its
actual license with `--license` and notice with `--license-file`. Creating a
pack does not grant rights or publish anything.

Open **Models > Import model.json…** and choose that folder's `model.json`.
Aura validates dimensions, transparent cells and SHA-256, copies only checked
image data and bounded license/provenance notices, and saves the selection.
Imported models remain separate library entries. Check the motion visually:
structural validation cannot judge identity, gait quality or correct gaze.

| Row | State | Used cells |
| --- | --- | --- |
| 0 | idle | 6 |
| 1 | running-right | 8 |
| 2 | running-left | 8 |
| 3 | waving | 4 |
| 4 | jumping | 5 |
| 5 | failed | 8 |
| 6 | waiting | 6 |
| 7 | running (active work / thinking) | 6 |
| 8 | review | 6 |
| 9–10 | look directions, clockwise from up | 16 total |

There are 57 standard frames and 16 direction poses. Aura maps these to walking,
work, waiting and reactions. Clothing is part of the images; sprite models have
no jointed equipment sockets or mouth lip sync.

## Provenance and sharing

Each included model has `LICENSE.txt`, `provenance.json` and a pinned checksum.
Its MIT grant covers the contributor's applicable rights; it does not promise
exclusive copyright in AI-generated images.

OpenAI's [individual terms](https://openai.com/policies/terms-of-use/) and
[business agreement](https://openai.com/policies/services-agreement/) assign
output rights as between the customer and OpenAI, to the extent allowed by law.
That does not clear rights in somebody else's reference or built-in pet artwork.
Keep custom exports local when sharing rights are uncertain. Before public
redistribution, retain the reference/output provenance and applicable license.
Account access, authoring tools and exported artwork have different terms.

See the models and previews in [Project Aura on GitHub](https://github.com/Alexflu/Project-Aura).

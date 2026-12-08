# Original Aura: animated 2D companion

Original Aura is the default for fresh profiles and the **Restore default Aura**
button. Open `Launch Aura 2D Studio.cmd` and choose **Float on desktop**.
**Models > Original Aura · animated 2D · default > Use selected model** selects
her explicitly. Anthropomorphic Aura (formerly Catgirl Aura), Classic Aura,
both existing rigs and imported models remain separate choices. Explicit saved
selections survive a restart, including the classic body's older saved selection.

This version uses the approved Stealth Striker artwork and the original 2D
atlas as visual references: short black/violet hair, violet eyes, human adult
proportions, black tactical clothing, stockings and boots. These are newly
generated animation frames; the original reference files are unchanged.

Original Aura shares Anthropomorphic Aura's offline roaming controller. She walks
left and right, looks around, waves, hops, thinks and inspects. Chat work,
requests for input, completion and errors trigger the corresponding reactions.
Pause, Reduce motion, dragging and open controls stop travel. The **Let
animated Aura roam and explore** preference applies to both animated bodies.
Right-click the floating companion for Larger/Smaller and other controls.

The artwork has nine animation states (57 frames) and sixteen look directions,
packed into a transparent RGBA PNG, 1536x2288, with 192x208 cells. The generated
clothing and accessories are part of the images; this model has no lip-sync or
equipment sockets. It uses the existing sprite player, without a Pets account
or service connection.

## Artwork and reproduction

Runtime files are in `aura/assets/original-aura/`: `spritesheet.png`,
`model.json`, `provenance.json` and `LICENSE.txt`. Artwork is provided under
the project's MIT terms to the extent the contributor holds applicable rights,
without claiming exclusive rights in AI-generated content.

The built-in image-generation tool produced a canonical reference and separate
animation strips, followed by coherent directional rows. Source images, the
exact row prompts, selected revisions, registration measurements, validation
and motion previews are retained in `artifacts/original-aura/`. The authoring
pass removed backgrounds, extracted connected figures, registered each row
with a shared scale, preserved the jump's vertical displacement, assembled
the atlas and removed chroma spill. No proprietary plugin/app code or built-in
pet artwork is included in the runtime asset directory.

## Checks

Run the regular unittest suite and `tools/gui_smoke.py`.
`python tools/catgirl_smoke.py --model @original --screenshots
artifacts/original-aura/ui` exercises the new model through real Tk controls,
including desktop movement, task signals, pause, resizing, switching back to
Anthropomorphic Aura and restart persistence. It uses a disposable profile and
simulated chat events. Run it without `--model` for the anthropomorphic model regression.

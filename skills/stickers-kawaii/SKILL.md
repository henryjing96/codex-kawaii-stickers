---
name: stickers-kawaii
description: Create a 9-GIF Chinese kawaii doodle sticker pack from reference images or text descriptions for animals, people, plush toys, mascots, characters, or objects, using parallel worker agents for row-strip generation after base approval by default. Use when the requested sticker style should feel cute, simple, hand-drawn, marker-doodle-like, big-headed, small-bodied, big-eyed, small-nosed, small-mouthed, expressive, and not overfitted to a specific species. Parent agent owns manifests, final spritesheet assembly, C2 handwritten Chinese captions, GIF edge cleanup, preview QA, repairs, and re-rendering from an existing base image and spritesheet.webp.
---

# Stickers Kawaii

## Purpose

Use this skill when the user wants a subject turned into a 9-piece animated GIF sticker pack in a cute simple-line kawaii doodle style. After the base is approved, the approved-base-to-row-strip stage uses parallel worker agents by default. The subject may be an animal, person, plush toy, mascot, character, object-with-face, or other user-provided identity:

`早安`, `晚安`, `哈哈`, `谢谢`, `委屈`, `疑惑`, `开心`, `累了`, `生气`.

Primary input is reference image(s) plus text describing the subject. Primary output is the GIF sticker pack. The workflow follows `hatch-pet-gifs`: create one canonical base image, wait for human approval, launch parallel worker agents for grounded row strips, validate/extract frames into a 9-row spritesheet, and render 9 GIF stickers.

Also use this skill when the user already has an approved `base.png` and `spritesheet.webp` and only wants to re-render the captioned GIF stickers, for example after changing fonts or caption style.

Default visual style: cute simple doodle sticker look like small chat stickers: thick uneven black marker outline, flat or lightly filled colors, minimal shading, round oversized head, tiny compact body, very large shiny eyes, tiny nose, tiny mouth, simple cheek blush when appropriate, and exaggerated but gentle expressions. Keep the style adaptable: preserve the input subject's species, age, gender presentation, outfit, markings, materials, and identity cues instead of forcing it to look like a cat or any fixed animal.

## Kawaii Style Contract

Apply these style traits while staying faithful to the user's actual subject:

- Use a simple marker-doodle sticker style: thick uneven black outline, clean simple shapes, flat fills, minimal shading, and charming hand-drawn wobble.
- Prefer cute proportions: very large rounded head, tiny compact body, oversized shiny eyes, small nose, small mouth, soft cheeks, and simple readable limbs or props.
- Use a limited friendly palette that follows the reference identity; warm yellow, cream, peach, blush, brown, and black accents are good defaults, but do not force them when the subject uses other colors.
- Make emotions clear and expressive but non-scary: happy, wronged, puzzled, tired, and angry states should read as adorable first.
- Add tiny attached emotion marks only when they help the expression and remain near or touching the subject; avoid loose clutter, dense effects, painterly texture, and background scenes.
- Generalize across inputs: for humans, keep recognizable hair, clothing, accessories, and facial traits; for animals, keep species-specific ears, snout, markings, tail, and body shape; for objects, keep the object silhouette and make the face/limbs secondary.
- Do not overfit to cat-specific features such as whiskers, triangular cat ears, cat paws, or cat fur unless the input subject is a cat or the user asks for cat styling.

## Output

Expected final bundle:

```text
run/
  decoded/base.png
  final/base.png
  final/spritesheet.webp
  qa/contact-sheet.png
  qa/stickers-preview.png
  qa/stickers/
    早安.gif
    晚安.gif
    哈哈.gif
    谢谢.gif
    委屈.gif
    疑惑.gif
    开心.gif
    累了.gif
    生气.gif
  qa/run-summary.json
```

The row strips should focus on subject animation only. During frame extraction, `extract_strip_frames.py` removes the chroma background and cleans anti-aliased chroma-key edge spill, including magenta/purple fringes from `#FF00FF` row strips. The final Chinese sticker labels are added deterministically by `render_sticker_gifs.py` so the text is stable and readable. The script also writes `qa/stickers-preview.png` by default so the user can inspect the first frame of every GIF quickly.

GIF edge cleanup is part of deterministic rendering. The clean source of truth is always `final/spritesheet.webp` (RGBA). `render_sticker_gifs.py` must render captioned GIFs from that spritesheet, then clean GIF edges before quantization:

- Pixels at or below alpha `24` become fully transparent.
- Semi-transparent edge pixels are pre-matted against `#ffffff` by default via `--gif-matte-color #ffffff`.
- This avoids magenta/purple fringe and isolated noisy pixels caused by GIF's one-bit transparency and palette quantization.
- If stickers are intended for a non-white chat background, rerender from `final/spritesheet.webp` with a matching `--gif-matte-color`.

Default caption style is the approved **C2 cute Chinese handwritten bold** style. Use a Chinese-capable handwritten or rounded font so all labels, including `谢谢`, render correctly and avoid Japanese font fallback.

- Optional env override: `STICKERS_KAWAII_FONT=/absolute/path/to/font.ttc`
- Optional index override for TTC collections: `STICKERS_KAWAII_FONT_INDEX=0`
- Built-in fallback attempts include common macOS and Linux CJK fonts, but the handwritten look is best when the user points the env vars at a suitable font.
- Fill: warm dark brown `#6a3b22`
- Stroke: creamy pale orange `#fff0d6`
- Stroke width: `7`
- Faux bold: enabled by slight multi-offset text drawing

## Visual Generation Rules

Use `$imagegen` for normal visual generation. Before generating base art or row strips, load and follow:

```text
${CODEX_HOME:-$HOME/.codex}/skills/.system/imagegen/SKILL.md
```

Do not draw, tile, edit, or synthesize subject visuals locally with Python, Pillow, SVG, canvas, HTML/CSS, or other code-native art. Local scripts may only prepare prompts, ingest selected imagegen outputs, remove chroma backgrounds, extract frames, validate geometry, compose the atlas, add deterministic text labels, render GIFs, and write summaries.

Do not ask `$imagegen` to draw the Chinese words inside the row-strip images. Keep generated row strips text-free; use deterministic caption rendering at the GIF stage.

Only the base job may be prompt-only. Every row-strip job must attach the listed grounding images from `imagegen-jobs.json`, including `references/canonical-base.png` and the matching `references/layout-guides/<state>.png` guide.

## Human Approval Gate

Always stop after the base image has been generated and recorded. Show the user the selected base image path, preferably with an inline image preview, and ask for explicit approval before generating any sticker row strips or GIFs.

Do not generate row strips, run repairs, finalize the atlas, or render sticker GIFs until the user confirms that the base image is acceptable.

If the user requests changes to the base, regenerate or repair only the base first, record the accepted replacement with `record_imagegen_result.py`, show it again, and wait for approval. The approved base becomes the canonical identity reference for every sticker.

## Parallel Row Generation

After the base image is explicitly approved and `decoded/base.png` plus `references/canonical-base.png` exist, use parallel worker agents for row-strip visual generation unless the user explicitly asks for a single-agent run.

The parent agent owns all filesystem state and deterministic processing:

- Prepare the run, generate the base, record the base, and wait for approval.
- Read `imagegen-jobs.json` and choose row jobs to delegate.
- Record accepted row sources with `record_imagegen_result.py`.
- Run finalization, GIF rendering, preview QA, repair queueing, and any re-render from `final/spritesheet.webp`.
- Do not let worker agents edit manifests, copy decoded files, run finalization, render GIFs, or repair the run.

Default launch pattern:

1. After approval, run `pet_job_status.py`.
2. Launch a first bounded wave for `早安`, `哈哈`, and `生气` to check style and identity consistency.
3. If returned sources pass visual QA, launch the remaining row jobs in waves of at most 3 concurrent worker agents. If the user explicitly prioritizes speed, one worker agent per row is acceptable.
4. If worker agents are unavailable or cannot receive the required prompt and input images, stop and ask the user whether to continue sequentially. Do not silently fall back.

Each row worker agent must receive:

- The absolute run directory.
- The row job id and Chinese state.
- The row prompt file from `imagegen-jobs.json`.
- Every input image listed for that job, with role labels, especially `references/canonical-base.png`, `decoded/base.png`, and the matching `references/layout-guides/<state>.png`.
- A reminder that the layout guide is layout-only context, while the approved base controls identity.

Worker task contract:

```text
Generate the <state> row strip for this stickers-kawaii run.
Use $imagegen only for visual generation.
Read and follow the row prompt exactly.
Attach every listed input image with its role label.
Keep the row text-free, on the requested chroma background, with 6 complete separated frames.
Preserve the approved base identity and kawaii doodle style.
Do not edit files, record results, run scripts, finalize, or render GIFs.
Return only:
selected_source=/absolute/path/to/$CODEX_HOME/generated_images/.../ig_*.png
qa_note=<one sentence about identity, frame separation, chroma cleanliness, and any concern>
```

Parent acceptance checks before recording a worker result:

- The returned path is an original `$imagegen` output under `$CODEX_HOME/generated_images/.../ig_*.png`, not a copied or edited derivative.
- The strip has exactly 6 intended animation frames and no visible Chinese text.
- The subject matches the approved base identity and keeps the big-head, small-body, big-eye, small-nose, small-mouth doodle style.
- The chroma background is clean, frames are separated, poses are complete, and the subject does not cross slot boundaries.
- Effects are attached to the subject and do not create detached clutter or likely GIF edge noise.

## Sticker States

Read `references/sticker-rows.md` for row counts, durations, and state intent.

Default row order:

1. `早安` - bright morning greeting.
2. `晚安` - sleepy good-night.
3. `哈哈` - laughing reaction.
4. `谢谢` - grateful bow or thankful gesture.
5. `委屈` - wronged, teary, small and soft.
6. `疑惑` - puzzled head tilt.
7. `开心` - cheerful happy bounce.
8. `累了` - tired, drooping, sleepy.
9. `生气` - cute angry pout, not scary.

Each row uses 6 frames. Unused columns 6-7 are transparent.

## Progress Checklist

For a normal run, keep this visible checklist and update it as real files are created:

1. Getting `<Name>` ready.
2. Generating `<Name>`'s base image.
3. Waiting for base approval.
4. Generating `<Name>`'s sticker rows.
5. Rendering `<Name>`'s sticker GIFs.

## Workflow

Set the skill directory to this skill:

```bash
SKILL_DIR="${CODEX_HOME:-$HOME/.codex}/skills/stickers-kawaii"
```

### Main Workflow: Reference Image + Text To GIFs

Use this path when the user provides reference image(s), a subject description, or both, and wants a finished GIF sticker pack.

1. Prepare the run folder and job manifest:

```bash
python "$SKILL_DIR/scripts/prepare_pet_run.py" \
  --pet-name "<Name>" \
  --description "<one sentence>" \
  --reference /absolute/path/to/reference.png \
  --output-dir /absolute/path/to/run \
  --pet-notes "<stable subject description>" \
  --style-notes "<style notes>" \
  --force
```

For text-only requests, pass the concept through `--pet-notes` and omit `--reference`.

2. Inspect ready jobs:

```bash
python "$SKILL_DIR/scripts/pet_job_status.py" --run-dir /absolute/path/to/run
```

3. Generate and record the base:

```bash
python "$SKILL_DIR/scripts/record_imagegen_result.py" \
  --run-dir /absolute/path/to/run \
  --job-id base \
  --source /absolute/path/to/$CODEX_HOME/generated_images/.../ig_*.png
```

Present `decoded/base.png` to the user and wait for explicit approval.

4. After approval, delegate sticker row generation to parallel worker agents.

For each row job, the responsible worker agent must pass:

- the row prompt file listed in `imagegen-jobs.json`
- every listed input image with role labels
- the matching layout guide image as layout-only context

The parent records each selected original `$imagegen` source with `record_imagegen_result.py` only after checking the returned path and QA note.

5. Finalize the sticker pack:

```bash
python "$SKILL_DIR/scripts/finalize_pet_sticker_run.py" \
  --run-dir /absolute/path/to/run
```

This validates completed jobs, extracts frames, composes `final/spritesheet.webp`, makes `qa/contact-sheet.png`, copies `decoded/base.png` to `final/base.png`, renders the 9 captioned GIFs into `qa/stickers/` using the C2 cute Chinese handwritten bold caption style, and updates `qa/run-summary.json`.

`finalize_pet_sticker_run.py` forwards GIF edge cleanup options to `render_sticker_gifs.py`; defaults are `--gif-matte-color #ffffff` and `--alpha-threshold 24`.

Frame extraction defaults:

- Chroma key threshold: `150`
- Chroma-key fringe cleanup: enabled
- Manifest: `frames/frames-manifest.json` records direct and fringe pixel removal counts per row

Only pass `--no-clean-key-fringe` to `extract_strip_frames.py` when the subject itself intentionally contains colors close to the chroma key, which should normally be avoided by the prompts.

### Re-render Workflow: Existing Base + Spritesheet To GIFs

Use this path when the user already has an approved base image and a finished `spritesheet.webp`, and only wants to regenerate the captioned GIF stickers. Do not call `$imagegen` in this path.

If the existing run folder already has `final/spritesheet.webp`, render directly:

```bash
python "$SKILL_DIR/scripts/render_sticker_gifs.py" \
  /absolute/path/to/run/final/spritesheet.webp \
  --output-dir /absolute/path/to/run/qa/stickers \
  --gif-matte-color "#ffffff" \
  --alpha-threshold 24
```

If the base image and spritesheet are outside a run folder, create the expected folders, copy the base to `final/base.png`, put the spritesheet at `final/spritesheet.webp`, then run the same command with `--output-dir /absolute/path/to/run/qa/stickers`.

This always writes the GIFs to `qa/stickers/`. It also writes a first-frame preview to `qa/stickers-preview.png` unless `--no-preview` is passed.

Always rerender GIFs from `final/spritesheet.webp`, not from previously exported GIFs or `stickers-preview.png`, so edge cleanup starts from the clean RGBA atlas.

## Repairs

If finalization fails frame QA, queue targeted repairs:

```bash
python "$SKILL_DIR/scripts/queue_pet_repairs.py" \
  --run-dir /absolute/path/to/run
```

Regenerate only the reopened failed row jobs with `$imagegen`, record them, then run `finalize_pet_sticker_run.py` again.

## Acceptance Criteria

- `decoded/base.png` exists and was explicitly approved by the user before row generation.
- All 9 sticker rows are grounded by the approved base and layout guides.
- Generated row strips contain no visible Chinese text; captions are added deterministically.
- `qa/review.json` has no errors.
- `final/validation.json` passes for the composed atlas.
- `frames/frames-manifest.json` records chroma removal and fringe cleanup details.
- `qa/contact-sheet.png` is visually inspected for identity consistency.
- `qa/stickers-preview.png` exists and is visually inspected for caption readability.
- `qa/stickers/` contains exactly the 9 requested GIFs.
- GIFs show complete, unclipped, separated poses with stable readable Chinese captions and no forbidden detached artifacts.
- GIFs and `qa/stickers-preview.png` have no visible chroma fringe, purple speckling, or noisy halo on the intended matte background.

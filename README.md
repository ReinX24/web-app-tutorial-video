# Web App Tutorial Video

An Agent Skill for recording web-app walkthroughs with narration and synchronized captions. Use it to create a tutorial, continue a series, or revise an episode with rushed actions, hidden navigation, or captions that drift out of sync. The bundled helper exports a 1080p MP4 and a matching SRT.

## What's included

- [SKILL.md](SKILL.md) defines the planning, recording, and review workflow.
- [tutorial_media.py](scripts/tutorial_media.py) generates narration, renders recorded footage, and verifies the export.
- [VOS tutorial conventions](references/vos-tutorials.md) cover Vertex VOS episodes. For other apps, point the agent to your own examples.
- [openai.yaml](agents/openai.yaml) provides Codex display metadata.

## Install

Copy the entire `web-app-tutorial-video` folder into a supported skills directory. The final path should end in `web-app-tutorial-video/SKILL.md`. Keep `scripts/` and `references/` beside `SKILL.md`. In the paths below, `~` is your home directory (`%USERPROFILE%` on Windows).

### ChatGPT and Codex

- **ChatGPT** — In a workspace with Skills enabled, open **Plugins → Skills → Add → Upload from your computer**. Upload the skill package there, then ask ChatGPT to use `web-app-tutorial-video`. If the Skills tab is unavailable, use Codex for the local workflow. [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt)
- **Codex app, CLI, or IDE extension** — Copy the folder to `.agents/skills/` in the repository or `~/.agents/skills/` for personal use. Open the project and start your prompt with `$web-app-tutorial-video`. [Codex skills](https://learn.chatgpt.com/docs/build-skills)

### Claude and Claude Code

- **Claude** — Zip the entire folder so the archive opens to `web-app-tutorial-video/SKILL.md` and its sibling folders. Open **Customize → Skills → + → Create skill → Upload a skill**, choose the ZIP, and enable the skill. Ask Claude to use `web-app-tutorial-video` in your prompt. [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) · [Package a custom skill](https://support.claude.com/en/articles/12512198-how-to-create-custom-skills)
- **Claude Code** — Copy the folder to `.claude/skills/` in the repository or `~/.claude/skills/` for personal use. Start a prompt with `/web-app-tutorial-video`. [Claude Code skills](https://code.claude.com/docs/en/skills)

### Gemini, Gemini CLI, and Antigravity

- **Gemini web app** — If Skills are available for your account, open **Customize → Skills → Create → Upload**, select the folder containing `SKILL.md`, review the import, and choose **Create**. Ask Gemini to use `web-app-tutorial-video` in your prompt. [Skills in Gemini](https://support.google.com/gemini/answer/17094296?hl=en)
- **Gemini CLI** — Copy the folder to `.agents/skills/` in the repository or `~/.agents/skills/` for personal use. Run `/skills list` to verify discovery and `/skills reload` if you added it while the CLI was open. Ask Gemini CLI to use `web-app-tutorial-video` and approve activation if prompted. [Gemini CLI skills](https://geminicli.com/docs/cli/skills/)
- **Antigravity** — Copy the folder to `.agents/skills/` in the workspace or `~/.gemini/config/skills/` for personal use. In the Antigravity app or CLI, start a prompt with `/web-app-tutorial-video`. [Antigravity skills](https://antigravity.google/docs/skills/)

### OpenCode

Copy the folder to `.agents/skills/` in the repository or `~/.config/opencode/skills/` for personal use. Open the project and mention `@web-app-tutorial-video` in your prompt. [OpenCode skills](https://opencode.ai/docs/skills/)

For a shared repository, `.agents/skills/web-app-tutorial-video/` gives Codex, Gemini CLI, Antigravity, and OpenCode a common installation. Claude Code users can copy the same folder into `.claude/skills/`.

## Run a tutorial

Use a local agent with access to your browser, application, and shell for the full recording workflow. Hosted chat is suitable for planning and writing narration. To record an app on `localhost` or a private network and render the video, run the workflow from a machine that can reach the app.

For local recording, start the app or make a test instance reachable, prepare a training account and sample data, and sign in before recording. Use Playwright for browser capture when available. Install Python 3, FFmpeg, and FFprobe. FFmpeg needs H.264 and AAC encoding and the libass `ass` filter. Check the toolchain from your terminal.

```sh
python --version
ffmpeg -version
ffprobe -version
ffmpeg -hide_banner -h filter=ass
```

Use your provider's invocation from above and give it the app URL, workflow, training data, and output location. Include a previous episode if the new video needs to match an existing series.

> Use `web-app-tutorial-video` to record how to add and edit a payee at `http://localhost:3000/fm/petty-cash/onboarding`. Use the signed-in training account and dummy records. Keep the sidebar visible, pause after opening dialogs and saving, and narrate each action when it happens. Export the reviewed MP4 and SRT to `tutorials/petty-cash/`. Use English narration and captions.

## Guided walkthroughs

Teach one action at a time. Explain why it matters, highlight the control for 1-2 seconds, then click as you name the action. Once the narration ends and the result is visible, pause for 3-5 seconds. Give viewers 5-8 seconds to compare dense tables or journal entries.

When updating a series, check the current app for missing steps and changed controls. Review the finished video at normal speed to catch obscured buttons, captions that arrive too early, and results that disappear too quickly.

## Run the media helper directly

Run these commands from the skill folder. For synthesized narration, run `python -m pip install "edge-tts>=7.2.0" num2words`. This sends narration text to the speech service, so use training-safe text. The default rate is `-15%`.

**Show each subject before you name it.** Keep the control, figure, or result readable for the entire explanation. Wait for scrolling and loading to finish. Check each phrase in the export and retime or record again if anything is hidden.

Load the hover overlay before navigation alongside your cursor indicator. In Playwright JS, use the following pattern.

```js
await context.addInitScript({ path: "scripts/tutorial_highlight.js" });
const page = await context.newPage();
await page.goto(trainingUrl);
const amount = page.getByText("₱1,250", { exact: true });
await amount.hover();
await amount.evaluate(el => window.tutorialHighlight(el));
```

Controls highlight automatically on hover. The last line explicitly highlights static information. The blue outline and tint clear when the pointer moves away. For Python Playwright, use `await context.add_init_script(path="scripts/tutorial_highlight.js")` and `await amount.evaluate("el => window.tutorialHighlight(el)")`.

Write numbers as displayed. In Taglish, `₱1,250` is spoken as “one thousand two hundred fifty pesos”. The MP4 highlights that figure throughout its reading and otherwise highlights one word at a time in yellow. The SRT remains plain text. Keep each generated `.words.json` with its narration. See [SKILL.md](SKILL.md) for supplied audio. Older manifests without word timings render static captions with a warning. Regenerate narration or supply timings before publishing. Existing samples predate these changes.

1. Save the narration as `narration.json`. Each scene needs a unique `id`.

   ```json
   [{"id":"intro","text":"Open the Payees tab to see the current payees."}]
   ```

2. Generate the narration before recording so you can pace the actions and leave time for viewers to read the result.

   ```sh
   python scripts/tutorial_media.py narrate narration.json --work-dir scratch/voice --voice en-US-JennyNeural --rate=-15%
   ```

3. Record the browser and save the measured scene starts and end time in `capture.json`. Use the same scene IDs and order as the narration. The video path is relative to `capture.json`. Replace these sample timestamps with the actual times from your recording. The example starts at 2 seconds and ends at 13.1 seconds, allowing a 0.1-second lead-in, 7 seconds of narration, and a 4-second reading pause. Extend the scene if the result appears later.

   ```json
   {"video":"capture.webm","timings":[{"id":"intro","start":2.0}],"end":13.1}
   ```

4. Render the MP4 and matching SRT, then verify the export.

   ```sh
   python scripts/tutorial_media.py render capture.json scratch/voice/manifest.json --output scratch/episode.mp4
   python scripts/tutorial_media.py verify scratch/episode.mp4
   ```

Watch the exported video before sharing it. Check that the narration and captions line up with each action, the navigation and controls are visible, and the result stays on screen long enough to read. Share the MP4 and SRT together.

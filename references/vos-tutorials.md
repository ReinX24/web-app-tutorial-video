# VOS tutorial conventions

- Inspect the related series under `video-tutorials/`. Separate Bank Management from Bank Reconciliation. Continue the published numbering, and tie a narrow addendum to its original episode.
- Use the current VOS UI and repository fixtures to ground the scene list. Reuse a demo record when its final state supports the new episode. Start with a separate fund, period, or record when the prior demo state would make the workflow invalid.
- Match the series' 1080p layout, Taglish narration, expanded sidebar, blue cursor highlight, and on-screen captions plus SRT. The established synthetic voice is `fil-PH-BlessicaNeural` at roughly `-5%` when available.
- A local preview with Playwright interception worked for earlier episodes. Keep preview-specific navigation or auth fixtures in an isolated copy or worktree. Allow only the required origins, handle demo writes in memory, and block unhandled mutation requests. Use an authorized dummy environment if requested. Label simulations visibly.
- Use a 1920×1080 browser viewport. Rehearse with assertions, verify the expanded sidebar after navigation, and hold on confirmations, paired columns, and posted values long enough to read them. Record through the last narrated line and hold.
- Use the existing PDF generator with the same training payload when showing a printout. Keep the resulting figures consistent across the report, CSV, and PDF. Use fictitious identifying details in training printouts, including sample certificates.
- Publish to the existing series folder, such as `video-tutorials/petty-cash-tutorial/`. Check the MP4 and SRT before putting them in that folder. Stop any preview process you started after capture.


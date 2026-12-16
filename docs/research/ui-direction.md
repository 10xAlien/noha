# R10 · Noha instrument display

## Findings

Liquid glass works best in a small navigation or controls layer. A changing backdrop behind dense readings can erase the difference between foreground and background. Blur alone cannot guarantee legibility. The critical question during an approval is which action will be authorized, by which factors, in which mode.

## Decision

- Keep the amount, recipient, required factors, error text and lock state on stable dark surfaces. Use translucent controls, an inner highlight and one quiet accent. Choose the solid fallback first. Add blur only where the layer separates content.
- Target WCAG AA. Measure text over the brightest and darkest composite a panel can cover, including during motion. Maintain at least 4.5:1 for regular text, 3:1 for large text and 3:1 for essential controls and graphics. Increase opacity if any state fails. Include focus, hover, disabled and high-contrast states in the review.
- Pair status words with shapes or icons. Reserve mint for confirmed presence, amber for a challenge and coral for lost contact. Always distinguish MOCK, REPLAYED and LIVE. Label simulated responses next to results. Treat unavailable or stale data separately from zero.
- Consider Geist and Geist Mono under the SIL Open Font License. Self-host the subset with its license. Use tabular figures, allow long identifiers to wrap and give copy buttons accessible names.
- For synthetic traces use one canvas, a fixed circular buffer and a shared time axis. Label channels and units, break the line at gaps and clip noisy channels to their lane. Downsample by plotting per-pixel extrema so narrow peaks survive. Avoid auto-scaling each channel independently. Show a pause control and a text summary.
- The current protocol reserves waveforms for MOCK. REPLAYED shows derived bands and quality. Label the actual T9/T10 electrodes as substitutes for TP9/TP10. Never present a quality indicator as a match probability. Do not announce every sample to assistive technology.
- Give the lock transition priority over decoration. Announce it once, including the reason. Keyboard users must reach every action, escape dialogs and return to the initiating control. With reduced motion, remove parallax and pulsing, and present static summaries with manual refresh.
- Use the brief's performance targets as budgets. Aim for a frame every 16.7 ms at 60 Hz. Limit overlapping backdrop filters to three, profile on a modest laptop, and remove large moving blurred layers first if frames drop. Defer optional WebGL, cap the drawing resolution, release buffers on cleanup and pause work in hidden tabs. Test the fallback without hardware acceleration. Aim for a useful first local view within three seconds.

## Sources

- [Apple materials](https://developer.apple.com/design/human-interface-guidelines/materials) and [web.dev backdrop filter](https://web.dev/articles/backdrop-filter)
- [WCAG contrast](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [non-text contrast](https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html), [pause controls](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- [MNE raw browser](https://mne.tools/stable/generated/mne.viz.plot_raw.html) for channel alignment and [Grafana time series](https://grafana.com/docs/grafana/latest/visualizations/panels-visualizations/visualizations/time-series/) for gaps, units and legends
- [Geist fonts](https://github.com/vercel/geist-font), [reduced motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion) and [canvas performance](https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API/Tutorial/Optimizing_canvas)

## Open questions

Verify contrast on final composited designs at desktop and phone widths. Measure frame times with the actual renderer and test signal loss while a dialog is open. Confirm hardware units and the meaning of future confidence bands with the engine team.

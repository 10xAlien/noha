# Noha UI assets

The design tokens and assets for the Noha web app. The design itself is in Figma; see [`docs/design/HANDOFF.md`](../../docs/design/HANDOFF.md).

| Path | What it is |
|---|---|
| `tokens.css` | Every design token as a CSS variable on `:root`. Import it once at the app root. |
| `tokens.json` | The same tokens in the [DTCG](https://www.designtokens.org/) format, for tooling. |
| `icons/solar/<name>.svg` | The 62 icons the design uses: Solar, Line Duotone style. Each is 24 × 24 with `currentColor`; the duotone layer is at 50% opacity. The names match `Icon/<name>` in Figma. |
| `icons/assets/xlm.svg`, `usdc.svg` | Token glyphs for `TokenAvatar`, in `currentColor`. |
| `brand/logo-mark.svg` | The Noha mark: a ring for presence, crossed by a signal wave. Render the logotype and the Arabic wordmark نُهى as live text with `--font-brand` (the `--text-brand-*` styles). |

The tokens and assets are exported from the Figma file and are not edited by hand. To change them, change Figma and export again.

This folder has no `package.json`, so it is not a workspace package yet. Import the files by path.

## Licences

- Icons: [Solar](https://www.figma.com/community/file/1166831539721848736) by 480 Design, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The app must credit it, for example on the About page or in Transparency. The files are unmodified Line Duotone exports.
- Token glyphs: [cryptocurrency-icons](https://www.npmjs.com/package/cryptocurrency-icons) by atomiclabs, CC0 1.0.
- Fonts (not included): Geist and Geist Mono by Vercel, and Readex Pro. All three use the SIL Open Font License 1.1.

# Noha UI assets

The web app uses the tokens and assets from the [Figma handoff](../../docs/design/HANDOFF.md).

| Path | What it is |
|---|---|
| `tokens.css` | Every design token as a CSS variable on `:root`. Import it once at the app root. |
| `tokens.json` | The same tokens in the [DTCG](https://www.designtokens.org/) format, for tooling. |
| `icons/solar/<name>.svg` | 62 Solar Line Duotone icons. Each uses a 24 × 24 canvas and `currentColor`. The duotone layer uses 50% opacity. The names match `Icon/<name>` in Figma. |
| `icons/assets/xlm.svg`, `usdc.svg` | Token glyphs for `TokenAvatar`, in `currentColor`. |
| `brand/logo-mark.svg` | A signal wave crosses the presence ring. The logotype uses `--text-brand-logotype`. The Arabic wordmark نُهى uses `--font-brand`. |

Update the tokens and assets in Figma and export them here. Import `tokens.css` by path. The web app serves the brand and icon directories under `/ui/`.

## Licences

- Icons: [Solar](https://www.figma.com/community/file/1166831539721848736) by 480 Design, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [About page](../../apps/web/src/app/site/pages.tsx) includes the credit. The files are unmodified Line Duotone exports.
- Token glyphs: [cryptocurrency-icons](https://www.npmjs.com/package/cryptocurrency-icons) by atomiclabs, CC0 1.0.
- The [web app](../../apps/web/package.json) loads Geist, Geist Mono and Readex Pro through Fontsource. All three use the SIL Open Font License 1.1.

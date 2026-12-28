# Noha UI assets

The web app uses the tokens and assets from the [Figma handoff](../../docs/design/HANDOFF.md).

| Path | What it is |
|---|---|
| `tokens.css` | Every design token as a CSS variable on `:root`. Import it once at the app root. |
| `tokens.json` | The same tokens in the [DTCG](https://www.designtokens.org/) format, for tooling. |
| `icons/solar/<name>.svg` | 62 Solar Line Duotone icons. Each uses a 24 × 24 canvas and `currentColor`. The duotone layer uses 50% opacity. The names match `Icon/<name>` in Figma. |
| `icons/site/<name>.svg` | 40 Phosphor icons for the website, on a 256 × 256 canvas in `currentColor`. Play and pause use the fill weight; the rest use regular. |
| `icons/assets/xlm.svg`, `usdc.svg` | Token glyphs for `TokenAvatar`, in `currentColor`. |
| `brand/logo-mark.svg` | A signal wave crosses the presence ring. The logotype uses `--text-brand-logotype`. |

Update the tokens and assets in Figma and export them here. Import `tokens.css` by path. The web app serves the brand and icon directories under `/ui/`.

## Licences

- Icons: [Solar](https://github.com/480-Design/Solar-Icon-Set) by 480 Design, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [About page](../../apps/web/src/app/site/pages.tsx) includes the credit. The files are unmodified Line Duotone exports.
- Website icons: [Phosphor 2.1.1](https://github.com/phosphor-icons/core) by Phosphor Icons, licensed under the [MIT License](icons/site/LICENSE.txt). The drawings are unmodified. Some files have shorter names. The notice travels with the icons to `/ui/icons/site/LICENSE.txt` in both static builds.
- Token glyphs: [cryptocurrency-icons](https://github.com/spothq/cryptocurrency-icons) by atomiclabs, CC0 1.0.
- The [web app](../../apps/web/package.json) loads Geist, Geist Mono and Readex Pro through Fontsource. The landing hero and the browser wallet add [Lexend and Lexend Giga](../../apps/web/src/noha/fonts/OFL.txt). All five use the SIL Open Font License 1.1.

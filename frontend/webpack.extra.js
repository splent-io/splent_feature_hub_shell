// What the shell serves besides its own bundle, from the npm packages
// frontend/package.json pins, into assets/dist:
//
// - AdminKit's build of Bootstrap 5.2.0 (@adminkit/core 3.3.0): its app.css,
//   and its app.js, which sets Bootstrap's JavaScript as window.bootstrap
//   and feather as window.feather, the two singletons the shell provides.
//   They are built already, so they are copied as they are and not minified
//   again (minimized): the files served are the package's, byte for byte.
// - The duotone icons of the shell's chrome, from @phosphor-icons/core:
//   one <symbol id="ph-<name>"> each in phosphor/duotone.svg, which
//   hub_shell/_icons.html draws with <use>. Each keeps its paths as
//   published; the tinted one reads its opacity from the skin's
//   --hub-icon-duotone-opacity instead of the fixed 0.2.
const fs = require("node:fs");
const path = require("node:path");
const CopyPlugin = require("copy-webpack-plugin");

const ADMINKIT = "node_modules/@adminkit/core/dist";
const DUOTONE = "node_modules/@phosphor-icons/core/assets/duotone";

// The icons hub_shell/_icons.html names, the values of its CHROME_ICONS
// and CHROME_HEADER_ICONS. To add one, add it to both.
const ICONS = [
  "magnifying-glass", "chart-line-up", "users-three", "stack",
  "folder-simple-plus", "folder-simple", "book-open-text", "key",
  "plus-circle", "user-gear", "user", "user-circle", "sign-in", "sign-out",
  "user-check", "house", "squares-four", "cloud-arrow-up", "cloud-arrow-down",
  "file-text", "envelope-simple", "image", "globe", "database", "gear-six",
  "sliders-horizontal", "list", "heart", "github-logo", "sun", "moon",
  "monitor", "x", "circle", "identification-card", "shield-check", "code",
  "file-magnifying-glass", "sidebar-simple",
];

const SPRITE = "phosphor/duotone.svg";
const SPRITE_HEADER = `<svg xmlns="http://www.w3.org/2000/svg">
<!-- Phosphor Icons 2.1.1, duotone weight (@phosphor-icons/core), MIT,
     Copyright (c) 2023 Phosphor Icons. Only the icons the hub shell's
     chrome draws, one <symbol> each, id ph-<name>. The tinted layer
     takes its opacity from the skin (hub_shell.css). -->
`;

// One published SVG as a <symbol> of the sprite.
function symbol(name, svg) {
  const viewBox = /viewBox="([^"]+)"/.exec(svg);
  if (!viewBox) throw new Error(`${name}-duotone.svg has no viewBox`);
  const inner = svg
    .replace(/^\s*<svg[^>]*>/, "")
    .replace(/<\/svg>\s*$/, "")
    .replace(
      / opacity="0\.2"/g,
      ' class="hub-icon-duo" style="opacity:var(--hub-icon-duotone-opacity,.3)"'
    );
  return `<symbol id="ph-${name}" viewBox="${viewBox[1]}">${inner}</symbol>`;
}

// Writes the sprite, and names the package it comes from as the source of
// the asset, so the manifest counts @phosphor-icons/core among what the
// build ships, with its licence.
class PhosphorSprite {
  apply(compiler) {
    const { Compilation, sources } = compiler.webpack;
    compiler.hooks.thisCompilation.tap("PhosphorSprite", (compilation) => {
      compilation.hooks.processAssets.tap(
        { name: "PhosphorSprite", stage: Compilation.PROCESS_ASSETS_STAGE_ADDITIONAL },
        () => {
          const symbols = ICONS.map((name) => {
            const file = path.join(compiler.context, DUOTONE, `${name}-duotone.svg`);
            compilation.fileDependencies.add(file);
            return symbol(name, fs.readFileSync(file, "utf8"));
          });
          compilation.emitAsset(
            SPRITE,
            new sources.RawSource(`${SPRITE_HEADER}${symbols.join("\n")}\n</svg>\n`),
            { sourceFilename: `${DUOTONE}/${ICONS[0]}-duotone.svg`, minimized: true }
          );
        }
      );
    });
  }
}

module.exports = {
  plugins: [
    new CopyPlugin({
      patterns: ["css/app.css", "js/app.js", "js/app.js.LICENSE.txt"].map((file) => ({
        from: `${ADMINKIT}/${file}`,
        to: `adminkit/${file}`,
        info: { minimized: true },
      })),
    }),
    new PhosphorSprite(),
  ],
};

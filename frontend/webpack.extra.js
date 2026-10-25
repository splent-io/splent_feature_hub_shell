// What the shell serves besides its own bundle, from the npm packages
// frontend/package.json pins, into assets/dist:
//
// - AdminKit's build of Bootstrap 5.2.0's stylesheet (@adminkit/core
//   3.3.0, css/app.css), which the look is drawn on. It is built already, so
//   it is copied as it is and not minified again (minimized): the file
//   served is the package's, byte for byte.
// - Bootstrap's own rules (bootstrap@5.2.0, dist/css/bootstrap.css) for the
//   components AdminKit's build leaves out, which Bootstrap's JavaScript
//   drives and the features draw: the alert, the breadcrumb, the modal, the
//   tooltip, the popover, the toast, the spinners, the progress bar and the
//   pagination. Taken as they are, in Bootstrap's order, into
//   bootstrap/components.css.
// - The duotone icons of the shell's chrome, from @phosphor-icons/core:
//   one <symbol id="ph-<name>"> each in phosphor/duotone.svg, which
//   hub_shell/_icons.html draws with <use>. Each keeps its paths as
//   published; the tinted one reads its opacity from the skin's
//   --hub-icon-duotone-opacity instead of the fixed 0.2.
//
// Bootstrap's JavaScript and feather are the bundle's own (js/scripts.js).
const fs = require("node:fs");
const path = require("node:path");
const CopyPlugin = require("copy-webpack-plugin");

const ADMINKIT = "node_modules/@adminkit/core/dist";
const BOOTSTRAP_CSS = "node_modules/bootstrap/dist/css/bootstrap.css";
const DUOTONE = "node_modules/@phosphor-icons/core/assets/duotone";

// A rule is a component's when every one of its selectors names one of
// these classes; a @keyframes, when it is one of the components'.
const COMPONENT = /\.(?:breadcrumb|alert|modal|tooltip|bs-tooltip|popover|bs-popover|toast|spinner|progress|pagination|page-)/;
const KEYFRAMES = ["progress-bar-stripes", "spinner-border", "spinner-grow"];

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

// The top-level blocks of a stylesheet, as [prelude, body, source], the
// body of an at-rule with its nested blocks.
function blocks(css) {
  const found = [];
  let at = 0;
  for (;;) {
    const open = css.indexOf("{", at);
    if (open < 0) return found;
    let depth = 1;
    let end = open + 1;
    while (depth) {
      if (css[end] === "{") depth += 1;
      else if (css[end] === "}") depth -= 1;
      end += 1;
    }
    const prelude = css.slice(at, open).replace(/\/\*[\s\S]*?\*\//g, "").trim();
    found.push([prelude, css.slice(open + 1, end - 1), css.slice(at, end).trim()]);
    at = end;
  }
}

// The components' rules of a stylesheet, in its order; a @media keeps the
// ones inside it.
function components(css) {
  const kept = [];
  for (const [prelude, body, source] of blocks(css)) {
    if (prelude.startsWith("@keyframes")) {
      if (KEYFRAMES.includes(prelude.split(/\s+/)[1])) kept.push(source);
    } else if (prelude.startsWith("@media")) {
      const inner = components(body);
      if (inner.length) kept.push(`${prelude} {\n${inner.join("\n")}\n}`);
    } else if (!prelude.startsWith("@")) {
      if (prelude.split(",").every((selector) => COMPONENT.test(selector))) kept.push(source);
    }
  }
  return kept;
}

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

// Writes the files built from a package's sources, and names that package
// as their source, so the manifest counts it among what the build ships,
// with its licence.
class Derived {
  apply(compiler) {
    const { Compilation, sources } = compiler.webpack;
    const read = (compilation, file) => {
      const absolute = path.join(compiler.context, file);
      compilation.fileDependencies.add(absolute);
      return fs.readFileSync(absolute, "utf8");
    };
    compiler.hooks.thisCompilation.tap("Derived", (compilation) => {
      compilation.hooks.processAssets.tap(
        { name: "Derived", stage: Compilation.PROCESS_ASSETS_STAGE_ADDITIONAL },
        () => {
          const bootstrap = read(compilation, BOOTSTRAP_CSS);
          const header = bootstrap.slice(0, bootstrap.indexOf("*/") + 2);
          compilation.emitAsset(
            "bootstrap/components.css",
            new sources.RawSource(
              `${header}\n/* The components AdminKit 3.3.0's build leaves out, from this file. */\n\n` +
                `${components(bootstrap.slice(header.length)).join("\n\n")}\n`
            ),
            { sourceFilename: BOOTSTRAP_CSS, minimized: true }
          );
          const symbols = ICONS.map((name) =>
            symbol(name, read(compilation, `${DUOTONE}/${name}-duotone.svg`))
          );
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
      patterns: [
        { from: `${ADMINKIT}/css/app.css`, to: "adminkit/css/app.css", info: { minimized: true } },
      ],
    }),
    new Derived(),
  ],
};

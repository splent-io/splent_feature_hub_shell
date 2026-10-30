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
//
// Bootstrap's JavaScript is the bundle's own (js/scripts.js). The icons are
// splent_feature_icons', drawn by the server.
const fs = require("node:fs");
const path = require("node:path");
const CopyPlugin = require("copy-webpack-plugin");

const ADMINKIT = "node_modules/@adminkit/core/dist";
const BOOTSTRAP_CSS = "node_modules/bootstrap/dist/css/bootstrap.css";

// A rule is a component's when every one of its selectors names one of
// these classes; a @keyframes, when it is one of the components'.
const COMPONENT = /\.(?:breadcrumb|alert|modal|tooltip|bs-tooltip|popover|bs-popover|toast|spinner|progress|pagination|page-)/;
const KEYFRAMES = ["progress-bar-stripes", "spinner-border", "spinner-grow"];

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

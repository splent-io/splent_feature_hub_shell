// Entry point of splent_feature_hub_shell's bundle. The SPLENT toolchain builds it
// from frontend/package.json into assets/dist/hub_shell.bundle.js:
//
//   splent feature:compile hub_shell            # once, in development mode
//   splent feature:compile hub_shell --watch    # again on every change
//
// Import what frontend/package.json declares. A dependency goes there with
//
//   splent feature:npm hub_shell install <package>
//
// and Bootstrap, which the shell provides, as a peerDependency instead.
//
// Load the bundle from the template that needs it:
//
//   <script src="{{ url_for('hub_shell.assets', subfolder='dist', filename='hub_shell.bundle.js') }}" nonce="{{ csp_nonce() }}"></script>

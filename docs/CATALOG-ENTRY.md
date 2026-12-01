# Draft catalog entry: Hermes Omarchy Themes

Generate named Hermes skins from Omarchy stock themes or a built Awesome Omarchy Themes gallery. Switch the classic CLI, Ink TUI, and Desktop with `hermes omarchy-themes apply tokyo-night`. Use `hermes omarchy-themes follow` to follow local Omarchy theme changes for one profile, until you stop the command.

- **Install:** `hermes plugins install kvnloo/hermes-omarchy-themes`
- **Capabilities:** One Python plugin CLI command. No tools, middleware, gateway hooks, credentials, or telemetry. No Python dependencies beyond Hermes. No network at runtime. Requires normal in-process plugin CLI support.
- **Writes:** Explicit commands generate color-only YAML under the active Hermes home's `skins/`. Apply and follow use Hermes's `display.skin` config writer. Follow does not install a daemon or change other profiles.
- **Source:** [Awesome Omarchy Themes](https://github.com/kvnloo/awesome-omarchy-themes) and [Omarchy](https://github.com/omacom/omarchy), MIT. Community themes are imported locally as palette data only.

This is a draft for the repo owner. Do not publish it before qualifying the selected commit and changing the repository visibility with owner approval.

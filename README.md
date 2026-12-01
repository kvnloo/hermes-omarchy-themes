# Hermes Omarchy Themes

Use named Omarchy palettes in the Hermes classic CLI, Ink TUI, and Desktop. The plugin writes native skins. It does not install or run Omarchy themes.

## Install and choose a skin

The plugin is on `feat/omarchy-skins`, not `main`. Look up the branch tip and pass its full commit SHA to the installer. To repeat an install exactly, reuse the same SHA.

```sh
ref=$(git ls-remote https://github.com/kvnloo/hermes-omarchy-themes.git refs/heads/feat/omarchy-skins | cut -f1)
hermes plugins install kvnloo/hermes-omarchy-themes --ref "$ref"
hermes omarchy-themes list
hermes omarchy-themes apply tokyo-night
```

Approve the normal enable prompt if it appears. For an unattended install you have reviewed, pass `--enable`. This is a Python plugin CLI command. Hermes profiles that use `plugins.isolation: host` do not expose plugin CLI commands.

`apply` generates a missing stock skin on demand. `sync` generates the entire bundled stock set without selecting a skin. Both commands work offline. A skin has an `omarchy-` prefix in native Hermes menus. To undo a switch, run `hermes config set display.skin default` or select your previous skin. A terminal still owns any background regions that Hermes does not paint.

## Import community or local themes

If you already built the [Awesome Omarchy Themes gallery](https://github.com/kvnloo/awesome-omarchy-themes), run:

```sh
hermes omarchy-themes sync --gallery /path/to/gallery/app/data.js
hermes omarchy-themes list
hermes omarchy-themes apply <slug>
```

The plugin reads the gallery's JSON payload as data and imports every palette present, including palette twins. Your gallery's upstream tier and fetch failures determine which themes are present. No community repository, script, application configuration, or wallpaper is bundled or downloaded by this plugin. Consult the source author's terms before redistributing a generated skin. To import from your local collection instead, use `sync --themes-dir ~/.config/omarchy/themes`. A sync that finds a skin you edited reports it and leaves that file unchanged.

## Follow Omarchy

```sh
hermes omarchy-themes follow
```

This foreground command selects the current Omarchy skin in the invoking Hermes profile, then applies each new selection. Stop with Ctrl+C. The last skin remains selected. No hook or service is installed. The watcher reads `$XDG_STATE_HOME/omarchy/current/theme.name` and the palette in `current/theme`. When `XDG_STATE_HOME` is unset, it uses `~/.local/state`. It also recognizes the legacy `~/.config/omarchy/current/theme` path. `--name-file` and `--theme-dir` let you point it at a test directory. If your Omarchy installation already manages a single Hermes skin named `omarchy`, you only need this plugin to browse named skins or follow from another profile.

## Credits

- [Awesome Omarchy Themes](https://github.com/kvnloo/awesome-omarchy-themes), MIT. The bundled palette parser is an excerpt from its build code. The plugin reads the output of its original fetch and palette pipeline for community imports.
- [Omarchy and its stock theme authors](https://github.com/omacom/omarchy/tree/5b024bd9a1ccf20cfaa444e2c357f014ac14732e/themes), MIT. The stock snapshot contains only derived palette data. See [OMARCHY-LICENSE](OMARCHY-LICENSE).
- Hermes Agent, MIT. Hermes loads and applies the generated skins through its own skin engine.

Run `python3 tools/refresh_stock.py` on a build machine to regenerate the vendored parser and pinned stock catalog. To verify the plugin with stock Hermes, run `python3 tests/integration.py --source OWNER/REPO --ref FULL_COMMIT_SHA`.

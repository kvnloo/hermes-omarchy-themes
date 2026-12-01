# Native TUI proof

Stock Hermes v0.23.5 (`a428f5344f777ccafe389c79d5b09384abef1437`) on Linux. The plugin was installed into a new `HERMES_HOME` from `e0a0366d6b3e35248cb5a8fc6d272be748665f21`. This evidence commit adds only documentation and captures.

```sh
hermes plugins install kvnloo/hermes-omarchy-themes --ref e0a0366d6b3e35248cb5a8fc6d272be748665f21 --enable
hermes omarchy-themes sync
hermes --tui
```

[Install output](install.txt) records the successful install and enable. Absolute scratch paths are redacted. The stock sync generated 24 skins.

Each screenshot shows a different `/skin` selection in the same ready Ink TUI session, without restarting the app. The background sample at `(992,575)` matched the bundled palette each time:

| Skin | Background | Capture |
| --- | --- | --- |
| `omarchy-tokyo-night` | `#1a1b26` | [Tokyo Night](tui-tokyo-night.png) |
| `omarchy-catppuccin-latte` | `#eff1f5` | [Catppuccin Latte](tui-catppuccin-latte.png) |
| `omarchy-nord` | `#2e3440` | [Nord](tui-nord.png) |

The skin captures did not run inference or test Hermes Desktop. A local model endpoint let the TUI reach a ready session without credentials. The no-provider setup screen can acknowledge `/skin` and save the setting without visibly repainting.

# PSS Support for VS Code

[![VS Code Marketplace](https://vsmarketplacebadges.dev/version/darshan.dsp-vsc-pss.svg
)](https://marketplace.visualstudio.com/items?itemName=Darshan.dsp-vsc-pss)
[![Visual Studio Marketplace Downloads](https://vsmarketplacebadges.dev/downloads-short/darshan.dsp-vsc-pss.svg?label=VS%20Code%20Marketplace%20Downloads)](https://marketplace.visualstudio.com/items?itemName=Darshan.dsp-vsc-pss)
[![Open VSX](https://img.shields.io/open-vsx/v/Darshan/dsp-vsc-pss?label=Open%20VSX)](https://open-vsx.org/extension/Darshan/dsp-vsc-pss)
[![Open VSX Downloads](https://img.shields.io/open-vsx/dt/Darshan/dsp-vsc-pss?label=Open%20VSX%20Downloads)](https://open-vsx.org/extension/Darshan/dsp-vsc-pss)
[![PSS Langserver](https://img.shields.io/badge/Based_On-PSS_Langserver-0F7C8D)](https://github.com/thisisthedarshan/pss-langserver)
[![License](https://img.shields.io/github/license/thisisthedarshan/vscode-pss)](LICENSE)

Language support for Accellera's [Portable Test and Stimulus Standard](https://www.accellera.org/downloads/standards/portable-stimulus) (PSS) in VS Code, following the PSS 3.1 language reference manual. It ships with the [PSS language server](https://github.com/thisisthedarshan/pss-langserver), so there is nothing else to install.

## What it does

**Reading code**

- Highlighting for all of PSS 3.1, including the embedded C, C++ and SystemVerilog in target templates, mustache expressions and directives in triple-quoted strings, and Doxygen comments.
- Names are coloured by what they are (a component, an action, a buffer, an enum item, a template parameter...), worked out across the whole project, and `compile if` branches that are switched off are greyed out.
- Hover on a name for its declaration and doc comment. Hover on a number for its value in decimal, hex and binary; click a bit to flip it.
- Folding for blocks, triple-quoted strings and comments.

**Finding your way**

- Go to definition, type definition and implementation (the `extend` statements and derived types of a type), and find references, across files.
- Errors and warnings as you type: syntax errors, names that don't resolve, types that don't match, values out of a field's domain, and more.

**Writing code**

- Completion that knows the scope: members after `.`, package contents after `::`, what fits inside a constraint, Doxygen commands inside doc comments.
- Signature help for functions, including the core library.
- Over 100 snippets for PSS 3.1 constructs.
- Generate a Doxygen comment for the declaration on the current line, and add or update a file header.

**Formatting**

- A formatter that only changes whitespace: braces in the Google style, a space after commas, optional alignment of `=`, `//` or any pattern you choose, and optional wrapping at a column limit. Strings, triple-quoted code and anything it cannot parse are left exactly as written.

## Installing

Search for **PSS** or `Darshan.dsp-vsc-pss` in the Extensions view (`Ctrl+Shift+X`), or get it from the [VS Code Marketplace](https://marketplace.visualstudio.com/items?itemName=Darshan.dsp-vsc-pss) or [Open VSX](https://open-vsx.org/extension/Darshan/dsp-vsc-pss) (for VSCodium and other editors built on VS Code). The [install guide](INSTALL.md) covers installing a release file or building from source.

## Projects and file lists

The extension indexes every `.pss` file in the workspace. To say which files make up a project, use a file list: a `.f` or `.psf` file that names `.pss` files and other lists, one or more per line:

```f
common.f
-f ip/blocks.f
src/top.pss  src/env.pss
$PROJ_ROOT/shared/types.pss
```

Only files named by the same list see each other. When the workspace has more than one top-level list, the status bar shows the one in use at the bottom right; click it, or run **PSS: Select Primary File List**, to switch.

## Commands

| Command | Keys |
| --- | --- |
| Add/Update File Header | `Ctrl+Shift+H` (`Cmd+Shift+H` on macOS) |
| Generate Doxygen comments for a keyword on current line | `Ctrl+Shift+C` (`Cmd+Shift+C`) |
| PSS: Select Primary File List | |

Formatting uses VS Code's own **Format Document** (`Shift+Alt+F`).

## Settings

All settings are under **Extensions → PSS** in the settings page, where each formatting setting shows an example of what it changes.

| Setting | Default | What it does |
| --- | --- | --- |
| `PSS.tabspaces` | `4` | Spaces per indent level. |
| `PSS.formatPatterns` | `["=", "//"]` | Patterns lined up in a column across neighbouring lines. |
| `PSS.alignScope` | `chunk` | `chunk`: a group of aligned lines ends after 3 lines without the pattern. `global`: the whole block lines up. |
| `PSS.wrapAt` | `0` | Wrap long lines at this column; `0` never wraps. |
| `PSS.autoFormatHeader` | `false` | Update the file header when formatting. |
| `PSS.fileAuthor` | `""` | Author name for file headers. |
| `PSS.primaryFileList` | `""` | The file list that is the project, when there are several. |
| `PSS.checkForUpdates` | `true` | Say when a newer release is out on GitHub (fetches the public release list once per start, nothing else). |
| `PSS.trace.server` | `off` | Log the messages between VS Code and the language server, for debugging. |

## Other editors

The language server works with any editor that speaks the Language Server Protocol. See its [IDE setup guide](https://github.com/thisisthedarshan/pss-langserver/blob/main/IDE-Setup.md) for Vim, Neovim, Emacs, Sublime Text and others.

## Contributing

Bug reports, ideas and pull requests are welcome on [GitHub](https://github.com/thisisthedarshan/vscode-pss/issues). See the [changelog](CHANGELOG.md) for what changed in each release.

## License

The extension is released under the [MIT License](LICENSE). The bundled language server, in [`server/`](server/), is released under the [GPL-3.0 License](LICENSE-SERVER).

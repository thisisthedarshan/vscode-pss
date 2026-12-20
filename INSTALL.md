# Installing PSS Support for VS Code

![Latest Release](https://img.shields.io/github/v/tag/thisisthedarshan/vscode-pss?style=for-the-badge&label=Latest%20Release)

## From the Marketplace or Open VSX

In VS Code, open the Extensions view (`Ctrl+Shift+X`), search for `Darshan.dsp-vsc-pss` and click **Install**. Or open Quick Open (`Ctrl+P`) and run:

```text
ext install darshan.dsp-vsc-pss
```

VSCodium and other editors built on VS Code install from [Open VSX](https://open-vsx.org/extension/Darshan/dsp-vsc-pss) the same way, from their Extensions view.

## From a release file

1. Download `release-pss-vsc.vsix` from the [latest release](https://github.com/thisisthedarshan/vscode-pss/releases/latest) ([direct link](https://github.com/thisisthedarshan/vscode-pss/releases/latest/download/release-pss-vsc.vsix)).
2. Install it:

   ```bash
   code --install-extension release-pss-vsc.vsix
   ```

## From source

You need [Node.js](https://nodejs.org/en/download) 18 or later and git. The language server is a git submodule, so clone with it:

```bash
git clone --recurse-submodules https://github.com/thisisthedarshan/vscode-pss.git
cd vscode-pss
npm install
npm run gen-release
code --install-extension release-pss-vsc.vsix
```

`npm run gen-release` builds the language server and its grammar, bundles everything and writes `release-pss-vsc.vsix`. While working on the extension, `npm run compile` rebuilds the bundle and `npm test` runs the tests; press `F5` in VS Code to try it in a new window.

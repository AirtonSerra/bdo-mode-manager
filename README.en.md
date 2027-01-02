# 🎮 BDO Mode Manager

[Português](README.md) | **English** | [Español](README.es.md)

Windows app with four profiles for Black Desert Online: **Potato**, **Semi Potato**, **DXVK - Normal** and **Original**. The first three use DXVK, a layer that translates DirectX 11 to Vulkan; Original removes that layer and restores the game's own DirectX.

**The current release is an `.exe` installer. You do not need to install Python or Tkinter, or download DLLs separately:** everything the manager needs is included.

## 📥 Download and install

1. Open the [Releases](https://github.com/AirtonSerra/bdo-mode-manager/releases/latest) page.
2. Under **Assets**, download the installer `BDO-Mode-Manager-v<VERSION>-Setup.exe`. **Source code (zip)** and **Source code (tar.gz)** are for development.
3. Run the installer and allow the administrator prompt.
4. Read the notice. To continue, scroll to the end of the text and accept it. If you do not agree, cancel the installation.
5. Choose the destination folder and finish the installation. The default is `Program Files\BDO Mode Manager`.
6. Open **BDO Mode Manager** from the Start menu or from the desktop shortcut, which the installer creates by default.

The app is installed for all users of the computer. You do not need to extract a ZIP, run `.vbs` files or set up shortcuts by hand. Silent installation is refused because the notice must be read and accepted on screen.

The installer and the app follow the Windows language: Portuguese, English or Spanish, and English for any other language. You can change the app language in **Settings**.

## 🖥️ Requirements

- 64-bit Windows supported by the installer.
- Black Desert Online installed, with write access to its `bin64` folder.
- A graphics card and driver with Vulkan support compatible with the included DXVK DLLs.
- Administrator permission to install and uninstall the manager.

Python is only needed to work on the source code or to build a new release. Those instructions are in the [development README](scripts/README.md), in Portuguese.

## ▶️ How to use

1. Close Black Desert Online.
2. Open the manager. It reuses the saved path when it is still valid; otherwise it looks for the game in the background and shows the progress.
3. If the game is not found, use **Change folder** and select the installation folder that contains `bin64`.
4. Click **Apply** on the profile you want. After the success message, open the game as usual.
5. To go back to the game's original DirectX, close the game and click **Apply** on the **Original** profile.

| Profile | What it applies |
|---|---|
| 🥔 **Potato** | DXVK/Vulkan with settings that lower visual quality: high texture LOD, MSAA off, and tessellation and anisotropic filtering tweaks. |
| **Semi Potato** | A more moderate texture simplification that favors performance and keeps some detail. Uses DXVK/Vulkan with LOD +3, adapted from SEMIPOTATO.nip and validated in game. |
| 🖼️ **DXVK - Normal** | Textures without simplification, using DXVK/Vulkan. Keeps the profile's other options, including performance tweaks. |
| **Original** | The original look of BDO, using DirectX without DXVK or texture simplification. Selecting it removes DXVK if it is installed. |

**DXVK - Normal also uses Vulkan: it does not restore BDO's original rendering.** To go back to the original DirectX, apply **Original**. Performance gains depend on your hardware, driver and game settings.

The app blocks applying and removing profiles while it detects that Black Desert is running. If it cannot check the running processes, it does not change any file either.

## 📁 What the installer includes

| Content | Purpose |
|---|---|
| `BDO Mode Manager.exe` | The app, with its graphical interface. |
| Python runtime, Tcl/Tk and support libraries | Let the manager run without Python or Tkinter installed. |
| `bin64/d3d11.dll` and `bin64/dxgi.dll` | DXVK DLLs meant for the game's `bin64` folder. |
| `game_modes/Batata/dxvk.conf`, `game_modes/Semi Batata/dxvk.conf` and `game_modes/Normal/dxvk.conf` | Settings for the Potato, Semi Potato and DXVK - Normal profiles. Folder names stay in Portuguese. |
| `assets/` | App images and icon. |
| `README.en.md`, `LICENSE` and `AVISO-DE-USO.en.txt` | Instructions, license and usage notice. |

The installed EXE uses the files that come with it. Keep the whole installation folder and use the installer to choose the destination instead of moving only the executable.

## ⚙️ How game files are changed

When you apply a profile, the manager places its `dxvk.conf` in the game's `bin64` folder and copies the missing DLLs. **Existing DLLs are not overwritten.** The game's original executables are not edited.

While applying, the manager temporarily keeps the previous content of `dxvk.conf`. If something fails, it tries to restore it and to remove the DLLs copied in that operation. This copy exists only while applying; it is not a permanent backup of the original installation.

Applying **Original** deletes `dxvk.conf` and the game files that have the same names as the DLLs in the manager's `bin64`, currently `d3d11.dll` and `dxgi.dll`. This can delete DLLs with those names that were already in the game before you used the app. Back up the original `bin64` folder before first use. Original means the game without DXVK and has no `dxvk.conf` of its own. It is also recognized on first launch when the game has no DXVK configuration or DLLs.

## 🎨 Active profile and interface

The **Active** profile is identified by comparing the options in the installed `dxvk.conf` with the available profiles. Comments, option order, surrounding spaces and line endings do not matter.

Original is shown as active when the game folder has no `dxvk.conf` and no DLLs with the names managed by the app. DLLs without a configuration are not identified as Original.

When there is no single match, the interface tells you whether the configuration is missing, custom or unknown, unreadable or invalid, or whether there are equivalent profiles. This does not confirm that the game is rendering with Vulkan.

In the **Settings** tab you can:

- choose the **Match Windows**, **Light** or **Dark** theme, applied right away;
- choose the language: **Match Windows**, **Português**, **English** or **Español**;
- turn the update check on startup on or off;
- after applying a profile, keep the manager open (default), minimize it or close it;
- after applying a profile, open the game, as long as the game and the launcher are both closed: **No** (default), **Launcher** or **My file**. For the Steam version, Steam itself opens the launcher, which may ask for administrator permission. Use **My file** if you start the game with your own file (`.bat`, `.cmd`, `.vbs` or `.exe`), for example to set the processor cores. `.bat` and `.cmd` files run as administrator, because otherwise Windows does not apply those cores to the launcher. Shortcuts are not accepted;
- minimize to the Windows tray, next to the clock (off by default). This also applies when minimizing after applying a profile. Click the icon to reopen the window, or right-click it to open or close the manager.

Only one instance runs per Windows session: opening the manager again brings the existing window to the front and restores it if minimized, even when you run another copy from a different folder.

To pin it to the taskbar, open the app, right-click its taskbar icon and select **Pin to taskbar**. If a pinned item still points to the previous version after an update, unpin it and pin the current one.

## 🔄 Settings, updates and uninstall

The game path and preferences are saved per user in:

```text
%LOCALAPPDATA%\BDOModeManager\config.json
```

This file is separate from the installation and is kept when you update or uninstall. If it does not exist yet, the app tries to import an old `config.json` next to the executable. If the old version was in another folder, you may need to select the game again.

The manager checks GitHub for new stable versions in the background on startup, unless you turn that off in **Settings**. Before checking, it deletes installers downloaded by previous updates. You can also use **Check for updates**. When there is a new version, click **Update to X.Y.Z** and confirm.

In a quick update, the app downloads only the files that changed from the official release, checks the SHA-256 of each one, asks for Windows authorization, replaces the files and reopens by itself. If something fails while replacing them, the previous version is restored.

The full installer is used when the quick update is not available, for example when the terms of use change or the installed version does not have this feature yet. In that case, the app downloads the official installer, checks the published SHA-256 and opens the setup wizard. The manager only closes after Windows agrees to open the installer. Allow the administrator prompt and finish the steps and the acceptance in the wizard. There is no silent installation.

The installer reuses the folder of the installed app, and personal settings stay in `%LOCALAPPDATA%\BDOModeManager`. Updating the app does not reapply profiles or change the game by itself. If the check or the download fails, the app stays open and lets you try again. The download must be complete and pass the integrity check, which is repeated before it runs. You can also download the official release and run the installer yourself.

To uninstall, use the Windows option to remove apps, and close Black Desert and the manager first. The uninstaller asks for administrator permission, looks up the BDO folders saved in the users' settings and checks their `bin64`. If it finds `dxvk.conf`, `d3d11.dll` or `dxgi.dll`, it deletes them before removing the manager. This also works for old installations, without requiring a record of who placed the files. Other game files are kept. Files with these three names are removed even if they existed before you used the app.

Missing components and removed game folders are accepted. If the game is running, the uninstaller asks you to close it. Permission errors, an invalid configuration or a failed cleanup stop the uninstall, with the option to try again; the app files stay available for the new attempt. If the game folder has changed, update it in the manager before uninstalling.

## 🔧 Common problems

- **Game not found:** use **Change folder** and select the folder that contains `bin64`.
- **No permission to change the game:** check write access to the game folder. If needed, run the manager as administrator.
- **Blocked because the game is running:** close Black Desert and try again.
- **Custom or unknown profile:** the installed `dxvk.conf` does not match the available profiles. Applying a profile replaces that configuration.
- **Missing app files:** reinstall with the installer to restore the full package.

## 💬 Feedback and support

Questions, suggestions or problems? Use **Send feedback**, next to the app's tabs, or join the [BDO Mode Manager Discord](https://discord.gg/v543T28Vpy).

## ⚠️ Usage notice

The app is free, open source, not affiliated with Pearl Abyss and has no stated authorization from the game operator. The notice in the installer says that using third-party DLLs may violate Black Desert Online policies and result in warnings, suspension or a ban. Check the official rules before deciding to use the program.

The current build is not digitally signed. If Windows shows a warning or blocks it, check that the file came from the project's release. The `.exe.sha256` file published with the installer lets you verify its integrity; it does not replace a digital signature.

The full text of the conditions comes with the installation in [AVISO-DE-USO.en.txt](installer/AVISO-DE-USO.en.txt). The software is provided under the [MIT License](LICENSE).

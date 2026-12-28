<div align="center">

<img src="assets/app.png" width="88" alt="FolderBox icon">

# FolderBox

[![Release](https://img.shields.io/github/v/release/ZJY-HSBL/FolderBox?label=Release)](https://github.com/ZJY-HSBL/FolderBox/releases/latest)
[![CI](https://github.com/ZJY-HSBL/FolderBox/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ZJY-HSBL/FolderBox/actions/workflows/ci.yml)

</div>

FolderBox lets you keep several local folders open as movable, resizable windows on the Windows desktop. It remembers your layout without moving or duplicating the files.

把常用的本地文件夹放到 Windows 桌面上，可以独立移动、缩放窗口并保存工作区。文件仍然保留在原来的目录中。

## Download / 下载

Latest stable release: **v1.12.0** · Windows · Python runtime bundled in both packages.

| Distribution / 版本 | Download / 下载 | Description / 说明 |
| --- | --- | --- |
| Windows Installer / 安装版 | [EXE](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/FolderBox-Setup-1.12.0.exe) | Install and launch / 安装后运行 |
| Portable / 便携版 | [ZIP](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/FolderBox-Portable-1.12.0.zip) | Extract and run FolderBox.exe / 解压运行 |
| Checksums / 校验文件 | [SHA256SUMS.txt](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/SHA256SUMS.txt) | Verify package integrity / 校验文件完整性 |

[All releases / 全部版本](https://github.com/ZJY-HSBL/FolderBox/releases) · [v1.12.0 release notes / 版本说明](release-notes/1.12.0.md) · [Changelog / 更新日志](CHANGELOG.md)

## Screenshots / 实际运行截图

![Original desktop screenshot / 原始桌面截图](images/example.png)

Original desktop capture; filenames were redacted for privacy. / 原始桌面实拍截图，文件名已作隐私处理。

The following screenshots were captured from real FolderBox widgets running on Windows CI with synthetic demo data and verified readable fonts. / 以下截图来自 Windows CI 中实际运行的 FolderBox 窗口，采用演示数据，已检查字体显示。

| Icon view / 图标视图 | Detail view / 详细信息视图 |
| --- | --- |
| ![Running FolderBox icon view](images/screenshots/01-icon-view.png) | ![Running FolderBox detail view](images/screenshots/02-detail-view.png) |

| Workspace manager / 工作区管理 | Quick Switcher / 快速切换 |
| --- | --- |
| ![Workspace manager](images/screenshots/03-workspace-manager.png) | ![Workspace Quick Switcher](images/screenshots/04-quick-switcher.png) |

**Workspace checkpoints / 工作区恢复点**

![Workspace checkpoints](images/screenshots/05-checkpoints.png)

## English

### Features

FolderBox is a desktop folder portal rather than a replacement for File Explorer. A Box points to an existing directory; it does not duplicate its contents or change its location.

| Feature | What you can do |
| --- | --- |
| Desktop Boxes | Open several real folders in movable, resizable windows; customize names, themes, opacity, accent colors and icon sizes. |
| File management | Use icon/detail views, breadcrumb navigation, wildcard search, copy, cut, paste, rename, new folder, recycle bin and drag-and-drop. |
| Workspace | Save, switch, duplicate, import or export entire multi-Box layouts. Assign global hotkeys and layout policies. |
| Checkpoints | Create local restore points. Restoring creates an automatic safety checkpoint; the latest 10 automatic checkpoints are retained without pruning manual ones. |
| Desktop interaction | Snap, lock, pin, edge auto-hide, arrange per monitor, hide/show all Boxes and switch from the tray. |
| Windows integration | Optional startup, Explorer context menu and single-instance routing. |

### Getting started

1. Download the installer or extract the portable package.
2. Launch FolderBox and select a local folder.
3. Create more Boxes from the menu or system tray.
4. Customize and arrange the Boxes, then save a named Workspace.
5. Switch Workspaces using the tray or keyboard shortcuts.

For changes in v1.12.0, see the [release notes](release-notes/1.12.0.md).

## 中文

### 核心功能

| 功能 | 说明 |
| --- | --- |
| 桌面 Box | 绑定真实目录，多个窗口独立移动、缩放、命名、锁定、置顶及调整外观。 |
| 文件操作 | 图标和详细视图、路径导航、通配符过滤、复制、剪切、粘贴、重命名、新建文件夹、回收站、拖放。 |
| Workspace | 保存、切换、复制、导入及导出整套布局，独立设置全局快捷键和自动排列策略。 |
| 恢复点 | 手动创建恢复点；恢复前自动建立安全点，仅保留最近 10 个自动安全点，不清理手动恢复点。 |
| 桌面交互 | 边缘吸附、自动收起、单屏独立排列、一键隐藏或显示所有 Box。 |
| 系统集成 | 系统托盘、可选开机启动、资源管理器右键入口及单实例请求转发。 |

### 快速上手

1. 下载安装版或便携版，启动 FolderBox。
2. 选择本地文件夹，将其绑定至桌面 Box。
3. 通过菜单或托盘添加更多 Box，调整位置与外观。
4. 将整套布局保存为 Workspace。
5. 通过托盘或全局快捷键随时切换工作区。

v1.12.0 的文件操作与配置恢复改动见 [版本说明](release-notes/1.12.0.md)。

## Keyboard shortcuts / 快捷键

| Shortcut / 快捷键 | Action / 功能 |
| --- | --- |
| `Ctrl+C / Ctrl+X / Ctrl+V` | Copy / Cut / Paste · 复制 / 剪切 / 粘贴 |
| `Ctrl+Shift+N` | New folder · 新建文件夹 |
| `Ctrl+F` | Filter · 文件过滤 |
| `Ctrl+Alt+B` | Hide/show all Boxes · 全局隐藏或显示 |
| `Ctrl+Alt+Space` | Workspace Quick Switcher · 快速切换 |
| `Ctrl+Alt+1…9` | Assigned Workspace · 已绑定工作区 |
| `Ctrl + mouse wheel` | Icon size · 图标大小 |
| `Alt+Left / Alt+Right` | Back/forward · 后退 / 前进 |
| `Backspace` | Parent folder · 上一级 |
| `F2` | Rename · 重命名 |
| `Delete` | Recycle bin · 移入回收站 |
| `F5` | Refresh · 刷新 |

Global shortcuts use Win32 RegisterHotKey; conflicts with existing shortcuts may prevent registration. / 全局快捷键使用 Win32 RegisterHotKey，若组合键被其他程序占用，可能无法注册。

## Reliability and limitations / 可靠性与限制

- Configuration backup protects settings, not files. Workspace exports omit local checkpoints and global hotkey assignments; missing folder paths are cleared on import.
- 配置备份不等于文件备份。工作区导出不包含本机恢复点与全局快捷键；导入时不存在的目录路径会被清空。
- Display recovery does not automatically return Boxes to a reconnected monitor. Over-capacity tiling falls back to overlapping cascade; mixed-DPI and physical hot-plug still require manual validation.
- 外接屏重新连接后不会自动迁回旧位置。超容量平铺会降级为层叠布局；真实混合 DPI 与热插拔仍需人工验证。
- Internal transfer protection is not a system-wide transaction. External-process move races, partial directory-copy cleanup and forced OS termination are not fully addressed.
- 文件传输保护不是系统级事务，外部进程移动竞争、目录复制失败残留与操作系统强制终止仍存在限制。

## Development / 开发

Python 3.10+ · PySide6 · QFileSystemModel · send2trash · PyInstaller

```bash
git clone https://github.com/ZJY-HSBL/FolderBox.git
cd FolderBox
python -m pip install -e ".[dev]"
python -m folderbox
```

Quality checks / 质量检查:

```bash
python -m ruff check folderbox tests
python -m pytest -q
```

Windows packaging is provided by GitHub Actions. See [CI](.github/workflows/ci.yml), [packaging smoke test](.github/workflows/package-smoke.yml), and [release workflow](.github/workflows/release.yml).

项目采用 Qt 原生界面，不使用 Electron、WebView、Web 服务、高频轮询或递归磁盘扫描；文件列表通过 QFileSystemModel 按需加载。长期运行性能与内存占用仍需实机测量。

## License / 许可证

See [LICENSE](LICENSE). / 详见许可证文件。

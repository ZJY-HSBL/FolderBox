<div align="center">

<img src="assets/app.png" width="88" alt="FolderBox icon">

# FolderBox

**Real folders. Right on your desktop.**

轻量级 Windows 桌面文件夹容器 · 不搬运文件，不改变目录结构

[![Release](https://img.shields.io/github/v/release/ZJY-HSBL/FolderBox?label=Release)](https://github.com/ZJY-HSBL/FolderBox/releases/latest)
[![CI](https://github.com/ZJY-HSBL/FolderBox/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/ZJY-HSBL/FolderBox/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)](https://www.python.org/)
[![Platform](https://img.shields.io/badge/Platform-Windows-0078D4)](https://github.com/ZJY-HSBL/FolderBox/releases/latest)

[Download / 下载](#download--下载) · [Screenshots / 截图](#screenshots--实际运行截图) · [English](#english) · [中文](#中文) · [Development / 开发](#development--开发)

</div>

FolderBox maps real local directories to persistent, movable desktop windows. Open, organize and navigate files without repeatedly opening Explorer.

FolderBox 将真实磁盘目录映射为可移动、可缩放、可持久保存的桌面窗口。无需搬动文件，即可在桌面上浏览、整理及访问多个工作目录。

## Download / 下载

Latest stable release: **v1.12.0** · Windows · Python runtime bundled in both packages.

| Distribution / 版本 | Download / 下载 | Description / 说明 |
| --- | --- | --- |
| Windows Installer / 安装版 | [EXE](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/FolderBox-Setup-1.12.0.exe) | Install and launch / 安装后运行 |
| Portable / 便携版 | [ZIP](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/FolderBox-Portable-1.12.0.zip) | Extract and run FolderBox.exe / 解压运行 |
| Checksums / 校验文件 | [SHA256SUMS.txt](https://github.com/ZJY-HSBL/FolderBox/releases/download/v1.12.0/SHA256SUMS.txt) | Verify package integrity / 校验文件完整性 |

[All releases / 全部版本](https://github.com/ZJY-HSBL/FolderBox/releases) · [v1.12.0 release notes / 版本说明](release-notes/1.12.0.md) · [Changelog / 更新日志](CHANGELOG.md)

## Screenshots / 实际运行截图

The original desktop capture shows FolderBox in use; filenames were redacted for privacy. The additional captures are taken from live FolderBox Qt widgets running on Windows CI, using synthetic folders and files. They are not mockups or AI-generated images. Offscreen widget captures do not show the Windows desktop or native window shadows.

原始桌面截图中的文件名已做隐私处理。新增图片来自 Windows CI 中真实运行的 FolderBox Qt 界面，使用演示文件和目录；不是效果图或 AI 生成图。离屏窗口截图不包含 Windows 桌面背景与系统窗口阴影。

![Original desktop screenshot / 原始桌面截图](images/example.png)

| Icon view / 图标视图 | Detail view / 深色详细视图 |
| --- | --- |
| ![Running FolderBox icon view](images/screenshots/01-icon-view.png) | ![Running FolderBox dark detail view](images/screenshots/02-detail-view.png) |

| Workspace manager / 工作区管理 | Quick Switcher / 快速切换 |
| --- | --- |
| ![Workspace manager](images/screenshots/03-workspace-manager.png) | ![Workspace Quick Switcher](images/screenshots/04-quick-switcher.png) |

**Workspace checkpoints / 工作区恢复点**

![Workspace checkpoints](images/screenshots/05-checkpoints.png)

## English

### What makes FolderBox different?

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

### What's new in v1.12.0

- Atomic configuration and Workspace export, recovery from the previous distinct valid configuration, and field-level settings normalization.
- Serialized internal file transfers, exclusive destination creation for ordinary copies, partial-file cleanup attempts and clipboard ownership protection.
- Screen-change recovery, cross-monitor snapping, safer edge auto-hide and capacity-aware layouts.
- Protection against closing a busy Box, switching/restoring Workspaces or exiting from the tray while file tasks are active.
- Explicit disposal of managed windows and filesystem models after close.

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

### v1.12.0 更新亮点

- 配置与工作区导出原子写入，异常配置自动容错，保留上一份不同的有效配置备份。
- 内部文件传输串行化，普通文件复制排他创建，尝试清理复制失败后的残留，防止旧任务误清除新剪贴板。
- 显示环境变化后的窗口恢复、跨屏吸附、相邻屏幕收起保护及超容量布局降级。
- 后台文件任务运行期间禁止危险的关闭、切换、恢复与退出操作。
- 关闭受管理的 Box 后释放窗口和文件系统模型。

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

<p align="center">
  <img src="assets/app_icon.png" alt="信息流成片批量整理工具 Logo" width="128">
</p>

<h1 align="center">信息流成片批量整理工具</h1>

<p align="center">Windows 本地视频批量改名、归档、日志与撤销工具</p>

<p align="center">
  <a href="https://github.com/littlexx15/feed-video-organizer/releases/latest">下载 Windows 独立版</a>
</p>

这是一个仅在本机运行的 Windows 小工具。它会先预览，再把各产品文件夹根层级的视频改名并移动到当天日期文件夹；不会扫描更深层目录，也不会覆盖任何已有文件。

## 独立软件版

前往 [Releases](https://github.com/littlexx15/feed-video-organizer/releases/latest) 下载 `feed-video-organizer-v1.0.0.exe`。它已包含 Python 和 PySide6，可直接双击运行，不需要执行 `install.bat`。

## 界面与操作流程

### 1. 选择每日剪辑根目录

程序会从目录名称自动识别日期，也允许手动修改文件名日期和日期文件夹。

![选择根目录并识别日期](docs/screenshots/01-select-folder.png)

### 2. 扫描并核对整理预览

预览会列出产品名称、原文件名、新文件名、原路径、目标路径和当前状态。此时不会修改任何文件。

![扫描后预览待整理视频](docs/screenshots/02-scan-preview.png)

### 3. 执行整理并生成日志

确认后才会真正改名和移动。完成后显示总进度，并生成 CSV 与 JSON 日志供核对或撤销。

![整理完成并生成日志](docs/screenshots/03-organize-complete.png)

## 安装与启动

1. 安装 Python 3.10 或更高版本。安装时勾选“Add Python to PATH”。
2. 双击 `install.bat`，等待依赖安装完成。
3. 以后双击 `run.bat` 启动。

## 使用方法

1. 点击“浏览…”选择每日根目录，例如 `D:\7.11剪辑`。
2. 程序会尝试从目录名识别 `7.11` 和 `0711`。识别失败时可手动填写。
3. 点击“扫描预览”，检查产品、原文件名、新文件名和目标路径。
4. 确认无误后点击“执行整理”，并在确认框中同意执行。
5. 完成后，可点击“打开输出目录”。CSV 和 JSON 日志位于根目录的 `整理日志` 文件夹中。

程序仅将根目录下的一级非隐藏文件夹视为产品文件夹；`0711` 这类日期文件夹不会被当成产品。每个产品文件夹中只扫描根层级的 mp4、mov、avi、mkv、m4v、webm 文件。

如果视频直接放在产品文件夹中，例如 `D:\紫山药\素材1.mp4`，请选择 `D:\紫山药`，然后勾选“所选目录本身就是产品文件夹”。程序会使用“紫山药”作为产品名，并将视频整理到 `D:\紫山药\0721`。通过“浏览”选择这类目录时，程序也会尝试自动勾选该选项。

## 编号与安全规则

- 文件按修改时间从早到晚排序；时间相同时按原文件名自然排序。
- 目标名格式为 `向-7.11-产品名称1.mp4`，保留原扩展名。
- 已整理文件会跳过。日期目录中已有的序号会被占用，即使扩展名不同也不会复用。
- 移动使用同一文件系统内的安全重命名操作，目标已存在时立即跳过，绝不覆盖。
- 单个文件失败不会中止其他文件，原文件会保留，并在日志中记录错误。

## 撤销

点击“撤销上一次整理”会读取当前根目录最近一次 JSON 整理日志并显示恢复预览。再次点击“执行整理”并确认后才会恢复。若原位置已有同名文件，该项会跳过，不会覆盖。

## 设置记忆

窗口关闭时通过 QSettings 保存上次根目录、日期、视频格式、排序规则、日期识别设置和窗口尺寸。

## 测试

安装后可在项目目录执行：

```powershell
.\.venv\Scripts\python.exe -m pytest
```

测试使用 pytest 自动创建的临时目录和空白占位视频，不会访问真实素材目录。覆盖中文文件夹、中文文件名、空格路径、日期目录存在/不存在、自动续号、防覆盖、失败后继续、撤销、手动日期、跳过已整理文件和设置恢复等场景。

## 项目结构

- `main.py`：程序入口
- `video_organizer/core.py`：产品识别和扫描计划
- `video_organizer/dates.py`：日期识别与校验
- `video_organizer/naming.py`：文件名清理和自然排序
- `video_organizer/operations.py`：安全执行、CSV/JSON 日志和撤销
- `video_organizer/ui.py`：PySide6 界面和 QSettings
- `tests/`：隔离自动化测试

建议第一次使用真实目录前，先复制少量素材到单独测试目录演练并核对预览。

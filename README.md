> [!IMPORTANT]
> Remove this line to confirm you've reviewed this PR before submitting.

<!---![zed](https://avatars.githubusercontent.com/u/79345384?s=200&v=4)--->
# 🌏 zed-loc (Zed 汉化)

 [![GitHub issues][issues-image]][issues-url]
 [![Github Pulls][pulls-image]][pulls-url]
 [![GitHub stars][stars-image]][stars-url]
 [![GitHub forks][forks-image]][forks-url]
 [![Github Downloads][download-image]][download-url]
 [![license][license-image]][license-url]
 ![repo-size][repo-size-image]

**简体中文**|[English](README.en.md)|[日本語](README.ja.md)|[한국어](README.ko.md)

## 项目简介

`zed-loc` 是一个用于本地化 [Zed 编辑器][zed-url]的工具。它提取源代码中的字符串并生成 JSON 文件，以便进行翻译和本地化，同时支持替换后直接构建可执行文件。

## 问题反馈

**只**接受汉化相关反馈，除非你确定该问题由汉化引起，否则请前往 [Zed 编辑器][zed-issues-url]反馈

## 特性

- 自动提取源代码中的字符串
- 生成 JSON 文件，便于翻译
- GitHub Actions 集成，自动构建和发布
- 目前每晚自动执行一次汉化构建

## 运行
### 配置
请确保您已安装 Python3 和 Rust。

运行以下命令克隆项目，或直接点击右上角“代码”下载压缩包：

```bash
git clone https://github.com/tc999/zed-loc.git
cd zed-loc
```
### 提取词条

首先你需要自行同步 Zed 源码到本地。默认目录名是 `zed`，也可以通过 `--zed-dir` 指定其他目录：

```bash
git clone https://github.com/zed-industries/zed.git
```

提取词条，默认保存至 `string.json` 文件：
```bash
python3 extract.py --zed-dir zed --output string.json
```
删除多余词条，删除规则保存在`del.yaml`文件中：
```bash
python3 delete.py string.json del.yaml
```

### 翻译词条
> [!caution]
>
> 警告：提取脚本规则是将引号内所有内容全部提取，翻译时请对照 Zed 源码翻译，同时留意不需要翻译的内容。
> 如有不需要翻译的词条请直接删除

翻译方法：丢给 GPT 机翻，再进行人工修正

根目录的 `zh.json` 保存当前简体中文译文。翻译文件中的路径统一以 `zed/` 开头，脚本会将其映射到 `--zed-dir` 指定的源码目录。执行替换前可以先进行不写文件的检查：
```bash
python3 replace.py zh.json --zed-dir zed --dry-run
```

确认替换数量后再写入源码：
```bash
python3 replace.py zh.json --zed-dir zed
```

### 构建
Windows 构建需要 CMake、`CXXFLAGS=/MT`，以及 Visual Studio Installer 中的 MSVC Spectre-mitigated libraries 组件（`Microsoft.VisualStudio.Component.VC.Runtimes.x86.x64.Spectre`）。`/MT` 让 LiveKit/WebRTC 的 C++ bridge 与 Zed 的静态 CRT 配置一致。

当前本地源码位于 `.build\zed`。先正常退出正在运行的 Zed，再在 PowerShell 中从 `zed-loc` 根目录执行以下步骤。测试或替换失败时会停止，构建由维护者手动执行。

```powershell
Set-Location 'D:\workspace\code\clone_projects\zed-loc'

python -B -m unittest -v test_localization
if ($LASTEXITCODE -ne 0) { throw '翻译维护测试失败，请先处理错误。' }

python -B replace.py zh.json --zed-dir .build\zed
if ($LASTEXITCODE -ne 0) { throw '应用中文词典失败，请先处理错误。' }

$env:CXXFLAGS = '/MT'
$env:RELEASE_CHANNEL = 'stable'
$env:ZED_RELEASE_CHANNEL = 'stable'
cargo +1.100.0-x86_64-pc-windows-msvc build --release --manifest-path .build\zed\Cargo.toml --jobs 4
if ($LASTEXITCODE -ne 0) { throw 'Zed 构建失败，请检查上方错误。' }

Get-Item -LiteralPath '.build\zed\target\release\zed.exe' |
    Select-Object FullName, LastWriteTime, Length,
        @{Name='ProductVersion'; Expression={$_.VersionInfo.ProductVersion}} |
    Format-List
```

构建产物为 `.build\zed\target\release\zed.exe`，完成后由维护者启动并进行应用验收。需要保留旧版本用于回退时，请在构建前将旧产物另存到其他目录。

`--release` 控制编译优化，以上两个渠道环境变量将本次构建的发布渠道设为 Stable。这些命令沿用当前源码提交，不会切换到官方稳定版标签。如需以官方稳定版本为基础，需要先准备对应标签的干净源码，再应用词典。更新源码后也应核对 `rust-toolchain.toml`，同步调整命令中的 Rust 版本。

请保留上述构建命令的工作目录。这里从 `zed-loc` 根目录使用 `--manifest-path`，沿用本机已有的构建方式和缓存。Cargo 从当前目录及其父目录加载 `.cargo/config.toml`，切换到 `.build\zed` 执行会使用不同配置。

### 设置界面翻译维护

设置页面的标题和说明主要位于 `crates/settings_ui/src/page_data.rs`，搜索、导航和通用按钮位于同目录的 `settings_ui.rs`。更新词典时需要同时检查这两个文件，以及 `pages/` 下的提供商、外部智能体、MCP、技能和工具权限子页面。枚举生成的下拉选项以及扩展提供的动态内容仍可能显示英文。

替换脚本会报告词典中已不存在的源码路径。更新 Zed 版本后，需要根据源码调整这些路径及对应词条，替换成功的数量不能作为完整汉化的覆盖率。

菜单文案位于 `crates/zed/src/zed/app_menus.rs`。最近项目弹层位于 `crates/recent_projects/src/recent_projects.rs`，侧栏最近项目位于 `crates/recent_projects/src/sidebar_recent_projects.rs`。新窗口首次打开的引导页位于 `crates/onboarding/src/`，项目工作区欢迎面板位于 `crates/workspace/src/welcome.rs`，空项目面板的通用提示位于 `crates/ui/src/components/project_empty_state.rs`。词典保留旧版欢迎页路径以兼容旧版本，当前路径也已加入词条提取列表。更新菜单时需要保留原文标点，`...` 和 `…` 会匹配不同的词条。

Git 远程菜单位于 `crates/git_ui/src/git_ui.rs`，提交选项同时出现在 `git_panel.rs` 和 `commit_modal.rs`。历史、贮藏、分支差异和右键菜单各有独立文件。大纲面板位于 `crates/outline_panel/src/outline_panel.rs`，停靠栏关闭与移动提示在 `crates/workspace/src/dock.rs` 中由格式字符串与位置名称组合生成。

底部调试面板的入口提示、空状态、断点标题和调试控件位于 `crates/debugger_ui/src/debugger_panel.rs`，调试器各子面板的标签与说明位于 `persistence.rs`。编辑器右上角控制菜单由 `crates/zed/src/zed/quick_action_bar.rs` 生成，编辑器行号和断点右键菜单位于 `crates/editor/src/editor.rs`。

`replace.py` 会先将诊断计数和冲突提示中的英文复数拼接规范化为完整词条，再应用词典，保证从英文源码重新执行时也能得到对应译文。`python -B -m unittest -v test_localization` 检查这些规则、重复替换、转义、换行和关键内部标识。翻译时应保留快捷键上下文、序列化类型、HTTP 请求头及 Git 原始输出的解析关键字。

# 鸣谢

- [Zed](https://github.com/zed-industries/zed) - Zed 编辑器的所有贡献者
- [deevus/zed-windows-builds](https://github.com/deevus/zed-windows-builds) - Zed Windows 构建脚本参考
- [Nriver/zed-translation](https://github.com/Nriver/zed-translation) - 提供思路
- [LI-NA/zed-i18n](https://github.com/LI-NA/zed-i18n) - 设置界面简体中文译文参考
- [GitHub Copilot](https://github.com/copilot) - 脚本编写

## 感谢所有贡献者

一如既往，感谢我们出色的贡献者❤️！

<a href="https://github.com/TC999" title="陈生杂物房">
  <img src="https://avatars.githubusercontent.com/u/88823709?v=4" width="42;" alt="陈生杂物房"/>
</a>
<a href="https://github.com/zhai23" title="shuishan">
  <img src="https://avatars.githubusercontent.com/u/64952459?v=4" width="42;" alt="shuishan"/>
</a>
<a href="https://github.com/shenjackyuanjie" title="shenjack">
  <img src="https://avatars.githubusercontent.com/u/54507071?v=4" width="42;" alt="shenjack"/>
</a>
<a href="https://github.com/oper0" title="oper0">
  <img src="https://avatars.githubusercontent.com/u/204131036?v=4" width="42;" alt="oper0"/>
</a>
<a href="https://github.com/fage520" title="fage520">
  <img src="https://avatars.githubusercontent.com/u/58712266?v=4" width="42;" alt="fage520"/>
</a>
<a href="https://github.com/reigadegr" title="reigadegr">
  <img src="https://avatars.githubusercontent.com/u/103645642?v=4" width="42;" alt="reigadegr"/>
</a>
<a href="https://github.com/21307369" title="21307369">
  <img src="https://avatars.githubusercontent.com/u/47931342?v=4" width="42;" alt="21307369"/>
</a>
<a href="https://github.com/lsmir3" title="lsmir3">
  <img src="https://avatars.githubusercontent.com/u/152374006?v=4" width="42;" alt="lsmir3"/>
</a>

# 许可证

本项目原有工具代码使用 [MIT 许可证](LICENSE)。`zh.json` 中本次补充的设置界面译文参考了 [LI-NA/zed-i18n 的简体中文词典](https://github.com/LI-NA/zed-i18n/blob/f84c5144994205c94a666ec4d86df77f00ba0255/translations/zh-CN.json)，并针对本地 Zed 源码进行了筛选、补译和修正。该项目将翻译词典标注为 GPL-3.0，这部分内容保留该许可，许可全文见 [LICENSES/GPL-3.0.txt](LICENSES/GPL-3.0.txt)。本次修改日期为 2026-12-18。

构建后的 Zed 程序及其源码继续遵循 Zed 自身的许可证。

[issues-url]: https://github.com/TC999/zed-loc/issues "议题"
[issues-image]: https://img.shields.io/github/issues/TC999/zed-loc?style=flat-square&logo=github&label=议题

[pulls-url]: https://github.com/TC999/zed-loc/pulls "拉取请求"
[pulls-image]: https://img.shields.io/github/issues-pr-raw/TC999/zed-loc?style=flat&logo=github&%3Fcolor%3Dgreen&label=%E6%8B%89%E5%8F%96%E8%AF%B7%E6%B1%82

[stars-url]: https://github.com/TC999/zed-loc/stargazers "星标"
[stars-image]: https://img.shields.io/github/stars/TC999/zed-loc?style=flat-square&logo=github&label=星标

[forks-url]: https://github.com/TC999/zed-loc/fork "复刻"
[forks-image]: https://img.shields.io/github/forks/TC999/zed-loc?style=flat-square&logo=github&label=复刻

[discussions-url]: https://github.com/TC999/zed-loc/discussions "讨论"

[hits-url]: https://hits.dwyl.com/ "访问量"
[hits-image]: https://custom-icon-badges.demolab.com/endpoint?url=https%3A%2F%2Fhits.dwyl.com%2FTC999%2Fzed-loc.json%3Fcolor%3Dgreen&label=%E8%AE%BF%E9%97%AE%E9%87%8F&logo=graph

[repo-url]: https://github.com/TC999/zed-loc "仓库地址"

[repo-size-image]:https://img.shields.io/github/repo-size/TC999/zed-loc?style=flat-square&label=%E4%BB%93%E5%BA%93%E5%A4%A7%E5%B0%8F


[download-url]: https://github.com/TC999/zed-loc/releases/latest "下载"
[download-image]: https://img.shields.io/github/downloads/TC999/zed-loc/total?style=flat-square&logo=github&label=%E6%80%BB%E4%B8%8B%E8%BD%BD%E6%95%B0 "总下载数"

[license-url]: https://github.com/TC999/zed-loc/blob/master/LICENSE "许可证"
[license-image]: https://custom-icon-badges.demolab.com/github/license/TC999/zed-loc?style=flat&logo=law&label=%E8%AE%B8%E5%8F%AF%E8%AF%81

[zed-url]: https://github.com/zed-industries/zed
[zed-issues-url]: https://github.com/zed-industries/zed/issues

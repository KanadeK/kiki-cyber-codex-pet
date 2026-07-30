# Kiki Cyber Squirrel Codex 宠物

[![CI](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/ci.yml)
[![Pages](https://github.com/KanadeK/kiki-cyber-codex-pet/actions/workflows/pages.yml/badge.svg)](https://kanadek.github.io/kiki-cyber-codex-pet/)
[![Release](https://img.shields.io/github/v/release/KanadeK/kiki-cyber-codex-pet)](https://github.com/KanadeK/kiki-cyber-codex-pet/releases/latest)

**[在线 Pet Lab](https://kanadek.github.io/kiki-cyber-codex-pet/)** · **[English](README.md)** · **[最新 Release](https://github.com/KanadeK/kiki-cyber-codex-pet/releases/latest)**

![Kiki 待机动画](artwork/qa/preview-idle.gif)

Kiki the Cyber Squirrel 是 Tyson Tan 设计的 Krita 官方开源吉祥物，不是
虚构出来的新角色。本项目把她制作成完整的 Codex v2 宠物：9 种状态动画、
16 个顺时针注视方向、1 个 neutral 帧、8×11 图集、共 74 个占用单元格。

本仓库不只是图片或网页外壳，还包含：

- 直接运行发布图集的离线 Pet Lab，可显示当前状态、行、列、方向和播放模式；
- 检查尺寸、有效格、空白格、透明像素残色、边缘裁切和绿幕残留的严格校验器；
- 两次构建字节完全一致的 ZIP 和 SHA-256 校验值；
- 写入前校验、自动备份、同盘暂存、失败恢复、可恢复卸载和回滚；
- Windows 与 Linux CI、Python 与 Node 测试、GitHub Pages 和标签触发 Release。

## 快速使用

需要 Python 3.10 以上和 Pillow。只有运行 JavaScript 测试时才需要 Node.js
20 以上。

```powershell
python -m pip install -r requirements.txt
python scripts/petlab.py validate pet --strict
python scripts/petlab.py install --source pet --dry-run
python scripts/petlab.py install --source pet
```

安装后刷新 Codex，或打开 **Settings > Create your own**。本项目针对 Codex
Desktop 与 CLI 的 v2 规格，不声称兼容独立的 1536×1872 网页上传格式。

## 验收命令

开发期间分别运行：

```powershell
python -m unittest discover -s tests -t . -v
node --test tests/js/pet-runtime.test.mjs
python scripts/petlab.py validate pet --strict --json
```

发布前在干净工作区运行唯一总闸门：

```powershell
python scripts/release_check.py
```

以下任一情况都会导致失败：必需文件缺失、仍有占位文字、工作区不干净、任一
Python 或 JavaScript 测试失败、图集不符合 v2、两次 ZIP 构建有一个字节不同、
静态 Pet Lab 无法组装。

本地生成发布物：

```powershell
python scripts/petlab.py package pet --version 0.1.0 --output dist/kiki-cyber-squirrel-codex-pet-v0.1.0.zip --manifest dist/release-manifest.json --checksums dist/SHA256SUMS
python scripts/build_site.py --output dist/site
python -m http.server 8000 --directory dist/site
```

然后访问 <http://localhost:8000/>。

## 安全安装与恢复

卸载不是删除，而是把当前宠物移动到备份目录：

```powershell
python scripts/petlab.py uninstall --id kiki-cyber-squirrel --dry-run
python scripts/petlab.py uninstall --id kiki-cyber-squirrel
python scripts/petlab.py backups --id kiki-cyber-squirrel
python scripts/petlab.py rollback --id kiki-cyber-squirrel --dry-run
python scripts/petlab.py rollback --id kiki-cyber-squirrel
```

遇到校验、安装中断、残留锁或 CI 问题，先收集诊断：

```powershell
python scripts/petlab.py doctor --source pet --json
```

再按 **[docs/REPAIR.md](docs/REPAIR.md)** 的症状表修复。命令行输出的每个
诊断项也带有对应修复建议。

## 仓库结构

| 路径 | 作用 |
| --- | --- |
| `pet/` | Codex 真正读取的两个文件 |
| `src/kiki_petlab/` | 清单、像素、打包、安装和恢复逻辑 |
| `web/` | 无构建依赖的交互 Pet Lab |
| `examples/` | 可执行的状态和指针场景数据 |
| `tests/` | Python 集成测试和 Node 运行时测试 |
| `artwork/references/` | Kiki 官方参考图 |
| `artwork/qa/` | 接触表、方向证据和动画预览 |
| `docs/` | 调研、架构、美术、修复与发布说明 |
| `.github/workflows/` | 跨平台 CI、Pages 与标签 Release |

选择理由和查重证据见 **[docs/RESEARCH.md](docs/RESEARCH.md)**，真实数据流和
安装安全边界见 **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**。

## 许可

- 代码与文档：[MIT](LICENSE)
- 官方参考图与 Kiki 衍生宠物美术：CC BY-SA 4.0
- 署名和边界：[NOTICE.md](NOTICE.md)
- Kiki 官方来源：<https://krita.org/en/about/mascot/>

Krita 与 Kiki 不属于本项目。本仓库是独立的社区改编项目。

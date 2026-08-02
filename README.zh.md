# Auto-Translate — Claude Code 自动翻译技能

[English](README.md) | [中文]

让你在 Claude Code 中直接用母语输入，自动翻译为英文交给 Claude 处理，Claude 的回复再自动用你的语言返回。

## 工作原理

```
你输入（中文）──→ [Hook 自动翻译为英文] ──→ Claude 用英文处理
                                                    │
你看到（中文）←── Claude 用中文回复 ←──────────────┘
```

翻译通过 Claude Code 的 `UserPromptSubmit` Hook 实现，在消息发送给 Claude 之前完成，整个过程对你透明。

## 前提条件

- 已安装 [Claude Code](https://claude.ai/code)
- 至少一个翻译服务提供商的 API Key（见下方）
- Python 3（macOS / Linux 自带）

## 安装

```bash
git clone https://github.com/your-username/Trans-Sklls.git
cd Trans-Sklls
chmod +x install.sh
./install.sh
```

安装完成后**重启 Claude Code**。

## 获取 API Key

选择一个翻译提供商，获取 API Key：

| 提供商 | 免费额度 | 注册地址 |
|--------|---------|---------|
| **百度翻译** | 每月 100 万字符 | https://fanyi-api.baidu.com → 通用翻译API |
| **DeepL** | 每月 50 万字符 | https://www.deepl.com/pro （选 "DeepL API Free"） |
| **Gemini** | 有免费额度 | https://aistudio.google.com/apikey |
| **Google 翻译** | $300 免费额度 | https://console.cloud.google.com → 启用 "Cloud Translation API" |
| **OpenAI** | 按量计费 | https://platform.openai.com/api-keys |
| **Anthropic** | 按量计费 | https://console.anthropic.com/settings/keys |

> **国内用户推荐：百度翻译** — 中文互译效果最好，每月 100 万字符免费，国内访问稳定无需翻墙。

### 百度翻译 API 申请步骤

1. 打开 https://fanyi-api.baidu.com
2. 点击右上角**"开发者中心"**，登录百度账号
3. 进入**"我的应用"** → **"立即创建应用"**
4. 应用名随意填写，功能选**"通用翻译"**
5. 创建成功后，在应用详情页找到：
   - **APP ID**（数字，例如 `20240101XXXXXXXX`）
   - **密钥**（字母数字混合）
6. 复制这两个值，运行：
   ```
   /auto-translate key baidu 你的AppID 你的密钥
   /auto-translate provider baidu
   ```

> 注：标准版（免费）每月 100 万字符，每秒最多 1 次请求，日常使用完全够用。

---

### DeepL 免费版注册步骤

1. 打开 https://www.deepl.com/pro
2. 点击 **"DeepL API Free"**（不是普通 Pro 版）
3. 注册账号，无需信用卡
4. 登录后进入 **Account → Authentication Key**
5. 复制 Key（格式为 `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx:fx`，末尾带 `:fx`）

### Anthropic API Key 获取步骤

1. 打开 https://console.anthropic.com/settings/keys
2. 点击 **"Create Key"**
3. 复制 Key（格式为 `sk-ant-...`）

## 配置

安装完成并重启后，在 Claude Code 里运行以下命令：

### 第一步：设置 API Key

```
/auto-translate key baidu     你的AppID 你的SecretKey   ← 百度需要两个值
/auto-translate key deepl     你的key:fx
/auto-translate key anthropic sk-ant-xxxxxxxx
/auto-translate key openai    sk-xxxxxxxx
/auto-translate key gemini    AIzaxxxxxxxx     ← Google AI Studio 的 Gemini API Key
/auto-translate key google    AIzaxxxxxxxx
```

### 第二步：选择提供商

```
/auto-translate provider deepl
```

### 第三步：确认配置

```
/auto-translate
```

输出示例：

```
Auto-Translate 状态
─────────────────────────────────────
启用：   ✓ 是
语言：   中文 → 英文
提供商： deepl ✓（当前使用）

提供商列表：
  ✗ anthropic  [key: ✗]  Claude Haiku
  ✗ openai     [key: ✗]  GPT-4o Mini
  ✓ deepl      [key: ✓]  DeepL（免费版可用）
  ✗ google     [key: ✗]  Google 翻译
```

## 所有命令

| 命令 | 作用 |
|------|------|
| `/auto-translate` | 查看当前状态 |
| `/auto-translate on` | 开启翻译 |
| `/auto-translate off` | 关闭翻译 |
| `/auto-translate provider <名称>` | 切换提供商 |
| `/auto-translate key <提供商> <key>` | 设置 API Key |
| `/auto-translate lang <用户语言> <AI语言>` | 修改语言设置 |
| `/auto-translate model <提供商> <模型>` | 修改模型（anthropic/openai/gemini） |

### 切换语言示例

```
/auto-translate lang Japanese English    # 日语用户
/auto-translate lang French   English    # 法语用户
/auto-translate lang Chinese  English    # 中文用户（默认）
```

## 支持的语言

| 语言类型 | 语言 | 自动检测输入 |
|---------|------|------------|
| CJK | 中文、日文、韩文 | ✓ 支持 |
| 西里尔字母 | 俄文、乌克兰文等 | ✓ 支持 |
| 阿拉伯字母 | 阿拉伯文、波斯文等 | ✓ 支持 |
| 拉丁字母 | 法文、德文、西班牙文、意大利文、葡萄牙文等 | ✗ 不支持自动检测 |

> **注意：** 法语、德语、西班牙语等拉丁字母语言与英文字母相同，系统无法自动区分，输入不会被自动翻译。这类语言用户可以直接用英文与 Claude 交流，或等待后续版本支持。

## 故障排查

**输入中文后没有看到翻译确认**

查看调试日志：
```bash
cat /tmp/auto-translate.log
```

常见原因：
- API Key 未配置或配置错误 → 运行 `/auto-translate` 检查
- DeepL Key 未带 `:fx` 后缀 → 确认 Key 格式
- Hook 未触发 → 重启 Claude Code

**Hook 没有注册成功**

```bash
cat ~/.claude/settings.json
```

确认里面有 `UserPromptSubmit` 相关配置。如果没有，重新运行 `./install.sh`。

**API Key 不生效**

也可以通过环境变量设置（在 `~/.zshrc` 里加）：

```bash
export ANTHROPIC_API_KEY="sk-ant-xxx"
export DEEPL_API_KEY="xxx:fx"
export OPENAI_API_KEY="sk-xxx"
export GEMINI_API_KEY="AIzaxxx"
export GOOGLE_TRANSLATE_API_KEY="AIzaxxx"
```

加完后执行 `source ~/.zshrc`，重启 Claude Code。

**完全重置**

```bash
./uninstall.sh
./install.sh
```

## 卸载

```bash
./uninstall.sh
```

## 文件结构

```
Trans-Sklls/
├── README.md                         # 英文文档
├── README.zh.md                      # 中文文档（本文件）
├── install.sh                        # 一键安装脚本
├── uninstall.sh                      # 一键卸载脚本
├── .gitignore                        # 排除 config.json（含 API Key）
└── .claude/
    └── skills/
        └── auto-translate/
            ├── SKILL.md              # /auto-translate 命令定义
            ├── hook.py               # 翻译 Hook 核心逻辑
            └── config.example.json  # 配置模板（无真实 Key）
```

> `config.json`（含你的 API Key）在安装时自动生成于本地，已被 `.gitignore` 排除，不会上传到 GitHub。

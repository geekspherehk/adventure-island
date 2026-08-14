# 三年级冒险岛 · AI 辅助教学闯关游戏（MVP）

知识库驱动的闯关类教学游戏原型。用户提供课本图片，经「内容工作流」提炼为结构化
本地知识库，游戏运行时结合云端 LLM 动态生成变体题库，最终打包为可分发、可云端/本地
部署的软件包。

> 当前已内置 **四大王国共 48 关完整内容**（数学火山 / 英文海洋 / 语文森林 / 常识天空，各 12 关），
> 免费模式开箱即玩；如需更多 / 真实课本内容，可通过内容工作流批量生成后自动接入。

## 产品形态

- 选择角色：小勇士 / 小学者 / 小探险家
- 四大王国：语文森林 / 数学火山 / 英文海洋 / 常识天空（各 12 关 = 12 单元）
- 每关四步：① 知识碎片（AI 讲解·表情·比喻）→ ② 试炼之地（A 级 3 题 → B 级 2 题 → C 级 1 题）
  → ③ 守护兽挑战（综合/口语）→ ④ 通关奖励（金币 + 称号 + 解锁下一关）
- 错题洞穴：答错题目化为「黑化怪物」，可定期讨伐重练
- 排行榜：本周连胜、本月勋章、已通关卡

## 架构

```
课本图片 ──内容工作流──▶ 本地知识库 (knowledge_base/*.json)
                              │
                              ▼
                        游戏应用 (前端 + 零依赖后端)
                              │ 运行时调用
                              ▼
                       AI 能力层 (云端 LLM / OpenAI 兼容)
                              │
                              ▼
                    部署分发 (Docker 镜像 → 云端 / 本地)
```

- **零依赖后端（Python）**：仅用 Python 标准库（`http.server` + `urllib`），用于本地/容器/自托管。
- **两模式（免费 / 付费）**：
  - **免费（默认）**：只用已人工校验的知识库（`reviewed=true`），返回「选项打乱」等确定性变体，
    不调用 LLM，**零成本、零风险**。
  - **付费（Pro 激活码）**：开启云端 LLM 实时出题，套四层正确性护栏（答案锚定 / 自动校验 /
    失败回退 / 报错人工闭环），付费用户也绝不看到未过校验的题。
  - 前端为双模式：检测到 `/api` 时走后端接口，检测不到则自动 fallback 读 `/data/*.json`。

## 目录结构

```
adventure-island/
├── app/
│   ├── server.py              # 零依赖后端(Python)：本地/容器/自托管场景
│   └── static/                # ★ Hostinger 部署包：整体上传到 public_html 即可
│       ├── index.html / style.css / game.js   # 双模式前端（有 /api 走接口，无则读 /data）
│       ├── admin.html         # ★ 管理员审核后台：网页里直接审阅/编辑题库、标记已审核
│       ├── api.php            # PHP 后端：/api/state /level /generate /activate /admin_*
│       ├── config.php         # 服务端配置（LLM 密钥 + Pro 激活码 + 管理员令牌），被 .htaccess 禁止外读
│       ├── .htaccess          # 路由重写 + 保护 config.php
│       └── data/              # 知识库镜像：index.json + <subject>.json（前端/后端共用）
├── content_pipeline/
│   ├── extract.py             # 课本(PDF/图片) → 本地知识库（多模态 LLM 提炼）
│   ├── requirements.txt       # 内容工作流依赖（pypdfium2 + pillow）
│   ├── pdfs/                  # 【主流程】每单元一个 PDF：01_xxx.pdf, 02_xxx.pdf ...
│   └── input/                 # 【兼容】旧模式：单关多张图片
├── knowledge_base/
│   └── math_volcano.json      # 样例知识库（数学火山·第1关，reviewed=true）
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## 快速开始（本地）

```bash
cd adventure-island
python app/server.py
# 浏览器打开 http://localhost:8000
```

无需任何依赖安装；未配置密钥时为演示模式。

## 接入云端 AI（可选）

复制 `.env.example` 为 `.env` 并填写 `OPENAI_API_KEY`（以及兼容的 `OPENAI_BASE_URL` /
`OPENAI_MODEL`，通义千问、智谱等均可）：

```bash
export OPENAI_API_KEY=sk-xxx
python app/server.py
```

此时「试炼之地 / 守护兽挑战」会调用 LLM **实时生成**全新变体题。

## 内容工作流：从课本生成题库

### 主流程：每个单元一个 PDF（推荐）

1. 把每个教学单元存成一个 PDF，按关号命名放进 `content_pipeline/pdfs/`：
   ```
   01_greetings.pdf   02_my_family.pdf   ...   12_review.pdf
   ```
   一个 PDF = 一关；PDF 内的多页会作为同单元的上下文一起送审。
2. 安装内容工作流依赖（仅此脚本需要，游戏运行仍零依赖）：
   ```bash
   pip install -r content_pipeline/requirements.txt
   ```
3. 配置环境变量（需 `OPENAI_API_KEY` 及支持视觉的模型）后运行：
   ```bash
   cd content_pipeline
   export SUBJECT=english KINGDOM=英文海洋 GRADE=三年级
   python extract.py
   ```
   脚本按文件名顺序逐个 PDF 提炼为「一关」，追加写入 `knowledge_base/<subject>.json`。
   已存在的关号会自动跳过，因此中途失败可补放 PDF 后重跑（续跑安全）。

### 兼容模式：单关多张图片

把若干页面图片（png/jpg/...）放入 `content_pipeline/input/`，运行同上（不指定 PDF 时生效），
全部图片作为「一关」处理。

脚本会调用多模态 LLM，把内容提炼为「知识点 + A/B/C 题 + 守护兽挑战」，写入
`knowledge_base/<subject>.json`。

> **严格校验（教育准确性红线）**：生成的题目 `reviewed` 默认 `false`。请用 **管理员审核后台**
> （见下）在网页里人工复核、修正答案并一键「标记已审核」；也可直接改 JSON 把 `reviewed`
> 改为 `true` 后视为正式入库。可在 `/api/state` 中查看各关校验状态。

## Docker 部署

```bash
cd adventure-island
cp .env.example .env   # 按需填写
docker compose up -d --build
# 访问 http://<服务器IP>:8000
```

知识库目录已挂载为卷，新增/修改题库后重启容器即可生效，无需重新构建镜像。

## Hostinger 部署（共享主机 / website）

`app/static/` 整个目录就是可直接部署到 Hostinger 共享主机的包（前端 + PHP 后端）。

1. 用 FTP / hPanel 文件管理器，把 `app/static/` 下的**全部文件**上传到 `public_html/`
   （含隐藏文件 `.htaccess`；`config.php` 会被自动禁止外读）。
2. 编辑 `config.php`：
   - `LLM_API_KEY`：填入你的 OpenAI 兼容密钥（通义/智谱等亦可，同时改 `LLM_BASE_URL`）。
     留空时，付费用户也会安全回退到已校验题库变体。
   - `PRO_CODES`：填入允许的 Pro 激活码数组（如 `'ADVENTURE-PRO-2026'`）。
3. 浏览器打开你的域名即可。免费用户开箱即玩；首页点「🔓 激活 Pro」输入激活码后，
   试炼之地/守护兽挑战即切换为云端 AI 实时出题。

> 新增/更新题库：把新的 `<subject>.json` 复制到 `public_html/data/` 并更新 `data/index.json`
> 的 `kingdoms` 列表即可，无需改代码。

### 管理员审核后台（admin.html）

内容工作流产出的题目 `reviewed=false`，需要人工核对。与其手改 JSON，可用网页后台直接审阅与编辑：

1. 浏览器打开 `https://你的域名/admin.html`（前端首页底部也有低调的「🔧 管理后台」链接）。
2. 输入 **管理员令牌** 登录（令牌在 `config.php` 的 `ADMIN_TOKEN`，默认 `ADVENTURE-ADMIN-2026`，
   **部署前请改成你自己的强口令**）。
3. 左侧列出四大王国与各关，带「待审 / 已审」徽章，可勾选「只看待审核」快速定位。
4. 点开某关即可在网页里编辑：
   - ① 知识碎片（讲解 / 比喻 / 知识点，可增删）
   - ② 试炼之地 A/B/C 各级题目：题干、选项（可增删）、正确答案（下拉选择）、解析
   - ③ 守护兽挑战（类型 / 题目 / 评分要点，可增删）
   - ④ 通关奖励（金币 / 称号）
5. 点「保存修改」写回 `data/<subject>.json`；确认无误后点「标记已审核并保存」，
   把关卡 `reviewed` 置为 `true` 并同步到 `data/index.json`（王国地图随即显示为已审）。
   也可「撤销审核」回到待审。

**正确性兜底**：保存时服务端强制校验「正确答案必须 ∈ 选项」「选项不少于 2 个」
「守护兽评分要点非空」，任一不过则拒绝保存并提示——孩子永远看不到一道错漏的题。

> 路径说明：本包资源用**根相对路径**（`style.css` / `game.js` / `admin.html`），因此既能在
> Hostinger 的 `public_html` 根目录直接运行，也能直接双击 `index.html` 打开，无需任何前缀。
> 若保存失败，多半是 `public_html/data/` 目录无可写权限，请在 hPanel 将其权限设为 `755`。
> 安全性建议：除令牌外，可用 Hostinger 的「目录密码保护」给 `admin.html` 再加一层，避免链接被猜到。

### 付费模式的四层正确性护栏（PHP 端实现）

1. **答案锚定**：LLM 只改写题干/干扰项，正确答案强制使用已校验答案，AI 无法改变答案真伪。
2. **自动校验**：生成后校验 `answer ∈ options`（及守护兽评分要点非空）。
3. **失败即回退**：任一校验不过，静默回退到该题已校验版本，孩子绝不看到未过校验的题。
4. **人工闭环**：前端「报错」→ 待审 → 复核通过后 `reviewed=true` 提入库，题库越用越准。

### 友情支持 / 收款码配置

非付费（免费）用户每关通关后，奖励页会显示一个「💛 友情支持」卡片，邀请扫码打赏。

- 配置收款码：将你的**微信或支付宝收款码截图**命名为 `donate.png`，
  分别放入 `app/static/data/` 和 `deploy/hostinger-public_html/data/`（两处保持一致）。
  刷新页面后卡片即显示真实可扫的收款码。
- 未配置时：卡片自动显示一个**占位框**（带二维码定位角 + 提示文字），不会报错、不影响游戏。
- 付费（PRO 已激活）用户**不显示**该卡片。
- 兜底：卡片另含「📋 复制支持链接」按钮，可分享给朋友。

> 提示：收款码含个人收款信息，请勿提交进公开 Git 仓库；若需随部署包分发，请仅在
> `deploy/hostinger-public_html/data/` 放置，并在 `.gitignore` 中加入 `donate.png`。

## 已知边界与下一步

- 四大王国共 48 关内容已由 `content_pipeline/gen_levels.py` 按三年级课标批量生成（数学题由代码计算保证答案正确）。
  如需替换为真实课本内容，可用 `admin.html` 审核台逐关复核 / 替换，或跑内容工作流重新生成。
- 守护兽挑战当前为「要点对照自检」，后续可接入 LLM 自动口语/作文评分。
- 错题洞穴、排行榜数据存于浏览器 `localStorage`（单机）；多用户/班级榜单需引入后端存储。
- 向量检索（语义相关题推荐）可作为知识库增强项后续加入。

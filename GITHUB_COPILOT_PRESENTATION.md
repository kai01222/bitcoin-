# GitHub 版控與 Copilot 協作實作簡報

## Slide 1：封面
- 標題：GitHub 版控與 Copilot 協作使用情形
- 副標題：以加密貨幣回測系統 `bitcoin2.py` 為實例
- 預備內容：GitHub、Git、VS Code、GitHub Copilot

## Slide 2：專案背景
- 專案名稱：加密貨幣回測系統
- 主要程式：`bitcoin2.py`
- 功能：透過 CoinGecko API 抓取加密貨幣歷史資料，進行均線回測
- 目標：讓開發流程更結構化、更可追蹤、可多人協作

## Slide 3：為什麼要用 GitHub 版控？
- 版本紀錄清楚，可還原歷史
- 分支管理方便多人同時開發
- Pull Request 可做程式碼審查
- 與團隊溝通更透明

## Slide 4：GitHub 版控實際步驟
1. 初始化本地版本庫：
   ```bash
   git init
   ```
   - 這步驟只需做一次，用於建立 `.git` 隱藏資料夾。
2. 建立遠端連線：
   ```bash
   git remote add origin https://github.com/<你的帳號>/<專案名稱>.git
   ```
   - 連結本地專案與 GitHub repository。
3. 檢查檔案狀態：
   ```bash
   git status
   ```
   - 查看新增、修改、刪除的檔案。
4. 暫存變更：
   ```bash
   git add .
   ```
   - 將檔案加入 staging area，準備 commit。
5. 提交變更：
   ```bash
   git commit -m "feat: 完成 bitcoin2.py 回測功能"
   ```
   - message 建議包含類別（feat/fix/docs/refactor）與具體說明。
6. 推送至遠端：
   ```bash
   git push origin main
   ```
   - 將本地 commit 發佈到 GitHub。

## Slide 5：分支協作實務
- 建立分支：`git checkout -b feature/add-coin-support`
- 編輯 `bitcoin2.py` 或其他專案檔案
- 暫存變更：`git add .`
- 提交分支：`git commit -m "feat: add new coin support"`
- 推送分支：`git push origin feature/add-coin-support`
- 在 GitHub 建 Pull Request（PR）
- 讓團隊成員 review、留言、合併

## Slide 6：.gitignore 與乾淨儲存庫
- 建議加入 `.gitignore`，排除：
  - `__pycache__/`
  - `*.pyc`
  - `*.log`
  - `test_90days_output.txt`, `compare_output.txt`
- 這樣可以讓 repo 保持乾淨、只保留原始程式碼與必要文件

## Slide 7：Commit message 建議格式
- `feat:` 新增功能
- `fix:` 修正 bug
- `docs:` 更新文件
- `refactor:` 重構程式碼
- `chore:` 其他維護

## Slide 8：Copilot 的用途
- 自動補全程式碼
- 依照註解建議函式實作
- 協助產生文件、註解與範例程式碼
- 可快速生成測試程式碼與 refactor 建議

## Slide 9：Copilot 示範情境
- 先在 `bitcoin2.py` 中輸入註解：
  ```python
  # 計算均線交叉買賣訊號
  def generate_signals(df):
      ...
  ```
- Copilot 會提示實作內容
- 接受建議後，再手動檢查邏輯是否正確

## Slide 10：GitHub + Copilot 最佳實務
- 使用 Copilot 產生初版程式碼
- 但重要邏輯依然由人 review
- 每次修改都要 commit 清楚
- 分支管理讓實驗與正式版本分離

## Slide 11：專案示例檔案
- 主程式：`bitcoin2.py`
- 文件：`README.md`
- 協作指南：`GITHUB_COPILOT_WORKFLOW.md`
- 簡報內容：`GITHUB_COPILOT_PRESENTATION.md`

## Slide 12：實際演示建議
1. 在 VS Code 開啟 `bitcoin2.py`
2. 展示 Git Source Control 面板
3. 於 `bitcoin2.py` 中輸入註解，讓 Copilot 補全
4. 執行 `git status` / `git add` / `git commit` / `git push`
5. 展示 GitHub 上的 PR 或 commit 歷史

## Slide 13：總結
- GitHub 讓專案更可追蹤、協調更容易
- Copilot 能加速開發，但需要人工審查
- 兩者合用，適合快速開發與版本控制的協作流程

## Slide 6：Copilot 的用途
- 自動補全程式碼
- 依照註解建議函式實作
- 協助產生文件、註解與範例程式碼
- 可快速生成測試程式碼與 refactor 建議

## Slide 7：Copilot 示範情境
- 先在 `bitcoin2.py` 中輸入註解：
  ```python
  # 計算均線交叉買賣訊號
  def generate_signals(df):
      ...
  ```
- Copilot 會提示實作內容
- 接受建議後，再手動檢查邏輯是否正確

## Slide 8：GitHub + Copilot 最佳實務
- 使用 Copilot 產生初版程式碼
- 但重要邏輯依然由人 review
- 每次修改都要 commit 清楚
- 分支管理讓實驗與正式版本分離

## Slide 9：專案示例檔案
- 主程式：`bitcoin2.py`
- 文件：`README.md`
- 協作指南：`GITHUB_COPILOT_WORKFLOW.md`
- 簡報內容：`GITHUB_COPILOT_PRESENTATION.md`

## Slide 10：實際演示建議
1. 在 VS Code 開啟 `bitcoin2.py`
2. 展示 Git Source Control 面板
3. 於 `bitcoin2.py` 中輸入註解，讓 Copilot 補全
4. 執行 `git status` / `git add` / `git commit` / `git push`
5. 展示 GitHub 上的 PR 或 commit 歷史

## Slide 11：總結
- GitHub 讓專案更可追蹤、協調更容易
- Copilot 能加速開發，但需要人工審查
- 兩者合用，適合快速開發與版本控制的協作流程

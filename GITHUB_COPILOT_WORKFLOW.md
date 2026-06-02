# GitHub 版控與 Copilot 協作使用指南

## 1. 目的
這份文件說明如何在本專案中使用 GitHub 進行版本控制，並搭配 GitHub Copilot 提升開發效率與協作品質。

## 2. 前置條件
- 已安裝 Git
- 已註冊 GitHub 帳號
- 已在 VS Code 安裝 `GitHub` 與 `GitHub Copilot` 擴充功能
- 專案已 clone 至本機（或準備新增至 GitHub）

## 3. GitHub 版控基本流程

### 3.1 初始化版本庫
如果你還沒有 `.git`，可在專案資料夾執行：
```bash
cd "c:\Users\Liyuankai\Desktop\程式專題2"
git init
```

### 3.2 連接遠端儲存庫
```bash
git remote add origin https://github.com/<你的帳號>/<專案名稱>.git
```

### 3.3 常用 Git 指令
- 檢查檔案狀態：`git status`
- 新增變更：`git add .`
- 提交變更：`git commit -m "說明文字"`
- 拉取最新：`git pull origin main`
- 推送變更：`git push origin main`

### 3.4 建議分支作業
1. `git checkout -b feature/xxx`  
2. 開發完成後 `git add` + `git commit`  
3. 推送分支：`git push origin feature/xxx`  
4. 在 GitHub 建 PR 進行程式碼審查

> 建議每次修改一個小功能或一個 bug，並用有意義的 commit message。

## 4. VS Code + GitHub 版本控制

### 4.1 使用 VS Code Source Control 面板
- 開啟 `Source Control`（Ctrl+Shift+G）
- 查看變更、暫存、提交
- 直接執行 `Pull` / `Push`

### 4.2 使用 GitHub Pull Requests
如果安裝 GitHub 擴充功能，可在 VS Code 中直接檢視 PR、新增評論與合併。

## 5. Copilot 協作建議

### 5.1 使用 Copilot 進行程式碼補全
- 在編輯器中輸入註解或函式名稱
- Copilot 會提供建議
- 按 `Tab` 接受或 `Ctrl+[` / `Ctrl+]` 切換建議

### 5.2 讓 Copilot 幫你撰寫註解或文件
例如：
```python
# 計算回測報酬率
def calculate_return(prices):
    ...
```
Copilot 會自動補全函式實作。

### 5.3 與團隊協作時的 Copilot 角色
- 用 Copilot 快速生成樣板程式碼
- 用 GitHub PR 讓人類審查 Copilot 生成的程式碼
- 對於重要邏輯手動檢查，避免直接採用所有自動建議

## 6. 專案協作實務建議

### 6.1 保持 commit 清晰
- `feat:` 新增功能
- `fix:` 修正錯誤
- `docs:` 文件更新
- `refactor:` 重構程式碼

### 6.2 撰寫有用的 PR 說明
PR 內容建議包含：
- 修改目的
- 主要變更
- 測試方式

### 6.3 定期同步上游
若多人協作，務必常拉取遠端更新，避免衝突擴大：
```bash
git pull origin main
```

## 7. 專案範例工作流程

1. 建立分支：`git checkout -b feature/add-new-coin`
2. 修改 `bitcoin.py` 或新增功能
3. 執行測試與確認無語法錯誤
4. 暫存並 commit：`git add .` / `git commit -m "feat: add new coin support"`
5. 推送分支：`git push origin feature/add-new-coin`
6. 在 GitHub 建 PR，並請團隊 review
7. 合併後刪除分支

## 8. 常見問題
- `git pull` 失敗：先 `git stash` 暫存本地變更，再拉取
- `Copilot` 無回應：確認擴充功能已登入 GitHub 並已啟用
- `merge conflict`：手動解決衝突後再 commit

## 9. 結語
透過 GitHub 版控與 Copilot 協作，能讓本專案更有條理、程式碼更易溝通，也能同時享受自動補全與人工審查的最佳組合。

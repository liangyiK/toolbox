# 接手筆記

給之後要改這個工具箱的人，或在新電腦上接手的 AI 助理。先讀這一份，就不用重新摸索。

更新：2026-12-26

## 現況

- 網站：https://liangyik.github.io/toolbox/ ，28 個工具，全部在瀏覽器裡執行，檔案不會上傳
- 推送到 `main` 會自動重建、測試，全部通過才上線，約 4～6 分鐘。測試沒過時，網站維持原本的版本
- 目前沒有未完成的工作

## 檔案在哪裡

| 位置 | 用途 |
|---|---|
| `home/` | 首頁。工具清單在 `app.js` 最前面的 `GROUPS`；`mini.html` 是自己寫的小工具 |
| `packs/` | 九套開源工具，一套一個壓縮檔 |
| `sources/` | PDF 工具和萬用轉檔的原始碼版本與修改內容 |
| `web/build_apps.sh` | 從官方原始碼重建 PDF 工具和萬用轉檔 |
| `web/build_site.py` | 組成網站 |
| `web/test_site.py` | 用真實檔案操作每一套工具 |
| `.github/workflows/site.yml` | 雲端流程：重建 → 測試 → 上線 |
| `server.py`、`開啟工具箱.bat` | 電腦版，需要 Python |
| `build_packs.py` | 把解開的工具資料夾重新打包成 `packs/` |

## 常見的修改

- **改首頁文字或小工具：** 改 `home/`，推送即可
- **加一個工具到首頁：** 在 `home/app.js` 的 `GROUPS` 加一行，並把 `web/test_site.py` 裡首頁的工具數量（28）一起改
- **升級 PDF 工具或萬用轉檔：** 改 `web/build_apps.sh` 裡的提交編號。元件換版本時要更新 `sources/bentopdf/SHA256SUMS`；`sources/vert/toolbox.patch` 套不上時要重做
- **升級其他工具：** 換掉 `packs/` 裡對應的壓縮檔，並更新 `home/VERSIONS.md`

## 已知限制

- 網站約 747 MB，GitHub Pages 上限是 1 GB；超過 950 MB 時建置會停下來
- GitHub Pages 不能自訂網頁標頭，所以萬用轉檔在分頁裡用比較慢的引擎，點陣圖轉向量圖應該不能用（沒有實測）
- 沒有開放：影片轉檔、Office 檔轉 PDF、數位簽章、時間戳記
- 圖片編輯器是英文介面；中文 OCR 偶爾會認錯字
- 白板和記事只存在使用者自己的瀏覽器裡，不會跨裝置同步

## 容易踩到的坑

- PDF 工具和萬用轉檔是 AGPL 授權。公開的版本一定要能對應到 `sources/` 裡的原始碼，不要直接放來路不明的編譯檔；`packs/pdf.zip` 和 `packs/vert.zip` 已經排除在倉庫之外
- 在 Windows 的 Git Bash 執行 `build_site.py`，前面要加 `MSYS_NO_PATHCONV=1`，不然網址前綴會被改掉
- 手繪白板要先點過畫布，鍵盤快捷鍵才有反應；SVG 編輯第一次打開會先問要不要存在瀏覽器。寫測試時要照真人的方式操作
- 電腦版固定用 8790 這個連接埠，換掉的話，原本存在瀏覽器裡的白板和記事會看不到

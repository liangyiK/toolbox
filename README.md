# 我的工具箱

PDF、圖片、轉檔、流程圖、白板、QR Code 和日常小工具，全部在瀏覽器裡執行。你的檔案不會上傳。

- **線上使用：** https://liangyik.github.io/toolbox/
- **下載到電腦（Windows）：** 下載整個倉庫，點兩下 `開啟工具箱.bat`（需要 Python）。下載版不含 PDF 工具和萬用轉檔，這兩套請用線上版
- **只要小工具：** 下載 `toolbox.html`，45 KB，點兩下就能用

白板和記事只存在你自己的瀏覽器裡。清除瀏覽資料會一起刪掉，重要內容請另外存檔。

## 裡面用了哪些開源專案

這個工具箱是把下面這些專案放在一起，再加上自己寫的首頁和小工具。各專案的著作權屬於原作者。

| 工具 | 專案 | 授權 |
|---|---|---|
| PDF | [BentoPDF](https://github.com/alam00000/bentopdf) 2.8.12，內含 PyMuPDF、Ghostscript、CoherentPDF、Tesseract.js | AGPL-3.0（Tesseract.js 為 Apache-2.0） |
| 萬用轉檔 | [VERT](https://github.com/VERT-sh/VERT) | AGPL-3.0 |
| 圖片編輯器 | [miniPaint](https://github.com/viliusle/miniPaint) 5.0.0 | MIT |
| 壓縮、縮圖 | [Pic Smaller](https://github.com/joye61/pic-smaller) 1.1.0 | MIT |
| SVG 編輯 | [SVG-Edit](https://github.com/SVG-Edit/svgedit) | MIT |
| QR Code | [zxing-wasm](https://github.com/Sec-ant/zxing-wasm) 3.1.9 | MIT、Apache-2.0 |
| 資料轉換 | [CyberChef](https://github.com/gchq/CyberChef) 11.7.0 | Apache-2.0 |
| 手繪白板 | [Excalidraw](https://github.com/excalidraw/excalidraw) 0.18.1 | MIT |
| 流程圖 | [draw.io](https://github.com/jgraph/drawio) 33.0.8 | Apache-2.0 |
| 圖示庫 | [Tabler Icons](https://github.com/tabler/tabler-icons) 3.61.0、[Lucide](https://github.com/lucide-icons/lucide) 1.95.0 | MIT、ISC |
| 中文字型 | 霞鶩文楷 TC、芫荽、jf open 粉圓 2.1 | SIL OFL 1.1 |

授權全文在 [licenses](licenses) 資料夾，字型的在 `packs/fonts.zip` 裡。draw.io 的圖形庫另外規定不能用在 Atlassian 產品，範本採用 CC BY 4.0。

每一套的來源版本和改了什麼，記在 [home/VERSIONS.md](home/VERSIONS.md)；PDF 和萬用轉檔是 AGPL 授權，原始碼版本、修改內容和建置方式在 [sources](sources) 資料夾。

## 網站怎麼上線

推送到 `main` 之後，GitHub Actions 會從官方原始碼重建 PDF 工具和萬用轉檔，把 `packs` 解開組成網站，再用真實檔案操作每一套工具，全部通過才會上線。

要修改或接手這個專案，先讀 [HANDOVER.md](HANDOVER.md)。

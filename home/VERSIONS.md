# 版本與修改紀錄（第一版，2026-12-22 建置）

## PDF 工具：BentoPDF 2.8.12（AGPL-3.0）
- 來源：github.com/alam00000/bentopdf，原始碼 commit 2026-12-15
- 建置設定：BASE_URL=/pdf/、SIMPLE_MODE=true、介面預設繁體中文、關閉 GitHub 星數
- CoherentPDF 2.5.5、PyMuPDF wasm 0.11.16、Ghostscript wasm 0.1.1、tesseract.js 7.0.0 都改成放在 pdf/wasm/，不從 jsDelivr 下載（來源為 npm 官方套件）
- OCR 語言：英文、繁體中文（@tesseract.js-data，4.0.0_best_int）
- OCR 字型：Noto Sans、Noto Sans CJK TC（googlefonts 官方 GitHub，與 BentoPDF 設定的同一個 commit）
- 拿掉 libreoffice-wasm（兩個檔案超過 Cloudflare 25 MiB 上限），pdf/config.json 停用 Office 轉 PDF 類工具
- pdf/config.json 另外停用：數位簽章、時間戳記（要連外部伺服器）、PDF 轉 Excel 與 Excel 轉 PDF
- xlsx 套件：官方 CDN 在建置環境連不到，改用 npm 上的 0.18.5（有已知漏洞，只影響已停用的 Excel 工具）

## 圖片編輯器：miniPaint 5.0.0（MIT）
- 來源：github.com/viliusle/miniPaint，commit 2026-12-21
- 拿掉：AI 去背、AI 放大、選取主體、搜尋圖片（Pixabay）、線上字型搜尋（Google Fonts），並刪除兩組 API 金鑰
- 移除工具：Search Images；Remove Tool 只保留 Classic 模式
- 字型清單改為系統字型加 Noto Sans TC（放在 image/fonts/）
- 頁面加上 noindex

## 尚未處理
- PDF 文字編輯器遇到缺字時，預設從 jsDelivr 補字型，現在會被 CSP 擋下，中文可能顯示不完整
- miniPaint 介面是英文（官方只有簡體中文翻譯）

# 第二版新增（2026-12-23）

## Office 編輯器：ranuts/document（AGPL-3.0，ONLYOFFICE 衍生）
- 來源：github.com/ranuts/document，原始碼 2026-12-21；本機 pnpm build
- 拿掉：179 個頁面裡的 Google Analytics 程式；編輯頁 CSP 移除 Google 與 Cloudflare 統計網域，對外連線改成只限本站（AI 服務因此無法使用）
- 因為程式用網站根目錄路徑，本機版另開在主網站埠號 +1（預設 8081）
- ONLYOFFICE 內建的分析元件只在設定檔帶追蹤 ID 時啟用，這裡沒有設定，CSP 也會擋

## 流程圖：draw.io 33.0.8（Apache-2.0）
- 來源：github.com/jgraph/drawio 的 src/main/webapp，原始碼 2026-12-23
- 首頁以 offline=1、stealth=1、lang=zh-tw 開啟，不連雲端儲存

## 資料轉換：CyberChef 11.7.0（Apache-2.0）
- 來源：github.com/gchq/CyberChef，原始碼 2026-12-19；本機 grunt prod 建置（官方下載點在建置環境連不到）

## 縮小（2026-12-23）
- PDF 工具只留英文與繁體中文頁面，其他 22 種語言頁面與部落格頁移除
- draw.io 移除開發用原始碼（js/diagramly、js/grapheditor）、嵌入用檔案（integrate、viewer）與其他語言的介面文字，只留英文、繁中、簡中
- CyberChef 移除預先壓縮的 .gz、.br 副本
- 圖片編輯器的中文字型改用 PDF 工具裡同一份檔案
- Office 編輯器的字型沒有動，拿掉後缺字的情況無法在這裡驗證

## 移除 Office 編輯器（2026-12-23）
- Office 編輯器整個拿掉，首頁不再有文件區。上面關於 Office 編輯器的紀錄留作參考。

# 第二版增補（2026-12-23）

## 壓縮縮圖：Pic Smaller 1.1.0（MIT）
- 來源：github.com/joye61/pic-smaller，原始碼 2026-12-05；本機 next build 靜態輸出
- 修改：網址前綴改成 /compress；拿掉 Google Fonts 和搜尋引擎驗證檔；相依套件來源從 npmmirror 改回官方 npm（套件內容與雜湊相同）

## 手繪白板：Excalidraw 0.18.1（MIT）
- 來源：npm 官方套件 @excalidraw/excalidraw，外面包一個簡單頁面（whiteboard/）
- 沒有協作、AI、登入、分享連結；畫的內容存在瀏覽器 localStorage；字型從本站 fonts 資料夾載入

## 圖示庫：Tabler Icons 3.61.0（MIT）、Lucide 1.95.0（ISC）
- 來源：npm 官方套件 @tabler/icons、lucide-static，取出圖示資料，搭配自寫的瀏覽頁（icons/）

## 中文字型（SIL OFL 1.1）
- 霞鶩文楷 TC、芫荽、jf open 粉圓 2.1，取自各自的 GitHub 原始碼庫，授權檔放在 fonts/
- 圖片編輯器的文字工具加入這三款字型

# 2.2 版增補（2026-12-23）

## 萬用轉檔：VERT（AGPL-3.0）
- 來源：github.com/VERT-sh/VERT，原始碼 2026-11-26；本機 vite build（靜態輸出）
- 設定：關閉所有對外連線（伺服器影片轉檔、Plausible 統計、Stripe 捐款）；網址前綴 /vert
- 修改：導覽連結和頁面判斷改成配合 /vert 前綴；拿掉 manifest 連結；翻譯外掛改用 npm 官方套件（原本從 jsDelivr 下載）
- 三個超過 25 MB 的 WASM（pandoc、ffmpeg 兩份）先用 gzip 壓縮，靠 Content-Encoding 讓瀏覽器自動解壓；兩份重複的 WASM 改成共用
- 放到 Cloudflare 時，這三個檔案的 gzip 標頭是否被保留還沒實測

## SVG 編輯：SVG-Edit（MIT）
- 來源：github.com/SVG-Edit/svgedit，原始碼 2026-12-23；本機 vite build；自帶 659 項單元測試全過
- 修改：介面語言設為 zh-TW（部分字串仍是英文或簡體）；拿掉測試檔、sourcemap 和 helloworld 範例外掛

## QR Code：zxing-wasm 3.1.9（MIT，底層 ZXing C++ 為 Apache-2.0）
- 來源：npm 官方套件；頁面（qr/）自己寫，可產生 PNG、SVG，並從圖片、拖放、貼上讀取

# 輕量版（2026-12-25，以 2.2 版為基礎）
- 各工具改成壓縮檔直接開啟，內容與 2.2 版逐檔比對相同；只拿掉開發用的 .map 檔
- 首頁重做：搜尋、常用、分頁；加入文字、比對、記事、密碼、單位、日期、計時、JSON 與 CSV 小工具
- 萬用轉檔：修正記憶體吃緊時「超過 -0.00GB 上限」而不能轉檔的問題，介面預設繁體中文
- 啟動程式：修正同時載入很多檔案時偶爾漏接

# 公開網站版（2026-12-25）
- PDF 工具（BentoPDF v2.8.12）和萬用轉檔（VERT 5f014fb）改由 GitHub Actions 從官方原始碼重建，不用 2.2 版的檔案；版本、設定和修改內容見 https://github.com/liangyiK/toolbox/tree/main/sources
- 重建的 PDF 工具保留官方全部 24 種語言，試算表元件是官方建議的 0.20.3 版
- 原始碼、建置方式與授權全文：https://github.com/liangyiK/toolbox

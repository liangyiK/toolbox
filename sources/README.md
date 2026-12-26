# AGPL 專案的原始碼

PDF 工具（BentoPDF）和萬用轉檔（VERT）採用 AGPL-3.0。公開網站上的這兩套，都是 GitHub Actions 直接從官方原始碼建置的，用到的版本、設定和修改全部在這個倉庫裡。

| 工具 | 官方原始碼 | 修改 |
|---|---|---|
| PDF | [BentoPDF v2.8.12](https://github.com/alam00000/bentopdf/tree/f1d685bcf607c904f0c6fb385e8048974a2bc8b0) | 程式沒有修改，只用官方提供的建置設定 |
| 萬用轉檔 | [VERT 5f014fb](https://github.com/VERT-sh/VERT/tree/5f014fb6fc9fadf17ac226741dd25058a6092c96)（2026-11-26） | [vert/toolbox.patch](vert/toolbox.patch) |

## 建置方式

完整步驟在 [web/build_apps.sh](../web/build_apps.sh)，在 Linux 上執行：

```bash
bash web/build_apps.sh pdf /toolbox _apps
bash web/build_apps.sh vert /toolbox _apps
```

## BentoPDF

- PyMuPDF、Ghostscript、CoherentPDF、Tesseract.js 和 OCR 用的語言檔、字型，原本會在使用時從外部網站下載，這裡改成放在自己的網站。內容是官方套件原封不動，指紋記在 [bentopdf/SHA256SUMS](bentopdf/SHA256SUMS)
- 停用要連外部伺服器的工具（數位簽章、時間戳記），以及 Office 轉檔類工具；拿掉官方的部落格頁面

## VERT

- 可以放在網站的子資料夾，不一定要在最上層
- 修正記憶體不足時顯示「超過 -0.00GB 上限」，什麼檔案都不能轉的問題
- 開在別的網頁裡面時，不再反覆提示瀏覽器不支援較快的引擎
- 頁尾的原始碼連結改指向這裡
- 關閉所有對外連線（影片轉檔伺服器、流量統計、捐款）

## 網站上另外加的東西

組成網站時，每一頁會加上一行「只准連本站」的規則，程式在 [web/build_site.py](../web/build_site.py)。

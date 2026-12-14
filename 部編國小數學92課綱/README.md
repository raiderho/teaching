# 部編國小數學92課綱

課本詳解採用 GPT-6.2 Sol 編寫，推理強度設定為 xhigh。

依部編92課綱國小數學課本的原書單元、題號及印刷頁碼查找。每冊另編一份 PDF，編製範圍為課本。需要自行觀察或量測的題目附判讀方式或示例。

| 冊別 | 課本詳解 |
| --- | --- |
| 第 1 冊 | [國小數學課本1詳解.pdf](build/國小數學課本1詳解.pdf) |
| 第 2 冊 | [國小數學課本2詳解.pdf](build/國小數學課本2詳解.pdf) |

第 3 至第 12 冊編製中。

## 重新產生 PDF

原稿按冊存放於 [textbook_solutions](textbook_solutions/)。在本目錄使用已安裝 ReportLab 的 Python 執行 `python build_pdf.py 1 2`，PDF 會輸出到 `build/`。

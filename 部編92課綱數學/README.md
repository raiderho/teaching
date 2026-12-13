# 部編92課綱數學

國中數學第 1 至第 6 冊詳解，使用 GPT-6.2 Sol 編寫與排版。

| 冊別 | 原書掃描 | 詳解 | 題組 |
| --- | --- | --- | ---: |
| 第 1 冊 | [原書 PDF](部編國中數學1.pdf) | [詳解 PDF](build/第1冊・詳解.pdf) | 167 |
| 第 2 冊 | [原書 PDF](部編國中數學2.pdf) | [詳解 PDF](build/第2冊・詳解.pdf) | 157 |
| 第 3 冊 | [原書 PDF](部編國中數學3.pdf) | [詳解 PDF](build/第3冊・詳解.pdf) | 138 |
| 第 4 冊 | [原書 PDF](部編國中數學4.pdf) | [詳解 PDF](build/第4冊・詳解.pdf) | 169 |
| 第 5 冊 | [原書 PDF](部編國中數學5.pdf) | [詳解 PDF](build/第5冊・詳解.pdf) | 128 |
| 第 6 冊 | [原書 PDF](部編國中數學6.pdf) | [詳解 PDF](build/第6冊・詳解.pdf) | 135 |

詳解按原書章節排列，涵蓋可辨識的隨堂練習、動動腦、自我評量及附錄學習單等未解題組。「PDF 第 9 張右」指從原書 PDF 封面起算的第 9 張掃描影像右半面。同一面有多組同類題時，從上往下編號。小題沿用原書順序，作圖題附定位坐標或作圖步驟。

第 4 冊原書第 20、21 頁（原書 PDF 第 12 張）誤收第 6 冊的內容。第 4 冊 1-1 自我評量已在詳解標為缺頁。

## 重建詳解

在本目錄使用 Python 3 和 ReportLab 執行。程式在 Windows 預設使用微軟正黑體及 Cambria，並可透過 `--font`、`--font-bold`、`--font-math` 指定本機字型。

```powershell
python -m pip install reportlab
python build_pdf.py
```

可傳入冊別以單獨重建，例如 `python build_pdf.py 4`。可編輯稿位於 [solutions](solutions/)，輸出位於 [build](build/)。

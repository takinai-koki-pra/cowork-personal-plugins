# PPTX → スライド画像 変換リファレンス

Step 1 で生成する Python スクリプトのテンプレート。
パスは引数に合わせて書き換える。

## 完全なスクリプト

```python
#!/usr/bin/env python3
"""
PPTX → PDF → スライドPNG 変換スクリプト。
Usage: python convert.py <pptx_path> <output_dir>
"""

import sys, json, shutil
from pathlib import Path
from datetime import datetime


def convert_pptx_to_pdf(pptx_path: Path, output_dir: Path) -> Path:
    """PPT/PPTXをPDFに変換。PowerPoint COM自動化を使用。"""
    import comtypes.client

    pdf_path = output_dir / "converted.pdf"
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    # 日本語パス対策: /tmp 配下にコピーしてから変換
    work_pptx = pptx_path
    if not str(pptx_path).isascii():
        work_pptx = output_dir / ("input" + pptx_path.suffix)
        shutil.copy2(str(pptx_path), str(work_pptx))

    powerpoint = None
    try:
        comtypes.CoInitialize()
        powerpoint = comtypes.client.CreateObject("PowerPoint.Application")
        powerpoint.Visible = 1
        deck = powerpoint.Presentations.Open(
            str(work_pptx.resolve()), WithWindow=False
        )
        deck.SaveAs(str(pdf_path.resolve()), 32)  # 32 = ppSaveAsPDF
        deck.Close()
        return pdf_path
    finally:
        if powerpoint:
            try:
                powerpoint.Quit()
            except Exception:
                pass
        comtypes.CoUninitialize()


def render_pdf_to_pngs(pdf_path: Path, output_dir: Path) -> list:
    """PDFの各ページをPNGに変換。150 DPI。"""
    import pypdfium2 as pdfium

    slides_dir = output_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    doc = pdfium.PdfDocument(str(pdf_path))
    manifest = []
    scale = 150 / 72  # 150 DPI

    for i in range(len(doc)):
        page = doc[i]
        bitmap = page.render(scale=scale)
        img = bitmap.to_pil()
        img_path = slides_dir / f"slide_{i + 1:04d}.png"
        img.save(str(img_path), optimize=True)
        manifest.append({
            "slide_number": i + 1,
            "image_path": str(img_path.resolve()),
        })

    return manifest


def main():
    if len(sys.argv) < 3:
        print("Usage: python convert.py <pptx_path> <output_dir>")
        sys.exit(1)

    pptx_path = Path(sys.argv[1]).resolve()
    output_dir = Path(sys.argv[2]).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    if not pptx_path.exists():
        print(f"Error: File not found: {pptx_path}")
        sys.exit(1)

    print(f"Converting: {pptx_path}")
    pdf_path = convert_pptx_to_pdf(pptx_path, output_dir)
    print(f"PDF created: {pdf_path}")

    manifest = render_pdf_to_pngs(pdf_path, output_dir)
    print(f"Rendered {len(manifest)} slides")

    manifest_path = output_dir / "manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as f:
        json.dump({
            "source": str(pptx_path),
            "converted_at": datetime.now().isoformat(),
            "total_slides": len(manifest),
            "slides": manifest,
        }, f, ensure_ascii=False, indent=2)

    print(f"Manifest: {manifest_path}")


if __name__ == "__main__":
    main()
```

## 設計判断

### DPI設定
- **150 DPI** (scale=150/72): Vision分析に十分な品質でファイルサイズを抑える
- doc-to-knowledge と同じ設定で実績あり

### 日本語パス対策
- 元ファイルが日本語パスにある場合、`output_dir`（`/tmp` 配下、ASCII）にコピーしてからCOM変換
- COM の `Presentations.Open()` は非ASCII パスで失敗することがある

### COM自動化の注意点
- `CoInitialize()` / `CoUninitialize()` を必ずペアで呼ぶ
- `powerpoint.Quit()` は `finally` ブロック内で実行（プロセス残留防止）
- `WithWindow=False` でバックグラウンド変換
- `powerpoint.Visible = 1` は COM の初期化に必要（非表示でも設定する）

### マニフェスト構造
```json
{
  "source": "C:/path/to/presentation.pptx",
  "converted_at": "2026-03-04T15:30:00",
  "total_slides": 20,
  "slides": [
    {
      "slide_number": 1,
      "image_path": "C:/tmp/pptx-check-20260304-153000/slides/slide_0001.png"
    }
  ]
}
```

### エラーハンドリング
- ファイル未存在 → sys.exit(1) で即座に終了
- COM変換失敗 → 例外がそのまま伝播（Claude Code がエラーメッセージを確認して対処）
- パスワード保護PPTX → COM がエラーを返す（"パスワード保護されたファイルです" と報告）

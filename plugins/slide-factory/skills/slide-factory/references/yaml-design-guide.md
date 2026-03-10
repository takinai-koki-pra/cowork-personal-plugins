# YAML Schema Design Guide

`slide-{type}` スキルの YAML 設定フォーマット設計ガイドライン。

## 基本原則

### 1. キー名は英語 snake_case、値は日本語 OK

```yaml
# Good
title: プロジェクト体制図
key_message: "2026年4月体制"

# Bad
タイトル: プロジェクト体制図
keyMessage: "2026年4月体制"
```

### 2. センシブルなデフォルト値を設定

必須項目を最小限にし、YAML をコンパクトに保つ。

```yaml
# Minimal（必須のみ）
title: 体制図
members:
  - name: 山田太郎
    role: PM

# Full（全オプション指定）
title: 体制図
subtitle: "2026年4月～"
layout: vertical
show_department: true
members:
  - name: 山田太郎
    role: PM
    department: 技術部
    color: accent1
```

### 3. 階層構造はデータの自然な形に合わせる

```yaml
# ツリー型（組織図）
root:
  name: CEO
  children:
    - name: CTO
      children:
        - name: 開発リーダー

# リスト型（スケジュール、比較表）
sections:
  - name: フェーズ1
    activities:
      - name: 要件定義
        start: 2026-04-01
        end: 2026-04-15

# マトリクス型（2x2、比較表）
rows:
  - label: "品質"
    columns:
      - value: "高"
      - value: "中"
```

### 4. 日付は `YYYY-MM-DD` 文字列

```yaml
period:
  start: 2026-04-01
  end: 2026-06-30
```

Python 側で `datetime.strptime(str(d), "%Y-%m-%d").date()` で変換。
YAML の Date 型（`2026-04-01` をそのまま書く）も `datetime.date` として扱えるが、
文字列として明示する方が安全。

### 5. 色はテーマカラー名で指定

```yaml
# Good: テーマカラー名
color: accent1
highlight: accent2

# Avoid: RGB直指定（テンプレート変更時に追従しない）
color: "#AD0021"
```

ジェネレータ側で文字列→`MSO_THEME_COLOR` にマッピング:

```python
THEME_COLORS = {
    "accent1": MSO_THEME_COLOR.ACCENT_1,
    "accent2": MSO_THEME_COLOR.ACCENT_2,
    "accent3": MSO_THEME_COLOR.ACCENT_3,
    "dark1": MSO_THEME_COLOR.DARK_1,
    "dark2": MSO_THEME_COLOR.DARK_2,
    "light1": MSO_THEME_COLOR.LIGHT_1,
}
```

## Schema Documentation Template

`references/yaml-schema.md` に書く内容:

```markdown
# YAML Schema

## Required Fields

| Field | Type | Description |
|-------|------|-------------|
| `title` | string | スライドタイトル |
| `items` | list | データ項目のリスト |

## Optional Fields

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `subtitle` | string | (empty) | サブタイトル |
| `layout` | string | "auto" | レイアウト方式 |

## Item Structure

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | 項目名 |
| `value` | string/number | yes | 値 |

## Examples

### Minimal

\```yaml
title: ...
items:
  - name: ...
\```

### Full

\```yaml
title: ...
subtitle: ...
layout: ...
items:
  - name: ...
    value: ...
    color: accent1
\```
```

## よくあるパターン

### 複数バー（不連続な期間）

```yaml
# 単一期間
- name: タスクA
  start: 2026-04-01
  end: 2026-04-15

# 複数期間（bars 配列）
- name: タスクB
  bars:
    - start: 2026-04-01
      end: 2026-04-10
    - start: 2026-05-01
      end: 2026-05-15
```

ジェネレータ側で統一:
```python
if "bars" not in item:
    item["bars"] = [{"start": item["start"], "end": item["end"]}]
```

### 入れ子グループ

```yaml
sections:
  - name: グループA
    items:
      - name: 項目1
      - name: 項目2
  - name: グループB
    items:
      - name: 項目3
```

### キー・バリューペア

```yaml
metrics:
  - label: 売上
    value: "¥120M"
    trend: up
  - label: 利益率
    value: "15%"
    trend: flat
```

# Schedule YAML Schema

## Structure

```yaml
title: string          # Slide title (default: "スケジュール")
key_message: string    # Summary line below the title (18pt, wraps if needed)

period:
  start: YYYY-MM-DD    # First date of the schedule range
  end: YYYY-MM-DD      # Last date of the schedule range

holidays:              # Optional: visual markers for holiday periods
  - name: string       # Display name (e.g., "GW", "年末年始")
    start: YYYY-MM-DD
    end: YYYY-MM-DD

sections:              # 1+ sections, rendered as grouped rows
  - name: string       # Section header (bold, no bullet)
    activities:        # 1+ activities within the section
      - name: string   # Activity label (bullet point)
        start: YYYY-MM-DD   # Bar start date
        end: YYYY-MM-DD     # Bar end date
```

## Multiple Bars per Activity

For activities with discontinuous work periods:

```yaml
- name: 断続的な作業
  bars:
    - start: 2026-01-05
      end: 2026-01-16
    - start: 2026-02-02
      end: 2026-02-13
```

When using `bars`, omit the top-level `start`/`end`.

## Holidays

Holiday markers render as semi-transparent overlays with vertical text on the Gantt chart. They are purely visual — holiday dates are still counted as business days for column layout.

```yaml
holidays:
  - name: GW
    start: 2026-04-29
    end: 2026-05-06
  - name: 年末年始
    start: 2025-12-28
    end: 2026-01-05
```

## Date Handling

- Only **business days** (Mon–Fri) appear as columns. Weekend dates in bar ranges are automatically snapped to the nearest weekday.
- Bar start dates snap forward to the next Monday; bar end dates snap backward to the previous Friday.
- The period range determines the visible columns. Bars outside this range are clamped.

## Week Column Layout

The date area is divided into **equal-width week columns** labeled "1W", "2W", etc.

**Week assignment rules:**
- Weeks are month-scoped: each week belongs entirely to one month.
- A calendar week spanning months is split at the month boundary.
- Within a month, a new week starts every Monday.
- Partial weeks with ≤2 business days at month edges are merged into the adjacent week (first partial → next, last partial → prev).
- Bars are proportionally positioned within each week column.

Example for April–June 2026:
| Month | Weeks | Notes |
|-------|-------|-------|
| 4月 | 1W(3d), 2W(5d), 3W(5d), 4W(5d), 5W(4d) | Apr 1 is Wed → 1W has 3 days |
| 5月 | 1W(6d), 2W(5d), 3W(5d), 4W(5d) | May 1 (Fri, 1d) merged into 1W |
| 6月 | 1W(5d), 2W(5d), 3W(5d), 4W(7d) | Jun 29-30 (2d) merged into 4W |

## Full Example (3 months with holidays)

```yaml
title: スケジュール
key_message: "4月に要件整理・ナレッジ基盤構築を開始し、5月にチャットボット開発、6月にナレッジ磨き上げとロジックチューニングを並行で進める"

period:
  start: 2026-04-01
  end: 2026-06-30

holidays:
  - name: GW
    start: 2026-04-29
    end: 2026-05-06

sections:
  - name: ナレッジ基盤構築
    activities:
      - name: 元ドキュメント棚卸し・優先度選定
        start: 2026-04-01
        end: 2026-04-10
      - name: 構造化方針の策定（変換ルール・分類体系）
        start: 2026-04-06
        end: 2026-04-17
      - name: ドキュメントの構造化・ナレッジ投入
        start: 2026-04-13
        end: 2026-05-29
      - name: 品質レビュー・ナレッジ磨き上げ（ユーザーFB反映）
        start: 2026-06-01
        end: 2026-06-30

  - name: AIチャットボット開発
    activities:
      - name: ユースケース定義・現状把握・要件整理
        start: 2026-04-01
        end: 2026-04-10
      - name: アーキテクチャ設計（RAG・LLM選定）
        start: 2026-04-06
        end: 2026-04-17
      - name: 開発環境セットアップ
        start: 2026-04-06
        end: 2026-04-17
      - name: プロンプト設計・参照ナレッジ連携
        start: 2026-04-20
        end: 2026-05-15
      - name: Teams連携UI実装
        start: 2026-05-11
        end: 2026-05-29
      - name: ロジックチューニング・回答品質改善
        start: 2026-06-01
        end: 2026-06-30

  - name: 運用・フィードバック設計
    activities:
      - name: フィードバック収集機構の設計
        start: 2026-05-18
        end: 2026-05-29
      - name: ユーザーテスト・受入検証
        start: 2026-06-01
        end: 2026-06-19
      - name: ナレッジ更新ワークフロー整備
        start: 2026-06-08
        end: 2026-06-19
      - name: 運用引き渡し・ドキュメント整備
        start: 2026-06-15
        end: 2026-06-30
```

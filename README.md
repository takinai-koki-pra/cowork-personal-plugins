# cowork-personal-plugins

Personal Claude Code plugin marketplace for [Cowork](https://claude.com).

## Install

In Cowork, add this marketplace:

```
takinai-koki-pra/cowork-personal-plugins
```

## Plugins

### Productivity
| Plugin | Description |
|--------|-------------|
| outlook-calendar | Extract calendar data from Outlook via COM (Windows) |
| outlook-mail-manager | Inbox Zero workflow — draft replies, archive, classify |
| outlook-mail-setup | Initial setup — analyze history, generate classification rules |
| outlook-free-slot-finder | Find free slots across multiple calendars, create meeting drafts |
| slack-inbox-manager | Manage Slack mentions/DMs — analyze, draft, send with approval |

### Presentations & Documents
| Plugin | Description |
|--------|-------------|
| slide-refiner | Read slide images with Vision, propose context-aware text revisions |
| slide-factory | Create PPTX-generating skills from reference slides |
| slide-schedule | Generate Gantt chart slides from YAML config |
| pptx-confidential-checker | Scan slides for confidential info via Vision |

### BI & Dashboards
| Plugin | Description |
|--------|-------------|
| evidence-dashboard | Create Evidence.dev dashboards with Markdown + SQL |
| evidence-deployer | Deploy Evidence.dev to GCP Cloud Run or Cloudflare Pages |

### Development
| Plugin | Description |
|--------|-------------|
| review-pr | Code review on GitHub PRs |
| skill-creator-v3 | Create, modify, test, and benchmark Claude Code skills |
| skill-finder | Search for existing skills and MCP servers |

### Diagrams & Recording
| Plugin | Description |
|--------|-------------|
| drawio | Generate flow/swimlane/architecture diagrams via draw.io MCP |
| screen-recorder | Record desktop + auto-generate captions via Vision |
| record-demo | Auto-operate demo apps via Playwright while recording |

### Design & Web
| Plugin | Description |
|--------|-------------|
| dads-design-review | Review CSS/HTML against Japan Digital Agency Design System |
| defuddle | Extract clean markdown from web pages |

### Knowledge & Notes
| Plugin | Description |
|--------|-------------|
| obsidian-cli | Interact with Obsidian vaults via CLI |
| ai-news-report | Generate weekly AI news reports |

### Operations
| Plugin | Description |
|--------|-------------|
| subcontractor-onboarding | IT setup, billing guidance, onboarding checklists |
| list-skills | Display all available skills by category |

## Requirements

- **All plugins**: Claude Code / Cowork
- **Outlook plugins**: Windows + Microsoft Outlook (COM automation)
- **Recording plugins**: FFmpeg, Playwright
- **draw.io plugin**: draw.io MCP server

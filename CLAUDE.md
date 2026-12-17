# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

A Jekyll-based static blog site for 南山圣約归正教会 (Nanshan Covenant Reformed Church), hosted on GitHub Pages at `whcjb.github.io`. The site is a Reformed/Calvinist church website with posts in Chinese.

## Local Development

```bash
# Install Ruby dependencies
bundle install

# Serve locally with live reload
bundle exec jekyll serve

# Build static site（_config.yml 已开 incremental，只重建改动部分）
bundle exec jekyll build

# 改了 _config.yml / _data / 列表类页面后，增量可能漏更新，强制全量：
rm -f .jekyll-metadata && bundle exec jekyll build
```

For CSS/JS asset compilation (requires Node.js):
```bash
npm install
grunt          # compile LESS → CSS and minify JS
grunt watch    # watch for changes
```

## Adding Content

### New Blog Post

Create a file in `_posts/` named `YYYY-MM-DD-title.md` with front matter:

```yaml
---
layout:     post
title:      文章标题
subtitle:   副标题
date:       YYYY-MM-DD
header-img: img/post-bg-2015.jpg
catalog:    true        # show sidebar table of contents
tags:
    - 标签名
---
```

### Audio/Index Posts

Posts with `.index` extension (e.g. `_posts/2018-09-24-*.index`) appear to be sermon audio listings — check existing ones for the format.

## Architecture

- **`_config.yml`** — site-wide settings: title, Gitalk comments config, pagination, friends links
- **`_layouts/`** — page templates (`default`, `post`, `page`, `keynote`)
- **`_includes/`** — reusable partials (`head.html`, `nav.html`, `footer.html`)
- **`_posts/`** — blog content in Markdown
- **`less/`** — LESS source files compiled to `css/hux-blog.css` and `css/hux-blog.min.css`
- **`js/`** — JavaScript source; `Gruntfile.js` compiles and minifies

## Comments

Comments use **Gitalk** (GitHub Issues–backed). Config is in `_config.yml` under `gitalk:`. The `clientSecret` is committed in plain text — treat it as already public.

## Deployment

Push to `master` → `.github/workflows/pages.yml`（GitHub Actions）构建并发布；仓库 Pages 来源已设为「GitHub Actions」，不再走经典分支构建。

- 默认**增量**：缓存上次的 `_site` 与 `.jekyll-metadata`，只重建改过的页面（只改几章约 3 分钟上线，其中 Jekyll 本身几秒）。
- 自动**全量**（约 10 分钟）：改了 `_config.yml` / `_data` / `_plugins` / `_includes` / `_posts` / `Gemfile*`（`_includes` 多是全站共用，增量逐页追依赖反而比全量慢：实测改 head.html 增量 12 分钟、全量 7 分钟），有文件新增、删除、改名，或缓存失效（7 天没构建）。
- 改了模板但增量漏更新（列表页、书卷目录取 `site.pages` 的数据等）→ Actions 页面手动 Run workflow 勾「强制全量」，或 `gh workflow run pages.yml -f full=true`。
- `_config.yml` 的 `exclude` 必须保留 `vendor`：Actions 把 gem 装在 `vendor/bundle`，不排除会把 Jekyll 自带模板当页面读，构建直接失败。

## Content Conventions

- **date 字段必须精确到分钟**：所有 reading 章节（`reading/*/` 下的 `.md` 文件）和 calvin 章节的 front matter `date` 字段格式固定为 `YYYY-MM-DD HH:MM`，不得只写日期。生成或修改这类文件时无需用户提醒，直接写入分钟级别时间戳。
- **date 字段必须使用真实时间**：新建文件时，`date` 字段必须使用当前的真实时间（通过 `date '+%Y-%m-%d %H:%M'` 获取），不得使用虚假或固定的时间戳。已有文件的时间不要修改。
- **date 是「这一章译完/做完的时刻」，不是「发布脚本跑起来的时刻」**：批量发布脚本若直接用 `date` 取当前时间，一次发布 N 章会写出 N 个一模一样的时间戳，等于没有信息。发布脚本必须从翻译侧记录的时间取值——翻译脚本每译完一章就把时刻落进 `<book>_raw/<book>/zh_meta.json`（`{章名: "YYYY-MM-DD HH:MM"}`），发布时按章查表。不要依赖文件 mtime：重出产物、`sed -i` 批量替换都会把它抹平。
- **新书卷的 layout 必须接上经文引用弹层**：`{% include scripture-popup.html container_selector=".<书>-content" accent="#xxx" vnum="#xxx" slide="down" %}`，只给中文页（该模块认的是中文书卷名，英文页挂了也匹配不上）。calvin / mhenry / hodge / owen / manton / bridges 都已接，新开一本书时容易漏。

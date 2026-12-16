#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 _posts/*.md 生成到 blog/ 下的静态博客。

用法：
    python tools/build_blog.py

依赖：mistune、PyYAML
GitHub Actions 会在 push _posts/ 时自动执行本脚本。
"""
import os
import re
import html
import shutil
import datetime
import urllib.parse

import yaml
import mistune

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POSTS_DIR = os.path.join(ROOT, "_posts")
OUT_DIR = os.path.join(ROOT, "blog")
SITE = "https://www.mwwztech.com"
SITE_NAME = "MWWZTech"
TODAY = datetime.date.today().isoformat()

# Google AdSense：放在每个页面 <head> 中，配合关闭 Auto ads 使用
ADSENSE_SCRIPT = """<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-47858460484875616" crossorigin="anonymous"></script>"""

MD = mistune.create_markdown(
    escape=False,
    plugins=["strikethrough", "table", "url", "task_lists", "math"],
)


def esc(value):
    return html.escape(str(value or ""), quote=True)


def parse_front_matter(text):
    m = re.match(r"^\s*---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        return {}, text
    try:
        meta = yaml.safe_load(m.group(1)) or {}
    except Exception:
        meta = {}
    if not isinstance(meta, dict):
        meta = {}
    return meta, m.group(2)


def parse_date(value):
    if isinstance(value, datetime.datetime):
        return value.date()
    if isinstance(value, datetime.date):
        return value
    s = str(value or "").strip()
    m = re.match(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return datetime.date.today()


def make_slug(title):
    slug = str(title or "").strip().replace(" ", "-")
    # 去掉 Windows 文件名非法字符（保留中文、括号、全角标点）
    slug = re.sub(r'[\\/:*?"<>|\r\n\t]', "", slug)
    slug = slug.strip(".-")
    return slug or "post"


def md_to_html(text):
    text = text.replace("https://www.mwwztech.xyz", "/blog").replace("http://www.mwwztech.xyz", "/blog").replace("/blog/download/", "/download/")
    return MD(text)


def make_excerpt(body, limit=120):
    t = re.sub(r"```.*?```", " ", body, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"[#>*_`~]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit] + ("…" if len(t) > limit else "")


def tags_of(meta):
    tags = meta.get("tags") or []
    if isinstance(tags, str):
        tags = [tags]
    return [str(t).strip() for t in tags if str(t).strip()]


def url_path(date, slug):
    return f"/blog/{date:%Y/%m/%d}/{slug}.html"


def encoded(path):
    return urllib.parse.quote(path, safe="/")


def page_shell(title, description, canonical, body, extra_head="", body_class=""):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="alternate" type="application/rss+xml" title="MWWZTech 开发笔记" href="/blog/feed.xml">
<meta property="og:type" content="article">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta name="twitter:card" content="summary">
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/blog/blog.css">
{extra_head}
{ADSENSE_SCRIPT}
</head>
<body class="{body_class}">
<a class="skip" href="#main">跳到主要内容</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="/" aria-label="MWWZTech 首页">MWWZ<span>TECH</span></a>
    <nav class="nav" aria-label="主导航">
      <a href="/#products">产品</a>
      <a href="/#platforms">平台</a>
      <a href="/#compare">对比</a>
      <a href="/blog/">开发笔记</a>
      <a href="/about.html">关于</a>
      <a href="/contact.html">联系</a>
    </nav>
    <a class="lang-switch" href="/en.html" hreflang="en" lang="en">EN</a>
    <a class="btn btn-sm" href="/#contact">获取试用</a>
  </div>
</header>
<main id="main" class="wrap blog-main">
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-grid">
    <div>
      <a class="brand brand-light" href="/">MWWZ<span>TECH</span></a>
      <p>工业视觉算法方案，HALCON 轻量替代。</p>
    </div>
    <div>
      <h4>产品</h4>
      <a href="/#products">模板匹配</a>
      <a href="/#products">2D 测量</a>
      <a href="/#products">工具与应用</a>
    </div>
    <div>
      <h4>资源</h4>
      <a href="/blog/">开发笔记</a>
      <a href="https://auth.mwwztech.com/feedback">反馈支持</a>
      <a href="/register.html">注册账号</a>
    </div>
    <div>
      <h4>联系</h4>
      <a href="mailto:mwwz@qq.com">mwwz@qq.com</a>
      <a href="/contact.html">联系方式</a>
    </div>
  </div>
  <div class="wrap footer-bottom">
    <p>© 2026 MWWZTech. 保留所有权利。</p>
    <p><a href="/privacy.html">隐私政策</a> · <a href="/terms.html">服务条款</a> · <a href="/about.html">关于</a> · <a href="/contact.html">联系</a></p>
    <p class="trademark">HALCON 是 MVTec Software GmbH 的注册商标，本站与 MVTec 无关联。</p>
  </div>
</footer>
</body>
</html>
"""


BLOG_CSS = r"""/* /blog/blog.css —— 博客排版（配合 /assets/site.css） */
.blog-main{padding-top:40px;padding-bottom:72px;max-width:880px}
.blog-hero{padding:16px 0 28px;border-bottom:1px solid var(--border);margin-bottom:8px}
.blog-hero h1{font-size:clamp(1.6rem,3vw,2.2rem);margin:0 0 10px}
.blog-hero .lead{margin:0;color:var(--muted)}
.post-list{padding-top:8px}
.post-item{padding:26px 0;border-bottom:1px solid var(--border)}
.post-item:last-child{border-bottom:0}
.post-item h2{margin:6px 0 8px;font-size:1.3rem;line-height:1.4}
.post-item h2 a{color:var(--text)}
.post-item h2 a:hover{color:var(--brand);text-decoration:none}
.post-meta{margin:0;color:var(--muted);font-size:.85rem}
.post-meta a{color:var(--brand)}
.post-excerpt{margin:8px 0 10px;color:var(--muted)}
.read-more{font-size:.9rem;font-weight:600}
.post{padding-top:8px}
.post h1{font-size:clamp(1.6rem,3.4vw,2.3rem);margin:8px 0 14px}
.post-content{margin-top:26px;font-size:1.02rem;line-height:1.85;color:#1e293b}
.post-content h2{margin:36px 0 12px;font-size:1.45rem;padding-bottom:6px;border-bottom:1px solid var(--border)}
.post-content h3{margin:28px 0 10px;font-size:1.2rem}
.post-content h4{margin:22px 0 8px;font-size:1.05rem}
.post-content p{margin:0 0 1.05em}
.post-content ul,.post-content ol{margin:0 0 1.05em;padding-left:1.5em}
.post-content li{margin:.3em 0}
.post-content img{border:1px solid var(--border);border-radius:10px;margin:18px auto;background:#fff}
.post-content blockquote{margin:18px 0;padding:12px 18px;border-left:4px solid var(--brand);background:var(--brand-soft);color:#1e3a5f;border-radius:0 8px 8px 0}
.post-content code{background:#eef2f7;border:1px solid #e2e8f0;border-radius:5px;padding:.1em .35em;font-size:.92em;font-family:Consolas,"Courier New",monospace}
.post-content pre{background:#0f172a;color:#e2e8f0;padding:16px 18px;border-radius:10px;overflow:auto;line-height:1.55;margin:18px 0}
.post-content pre code{background:transparent;border:0;color:inherit;padding:0;font-size:.9rem}
.post-content table{width:100%;border-collapse:collapse;margin:18px 0;font-size:.95rem}
.post-content th,.post-content td{border:1px solid var(--border);padding:8px 10px;text-align:left}
.post-content th{background:var(--brand-soft)}
.post-content hr{border:0;border-top:1px solid var(--border);margin:28px 0}
.post-nav{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:40px;padding-top:20px;border-top:1px solid var(--border);font-size:.92rem}
.post-nav a{max-width:48%}
.post-back{margin-top:24px}
.post-back a{font-size:.9rem}
@media (max-width:640px){
  .post-nav a{max-width:100%}
  .post-content{font-size:1rem}
}
"""


def load_posts():
    posts = []
    for name in os.listdir(POSTS_DIR):
        if not name.lower().endswith(".md"):
            continue
        path = os.path.join(POSTS_DIR, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        meta, body = parse_front_matter(text)
        date = parse_date(meta.get("date"))
        title = str(meta.get("title") or os.path.splitext(name)[0]).strip()
        slug = make_slug(title)
        posts.append({
            "file": name,
            "meta": meta,
            "body": body,
            "date": date,
            "title": title,
            "slug": slug,
            "tags": tags_of(meta),
            "author": str(meta.get("author") or "mwwz"),
            "math": bool(meta.get("math")),
        })
    posts.sort(key=lambda p: (p["date"], p["title"]), reverse=True)
    # 去重 URL
    seen = {}
    for p in posts:
        key = (p["date"], p["slug"])
        n = seen.get(key, 0)
        seen[key] = n + 1
        if n:
            p["slug"] = f"{p['slug']}-{n + 1}"
    return posts


def build():
    posts = load_posts()
    if os.path.isdir(OUT_DIR):
        shutil.rmtree(OUT_DIR)
    os.makedirs(OUT_DIR, exist_ok=True)

    with open(os.path.join(OUT_DIR, "blog.css"), "w", encoding="utf-8") as f:
        f.write(BLOG_CSS)

    # 文章页
    for i, p in enumerate(posts):
        p["url"] = url_path(p["date"], p["slug"])
        p["abs_url"] = SITE + encoded(p["url"])
        p["excerpt"] = make_excerpt(p["body"])
        p["html"] = md_to_html(p["body"])
        p["out_file"] = os.path.join(
            OUT_DIR, f"{p['date']:%Y}", f"{p['date']:%m}", f"{p['date']:%d}",
            f"{p['slug']}.html",
        )

    for i, p in enumerate(posts):
        prev_post = posts[i + 1] if i + 1 < len(posts) else None  # 更早
        next_post = posts[i - 1] if i - 1 >= 0 else None        # 更新
        nav = []
        if prev_post:
            nav.append(f'<a href="{esc(prev_post["url"])}">← {esc(prev_post["title"])}</a>')
        else:
            nav.append("<span></span>")
        if next_post:
            nav.append(f'<a href="{esc(next_post["url"])}">{esc(next_post["title"])} →</a>')
        nav_html = "\n".join(nav)

        tags_html = " · ".join(esc(t) for t in p["tags"])
        meta_line = f'{p["date"]:%Y-%m-%d}' + (f" · {tags_html}" if tags_html else "") + f' · {esc(p["author"])}'

        extra_head = ""
        if p["math"]:
            extra_head = r"""<script>
window.MathJax = {tex: {inlineMath: [['$','$'], ['\\(','\\)']], displayMath: [['$$','$$'], ['\\[','\\]']]}};
</script>
<script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-mml-chtml.js"></script>"""

        body = f"""
<article class="post">
  <p class="post-meta"><a href="/blog/">开发笔记</a> · {meta_line}</p>
  <h1>{esc(p["title"])}</h1>
  <div class="post-content">{p["html"]}</div>
  <nav class="post-nav">{nav_html}</nav>
  <p class="post-back"><a href="/blog/">← 返回全部文章</a></p>
</article>
"""
        html_doc = page_shell(
            f'{p["title"]} - {SITE_NAME} 开发笔记',
            p["excerpt"],
            p["abs_url"],
            body,
            extra_head=extra_head,
            body_class="blog-post",
        )
        os.makedirs(os.path.dirname(p["out_file"]), exist_ok=True)
        with open(p["out_file"], "w", encoding="utf-8") as f:
            f.write(html_doc)

    # 博客首页
    items = []
    for p in posts:
        tags_html = " · ".join(esc(t) for t in p["tags"])
        meta_line = f'{p["date"]:%Y-%m-%d}' + (f" · {tags_html}" if tags_html else "")
        items.append(f"""
<article class="post-item">
  <p class="post-meta">{meta_line}</p>
  <h2><a href="{esc(p["url"])}">{esc(p["title"])}</a></h2>
  <p class="post-excerpt">{esc(p["excerpt"])}</p>
  <a class="read-more" href="{esc(p["url"])}">阅读全文 →</a>
</article>""")
    index_body = f"""
<section class="blog-hero">
  <p class="eyebrow">开发笔记</p>
  <h1>机器视觉与算法工程笔记</h1>
  <p class="lead">形状模板匹配、2D 测量、区域形态学，以及 C / C++ / C# / Python 的工程实践。共 {len(posts)} 篇。</p>
  <p class="lead">本博客由 MWWZTech 团队维护，记录真实的算法实现与工程问题；你可以通过 <a href="/about.html">关于我们</a> 了解团队，或 <a href="/contact.html">联系我们</a> 交流。也欢迎 <a href="/blog/feed.xml">订阅 RSS</a>。</p>
</section>
<div class="post-list">{''.join(items)}
</div>
"""
    index_doc = page_shell(
        f"开发笔记 - {SITE_NAME}",
        "MWWZTech 开发笔记：机器视觉、形状模板匹配、2D 测量、区域形态学与工程实践。",
        f"{SITE}/blog/",
        index_body,
        body_class="blog-index",
    )
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_doc)

    # RSS
    rss_items = []
    for p in posts[:20]:
        dt = datetime.datetime.combine(p["date"], datetime.time(8, 0))
        rss_items.append(f"""<item>
  <title>{esc(p["title"])}</title>
  <link>{esc(p["abs_url"])}</link>
  <guid>{esc(p["abs_url"])}</guid>
  <pubDate>{dt.strftime("%a, %d %b %Y %H:%M:%S +0800")}</pubDate>
  <description>{esc(p["excerpt"])}</description>
</item>""")
    rss = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
<channel>
  <title>{SITE_NAME} 开发笔记</title>
  <link>{SITE}/blog/</link>
  <description>机器视觉、形状模板匹配、2D 测量与工程实践。</description>
  <language>zh-cn</language>
{''.join(rss_items)}
</channel>
</rss>
"""
    with open(os.path.join(OUT_DIR, "feed.xml"), "w", encoding="utf-8") as f:
        f.write(rss)

    # sitemap（根目录，包含全站）
    static_pages = [
        ("/", "1.0", "weekly"),
        ("/en.html", "0.9", "weekly"),
        ("/about.html", "0.6", "monthly"),
        ("/contact.html", "0.6", "monthly"),
        ("/privacy.html", "0.4", "yearly"),
        ("/terms.html", "0.4", "yearly"),
        ("/blog/", "0.9", "weekly"),
    ]
    urls = []
    for path, prio, freq in static_pages:
        urls.append(f"""  <url>
    <loc>{SITE}{path}</loc>
    <lastmod>{TODAY}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>""")
    for p in posts:
        urls.append(f"""  <url>
    <loc>{esc(p["abs_url"])}</loc>
    <lastmod>{p["date"]:%Y-%m-%d}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.7</priority>
  </url>""")
    sitemap = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{chr(10).join(urls)}
</urlset>
"""
    with open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write(sitemap)

    print(f"built {len(posts)} posts -> {OUT_DIR}")
    print(f"sitemap -> {os.path.join(ROOT, 'sitemap.xml')}")


if __name__ == "__main__":
    build()



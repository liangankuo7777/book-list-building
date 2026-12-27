# -*- coding: utf-8 -*-
"""豆瓣 doulist 批量提取：解析豆列 → 逐本抓 subject 信息 + 官方简介 + 干净封面下载。

用法（在 execute_code / python 中）:
    from fetch_doulist import fetch_doulist
    books = fetch_doulist("https://www.douban.com/doulist/164769250/")
    # books: list of dict {sid,title,author,publisher,brand,year,intro,cover_file,cover_url,douban}

依赖: 仅标准库。输出目录由调用方指定（默认不落桌面，存 Obsidian 书单目录）。
"""
import urllib.request, urllib.parse, re, html as H, time, os

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "text/html", "Accept-Language": "zh-CN,zh;q=0.9"}

def _get(url, referer=None, timeout=15):
    h = dict(UA)
    if referer: h["Referer"] = referer
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout).read()

def parse_doulist(url):
    """doulist 页 → [(subject_id, title), ...]"""
    t = _get(url).decode('utf-8', 'ignore')
    pairs = re.findall(r'<a[^>]+href="https://book\.douban\.com/subject/(\d+)/"[^>]*>([^<]+)</a>', t)
    seen, out = set(), []
    for sid, title in pairs:
        if sid not in seen:
            seen.add(sid); out.append((sid, title.strip()))
    return out

def _clean(s):
    s = re.sub(r'<style[^>]*>.*?</style>', '', s, flags=re.S)
    s = re.sub(r'<[^>]+>', ' ', s)
    s = re.sub(r'\.intro\s*p\{[^}]*\}', '', s)
    s = re.sub(r'\.indent[^}]*\}', '', s)
    return H.unescape(re.sub(r'\s+', ' ', s)).strip()

def grab(label, info):
    """从 info 文本(标签被替换为|的分隔文本)取 label 后第一个非空字段值"""
    m = re.search(label + r'\s*[:|]*\s*(.*)', info)
    if not m: return ""
    skip = ("出品方","出版年","ISBN","页数","装帧","定价","丛书","原作名","副标题","译者")
    for p in [x.strip() for x in m.group(1).split("|")]:
        if not p or p == ":" or p.startswith(":"): continue  # 跳过纯冒号分段
        if not p.startswith(skip): return p
    return ""

def trim_intro(intro, minlen=150, maxlen=300):
    """删营销前缀/名人推荐/按钮词/符号, 截到 ≤maxlen 字。若结果 <minlen 返回 None(需换源补)。"""
    s = intro
    s = re.sub(r'^(编辑推荐[:：]?|【编辑推荐】[：:]?|连修\d+版[的的]?|欧美畅销\d+年[的的]?)\s*', '', s)
    cut = re.search(r'(★|✍|展开|更多|【编辑|收起|——媒体|——名人|——获奖|【作者简介】|作者简介)', s)
    if cut: s = s[:cut.start()]
    s = re.sub(r'[◆★✍┃▶▌\u3000]', '', s)
    s = re.sub(r'\s+', ' ', s).strip()
    if len(s) > maxlen:
        i = max(s[:maxlen].rfind('。'), s[:maxlen].rfind('！'), s[:maxlen].rfind('？'))
        s = s[:i+1] if i > maxlen*0.6 else s[:maxlen] + '…'
    return s if len(s) >= minlen else None

def _intro_candidates(t):
    """返回 (书介候选列表)。div.intro 优先, span.all.hidden 兜底; 再试'内容简介'锚点段。"""
    cands = []
    m = re.search(r'<div class="intro">(.*?)</div>', t, re.S)
    if m: cands.append(_clean(m.group(1)))
    m = re.search(r'<span class="all hidden">(.*?)</span>', t, re.S)
    if m: cands.append(_clean(m.group(1)))
    return cands

AUTHOR_INTRO_PAT = re.compile(r'^([\u4e00-\u9fa5]{2,4}[,，]? ?(日本)?著名)|^(拉马钱德兰博士|上野正彦 |[\u4e00-\u9fa5]{2,4}（[^）]*）生于)')

def fetch_book(sid):
    t = _get(f"https://book.douban.com/subject/{sid}/").decode('utf-8', 'ignore')
    title = re.search(r'<meta property="og:title" content="([^"]+)"', t).group(1)
    cover_url = re.search(r'<meta property="og:image" content="([^"]+)"', t).group(1)
    info = re.search(r'<div id="info"[^>]*>(.*?)</div>', t, re.S)
    info_txt = H.unescape(re.sub(r'\s+',' ', re.sub('<[^>]+>','|', info.group(1)))) if info else ""
    info_txt = re.sub(r'\|+',' | ', info_txt).strip(" |")

    intro = None
    for cand in _intro_candidates(t):
        intro = trim_intro(cand)
        if intro and not AUTHOR_INTRO_PAT.match(intro): break
        intro = None
    # 简介 status: ok / short(需人工或微信读书补) 
    status = "ok" if intro else "short"

    return {"sid": sid, "title": title, "cover_url": cover_url,
            "author": grab("作者", info_txt), "publisher": grab("出版社", info_txt),
            "brand": grab("出品方", info_txt), "year": (grab("出版年", info_txt) or grab("出版时间", info_txt)),
            "intro_raw_all": [c for c in _intro_candidates(t)],
            "intro": intro or "", "intro_status": status,
            "douban": f"https://book.douban.com/subject/{sid}/"}

def download_cover(sid, cover_url, out_dir):
    """带 Referer 下载豆瓣官方封面(白底干净图)。返回本地文件名。"""
    os.makedirs(out_dir, exist_ok=True)
    fn = f"{sid}.jpg"
    try:
        data = _get(cover_url, referer=f"https://book.douban.com/subject/{sid}/", timeout=10)
        if len(data) > 1000:
            open(os.path.join(out_dir, fn), "wb").write(data)
            return fn
    except Exception:
        pass
    return None

def fetch_doulist(doulist_url, cover_dir=None, sleep=0.6):
    """主入口。cover_dir=None 则不下封面只取元数据。"""
    items = parse_doulist(doulist_url)
    books = []
    for sid, _t in items:
        b = fetch_book(sid)
        if cover_dir:
            b["cover_file"] = download_cover(sid, b["cover_url"], cover_dir) or ""
        else:
            b["cover_file"] = ""
        books.append(b)
        time.sleep(sleep)
    return books

#!/usr/bin/env python3
"""抓中文图书豆瓣完整官方简介(span.all.hidden 折叠段)+出版社+封面+subject链接.
用法: python fetch_book_full_intro.py "海错图笔记" ["潮汐国度" ...]
对每本书: ① 豆瓣 subject_suggest 拿候选 id; ② 取第一个候选的 subject 页;
         ③ 解析 完整简介 / 出版社 / 封面 s 图 / subject 链接.
stdlib only. 每次请求 sleep(~0.8s) 防限流.
注意: 部分较新/冷门书豆瓣无条目(suggest 返回空), 会打印提示, 需改从当当/微信读书补简介.
"""
import sys, time, json, re, urllib.request, urllib.parse, html as H

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "text/html", "Accept-Language": "zh-CN,zh;q=0.9"}

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=15).read().decode("utf-8", "ignore")

def douban_suggest(kw):
    url = "https://book.douban.com/j/subject_suggest?q=" + urllib.parse.quote(kw)
    try:
        return [(x.get("id"), x.get("title", "")) for x in json.loads(get(url))][:4]
    except Exception:
        return []

def subject_full(sid):
    t = get(f"https://book.douban.com/subject/{sid}/")
    title = re.search(r'<meta property="og:title" content="([^"]+)"', t)
    cover = re.search(r'<meta property="og:image" content="([^"]+)"', t)
    info = re.search(r'<div id="info"[^>]*>(.*?)</div>', t, re.S)
    info_txt = ""
    if info:
        info_txt = H.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', '|', info.group(1))))
        info_txt = re.sub(r'\|+', ' | ', info_txt).strip(" |")
    intro = re.search(r'<span class="all hidden">(.*?)</span>', t, re.S) or re.search(r'<div class="intro">(.*?)</div>', t, re.S)
    intro_txt = H.unescape(re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', intro.group(1)))).strip() if intro else ""
    return {"title": title.group(1) if title else "", "cover": cover.group(1) if cover else "",
            "info": info_txt, "intro": intro_txt,
            "url": f"https://book.douban.com/subject/{sid}/"}

def main():
    for kw in (sys.argv[1:] or ["海错图笔记"]):
        print("=" * 64)
        print("Q:", kw)
        ids = douban_suggest(kw)
        if not ids:
            print("  豆瓣无候选(可能较新/冷门), 改查当当/微信读书")
            time.sleep(0.8)
            continue
        sid = ids[0][0]
        r = subject_full(sid)
        print("  标题:", r["title"])
        print("  出版社:", r["info"][:120])
        print("  封面:", r["cover"])
        print("  简介长:", len(r["intro"]))
        print("  简介:", r["intro"][:400])
        time.sleep(0.8)

if __name__ == "__main__":
    main()

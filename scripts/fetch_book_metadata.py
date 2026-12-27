#!/usr/bin/env python3
"""查中文图书元数据: 微信读书(官方简介/封面) + 豆瓣ID, 一次输出.
用法: python fetch_book_metadata.py "星空的琴弦" ["望向星空深处" ...]
输出每本书: 微信读书 top2 (title/author/publisher/intro/cover) + 豆瓣 suggest IDs.
stdlib only, 无需安装. 建议每次请求后 sleep(~0.8s).
"""
import sys, time, json, re, urllib.request, urllib.parse, html as H

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "application/json, text/html", "Accept-Language": "zh-CN,zh;q=0.9"}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    return urllib.request.urlopen(req, timeout=15).read().decode("utf-8", "ignore")


def weread(kw, n=2):
    url = ("https://weread.qq.com/web/search/global?keyword="
           + urllib.parse.quote(kw) + "&scope=1&maxIdx=0&count=6")
    try:
        books = json.loads(get(url)).get("books", [])[:n]
    except Exception as e:
        return [("ERR", str(e)[:60])]
    out = []
    for b in books:
        bi = b.get("bookInfo", {})
        out.append({"title": bi.get("title", ""), "author": bi.get("author", ""),
                    "publisher": bi.get("publisher", ""),
                    "intro": (bi.get("intro", "") or "")[:150],
                    "cover": bi.get("cover", ""), "bookId": bi.get("bookId", "")})
    return out


def douban_suggest(kw):
    url = ("https://book.douban.com/j/subject_suggest?q="
           + urllib.parse.quote(kw))
    try:
        j = json.loads(get(url))
    except Exception as e:
        return [("ERR", str(e)[:60])]
    return [{"id": x.get("id"), "title": x.get("title")} for x in j][:3]


def main():
    titles = sys.argv[1:] or ["星空的琴弦"]
    for kw in titles:
        print("=" * 64)
        print("Q:", kw)
        print("-- 微信读书:")
        for r in weread(kw):
            print("  ", json.dumps(r, ensure_ascii=False)[:240])
        time.sleep(0.8)
        print("-- 豆瓣 suggest (id → subject页取完整简介/出版社):")
        for r in douban_suggest(kw):
            print("   id=%s %s" % (r.get("id"), r.get("title")))
        time.sleep(0.8)


if __name__ == "__main__":
    main()
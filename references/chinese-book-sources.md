# 中文图书数据源:精确端点与解析 (2026-08 实测)

All requests need browser-like UA: `Mozilla/5.0 (Windows NT 10.0; Win64; x64) ... Chrome/124.0`.

## 1. 微信读书搜索 (官方简介 + 小封面, 不反爬)
```
GET https://weread.qq.com/web/search/global?keyword={utf8-quote}&scope=1&maxIdx=0&count=6
```
返回 JSON: `books[].bookInfo`:
- `bookId` (数字), `title`, `author`, `publisher`, `intro` (出版方官方简介全文), `cover` (70×101 小图, 永远糊)
- 注意: 多词查询可能被拆词, 要带书名+作者 (如"星空帝国 中国古代星宿揭秘"); 书名不一致时 top 结果会跑偏 (如"星星离我们多远"命中"星星离我们有多远").

## 2. 豆瓣 subject_suggest (拿豆瓣 ID, 反爬弱)
```
GET https://book.douban.com/j/subject_suggest?q={utf8-quote}
```
返回 JSON 数组, 每项有 `id` (subject id) + `title`. 用 id 拼 subject 页.
**该接口可能返空数组 (`[]`) 或 403**, `m.douban.com/rexxar/api/v2/search?q=...&type=book` 同样可能 403. 失效时的兜底: web_search `site:book.douban.com <书名> <作者>`, 结果 URL 里的 `/subject/(\d+)/` 就是 ID (标签页/丛书页/作者作品页/比价页都会带), 比反复重试接口快.

## 3. 豆瓣 subject 页 (完整官方简介 / 出版社 / ISBN / 评分 / 封面 s 图)
```
GET https://book.douban.com/subject/{id}/
```
- 完整简介: `<span class="all hidden">(.*?)</span>` (优先) 或 `<div class="intro">(.*?)</div>`
- 封面小图: `<meta property="og:image" content="...s{id}.jpg">`
- 出版社: 页面文本 "出版社: <a ...>人民邮电出版社</a>"; 出版年/ISBN/页数/定价/豆瓣评分都在页面上.
- urllib + 浏览器 UA 可抓; 偶发 403/状态不稳, 隔几秒重试一次.

## 4. 当当搜索 (在售版本封面 + 购买链接, 唯一稳定拿 200px 封面)
**关键词必须 GBK 编码**: `urllib.parse.quote(keyword, encoding="gbk")` (UTF-8 编码 → 页面无结果/乱码).
```
GET https://search.dangdang.com/?key={gbk-quote}
```
商品块正则: `<li[^>]*class="line1"[^>]*>(.*?)</li>` (re.S), 块内:
- 书名: `<a[^>]*title="([^"]*)"[^>]*class="pic"` (或 `<p class="name">`)
- 封面: `<img[^>]*src='([^']+)'` → 形如 `//img3m7.ddimg.cn/91/1/{pid}-1_b_{ts}.jpg` → 补 `https:`
- 商品页: `//product.dangdang.com/{pid}.html` → `https://product.dangdang.com/{pid}.html`
封面尺寸变体: `_b_`=200×200 (最大), `_l_`=150, `_m_`=120. 无更大图.
限流: 连续 6+ 次快速请求后返回空块 (块数 0 / "搜索无结果页"); 间隔 ≥1s, 限流后等 30–60s.
多关键词搜索易无结果 → 用单书名或 书名+出版社 短词.

## 5. 微信读书高清变体 (只有部分书有, 用前必须 probe)
```
GET https://cdn.weread.qq.com/outpic/{bookId末三位}/{bookId}.jpg
```
实测: 漫步中国星空 bookId=3000195603 → outpic/603/3000195603.jpg = 363×363. 其余书 404.
probe 方法: 下载前 ~20KB, 解析 JPEG SOF 段宽高 (stdlib 即可).

## 6. 豆瓣封面图 (官方封面, 排版可用 — 关键修正)
- **结论(2026-08 实测修正)**: 豆瓣 `og:image` (`https://img{N}.doubanio.com/view/subject/l/public/s{id}.jpg`) 是出版社上传的**官方干净封面**(白底/透明底, 非商品图), 可直接用于排版/抠图.
- **之前误判**: 本 skill 旧版称 doubanio.com "对无 cookie 脚本请求一律 418, 不能下载". 实测: **脚本请求必须带 `Referer: https://book.douban.com/subject/{id}/` 才能下载**, 否则返回 418. 加上 Referer 后 196KB 完整图秒下. 浏览器无 cookie 打开页面内图裂是另一回事(那是浏览器侧), 脚本侧加 Referer 即可.
- 下载方法(urllib):
  ```python
  req = urllib.request.Request(cover_url, headers={**UA, "Referer": f"https://book.douban.com/subject/{id}/"})
  data = urllib.request.urlopen(req, timeout=10).read()  # 成功, 得到干净封面 jpg
  ```
- 尺寸: s 图约 800×1135 / 650×902 等(书封正常比例), **不是** 1920×1080 带网页边框的截图. p 大图变体(`/p/public/p{id}.jpg`)实测多返回 1 字节, 用 s 图即可满足排版.
- **用途**: 作为 CSV 的 `cover_local` 列 + 文档内 `![]({filename})` 相对引用(把图复制到书单目录). 用户已确认"干净的封面"可直接排版 —— 这是比当当 200px 商品图更优的主封面源(当当图带背景/非纯色底, 难抠图).
- 当当封面仍作兜底(部分书豆瓣无图时).

## 7. 豆瓣豆列(doulist)批量提取 (2026-08 实测, 10/10 成功)
- 用户直接给 doulist 链接 → 自动提取全部书目, 省去逐本点名.
- 解析: `GET https://www.douban.com/doulist/{id}/` (浏览器 UA) → 正则 `/subject/(\d+)/` 抓全部 subject id (一页通常 ≤25 本, 超限需翻页 `?start=25`).
- 逐本抓 subject 页拿 书名/出版社/出版年/完整简介/封面(带 Referer 下载).
- **info 块解析坑**: 豆瓣 info 文本格式为 `作者 | :  |  张三 |   |  出版社: |   | 四川人民出版社 |   |  出品方:`. 朴素正则 `出版社:([^|]+)` 会吃到 `|  |` 间的空值 → 必须取 `label:` 之后所有 `|` 分隔字段里的**第一个非空且非字段名**的值. 参考 `scripts/fetch_doulist.py` 的 `grab()` 实现.
- **年份标签有两种**: 老书 `出版年:`, 部分新书 `出版时间:`. 只认前者会让整批 year 全空 → `year: grab("出版年", info) or grab("出版时间", info)`.
- 完整脚本见 `scripts/fetch_doulist.py` (输入 doulist URL, 输出 Obsidian md + 封面图 + CSV).

## 不可用渠道 (已验证, 别浪费时间)
- 京东搜索页: 反爬 "抱歉由于访问频繁导致无法搜索" → 不做脚本抓图; 京东搜索 URL 可作购买链接.
- 苏宁 searchV1Product.do: 已死 (返回 HTML 不是 JSONP).
- 必应网页/图片搜索: 中文书名被拆词, 结果彻底跑偏.
- 当当图片 CDN 直变大图: 无, b=200px 封顶.
- 搜索建议接口 (search.douban.com/j/search): 404.
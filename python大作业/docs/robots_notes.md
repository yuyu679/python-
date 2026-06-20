# Robots and Data Collection Notes

This project should not treat login cookies as permission to scrape a platform.
Cookies only identify a logged-in session; they do not override robots.txt,
platform terms, API terms, or personal information protection duties.

## Platform notes checked on 2026-06-03

### Weibo

`https://weibo.com/robots.txt` declares a broad `Disallow: /` for ordinary
crawlers. The project keeps the Weibo crawler code for extensibility, but the
default configuration disables it.

### Zhihu

`https://www.zhihu.com/robots.txt` did not return a normal robots document in
the current environment and triggered anti-bot/security handling. Treat this as
not suitable for unauthorised automated scraping. Use an authorised export,
manual CSV, or a data source with explicit permission.

### Reddit

`https://www.reddit.com/robots.txt` includes restrictions for search and JSON
paths, including patterns such as `/search` and `/*.json`. The previous public
JSON search crawler is therefore disabled by default. Prefer official API access
or a permitted public dataset.

### X / Twitter

`https://x.com/robots.txt` broadly disallows ordinary crawlers. The project does
not scrape X web pages. It only supports the official X API path when a valid
Bearer Token is configured.

### Tieba, NetEase, and Sina

The project includes best-effort collectors for Baidu Tieba, NetEase, and Sina
public pages because they are easier to test than Weibo/Zhihu. They still use
low-rate requests, normal browser headers, and failure limits. If a platform
refuses access, the crawler stops instead of trying to bypass restrictions.
Tieba is disabled by default because the current environment receives repeated
502/SSL failures.

### YouTube

The project only supports YouTube through the official YouTube Data API. It does
not scrape YouTube web pages.

### Bilibili

The project uses Bilibili public web API endpoints for video search and public
reply data. It uses normal browser headers, low request rates, and stops on API
or network failures.

## Recommended workflow

1. Use `--input-csv` with verified data collected through authorised means.
2. Keep raw personal data local and do not publish account identifiers.
3. In the report, describe data source limits and anonymisation.
4. Use official APIs when available and follow their rate limits and terms.

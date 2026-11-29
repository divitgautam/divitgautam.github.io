"""Point the site's "Latest Short" at the newest public YouTube Short (runs in the Pages deploy workflow).

Reads the channel's public RSS feed, keeps entries that are Shorts (youtube.com/shorts/<id> answers 200 instead of
redirecting to /watch), and rewrites index.html in the build only (nothing is committed). On any error it leaves the
committed Short in place, so the site always deploys. Standard library only.
"""
import html
import re
import sys
import urllib.error
import urllib.request

CHANNEL = "UCqcFIeTBSlMdASnhqRw1H0w"
PAGE = "index.html"
UA = {"User-Agent": "Mozilla/5.0 (site build; +https://divitgautam.github.io)"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def is_short(video_id):
    opener = urllib.request.build_opener(NoRedirect)
    try:
        r = opener.open(urllib.request.Request(f"https://www.youtube.com/shorts/{video_id}", headers=UA), timeout=20)
        return r.status == 200
    except urllib.error.HTTPError:
        return False                         # 3xx (not a Short) or 4xx


def main():
    feed = urllib.request.urlopen(urllib.request.Request(
        f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}", headers=UA), timeout=20).read().decode("utf-8")
    entries = re.findall(r"<entry>.*?<yt:videoId>(.*?)</yt:videoId>.*?<title>(.*?)</title>.*?<published>(.*?)</published>",
                         feed, re.S)
    entries.sort(key=lambda e: e[2], reverse=True)
    pick = next(((vid, title) for vid, title, _ in entries if is_short(vid)), None)
    if not pick:
        print("no Short found in the feed; keeping the committed one")
        return
    vid, raw_title = pick
    title = re.sub(r"\s*#\w+", "", html.unescape(raw_title)).strip()
    page = open(PAGE, encoding="utf-8").read()
    old_id = re.search(r'data-short-id="([^"]+)"', page).group(1)
    old_title = html.unescape(re.search(r'data-short-title="([^"]*)"', page).group(1))
    if vid == old_id:
        print(f"already the latest: {vid}")
        return
    page = page.replace(old_id, vid).replace(html.escape(old_title, quote=True), html.escape(title, quote=True))
    open(PAGE, "w", encoding="utf-8").write(page)
    print(f"latest Short: {vid} ({title}); was {old_id}")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:                   # never block the deploy
        print(f"update skipped: {e}", file=sys.stderr)

#!/usr/bin/env python3
"""
Export all of YOUR WhatsApp chats (text + media) to a folder of JSON files.

    pip install playwright
    playwright install chromium
    python wa_export.py                  # everything
    python wa_export.py --only Shenouda  # one chat (good first test)
    python wa_export.py --no-media       # text only
"""
import argparse, base64, hashlib, json, mimetypes, re, sys, time, urllib.request
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

WAJS_VERSION = "4.8.6"
CDN = "https://cdn.jsdelivr.net/npm/@wppconnect/wa-js@{}/dist/wppconnect-wa.js"
PAGE_SIZE = 500                 # messages per request
CHUNK = 4 * 1024 * 1024         # media transfer chunk
MEDIA_TIMEOUT_MS = 180_000

# ---------------- JavaScript that runs inside WhatsApp Web ----------------

JS_CHATS = """async () => (await WPP.chat.list({ignoreGroupMetadata: true})).map(c => ({
  id: c.id._serialized,
  name: c.formattedTitle || c.name || c.contact?.name || c.contact?.pushname || c.id.user,
  isGroup: c.id.isGroup(), archived: !!c.archive, unread: c.unreadCount || 0
}))"""

JS_PAGE = """async ({chatId, before, count, raw}) => {
  const opts = {count, includeCallMessages: true};
  if (before) Object.assign(opts, {direction: 'before', id: before});
  const msgs = await WPP.chat.getMessages(chatId, opts);
  const sid = w => w ? (w._serialized || String(w)) : null;
  const nameOf = id => {
    const c = id && WPP.whatsapp.ContactStore.get(id);
    return c ? (c.name || c.pushname || c.formattedName || null) : null;
  };
  const MEDIA = ['image', 'video', 'audio', 'ptt', 'ptv', 'document', 'sticker'];
  const SECRET = ['mediaKey', 'directPath', 'deprecatedMms3Url', 'clientUrl',
                  'messageSecret', 'mediaData', 'mediaObject'];
  const out = [];
  for (const m of msgs) {
    const isMedia = MEDIA.includes(m.type);
    const fromMe = !!m.id.fromMe;
    const sender = fromMe ? null : sid(m.author || m.from);
    const q = m.quotedMsg;
    const d = {
      id: m.id._serialized, timestamp: m.t, type: m.type, subtype: m.subtype || null,
      fromMe, sender, senderName: fromMe ? 'You' : (nameOf(sender) || m.notifyName || null),
      // for media, m.body is only a tiny thumbnail, so the text is the caption
      text: isMedia ? (m.caption || null) : (m.body || null),
      isMedia, mimetype: m.mimetype || null, fileName: m.filename || null,
      size: m.size || null, duration: m.duration || null,
      isForwarded: !!m.isForwarded, isStarred: !!m.star, isViewOnce: !!m.isViewOnce,
      edited: !!m.latestEditSenderTimestampMs
    };
    if (m.quotedStanzaID) d.replyTo = {
      messageId: m.quotedStanzaID, sender: sid(m.quotedParticipant),
      type: q?.type || null,
      text: q ? (MEDIA.includes(q.type) ? (q.caption || null) : (q.body || null)) : null
    };
    if (m.type === 'location') d.location = {lat: m.lat, lng: m.lng, label: m.loc || null};
    if (m.type === 'poll_creation') d.poll = {
      question: m.pollName, options: (m.pollOptions || []).map(o => o.name)};
    if (m.title || m.matchedText) d.link = {
      url: m.matchedText || null, title: m.title || null, description: m.description || null};
    if (m.hasReaction) {
      try {
        const r = await WPP.chat.getReactions(m.id._serialized);
        d.reactions = (r.reactions || []).flatMap(g => (g.senders || []).map(s => ({
          emoji: s.reactionText, sender: sid(s.senderUserJid)})));
      } catch (e) {}
    }
    if (raw) {
      try {
        d.raw = JSON.parse(JSON.stringify(m.toJSON(), (k, v) =>
          SECRET.includes(k) || (k === 'body' && isMedia) ? undefined : v));
      } catch (e) {}
    }
    out.push(d);
  }
  return out;
}"""

JS_DOWNLOAD = """async ({id, timeout}) => {
  let timer;
  try {
    const blob = await Promise.race([
      WPP.chat.downloadMedia(id),
      new Promise((_, no) => timer = setTimeout(() => no(new Error('timeout')), timeout))
    ]);
    window.__blob = blob;
    return {size: blob.size, mimetype: blob.type};
  } catch (e) {
    return {error: e.message || e.code || String(e)};
  } finally { clearTimeout(timer); }
}"""

JS_CHUNK = """async ({start, end}) => new Promise((ok, no) => {
  const r = new FileReader();
  r.onload = () => ok(r.result.slice(r.result.indexOf(',') + 1));
  r.onerror = () => no(r.error);
  r.readAsDataURL(window.__blob.slice(start, end));
})"""

# ---------------- Python side ----------------

def safe_name(text, limit=50):
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", text or "").strip(" .")
    return text[:limit].strip(" .") or "chat"


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(path)


def load_wajs(version):
    cache = Path(f"wa-js-{version}.js")
    if not cache.exists():
        print("Downloading wa-js", version)
        with urllib.request.urlopen(CDN.format(version), timeout=60) as r:
            cache.write_bytes(r.read())
    return cache.read_text(encoding="utf-8")


def connect(page, wajs):
    page.goto("https://web.whatsapp.com", wait_until="load", timeout=120_000)
    print("Waiting for WhatsApp Web... scan the QR code if asked.")
    while True:
        try:
            if not page.evaluate("() => !!window.WPP"):
                page.add_script_tag(content=wajs)
            if page.evaluate("() => !!(window.WPP?.isReady && WPP.conn.isAuthenticated()"
                             " && WPP.conn.isMainReady())"):
                return
        except Exception:
            pass  # page is reloading after login
        time.sleep(3)


def all_messages(page, chat_id, raw):
    seen, before = {}, None
    while True:
        batch = page.evaluate(JS_PAGE, {"chatId": chat_id, "before": before,
                                        "count": PAGE_SIZE, "raw": raw})
        new = [m for m in batch if m["id"] not in seen]
        if not new:
            break
        for m in new:
            seen[m["id"]] = m
        before = min(new, key=lambda m: m["timestamp"] or 0)["id"]
        print(f"   {len(seen)} messages", end="\r")
    return sorted(seen.values(), key=lambda m: m["timestamp"] or 0)


def save_media(page, msg, media_dir):
    """Download one attachment. Files already on disk are skipped (resume)."""
    key = hashlib.sha1(msg["id"].encode()).hexdigest()[:16]
    stamp = datetime.fromtimestamp(msg["timestamp"] or 0).strftime("%Y%m%d_%H%M%S")
    stem = f"{stamp}_{msg['type']}_{key}"
    for old in media_dir.glob(stem + ".*"):
        if old.suffix != ".part":
            return f"media/{old.name}", None

    info = page.evaluate(JS_DOWNLOAD, {"id": msg["id"], "timeout": MEDIA_TIMEOUT_MS})
    if "error" in info:
        return None, info["error"]

    mime = (msg["mimetype"] or info["mimetype"] or "").split(";")[0]
    ext = (Path(msg["fileName"] or "").suffix
           or {"audio/ogg": ".ogg", "image/webp": ".webp", "image/jpeg": ".jpg"}.get(mime)
           or mimetypes.guess_extension(mime) or ".bin")
    ext = "." + (re.sub(r"[^A-Za-z0-9]", "", ext)[:10] or "bin")
    target = media_dir / (stem + ext)
    part = media_dir / (stem + ".part")
    with part.open("wb") as f:
        for start in range(0, info["size"], CHUNK):
            f.write(base64.b64decode(
                page.evaluate(JS_CHUNK, {"start": start, "end": start + CHUNK})))
    page.evaluate("() => { window.__blob = null; }")
    part.replace(target)
    return f"media/{target.name}", None


def export_chat(page, chat, out, args):
    digest = hashlib.sha1(chat["id"].encode()).hexdigest()[:8]
    folder = out / "chats" / f"{safe_name(chat['name'])}_{digest}"
    media_dir = folder / "media"
    media_dir.mkdir(parents=True, exist_ok=True)

    messages = all_messages(page, chat["id"], args.raw)
    failed = 0
    for i, m in enumerate(messages, 1):
        m["date"] = datetime.fromtimestamp(m["timestamp"] or 0).astimezone().isoformat()
        if m["isMedia"] and not args.no_media:
            try:
                m["mediaFile"], err = save_media(page, m, media_dir)
            except Exception as e:
                m["mediaFile"], err = None, str(e).splitlines()[0]
            if err:
                m["mediaError"] = err
                failed += 1
        if i % 50 == 0:
            print(f"   processed {i}/{len(messages)}      ", end="\r")

    write_json(folder / "chat.json",
               {"chat": chat, "messageCount": len(messages), "messages": messages})
    print(f"   done: {len(messages)} messages, {failed} media failed      ")
    return {**chat, "folder": folder.relative_to(out).as_posix(),
            "messageCount": len(messages), "failedMedia": failed}


def combine(out, index):
    """Stream every chat.json into one all_chats.json (low memory use)."""
    with (out / "all_chats.json").open("w", encoding="utf-8") as f:
        f.write("[\n")
        done = [c for c in index if "folder" in c]
        for i, c in enumerate(done):
            f.write((",\n" if i else "") +
                    (out / c["folder"] / "chat.json").read_text(encoding="utf-8"))
        f.write("\n]\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="WhatsApp_Export")
    ap.add_argument("--only", help="only chats whose name contains this text")
    ap.add_argument("--no-media", action="store_true")
    ap.add_argument("--raw", action="store_true", help="also keep WhatsApp's raw fields")
    ap.add_argument("--wajs-version", default=WAJS_VERSION)
    args = ap.parse_args()

    out = Path(args.out)
    (out / "chats").mkdir(parents=True, exist_ok=True)
    wajs = load_wajs(args.wajs_version)

    with sync_playwright() as p:
        # wa_profile keeps you logged in. It gives access to your account: keep it private.
        ctx = p.chromium.launch_persistent_context(
            "wa_profile", headless=False, bypass_csp=True, no_viewport=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        connect(page, wajs)

        print("Sync status:", page.evaluate("() => WPP.conn.getHistorySyncProgress()"))
        input("Keep the phone online. When the chats finish syncing, press Enter... ")

        chats = page.evaluate(JS_CHATS)
        if args.only:
            chats = [c for c in chats if args.only.lower() in c["name"].lower()]
        print(f"Found {len(chats)} chats")

        index = []
        for n, chat in enumerate(chats, 1):
            print(f"[{n}/{len(chats)}] {chat['name']}")
            try:
                index.append(export_chat(page, chat, out, args))
            except Exception as e:
                print("   FAILED:", str(e).splitlines()[0])
                index.append({**chat, "error": str(e)})
            write_json(out / "index.json", index)

        combine(out, index)
        ctx.close()
    print("Finished:", out.resolve())


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run again to resume: downloaded media is skipped.")

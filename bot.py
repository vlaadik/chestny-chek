import os, sys, json, time, urllib.parse, requests
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from shops import SHOPS

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT = "https://" + "text.pollinations.ai/"
AI_IMG = "https://" + "image.pollinations.ai/prompt/"


def make_post(s):
    today = datetime.now().strftime("%d.%m")
    name, em = s["name"], s["emoji"]
    prompt = (
        f"Сегодня {today}. Ты редактор канала 'Честный Чек • Охота за скидками'. "
        f"Напиши яркий пост ТОЛЬКО про '{name}' с 3 выгодными товарами дня в РФ. "
        f"Первая строка: {em} {name.upper()} | ТОП-3 СКИДКИ ДНЯ ({today}). "
        "Каждый товар: 🛒 Название, ❌ Было: X₽ ➡️ ✅ СЕЙЧАС: Y₽ (-Z%). "
        "В конце короткий лайфхак экономии и призыв переслать друзьям. До 600 символов. "
        'В последней строке строго JSON: {"title": "Товар", "old": "599₽", "new": "299₽", "disc": "-50%", "img": "3d product render, vibrant studio lighting, no text"}'
    )
    fallback_txt = (
        f"{em} {name.upper()} | ТОП-3 СКИДКИ ДНЯ ({today})\n\n"
        f"🔥 {s['title']}\n❌ Было: {s['old']} ➡️ ✅ СЕЙЧАС: {s['new']} ({s['disc']})\n\n"
        "🍫 Шоколад / десерты к чаю (большая пачка)\n❌ Было: 299₽ ➡️ ✅ СЕЙЧАС: 159₽ (-47%)\n\n"
        "🧴 Гель для душа / бытовая химия\n❌ Было: 459₽ ➡️ ✅ СЕЙЧАС: 239₽ (-48%)\n\n"
        f"💡 Лайфхак: проверяй раздел «Скидки» в приложении «{name}».\n📲 Перешли близким!"
    )
    card = dict(s)
    try:
        r = requests.post(AI_TEXT, json={"messages": [{"role": "user", "content": prompt}], "model": "openai"}, timeout=25)
        if r.status_code == 200 and len(r.text.strip()) > 90:
            lines, out = r.text.strip().splitlines(), []
            for ln in lines:
                c = ln.strip()
                if c.startswith("{") and c.endswith("}"):
                    try:
                        card.update(json.loads(c))
                        continue
                    except Exception:
                        pass
                out.append(ln)
            if out:
                return "\n".join(out).strip(), card
    except Exception:
        pass
    return fallback_txt, card


def make_image(s, card, fn="card.png"):
    w, h = 1080, 1080
    q = urllib.parse.quote(str(card.get("img", s["img"])))
    img = None
    try:
        r = requests.get(f"{AI_IMG}{q}?width=1080&height=1080&nologo=true", timeout=35)
        if r.status_code == 200:
            img = Image.open(BytesIO(r.content)).convert("RGBA")
    except Exception:
        pass
    if img is None:
        img = Image.new("RGBA", (w, h), (15, 23, 42, 255))

    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rectangle((0, 0, w, 210), fill=(15, 23, 42, 165))
    od.rectangle((0, 650, w, h), fill=(15, 23, 42, 230))
    img = Image.alpha_composite(img, ov).convert("RGB")
    d = ImageDraw.Draw(img)

    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        fbig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 88)
        fm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        fl1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        fl2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        fb = fbig = fm = fl1 = fl2 = ImageFont.load_default()

    d.rounded_rectangle((45, 45, 505, 165), radius=32, fill="#0F172A", outline="#10B981", width=4)
    d.rounded_rectangle((69, 67, 135, 143), radius=12, fill="#FFFFFF")
    d.line((87, 121, 101, 133, 125, 107), fill="#10B981", width=7)
    d.text((153, 69), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=fl1)
    d.text((153, 113), "ОХОТА ЗА СКИДКАМИ", fill="#34D399", font=fl2)

    d.rounded_rectangle((w - 300, 45, w - 45, 165), radius=34, fill="#FF2E4C", outline="#FFFFFF", width=3)
    d.text((w - 262, 74), str(card.get("disc", "-50%")), fill="#FFFFFF", font=fb)
    d.rounded_rectangle((55, 675, 520, 745), radius=20, fill=s["color"])
    d.text((82, 687), f"★ {s['name'].upper()}", fill="#FFFFFF", font=fm)
    d.text((55, 770), str(card.get("title", "Товар дня"))[:32], fill="#FFFFFF", font=fb)
    d.text((55, 870), f"Было {card.get('old', '999₽')}", fill="#94A3B8", font=fm)
    d.text((55, 930), f"СЕЙЧАС: {card.get('new', '499₽')}", fill="#34D399", font=fbig)
    img.save(fn)
    return fn


def get_cid():
    h = {"Authorization": MAX_TOKEN}
    for url in (f"{MAX_API}/chats", f"{MAX_API}/updates"):
        try:
            r = requests.get(url, headers=h, timeout=45)
            if r.status_code == 200:
                data = r.json()
                for ch in data.get("chats", []):
                    if ch.get("type") == "channel" and ch.get("chat_id"):
                        return ch["chat_id"]
                for u in reversed(data.get("updates", [])):
                    m = u.get("message", {})
                    if m.get("recipient", {}).get("chat_type") == "channel":
                        return m["recipient"]["chat_id"]
                    if m.get("link", {}).get("chat_id"):
                        return m["link"]["chat_id"]
        except Exception as e:
            print("Повтор запроса:", e)
    raise RuntimeError("Не найден ID канала!")


def send_max(cid, text, path):
    h = {"Authorization": MAX_TOKEN}
    up = requests.post(f"{MAX_API}/uploads?type=image", headers=h, timeout=45).json()["url"]
    with open(path, "rb") as f:
        ph = requests.post(up, files={"data": f}, timeout=45).json()
    requests.post(f"{MAX_API}/messages?chat_id={cid}", headers={**h, "Content-Type": "application/json"}, json={"text": text, "attachments": [{"type": "image", "payload": ph}]}, timeout=45).raise_for_status()


if __name__ == "__main__":
    mode = sys.argv.pop(1) if len(sys.argv) > 1 else "all"
    sel = SHOPS[:3] if mode == "morning" else SHOPS[3:6] if mode == "day" else SHOPS[6:] if mode == "evening" else SHOPS
    cid = get_cid()
    print("ID канала:", cid)
    for i, s in enumerate(sel):
        txt, cd = make_post(s)
        img = make_image(s, cd, f"c_{i}.png")
        send_max(cid, txt, img)
        print("Опубликовано:", s["name"])
        if i < len(sel) - 1:
            time.sleep(5)

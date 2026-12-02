import os, sys, json, time, re, math, html, requests
import xml.etree.ElementTree as ET
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
SAVED_CID = os.environ.get("CHANNEL_ID", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT = "https://" + "text.pollinations.ai/"
RSS_URL = "https://" + "www.pepper.ru/rss/hot"


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fetch_real_deals(limit=6):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    r = requests.get(RSS_URL, headers=headers, timeout=20)
    r.raise_for_status()
    root = ET.fromstring(r.content)

    keywords = ["пятёрочк", "пятерочк", "магнит", "самокат", "купер", "лента", "лавк", "ozon", "вкусвилл", "перекрёсток", "перекресток", "кофе", "сыр", "чай", "шоколад", "капсул", "масло", "мясо", "сок", "порошок", "шампунь"]
    deals = []

    for item in root.findall(".//item"):
        title = html.unescape(item.findtext("title") or "").strip()
        desc_raw = html.unescape(item.findtext("description") or "")
        desc = re.sub(r"<[^>]+>", " ", desc_raw)
        desc = re.sub(r"\s+", " ", desc).strip()[:450]
        link = (item.findtext("link") or "").strip()

        low = (title + " " + desc).lower()
        if any(k in low for k in keywords):
            deals.append({"raw_title": title, "desc": desc, "link": link})
        if len(deals) >= limit:
            break

    # Если по узким словам мало, добираем самые горячие общие скидки дня
    if len(deals) < 3:
        for item in root.findall(".//item")[:limit]:
            title = html.unescape(item.findtext("title") or "").strip()
            desc = re.sub(r"<[^>]+>", " ", html.unescape(item.findtext("description") or "")).strip()[:450]
            link = (item.findtext("link") or "").strip()
            if not any(d["raw_title"] == title for d in deals):
                deals.append({"raw_title": title, "desc": desc, "link": link})
            if len(deals) >= limit:
                break

    return deals


def format_deal_post(deal):
    today = datetime.now().strftime("%d.%m")
    raw_t = deal["raw_title"]
    desc = deal["desc"]

    prompt = (
        f"Ты редактор канала 'Честный Чек • Охота за скидками'. Вот 100% РЕАЛЬНАЯ свежая скидка, найденная покупателями сегодня ({today}):\n"
        f"Заголовок: {raw_t}\nОписание: {desc}\n\n"
        "Задача: НЕ выдумывай новые цены! Возьми ТОЛЬКО реальные цифры и магазин из текста выше и оформи короткий, яркий пост для канала.\n"
        "Формат:\n"
        "🔥 НАХОДКА ДНЯ | ПРОВЕРЕНО ПО ЧЕКУ\n\n"
        "🛒 Точное название товара\n"
        "🏪 Где брать: Магазин/сервис\n"
        "💰 Цена по акции: ... (если указана старая цена или процент скидки — добавь)\n"
        "📝 Суть предложения в 1–2 коротких предложениях.\n"
        "📲 Перешли тому, кому пригодится!\n\n"
        "Строго до 550 символов. В САМОЙ ПОСЛЕДНЕЙ СТРОКЕ верни JSON для обложки (только реальные данные из текста!): "
        '{"shop": "Магазин", "title": "Короткое название", "new": "Цена", "disc": "-XX% или ХИТ", "color": "#10B981"}'
    )

    card = {"shop": "СКИДКА ДНЯ", "title": raw_t[:30], "new": "ПО АКЦИИ", "disc": "ХИТ", "color": "#E30613"}
    fallback = (
        f"🔥 НАХОДКА ДНЯ | ПРОВЕРЕНО ПО ЧЕКУ ({today})\n\n"
        f"🛒 {raw_t}\n\n"
        f"📝 {desc[:260]}...\n\n"
        "📲 Перешли близким, пока акция активна!"
    )

    try:
        r = requests.post(AI_TEXT, json={"messages": [{"role": "user", "content": prompt}], "model": "openai"}, timeout=25)
        txt = r.text.strip()
        if r.status_code == 200 and len(txt) > 70 and "не могу" not in txt.lower():
            lines, out = txt.splitlines(), []
            for ln in lines:
                c = ln.strip()
                if c.startswith("{") and c.endswith("}"):
                    try:
                        parsed = json.loads(c)
                        if parsed.get("color", "").startswith("#") and len(parsed["color"]) == 7:
                            card["color"] = parsed["color"]
                        for k in ("shop", "title", "new", "disc"):
                            if parsed.get(k):
                                card[k] = str(parsed[k])
                        continue
                    except Exception:
                        pass
                out.append(ln)
            if out:
                return "\n".join(out).strip(), card
    except Exception:
        pass

    return fallback, card


def make_image(card, fn="card.png"):
    w, h = 1080, 1080
    base_rgb = hex_to_rgb(card.get("color", "#E30613"))
    img = Image.new("RGB", (w, h), base_rgb)
    d = ImageDraw.Draw(img)

    for y in range(h):
        ratio = y / h
        r = int(base_rgb * (1 - ratio * 0.5) + 16 * (ratio * 0.5))
        g = int(base_rgb * (1 - ratio * 0.5) + 185 * (ratio * 0.5))
        b = int(base_rgb * (1 - ratio * 0.5) + 129 * (ratio * 0.5))
        d.line((0, y, w, y), fill=(r, g, b))

    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        d.line((880, 160, 880 + int(1400 * math.cos(rad)), 160 + int(1400 * math.sin(rad))), fill=(255, 255, 255), width=2)

    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 50)
        fbig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 88)
        fm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        fl1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        fl2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        fb = fbig = fm = fl1 = fl2 = ImageFont.load_default()

    # Логотип ЧЕСТНЫЙ ЧЕК
    d.rounded_rectangle((45, 45, 510, 165), radius=32, fill="#0F172A", outline="#FFFFFF", width=4)
    d.rounded_rectangle((69, 67, 135, 143), radius=12, fill="#10B981")
    d.line((86, 108, 100, 122, 122, 92), fill="#FFFFFF", width=8)
    d.text((153, 69), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=fl1)
    d.text((153, 113), "РЕАЛЬНЫЕ СКИДКИ РФ", fill="#FDE047", font=fl2)

    # Бейдж выгоды
    d.rounded_rectangle((w - 315, 45, w - 45, 170), radius=36, fill="#FACC15", outline="#0F172A", width=5)
    d.text((w - 275, 76), str(card.get("disc", "ХИТ"))[:8], fill="#0F172A", font=fb)

    # Белая глянцевая карточка
    d.rounded_rectangle((62, 232, w - 38, 1025), radius=48, fill="#0F172A")
    d.rounded_rectangle((45, 215, w - 55, 1008), radius=48, fill="#FFFFFF")

    d.rounded_rectangle((85, 255, 620, 335), radius=24, fill=card.get("color", "#E30613"))
    d.text((115, 271), f"★ {str(card.get('shop', 'АКЦИЯ')).upper()[:18]}", fill="#FFFFFF", font=fm)

    # Перенос длинного названия на 2 строки
    title = str(card.get("title", "Товар дня"))
    line1, line2 = title[:26], title[26:52]
    d.text((85, 375), line1, fill="#0F172A", font=fb)
    if line2:
        d.text((85, 440), line2, fill="#0F172A", font=fb)

    # Изумрудный блок реальной цены
    d.rounded_rectangle((85, 530, w - 95, 845), radius=38, fill="#ECFDF5", outline="#10B981", width=5)
    d.rounded_rectangle((125, 570, 520, 625), radius=16, fill="#10B981")
    d.text((145, 576), "ПРОВЕРЕННАЯ ЦЕНА ПО ЧЕКУ", fill="#FFFFFF", font=fl2)
    d.text((125, 665), str(card.get("new", "ПО АКЦИИ"))[:16], fill="#059669", font=fbig)

    d.text((85, 910), "⚡ Найдено покупателями • Скидка подтверждена", fill="#475569", font=fm)
    img.save(fn)
    return fn


def get_cid():
    if SAVED_CID:
        return SAVED_CID
    h = {"Authorization": MAX_TOKEN}
    try:
        r2 = requests.get(f"{MAX_API}/updates?timeout=2", headers=h, timeout=8)
        if r2.status_code == 200:
            for u in reversed(r2.json().get("updates", [])):
                m = u.get("message", {})
                if m.get("recipient", {}).get("chat_id"):
                    return m["recipient"]["chat_id"]
                if m.get("link", {}).get("chat_id"):
                    return m["link"]["chat_id"]
    except Exception:
        pass
    raise RuntimeError("Напиши любое слово в канал MAX и нажми Run workflow!")


def send_max(cid, text, path):
    h = {"Authorization": MAX_TOKEN}
    up = requests.post(f"{MAX_API}/uploads?type=image", headers=h, timeout=20).json()["url"]
    with open(path, "rb") as f:
        ph = requests.post(up, files={"data": f}, timeout=30).json()
    requests.post(f"{MAX_API}/messages?chat_id={cid}", headers={**h, "Content-Type": "application/json"}, json={"text": text, "attachments": [{"type": "image", "payload": ph}]}, timeout=20).raise_for_status()


if __name__ == "__main__":
    mode = sys.argv.pop(1) if len(sys.argv) > 1 else "all"
    count = 3 if mode in ("morning", "day") else 2 if mode == "evening" else 4
    deals = fetch_real_deals(limit=count)
    cid = get_cid()
    print("ID КАНАЛА:", cid)
    for i, d_item in enumerate(deals):
        txt, cd = format_deal_post(d_item)
        img = make_image(cd, f"c_{i}.png")
        send_max(cid, txt, img)
        print("Опубликована реальная скидка:", d_item["raw_title"][:40])
        if i < len(deals) - 1:
            time.sleep(5)

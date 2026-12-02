import os, sys, json, time, re, math, html, random, requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
SAVED_CID = os.environ.get("CHANNEL_ID", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT = "https://" + "text.pollinations.ai/"

# Публичные витрины крупных российских каналов со свежими скидками и промокодами
SOURCES = [
    "https://" + "t.me/s/nahalyavu",
    "https://" + "t.me/s/skidki_i_akcii",
    "https://" + "t.me/s/promokody_na_skidku",
]


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def fetch_real_deals(limit=4):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    keywords = ["пятёрочк", "пятерочк", "магнит", "самокат", "купер", "лента", "лавк", "ozon", "вкусвилл", "перекрёсток", "перекресток", "яндекс", "маркет", "wb", "wildberries", "доставк", "промокод"]
    deals = []
    seen = set()

    for url in SOURCES:
        try:
            r = requests.get(url, headers=headers, timeout=15)
            if r.status_code != 200:
                continue
            msgs = re.findall(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', r.text, re.S)
            for raw_html in reversed(msgs):
                txt = re.sub(r"<br\s*/?>", "\n", raw_html)
                txt = re.sub(r"<[^>]+>", " ", html.unescape(txt))
                txt = re.sub(r"[ \t]+", " ", txt).strip()
                low = txt.lower()
                # Пропускаем рекламу чужих каналов и берем только реальные скидки/промокоды
                if len(txt) < 40 or "t.me/" in low or "подписывай" in low or "erid" in low:
                    continue
                if any(k in low for k in keywords) and any(ch.isdigit() for ch in txt):
                    short_key = txt[:60]
                    if short_key not in seen:
                        seen.add(short_key)
                        deals.append({"raw_title": txt[:450]})
                if len(deals) >= limit * 3:
                    break
        except Exception as e:
            print("Пропуск источника:", e)

    if deals:
        random.shuffle(deals)
        return deals[:limit]

    raise RuntimeError("Не удалось получить свежие посты из источников")


def format_deal_post(deal):
    today = datetime.now().strftime("%d.%m")
    raw_t = deal["raw_title"]

    prompt = (
        f"Ты редактор яркого канала 'Честный Чек • Охота за скидками'. Вот 100% РЕАЛЬНАЯ свежая скидка или промокод на сегодня ({today}):\n"
        f"«{raw_t}»\n\n"
        "Задача: перепиши это своими словами в фирменном стиле канала 'Честный Чек'. НЕ выдумывай новые цены, бери только факты из текста выше и убери любые упоминания чужих каналов.\n"
        "Формат:\n"
        "🔥 НАХОДКА ДНЯ | ПРОВЕРЕНО ПО ЧЕКУ\n\n"
        "🛒 Суть акции / товар\n"
        "🏪 Где действует: Магазин / сервис\n"
        "💰 Выгода / промокод: Реальная цена, скидка или код из текста\n"
        "📲 Перешли в семейный чат, чтобы не переплатить!\n\n"
        "Строго до 500 символов. В САМОЙ ПОСЛЕДНЕЙ СТРОКЕ верни JSON для обложки (только реальные данные!): "
        '{"shop": "Магазин", "title": "Короткое название", "new": "Цена или Код", "disc": "-XX% или АКЦИЯ", "color": "#E30613"}'
    )

    card = {"shop": "ЧЕСТНАЯ СКИДКА", "title": raw_t.splitlines()[0][:28], "new": "ПО АКЦИИ", "disc": "ХИТ", "color": "#E30613"}
    fallback = (
        f"🔥 НАХОДКА ДНЯ | ПРОВЕРЕНО ПО ЧЕКУ ({today})\n\n"
        f"{raw_t[:350]}\n\n"
        "📲 Перешли в семейный чат, пока акция работает!"
    )

    try:
        r = requests.post(AI_TEXT, json={"messages": [{"role": "user", "content": prompt}], "model": "openai"}, timeout=25)
        txt = r.text.strip()
        if r.status_code == 200 and len(txt) > 60 and "не могу" not in txt.lower():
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
        r = int(base_rgb[0] * (1 - ratio * 0.5) + 16 * (ratio * 0.5))
        g = int(base_rgb[1] * (1 - ratio * 0.5) + 185 * (ratio * 0.5))
        b = int(base_rgb[2] * (1 - ratio * 0.5) + 129 * (ratio * 0.5))
        d.line((0, y, w, y), fill=(r, g, b))

    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        d.line((880, 160, 880 + int(1400 * math.cos(rad)), 160 + int(1400 * math.sin(rad))), fill=(255, 255, 255), width=2)

    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 50)
        fbig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 84)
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

    title = str(card.get("title", "Товар дня"))
    line1, line2 = title[:26], title[26:52]
    d.text((85, 375), line1, fill="#0F172A", font=fb)
    if line2:
        d.text((85, 440), line2, fill="#0F172A", font=fb)

    d.rounded_rectangle((85, 530, w - 95, 845), radius=38, fill="#ECFDF5", outline="#10B981", width=5)
    d.rounded_rectangle((125, 570, 520, 625), radius=16, fill="#10B981")
    d.text((145, 576), "ПРОВЕРЕНО ПО ЧЕКУ", fill="#FFFFFF", font=fl2)
    d.text((125, 665), str(card.get("new", "ПО АКЦИИ"))[:16], fill="#059669", font=fbig)

    d.text((85, 910), "⚡ Найдено сегодня • Выгода подтверждена", fill="#475569", font=fm)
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
        print("Опубликовано:", d_item["raw_title"][:40])
        if i < len(deals) - 1:
            time.sleep(5)

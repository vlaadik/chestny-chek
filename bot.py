import os, sys, json, time, random, math, requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from shops import SHOPS

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
SAVED_CID = os.environ.get("CHANNEL_ID", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT = "https://" + "text.pollinations.ai/"


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def make_post(s):
    today = datetime.now().strftime("%d.%m")
    name, em = s["name"], s["emoji"]
    themes = ["завтраки, кофе и сыр", "мясо, рыба и ужин", "сладости к чаю и напитки", "бытовая химия и стирка", "фрукты, овощи и перекусы"]
    focus = random.choice(themes)

    prompt = (
        f"Ты топовый автор яркого канала 'Честный Чек • Охота за скидками'. "
        f"Составь свежую подборку 3 выгодных товаров со скидками для '{name}' (тема: {focus}). "
        f"Первая строка: {em} {name.upper()} • УЛОВ ДНЯ ({today})\n"
        "Сразу после заголовка напиши 1 короткую живую подводку (без штампов вроде 'Проверили свежие ценники'). "
        "Затем 3 товара с разными эмодзи:\n"
        "🍓 Название товара (вес/объем)\n"
        "❌ Было: 599₽  ➡️  🔥 СЕЙЧАС: 299₽ (-50%)\n"
        "В конце — 1 неочевидный лайфхак экономии именно для этого сервиса и призыв переслать в семейный чат. До 620 символов. "
        'В последней строке строго JSON: {"title": "Главный товар", "old": "599₽", "new": "299₽", "disc": "-50%"}'
    )
    fallback_txt = (
        f"{em} {name.upper()} • УЛОВ ДНЯ ({today})\n\n"
        f"Забрали три самые сочные позиции из каталога «{name}», где цена реально упала:\n\n"
        f"🔥 {s['title']}\n❌ Было: {s['old']}  ➡️  ✅ СЕЙЧАС: {s['new']} ({s['disc']})\n\n"
        "🍫 Шоколад / десерты к чаю (большая пачка)\n❌ Было: 299₽  ➡️  ✅ СЕЙЧАС: 159₽ (-47%)\n\n"
        "🧴 Гель для душа / бытовая химия\n❌ Было: 459₽  ➡️  ✅ СЕЙЧАС: 239₽ (-48%)\n\n"
        f"⚡️ Фишка: в «{name}» выгоднее всего брать товары с желтыми и красными ценниками в утренние часы.\n📲 Кидай в семейный чат!"
    )
    card = dict(s)
    try:
        r = requests.post(AI_TEXT, json={"messages": [{"role": "user", "content": prompt}], "model": "openai", "seed": random.randint(1, 99999)}, timeout=25)
        txt = r.text.strip()
        if r.status_code == 200 and len(txt) > 90 and "не могу" not in txt.lower() and "извините" not in txt.lower():
            lines, out = txt.splitlines(), []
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
    base_rgb = hex_to_rgb(s["color"])
    img = Image.new("RGB", (w, h), base_rgb)
    d = ImageDraw.Draw(img)

    # Яркий градиент от фирменного цвета магазина к солнечно-изумрудному оттенку
    for y in range(h):
        ratio = y / h
        r = int(base_rgb[0] * (1 - ratio * 0.55) + 16 * (ratio * 0.55))
        g = int(base_rgb[1] * (1 - ratio * 0.55) + 185 * (ratio * 0.55))
        b = int(base_rgb[2] * (1 - ratio * 0.55) + 129 * (ratio * 0.55))
        d.line((0, y, w, y), fill=(r, g, b))

    # Декоративные световые лучи и круги-блики на фоне
    cx, cy = 880, 160
    for angle in range(0, 360, 30):
        rad = math.radians(angle)
        x2 = cx + int(1400 * math.cos(rad))
        y2 = cy + int(1400 * math.sin(rad))
        d.line((cx, cy, x2, y2), fill=(255, 255, 255), width=2)

    d.ellipse((-120, -120, 420, 420), outline=(255, 255, 255), width=6)
    d.ellipse((740, 740, 1240, 1240), outline=(255, 255, 255), width=8)

    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        fbig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 98)
        fm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        fl1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        fl2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        fb = fbig = fm = fl1 = fl2 = ImageFont.load_default()

    # Верхний контрастный логотип ЧЕСТНЫЙ ЧЕК
    d.rounded_rectangle((45, 45, 510, 165), radius=32, fill="#0F172A", outline="#FFFFFF", width=4)
    d.rounded_rectangle((69, 67, 135, 143), radius=12, fill="#10B981")
    d.line((86, 108, 100, 122, 122, 92), fill="#FFFFFF", width=8)
    d.text((153, 69), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=fl1)
    d.text((153, 113), "ОХОТА ЗА СКИДКАМИ", fill="#FDE047", font=fl2)

    # Яркий желто-красный взрывной бейдж скидки
    d.rounded_rectangle((w - 315, 45, w - 45, 170), radius=36, fill="#FACC15", outline="#0F172A", width=5)
    d.text((w - 275, 76), str(card.get("disc", "-50%")), fill="#0F172A", font=fb)

    # Белая глянцевая 3D-карточка товара с тенью (светится в ленте!)
    d.rounded_rectangle((62, 232, w - 38, 1025), radius=48, fill="#0F172A")
    d.rounded_rectangle((45, 215, w - 55, 1008), radius=48, fill="#FFFFFF")

    # Цветная лента магазина сверху карточки
    d.rounded_rectangle((85, 255, 580, 335), radius=24, fill=s["color"])
    d.text((115, 271), f"★ {s['name'].upper()}", fill="#FFFFFF", font=fm)

    # Крупный черный заголовок товара
    d.text((85, 380), str(card.get("title", "Товар дня"))[:29], fill="#0F172A", font=fb)

    # Сочный изумрудный блок цены внутри белой карточки
    d.rounded_rectangle((85, 500, w - 95, 845), radius=38, fill="#ECFDF5", outline="#10B981", width=5)
    d.text((125, 535), f"Было: {card.get('old', '999₽')}", fill="#64748B", font=fm)
    d.line((125, 558, 430, 558), fill="#EF4444", width=6)

    d.rounded_rectangle((125, 610, 460, 665), radius=16, fill="#10B981")
    d.text((145, 616), "ВЫГОДА ПО ЧЕКУ", fill="#FFFFFF", font=fl2)
    d.text((125, 685), str(card.get("new", "499₽")), fill="#059669", font=fbig)

    # Нижняя подпись
    d.text((85, 910), "⚡ Успей забрать, пока товар есть в наличии!", fill="#475569", font=fm)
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
    sel = SHOPS[:3] if mode == "morning" else SHOPS[3:6] if mode == "day" else SHOPS[6:] if mode == "evening" else SHOPS
    cid = get_cid()
    print("ID КАНАЛА:", cid)
    for i, s in enumerate(sel):
        txt, cd = make_post(s)
        img = make_image(s, cd, f"c_{i}.png")
        send_max(cid, txt, img)
        if i < len(sel) - 1:
            time.sleep(5)

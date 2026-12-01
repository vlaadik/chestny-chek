import os, sys, json, time, random, requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont
from shops import SHOPS

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
SAVED_CID = os.environ.get("CHANNEL_ID", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT = "https://" + "text.pollinations.ai/"


def make_post(s):
    today = datetime.now().strftime("%d.%m")
    name, em = s["name"], s["emoji"]
    themes = ["завтраки, кофе и молочка", "мясо, рыба и ужин", "сладости к чаю и напитки", "товары для дома и стирки", "фрукты, овощи и перекусы"]
    focus = random.choice(themes)

    prompt = (
        f"Ты креативный копирайтер канала 'Честный Чек • Охота за скидками'. "
        f"Составь примерную подборку из 3 популярных товаров со скидками для магазина '{name}' (категория дня: {focus}). "
        f"Это демонстрационный обзор выгодных предложений, придумай реалистичные российские товары и скидки от 35% до 55%. "
        f"Первая строка: {em} {name.upper()} | ТОП-3 СКИДКИ ДНЯ ({today})\n"
        "Формат каждого товара:\n"
        "🛒 Название товара (вес/объем)\n"
        "❌ Было: 599₽ ➡️ ✅ СЕЙЧАС: 299₽ (-50%)\n"
        "В конце добавь 1 полезный совет по экономии в доставке и призыв переслать друзьям. Строго до 600 символов, без отказов и пояснений. "
        'В самой последней строке строго JSON: {"title": "Главный товар", "old": "599₽", "new": "299₽", "disc": "-50%"}'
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
    img = Image.new("RGB", (w, h), "#0B1120")
    d = ImageDraw.Draw(img)

    # Яркие декоративные круги и акценты в фирменном цвете магазина
    sc = s["color"]
    d.ellipse((580, -140, 1220, 500), fill=sc)
    d.ellipse((650, -70, 1150, 430), fill="#111827")
    d.ellipse((-180, 480, 460, 1120), fill="#064E3B")
    d.rounded_rectangle((28, 28, w - 28, h - 28), radius=48, outline="#1E293B", width=6)

    # Центральная карточка-витрина с ценой
    d.rounded_rectangle((45, 220, w - 45, 1025), radius=44, fill="#111827", outline=sc, width=5)

    try:
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        fbig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 92)
        fm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
        fl1 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        fl2 = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        fb = fbig = fm = fl1 = fl2 = ImageFont.load_default()

    # Фирменный логотип ЧЕСТНЫЙ ЧЕК
    d.rounded_rectangle((45, 45, 505, 165), radius=32, fill="#0F172A", outline="#10B981", width=4)
    d.rounded_rectangle((69, 67, 135, 143), radius=12, fill="#FFFFFF")
    d.line((83, 89, 121, 89), fill="#94A3B8", width=4)
    d.line((83, 103, 113, 103), fill="#94A3B8", width=4)
    d.line((87, 121, 101, 133, 125, 107), fill="#10B981", width=7)
    d.text((153, 69), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=fl1)
    d.text((153, 113), "ОХОТА ЗА СКИДКАМИ", fill="#34D399", font=fl2)

    # Стикер скидки сверху справа
    d.rounded_rectangle((w - 300, 45, w - 45, 165), radius=34, fill="#FF2E4C", outline="#FFFFFF", width=3)
    d.text((w - 262, 74), str(card.get("disc", "-50%")), fill="#FFFFFF", font=fb)

    # Плашка магазина и заголовок товара
    d.rounded_rectangle((85, 265, 560, 340), radius=22, fill=sc)
    d.text((115, 279), f"★ {s['name'].upper()}", fill="#FFFFFF", font=fm)
    d.text((85, 385), str(card.get("title", "Товар дня"))[:30], fill="#FFFFFF", font=fb)

    # Яркий блок ценников
    d.rounded_rectangle((85, 510, w - 85, 830), radius=36, fill="#0B1120", outline="#10B981", width=3)
    d.text((125, 550), f"Обычная цена: {card.get('old', '999₽')}", fill="#94A3B8", font=fm)
    d.line((125, 572, 520, 572), fill="#EF4444", width=5)
    d.text((125, 625), "ЦЕНА ПО ЧЕКУ:", fill="#34D399", font=fm)
    d.text((125, 680), str(card.get("new", "499₽")), fill="#10B981", font=fbig)

    d.text((85, 920), "Ежедневный отбор выгодных цен • РФ", fill="#64748B", font=fm)
    img.save(fn)
    return fn


def get_cid():
    if SAVED_CID:
        return SAVED_CID
    h = {"Authorization": MAX_TOKEN}
    r1 = requests.get(f"{MAX_API}/chats", headers=h, timeout=30)
    if r1.status_code == 200:
        for ch in r1.json().get("chats", []):
            if ch.get("chat_id") and ch.get("type") in ("channel", "chat"):
                return ch["chat_id"]
    r2 = requests.get(f"{MAX_API}/updates", headers=h, timeout=30)
    if r2.status_code == 200:
        for u in reversed(r2.json().get("updates", [])):
            m = u.get("message", {})
            if m.get("recipient", {}).get("chat_id"):
                return m["recipient"]["chat_id"]
            if m.get("link", {}).get("chat_id"):
                return m["link"]["chat_id"]
    raise RuntimeError("Напиши любое слово в канал MAX перед запуском!")


def send_max(cid, text, path):
    h = {"Authorization": MAX_TOKEN}
    up = requests.post(f"{MAX_API}/uploads?type=image", headers=h, timeout=30).json()["url"]
    with open(path, "rb") as f:
        ph = requests.post(up, files={"data": f}, timeout=45).json()
    requests.post(f"{MAX_API}/messages?chat_id={cid}", headers={**h, "Content-Type": "application/json"}, json={"text": text, "attachments": [{"type": "image", "payload": ph}]}, timeout=30).raise_for_status()


if __name__ == "__main__":
    mode = sys.argv.pop(1) if len(sys.argv) > 1 else "all"
    sel = SHOPS[:3] if mode == "morning" else SHOPS[3:6] if mode == "day" else SHOPS[6:] if mode == "evening" else SHOPS
    cid = get_cid()
    for i, s in enumerate(sel):
        txt, cd = make_post(s)
        img = make_image(s, cd, f"c_{i}.png")
        send_max(cid, txt, img)
        if i < len(sel) - 1:
            time.sleep(5)

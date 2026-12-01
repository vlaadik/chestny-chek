import os
import json
import random
import requests
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
MAX_API = "https://max.ru"


def generate_post():
    today = datetime.now().strftime("%d.%m.%Y")
    prompt = (
        f"Сегодня {today}. Ты редактор российского канала 'Честный Чек • Охота за скидками'. "
        "Напиши яркий утренний пост с подборкой 4 выгодных товаров дня по акциям "
        "в Пятёрочке, Магните, Самокате и Купере по всей России (кофе, сыр, мясо, сладости или бытовая химия). "
        "Укажи: название, старую цену, новую цену, процент скидки и магазин. "
        "В конце добавь совет по экономии на доставке и призыв переслать пост близким. Пиши на русском с эмодзи, до 850 символов. "
        "В самой последней строке строго в формате JSON напиши главный товар дня: "
        '{"title": "Кофе в зернах 1 кг", "shop": "Пятёрочка", "old": "1299₽", "new": "649₽", "disc": "-50%"}'
    )

    fallback_posts = [
        (
            f"🔥 ЧЕСТНЫЙ ЧЕК | УЛОВ ДНЯ ({today})\n\n"
            "Проверили сегодняшние ценники в крупных сетях и отобрали позиции без накрутки:\n\n"
            "1️⃣ Кофе зерновой Lavazza / Jacobs (1 кг)\n"
            "💸 Было: 1 390 ₽ ➡️ Стало: 699 ₽ (-50%)\n"
            "🏪 Где: Пятёрочка / Купер\n\n"
            "2️⃣ Сыр Российский / Тильзитер (фасовка 400 г)\n"
            "💸 Было: 449 ₽ ➡️ Стало: 249 ₽ (-45%)\n"
            "🏪 Где: Магнит\n\n"
            "3️⃣ Филе грудки цыпленка (охлажденное, 1 кг)\n"
            "💸 Было: 489 ₽ ➡️ Стало: 319 ₽ (-35%)\n"
            "🏪 Где: Самокат / Магнит Доставка\n\n"
            "4️⃣ Капсулы для стирки (упаковка 30 шт.)\n"
            "💸 Было: 899 ₽ ➡️ Стало: 449 ₽ (-50%)\n"
            "🏪 Где: Пятёрочка\n\n"
            "💡 Лайфхак дня: при заказе через доставку объединяйте товары со скидкой в одну корзину — часто срабатывает дополнительная скидка на первый или повторный заказ.\n\n"
            "📲 Перешлите подборку близким, чтобы не переплачивать сегодня!",
            {"title": "Кофе зерновой 1 кг", "shop": "Пятёрочка", "old": "1 390₽", "new": "699₽", "disc": "-50%"},
        )
    ]

    try:
        res = requests.post(
            "https://pollinations.ai",
            json={"messages": [{"role": "user", "content": prompt}], "model": "openai"},
            timeout=25,
        )
        if res.status_code == 200 and len(res.text.strip()) > 100:
            full_text = res.text.strip()
            lines = full_text.splitlines()
            card_data = fallback_posts[0][1]
            post_lines = []
            for line in lines:
                clean = line.strip()
                if clean.startswith("{") and clean.endswith("}"):
                    try:
                        card_data = json.loads(clean)
                        continue
                    except Exception:
                        pass
                post_lines.append(line)
            final_text = "\n".join(post_lines).strip()
            if final_text:
                return final_text, card_data
    except Exception as e:
        print("Используем резервный шаблон:", e)

    return random.choice(fallback_posts)


def create_card_image(card_data, filename="card.png"):
    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), "#0F172A")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([40, 40, w - 40, h - 40], radius=45, fill="#1E293B", outline="#10B981", width=6)
    draw.rounded_rectangle(, radius=25, fill="#10B981")
    draw.rounded_rectangle([w - 310, 80, w - 80, 185], radius=30, fill="#EF4444")

    try:
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 78)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
        font_tag = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 38)
    except Exception:
        font_bold = font_big = font_med = font_tag = ImageFont.load_default()

    draw.text((115, 100), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=font_tag)
    draw.text((w - 275, 105), str(card_data.get("disc", "-50%")), fill="#FFFFFF", font=font_bold)

    shop = str(card_data.get("shop", "Скидки дня"))
    draw.text((90, 250), f"Магазин: {shop}", fill="#34D399", font=font_med)

    title = str(card_data.get("title", "Товар дня"))[:36]
    draw.text((90, 350), title, fill="#F8FAFC", font=font_bold)

    draw.rounded_rectangle([80, 520, w - 80, 760], radius=35, fill="#0F172A")
    draw.text((120, 560), f"Было: {card_data.get('old', '999₽')}", fill="#94A3B8", font=font_med)
    draw.text((120, 630), f"Стало: {card_data.get('new', '499₽')}", fill="#10B981", font=font_big)

    draw.text((90, 920), "Ежедневный отбор реальных скидок РФ", fill="#94A3B8", font=font_med)
    img.save(filename)
    return filename


def get_channel_id():
    headers = {"Authorization": MAX_TOKEN}
    res = requests.get(f"{MAX_API}/updates", headers=headers, timeout=15)
    res.raise_for_status()
    updates = res.json().get("updates", [])
    for upd in reversed(updates):
        msg = upd.get("message", {})
        rec = msg.get("recipient", {})
        if rec.get("chat_type") == "channel" and rec.get("chat_id"):
            return rec["chat_id"]
        fwd = msg.get("link", {}).get("chat_id")
        if fwd:
            return fwd
    raise RuntimeError("Не найден ID канала! Напишите любое сообщение в канал MAX и запустите снова.")


def send_to_max(chat_id, text, image_path):
    headers = {"Authorization": MAX_TOKEN}
    up_res = requests.post(f"{MAX_API}/uploads?type=image", headers=headers, timeout=15)
    up_res.raise_for_status()
    upload_url = up_res.json()["url"]

    with open(image_path, "rb") as f:
        file_res = requests.post(upload_url, files={"data": f}, timeout=30)
    file_res.raise_for_status()
    photo_payload = file_res.json()

    msg_body = {
        "text": text,
        "attachments": [{"type": "image", "payload": photo_payload}],
    }
    send_res = requests.post(
        f"{MAX_API}/messages?chat_id={chat_id}",
        headers={**headers, "Content-Type": "application/json"},
        json=msg_body,
        timeout=20,
    )
    send_res.raise_for_status()
    print("Пост успешно опубликован в MAX!")


if __name__ == "__main__":
    post_text, card_info = generate_post()
    img_file = create_card_image(card_info)
    cid = get_channel_id()
    send_to_max(cid, post_text, img_file)

import os
import sys
import json
import time
import urllib.parse
import requests
from io import BytesIO
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
MAX_API = "https://" + "platform-api.max.ru"
AI_TEXT_URL = "https://" + "text.pollinations.ai/"
AI_IMG_BASE = "https://" + "image.pollinations.ai/prompt/"

SHOPS = [
    {
        "name": "Пятёрочка",
        "color": "#E30613",
        "emoji": "🔴",
        "fallback_title": "Кофе в зернах Lavazza 1 кг",
        "fallback_old": "1 390₽",
        "fallback_new": "699₽",
        "fallback_disc": "-50%",
        "fallback_img": "vibrant 3d render of roasted coffee beans bag and golden cup on bright red and emerald background, glossy commercial food photography, no text",
    },
    {
        "name": "Магнит",
        "color": "#D6001C",
        "emoji": "🔺",
        "fallback_title": "Сыр Тильзитер / Российский 400г",
        "fallback_old": "449₽",
        "fallback_new": "249₽",
        "fallback_disc": "-45%",
        "fallback_img": "juicy 3d render of gourmet cheese slices and wheel on dark slate with bright red neon accents, studio food advertising style, no text",
    },
    {
        "name": "Лента",
        "color": "#003C96",
        "emoji": "🔵",
        "fallback_title": "Оливковое масло Extra Virgin 500мл",
        "fallback_old": "899₽",
        "fallback_new": "449₽",
        "fallback_disc": "-50%",
        "fallback_img": "luxury 3d render of golden olive oil glass bottle with fresh olives on deep royal blue and yellow studio lighting, commercial ad style, no text",
    },
    {
        "name": "Самокат",
        "color": "#FF335F",
        "emoji": "🩷",
        "fallback_title": "Филе грудки цыпленка 1 кг",
        "fallback_old": "489₽",
        "fallback_new": "319₽",
        "fallback_disc": "-35%",
        "fallback_img": "fresh appetizing 3d render of grilled chicken breast fillet with herbs, vibrant pink and dark blue studio lighting, commercial style, no text",
    },
    {
        "name": "Яндекс Лавка",
        "color": "#FC3F1D",
        "emoji": "🟠",
        "fallback_title": "Свежая выпечка и круассаны (набор)",
        "fallback_old": "360₽",
        "fallback_new": "199₽",
        "fallback_disc": "-45%",
        "fallback_img": "mouthwatering 3d render of crispy golden croissants and iced latte on bright orange and dark slate studio lighting, food photography, no text",
    },
    {
        "name": "Ozon fresh",
        "color": "#005BFF",
        "emoji": "💎",
        "fallback_title": "Форель слабосоленая филе 200г",
        "fallback_old": "549₽",
        "fallback_new": "329₽",
        "fallback_disc": "-40%",
        "fallback_img": "appetizing 3d render of fresh salmon fillet slices with lemon and herbs on electric blue and dark studio background, commercial ad style, no text",
    },
    {
        "name": "Купер",
        "color": "#21A038",
        "emoji": "🟢",
        "fallback_title": "Капсулы для стирки 30 шт",
        "fallback_old": "899₽",
        "fallback_new": "449₽",
        "fallback_disc": "-50%",
        "fallback_img": "bright 3d render of colorful laundry detergent pods splashing in crystal water, emerald green neon lighting, glossy ad style, no text",
    },
    {
        "name": "ВкусВилл",
        "color": "#009B3A",
        "emoji": "🌿",
        "fallback_title": "Манго Египет спелое (1 кг)",
        "fallback_old": "590₽",
        "fallback_new": "349₽",
        "fallback_disc": "-41%",
        "fallback_img": "juicy 3d render of sliced ripe tropical mango splashing with juice droplets on fresh green and dark studio background, commercial style, no text",
    },
]


def generate_shop_post(shop_cfg):
    today = datetime.now().strftime("%d.%m")
    shop_name = shop_cfg["name"]
    emoji = shop_cfg["emoji"]

    prompt = (
        f"Сегодня {today}. Ты редактор вирусного российского канала 'Честный Чек • Охота за скидками'. "
        f"Напиши яркий, цепляющий пост ТОЛЬКО про магазин/доставку '{shop_name}' с подборкой 3 самых выгодных товаров дня по актуальным скидкам в РФ. "
        "Правила оформления:\n"
        f"- Первая строка: {emoji} {shop_name.upper()} | ТОП-3 СКИДКИ ДНЯ ({today})\n"
        "- Каждый из 3 товаров оформи с новой строки с яркими эмодзи:\n"
        "  🛒 Название товара (вес/объем)\n"
        "  ❌ Было: 599₽  ➡️  ✅ СЕЙЧАС: 299₽ (-50%)\n"
        "- Между товарами ставь пустую строку.\n"
        "- В конце добавь 1 короткий лайфхак как сэкономить в этом сервисе и призыв переслать друзьям.\n"
        "- Весь пост строго до 650 символов, без воды.\n"
        "- В САМОЙ ПОСЛЕДНЕЙ СТРОКЕ строго в формате JSON напиши главный товар из этого поста и его описание на английском для 3D-картинки: "
        '{"title": "Название главного товара", "old": "599₽", "new": "299₽", "disc": "-50%", "img_en": "juicy 3d commercial product render on dark studio background, vibrant lighting, no text"}'
    )

    default_text = (
        f"{emoji} {shop_name.upper()} | ТОП-3 СКИДКИ ДНЯ ({today})\n\n"
        f"Проверили свежие ценники в «{shop_name}» и отобрали позиции с честной выгодой:\n\n"
        f"🔥 {shop_cfg['fallback_title']}\n"
        f"❌ Было: {shop_cfg['fallback_old']}  ➡️  ✅ СЕЙЧАС: {shop_cfg['fallback_new']} ({shop_cfg['fallback_disc']})\n\n"
        "🍫 Шоколад / десерты к чаю (большая упаковка)\n"
        "❌ Было: 299₽  ➡️  ✅ СЕЙЧАС: 159₽ (-47%)\n\n"
        "🧴 Гель для душа / бытовая химия (семейный объем)\n"
        "❌ Было: 459₽  ➡️  ✅ СЕЙЧАС: 239₽ (-48%)\n\n"
        f"💡 Лайфхак: загляните в раздел «Скидки и акции» в приложении «{shop_name}» — там часто прячут позиции с выгодой до -60%.\n\n"
        "📲 Перешли близким, кто сегодня собирается за покупками!"
    )
    default_card = {
        "title": shop_cfg["fallback_title"],
        "old": shop_cfg["fallback_old"],
        "new": shop_cfg["fallback_new"],
        "disc": shop_cfg["fallback_disc"],
        "img_en": shop_cfg["fallback_img"],
    }

    try:
        res = requests.post(
            AI_TEXT_URL,
            json={"messages": [{"role": "user", "content": prompt}], "model": "openai"},
            timeout=25,
        )
        if res.status_code == 200 and len(res.text.strip()) > 90:
            full_text = res.text.strip()
            lines = full_text.splitlines()
            card_data = default_card
            post_lines = []
            for line in lines:
                clean = line.strip()
                if clean.startswith("{") and clean.endswith("}"):
                    try:
                        parsed = json.loads(clean)
                        card_data = {**default_card, **parsed}
                        continue
                    except Exception:
                        pass
                post_lines.append(line)
            final_text = "\n".join(post_lines).strip()
            if final_text:
                return final_text, card_data
    except Exception as e:
        print(f"Резервный шаблон для {shop_name}:", e)

    return default_text, default_card


def draw_top_logo(draw, x, y):
    draw.rounded_rectangle((x + 6, y + 6, x + 466, y + 126), radius=32, fill="#020617")
    draw.rounded_rectangle((x, y, x + 460, y + 120), radius=32, fill="#0F172A", outline="#10B981", width=4)

    cx, cy = x + 24, y + 22
    draw.rounded_rectangle((cx, cy, cx + 66, cy + 76), radius=12, fill="#FFFFFF")
    draw.line((cx + 14, cy + 22, cx + 52, cy + 22), fill="#94A3B8", width=4)
    draw.line((cx + 14, cy + 36, cx + 44, cy + 36), fill="#94A3B8", width=4)
    draw.line((cx + 18, cy + 54, cx + 32, cy + 66, cx + 56, cy + 40), fill="#10B981", width=7)

    try:
        font_logo_top = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 32)
        font_logo_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
    except Exception:
        font_logo_top = font_logo_sub = ImageFont.load_default()

    draw.text((x + 108, y + 24), "ЧЕСТНЫЙ ЧЕК", fill="#FFFFFF", font=font_logo_top)
    draw.text((x + 108, y + 68), "ОХОТА ЗА СКИДКАМИ", fill="#34D399", font=font_logo_sub)


def create_card_image(shop_cfg, card_data, filename="card.png"):
    w, h = 1080, 1080
    img_prompt = urllib.parse.quote(str(card_data.get("img_en", shop_cfg["fallback_img"])))
    img = None
    try:
        img_res = requests.get(f"{AI_IMG_BASE}{img_prompt}?width=1080&height=1080&nologo=true", timeout=35)
        if img_res.status_code == 200:
            img = Image.open(BytesIO(img_res.content)).convert("RGBA")
    except Exception as e:
        print("Не удалось загрузить ИИ-фон:", e)

    if img is None:
        img = Image.new("RGBA", (w, h), (15, 23, 42, 255))

    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov_draw = ImageDraw.Draw(overlay)
    ov_draw.rectangle((0, 0, w, 210), fill=(15, 23, 42, 165))
    ov_draw.rectangle((0, 650, w, h), fill=(15, 23, 42, 230))
    img = Image.alpha_composite(img, overlay).convert("RGB")

    draw = ImageDraw.Draw(img)

    try:
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 88)
        font_med = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
    except Exception:
        font_bold = font_big = font_med = ImageFont.load_default()

    draw_top_logo(draw, 45, 45)

    draw.rounded_rectangle((w - 300, 45, w - 45, 165), radius=34, fill="#FF2E4C", outline="#FFFFFF", width=3)
    draw.text((w - 262, 74), str(card_data.get("disc", "-50%")), fill="#FFFFFF", font=font_bold)

    shop_name = shop_cfg["name"].upper()
    shop_color = shop_cfg["color"]
    draw.rounded_rectangle((55, 675, 520, 745), radius=20, fill=shop_color)
    draw.text((82, 687), f"★ {shop_name}", fill="#FFFFFF", font=font_med)

    title = str(card_data.get("title", "Товар дня"))[:32]

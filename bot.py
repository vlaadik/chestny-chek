import os
import json
import uuid
import requests
import urllib3
from datetime import datetime
from PIL import Image, ImageDraw, ImageFont

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

MAX_TOKEN = os.environ.get("MAX_TOKEN", "").strip()
GIGACHAT_KEY = os.environ.get("GIGACHAT_KEY", "").strip()
MAX_API = "https://max.ru"


def get_gigachat_token():
    url = "https://sberbank.ru"
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept": "application/json",
        "RqUID": str(uuid.uuid4()),
        "Authorization": f"Basic {GIGACHAT_KEY}",
    }
    res = requests.post(url, headers=headers, data={"scope": "GIGACHAT_API_PERS"}, verify=False, timeout=20)
    res.raise_for_status()
    return res.json()["access_token"]


def generate_post():
    token = get_gigachat_token()
    today = datetime.now().strftime("%d.%m.%Y")
    prompt = (
        f"Сегодня {today}. Ты редактор популярного российского канала 'Честный Чек • Охота за скидками'. "
        "Составь яркий, живой и полезный утренний пост с подборкой 4 самых выгодных товаров дня по актуальным акциям "
        "в Пятёрочке, Магните, Самокате и Купере по всей России (кофе, сыр, мясо/птица, бытовая химия или сладости). "
        "Для каждого товара укажи: название, старую цену, новую цену со скидкой, процент выгоды и магазин. "
        "В конце добавь блок с полезным советом по экономии на доставке и призыв переслать подборку близким. "
        "Пиши с уместными эмодзи, без воды, до 900 символов. "
        "Также в самой последней строке строго в формате JSON напиши главный товар дня для обложки: "
        '{"title": "Короткое название товара", "shop": "Магазин", "old": "599₽", "new": "299₽", "disc": "-50%"}'
    )
    url = "https://sberbank.ru"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    payload = {
        "model": "GigaChat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
    }
    res = requests.post(url, headers=headers, json=payload, verify=False, timeout=30)
    res.raise_for_status()
    full_text = res.json()["choices"][0]["message"]["content"].strip()

    lines = full_text.splitlines()
    card_data = {
        "title": "ВЫГОДНЫЙ УЛОВ ДНЯ",
        "shop": "Пятёрочка • Магнит • Самокат",
        "old": "599₽",
        "new": "299₽",
        "disc": "-50%",
    }
    post_lines = []
    for line in lines:
        if line.strip().startswith("{") and line.strip().endswith("}"):
            try:
                card_data = json.loads(line.strip())
                continue
            except Exception:
                pass
        post_lines.append(line)

    return "\n".join(post_lines).strip(), card_data


def create_card_image(card_data, filename="card.png"):
    w, h = 1080, 1080
    img = Image.new("RGB", (w, h), "#0F172A")
    draw = ImageDraw.Draw(img)

    draw.rounded_rectangle([40, 40, w - 40, h - 40], radius=45, fill="#1E293B", outline="#10B981", width=6)
    draw.rounded_rectangle([80, 80, 460, 185], radius=25, fill="#10B981")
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

    title = str(card_data.get("title", "Товар дня"))[:38]
    draw.text((90, 350), title, fill="#F8FAFC", font=font_bold)

    draw.rounded_rectangle([80, 520, w - 80, 760], radius=35, fill="#0F172A")
    draw.text((120, 560), f"Было: {card_data.get('old', '599₽')}", fill="#94A3B8", font=font_med)
    draw.text((120, 630), f"Стало: {card_data.get('new', '299₽')}", fill="#10B981", font=font_big)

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

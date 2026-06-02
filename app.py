from flask import Flask, render_template, request, send_file
import requests
import os
from PIL import Image
from datetime import datetime
import json
import random

app = Flask(__name__, template_folder="templates")

WIDTH, HEIGHT = 3840, 2160
BG_COLOR = (5, 5, 15)

os.makedirs("letters", exist_ok=True)
os.makedirs("static", exist_ok=True)


# -------- HISTORY (LOG ONLY) --------

def save_history(name):
    record = {
        "name": name,
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    try:
        with open("history.json", "r") as f:
            data = json.load(f)
    except:
        data = []

    data.append(record)

    with open("history.json", "w") as f:
        json.dump(data, f, indent=4)

    print("[LOG]", record)


# -------- FIXED LETTER → SPACE TYPE --------

LETTER_MAP = {
    "A": "galaxy",
    "B": "black hole",
    "C": "cosmos",
    "D": "deep space",
    "E": "exoplanet",
    "F": "flare star",
    "G": "galaxy",
    "H": "nebula",
    "I": "star",
    "J": "jet nebula",
    "K": "black hole",
    "L": "lunar surface",
    "M": "milky way",
    "N": "nebula",
    "O": "orbit",
    "P": "planet",
    "Q": "quasar",
    "R": "ring nebula",
    "S": "supernova",
    "T": "cosmos",
    "U": "universe",
    "V": "void space",
    "W": "wormhole",
    "X": "x-ray space",
    "Y": "young star",
    "Z": "zodiac constellation"
}

def build_query(letter):
    keyword = LETTER_MAP.get(letter, "galaxy")
    return f"{letter} {keyword}"


# -------- IMAGE FETCH (UNIQUE) --------

def get_space_image(letter, index, used_urls):
    query = build_query(letter)
    url = f"https://images-api.nasa.gov/search?q={query}&media_type=image"

    try:
        data = requests.get(url).json()
        items = data['collection']['items']

        if not items:
            return None, None, None, None

        random.shuffle(items)

        for item in items[:20]:
            image_url = item['links'][0]['href']

            if image_url in used_urls:
                continue

            used_urls.add(image_url)

            title = item['data'][0].get('title', 'No title')
            desc = item['data'][0].get('description', 'No description')

            img_data = requests.get(image_url).content
            filename = f"letters/{letter}_{index}.jpg"

            with open(filename, "wb") as f:
                f.write(img_data)

            return filename, image_url, title, desc

        return None, None, None, None

    except:
        return None, None, None, None


# -------- WALLPAPER --------

def create_wallpaper(name):
    files = []
    info = []
    used_urls = set()

    for i, letter in enumerate(name.upper()):
        if letter.isalpha():
            f, img_url, title, desc = get_space_image(letter, i, used_urls)
            if f:
                files.append(f)
                info.append({
                    "letter": letter,
                    "image": img_url,
                    "title": title,
                    "desc": desc
                })

    with open("static/info.json", "w") as f:
        json.dump(info, f, indent=4)

    if not files:
        return None

    canvas = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)

    spacing = 40
    tile_w = int((WIDTH - spacing*(len(files)+1)) / len(files))
    tile_h = int(tile_w * 1.2)

    x = spacing
    y = (HEIGHT - tile_h)//2

    for f in files:
        img = Image.open(f).resize((tile_w, tile_h))
        canvas.paste(img, (x, y))
        x += tile_w + spacing

    output = "static/output.jpg"
    canvas.save(output, quality=95)

    return output


# -------- ROUTES --------

@app.route("/", methods=["GET", "POST"])
def index():
    image_path = None

    if request.method == "POST":
        name = request.form.get("name")

        if name:
            save_history(name)
            image_path = create_wallpaper(name)

    return render_template("index.html", image_path=image_path)


@app.route("/download")
def download():
    return send_file("static/output.jpg", as_attachment=True)


@app.route("/info")
def info():
    try:
        with open("static/info.json") as f:
            data = json.load(f)
    except:
        data = []

    return render_template("info.html", data=data)


# -------- RUN --------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
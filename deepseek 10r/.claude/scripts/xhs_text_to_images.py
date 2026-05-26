"""
Convert long text to XHS image cards (1080x1440, 3:4 portrait).
"""
import os, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1440  # 3:4 portrait
MARGIN = 72
CONTENT_W = W - 2 * MARGIN  # 936

FONT_PATHS = {
    "title":    ["C:/Windows/Fonts/msyhbd.ttc", "C:/Windows/Fonts/simhei.ttf"],
    "body":     ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf"],
    "accent":   ["C:/Windows/Fonts/simkai.ttf", "C:/Windows/Fonts/STKAITI.TTF"],
}

_font_cache = {}

def _font(key, size):
    ck = (key, size)
    if ck in _font_cache:
        return _font_cache[ck]
    for fp in FONT_PATHS.get(key, FONT_PATHS["body"]):
        if os.path.exists(fp):
            try:
                f = ImageFont.truetype(fp, size)
                _font_cache[ck] = f
                return f
            except Exception:
                pass
    f = ImageFont.load_default()
    _font_cache[ck] = f
    return f


def wrap_lines(text, font, max_width):
    """Wrap CJK text to fit max_width."""
    lines = []
    cur = ""
    for ch in text:
        trial = cur + ch
        bb = font.getbbox(trial)
        if (bb[2] - bb[0]) > max_width and cur:
            lines.append(cur)
            cur = ch
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def draw_card(title, body_lines, out_path, section_num=0, total=0, bg="#FFF8F0", accent="#E8725A", text_color="#3D2C2C"):
    img = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(img)

    # Decorative top bar
    draw.rectangle([0, 0, W, 8], fill=accent)

    # Page indicator
    if total > 1:
        indicator = f"{section_num}/{total}"
        f = _font("body", 24)
        bb = draw.textbbox((0, 0), indicator, font=f)
        draw.text((W - MARGIN - (bb[2]-bb[0]), H - 64), indicator, fill=accent + "80", font=f)

    y = 60

    # Title
    if title:
        font_title = _font("title", 56)
        for line in wrap_lines(title, font_title, CONTENT_W):
            bb = draw.textbbox((0, 0), line, font=font_title)
            draw.text((MARGIN, y), line, fill=text_color, font=font_title)
            y += bb[3] - bb[1] + 8
        y += 32

    # Accent separator
    draw.rectangle([MARGIN, y, MARGIN + 60, y + 3], fill=accent)
    y += 28

    # Body text
    font_body = _font("body", 36)
    font_accent = _font("accent", 36)
    line_height = 52

    for raw in body_lines:
        if raw.startswith(">>"):  # accent/highlight line
            f = _font("accent", 36)
            clr = accent
            text = raw[2:]
        elif raw.startswith("##"):  # sub-heading
            f = _font("title", 44)
            clr = text_color
            text = raw[2:]
        elif raw.startswith("--"):  # separator
            draw.rectangle([MARGIN, y + 8, MARGIN + 40, y + 11], fill=accent + "40")
            y += 28
            continue
        else:
            f = font_body
            clr = text_color
            text = raw

        for line in wrap_lines(text, f, CONTENT_W):
            if y + line_height > H - 80:
                break
            bb = draw.textbbox((0, 0), line, font=f)
            draw.text((MARGIN, y), line, fill=clr, font=f)
            y += max(line_height, bb[3] - bb[1] + 6)

        y += 4  # paragraph spacing

    img.save(out_path, quality=95)
    return out_path


def render_full_article():
    """Render the user's full article into multiple image cards."""
    import tempfile
    out_dir = tempfile.gettempdir()

    # === THE USER'S ORIGINAL TEXT (reconstructed from fragments) ===
    # Card 1: Title + opening
    cards = []

    # Card 1 — Title & Hook
    cards.append({
        "title": "活该你保上研\n也活该你保不上研",
        "body": [
            "今天想说的主题就是：活该你能保上研，同时也活该你保不上研。",
            "看似矛盾，其实每一句都有道理，给准备保研的你们聊聊👇",
        ],
    })

    # Card 2 — Two types of people
    cards.append({
        "title": "两类人",
        "body": [
            "其实说的就是两类人：",
            "",
            "一类是思维活跃，但只停留在空想，就是我们常说的「语言的巨人，行动的矮子」。",
            "",
            "另一类是踏踏实实地出力，想到就去做。",
        ],
    })

    # Card 3 — Core philosophy
    cards.append({
        "title": "与其像神明一样思考\n不如先做出一坨狗屎",
        "body": [
            "我一直说：与其像神明一样去思考，都不如先去做，哪怕做出一坨狗屎出来。",
            "",
            "我们本来就是普通人，没做成事之前，你根本不知道自己有多少天赋、多少力气。",
            "",
            "但只要你做了，就会拿到刻骨铭心的反馈，这是空想永远给不了你的。",
        ],
    })

    # Card 4 — Action vs Daydreaming
    cards.append({
        "title": "做了才知道好坏深浅",
        "body": [
            "你做了才知道好坏深浅，哪怕不完美也有真实反馈。",
            "",
            "但你光想不做，一切都只能按你理想里的样子画饼，最后只能活在自己构建的虚幻里，泛泛想想就过去了，什么也得不到。",
            "",
            "解决了问题，哪怕另外几种没试，你也达成了目标，那就算做成了。",
        ],
    })

    # Card 5 — Results don't lie
    cards.append({
        "title": "结果不会陪你演戏",
        "body": [
            "在不违反规则的前提下，拿到上岸结果就是胜利。",
            "",
            "你没保上，说的天花乱坠也没用，结果不会陪你演戏。",
        ],
    })

    # Card 6 — University reflection
    cards.append({
        "title": "大学四年最大感悟\n就三个字：多尝试",
        "body": [
            "跑步、游泳、竞赛、社团什么都玩，经历说不上多牛，但足够丰富，总结下来就三个字：多尝试。",
            "",
            "哪怕是失败，留下的真实经历都是你自己的宝藏。",
            "",
            "走弯路怎么了？本来人生就不是只有三条路的游戏峡谷，地球online是开放世界，你走的每一步弯路都是开荒标记，积累的经验总有能用得上的一天。",
            "",
            "哪怕当谈资都比你编的靠谱，真的永远假不了。",
        ],
    })

    # Card 7 — Tree metaphor
    cards.append({
        "title": "裂痕，才会让光照进来",
        "body": [
            "这是一个有边界的过程，就像大树。",
            "",
            "没有一棵粗壮的大树是没有伤疤裂痕的。",
            "",
            "恰恰是这些裂痕，才会让光照进来啊。",
        ],
    })

    # Card 8 — 3 truths (1)
    cards.append({
        "title": "给保研人的3个真心话",
        "body": [
            "##1. 你得自己给自己加buff",
            "",
            "保研扩招是大趋势，相当于所有人都加了一层增益，但想要脱颖而出，你就得自己多努力、多尝试、多交流。",
            "",
            "我今天分享这些，本质也是我自己对四年经历的复盘总结，对我自己也是增益。",
        ],
    })

    # Card 9 — 3 truths (2 & 3)
    cards.append({
        "title": "给保研人的真心话（续）",
        "body": [
            "##2. 大家都50分，你考100分就是清北",
            "",
            "像高考那年题特别难，所有人都只考50多分，你考100分就能上清北，道理就是这么简单。",
            "",
            "##3. 积累的力量，比你想的大太多",
            "",
            "1.01的365次方和0.99的365次方，结果差得离谱，这就是每天攒一点的力量。",
        ],
    })

    # Card 10 — Ending
    cards.append({
        "title": "你想做哪一类人？",
        "body": [
            "活该你保上研，也活该你保不上研。",
            "",
            "所以问问自己：你想做哪一类人呢？",
            "",
            "与其像神明一样思考，不如先做出一坨狗屎。先动起来，结果不会骗你。",
        ],
    })

    # Render all cards
    paths = []
    total = len(cards)
    styles = [
        ("#FFF8F0", "#E8725A", "#3D2C2C"),  # warm
        ("#F5FAF7", "#2E8B6F", "#2C4A3E"),  # fresh
        ("#FFF5F5", "#C53030", "#2D1A1A"),  # red tint
        ("#FFFFFF", "#FF2442", "#1A1A1A"),  # clean
        ("#F8F6F0", "#8B6914", "#3D3520"),  # gold tint
        ("#FFF8F0", "#E8725A", "#3D2C2C"),  # warm
        ("#F0F4F0", "#2E5A3E", "#2A3A2A"),  # dark fresh
        ("#FFFFFF", "#FF2442", "#1A1A1A"),  # clean
        ("#F5FAF7", "#2E8B6F", "#2C4A3E"),  # fresh
        ("#FFF8F0", "#E8725A", "#3D2C2C"),  # warm
    ]

    for i, card in enumerate(cards):
        out = os.path.join(out_dir, f"xhs_text_{i+1:02d}.png")
        bg, accent, tc = styles[i % len(styles)]
        draw_card(
            card["title"], card["body"], out,
            section_num=i+1, total=total,
            bg=bg, accent=accent, text_color=tc
        )
        paths.append(out)
        print(out)

    return paths


if __name__ == "__main__":
    render_full_article()

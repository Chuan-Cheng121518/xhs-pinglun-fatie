"""Batch publish notes to both accounts."""
import sys
import io
import requests
import time
import random

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

API = "http://127.0.0.1:8000/api/notes/publish"

NOTES = [
    {
        "title": "保研面试必问清单",
        "content": (
            "整理了今年保研面试最高频的20道真题，覆盖清北复交浙的夏令营和预推免。\n\n"
            "1. 自我介绍类（中英文都要准备）\n"
            "2. 科研项目深挖（老师会一直追问细节）\n"
            "3. 专业知识问答（重点在基础概念）\n"
            "4. 英语口语测试（有的学校会有文献翻译）\n\n"
            "每一道题都附了参考答案框架，不是模板是思路，帮你在面试里有话可说。\n\n"
            "需要的同学评论区扣1，我私信发你完整版。\n"
            "也可以关注我蹲更多保研干货~"
        ),
        "subtitle": "20道高频真题+答题框架",
        "points": ["自我介绍模板", "科研项目深挖", "专业知识问答", "英文口语突击"],
        "cover_style": "xhs_red",
    },
    {
        "title": "夏令营申请全攻略",
        "content": (
            "今年夏令营已经开始陆续出通知了，整理了申请全流程避坑指南。\n\n"
            "时间线：\n"
            "4-5月：关注目标院校官网，整理材料清单\n"
            "5-6月：集中投递，建议海投10-15所\n"
            "6-7月：参营，注意时间冲突提前协调\n\n"
            "材料准备：\n"
            "个人陈述（800/1000/1500字各备一份）\n"
            "推荐信（提前联系老师，不要临时抱佛脚）\n"
            "成绩单、排名证明、获奖证书扫描件\n\n"
            "群里已经有好几个今年上岸的学长学姐，想进群交流的dd我~"
        ),
        "subtitle": "从准备到上岸的完整时间线",
        "points": ["4-7月时间线", "材料清单模板", "海投策略", "入营后准备"],
        "cover_style": "clean",
    },
    {
        "title": "保研定位选校指南",
        "content": (
            "很多保研er最迷茫的就是「我到底能去哪个学校」。\n\n"
            "三步定位法：\n"
            "1. 看本校往届去向：学长学姐去了哪，你就大概率能去哪\n"
            "2. 看排名匹配度：专业前5%冲清北，前15%冲华五，前30%稳住985\n"
            "3. 看科研竞赛加成：有论文/大创/竞赛可以往上跳一档\n\n"
            "冲稳保策略：\n"
            "冲2-3所 dream school\n"
            "稳3-4所 匹配院校\n"
            "保2-3所 兜底选择\n\n"
            "群里有各个学校的学长学姐，可以帮你参考定位，需要的dd！"
        ),
        "subtitle": "三步定位法找到你的梦校",
        "points": ["往届去向参考", "排名匹配度", "科研竞赛加分", "冲稳保策略"],
        "cover_style": "dark",
    },
    {
        "title": "预推免捡漏秘籍",
        "content": (
            "夏令营没拿到满意offer？别慌，预推免才是捡漏的最佳时机！\n\n"
            "为什么预推免更容易上岸：\n"
            "- 大佬们已经锁定offer，竞争变小\n"
            "- 很多学校预推免名额比夏令营还多\n"
            "- 面试流程更简单，有的甚至只有电话面\n\n"
            "捡漏重点盯这些：\n"
            "- 985的冷门专业/交叉学科\n"
            "- 刚拿到博士点的新项目\n"
            "- 往年招不满的院校\n\n"
            "我们群每天都在更新预推免信息，比别人快一步知道名额，想进的dd我拉你！"
        ),
        "subtitle": "夏令营失利？预推免翻盘攻略",
        "points": ["预推免优势分析", "捡漏院校清单", "面试简化技巧", "信息差破局"],
        "cover_style": "warm",
    },
    {
        "title": "保研搭子蹲一个",
        "content": (
            "一个人准备保研真的太焦虑了。\n\n"
            "信息不对称、没人商量、不知道自己的定位准不准...\n\n"
            "我们建了个保研互助群，目前已经有200+人：\n"
            "- 每天更新各校夏令营/预推免通知\n"
            "- 已经上岸的学长学姐在线答疑\n"
            "- 面试真题、文书模板免费共享\n"
            "- 同届保研er互相打气、模拟面试\n\n"
            "群里氛围超好，不是那种卖课的机构群，就是纯学生互助。\n"
            "需要的dd我拉你进群，一起上岸！"
        ),
        "subtitle": "200+人保研互助群等你加入",
        "points": ["招生信息每日更新", "上岸学长答疑", "文书模板共享", "模拟面试搭子"],
        "cover_style": "fresh",
    },
]


def publish_note(note, account, port):
    payload = {**note, "account": account, "port": port, "auto_publish": True}
    resp = requests.post(API, json=payload, timeout=10)
    if resp.status_code == 200:
        data = resp.json()
        print(f"  [{account}] OK {note['title']} - task_id={data['task_id']}")
        return data["task_id"]
    else:
        print(f"  [{account}] FAIL {note['title']} - {resp.status_code} {resp.text[:100]}")
        return None


def main():
    accounts = [("account_a", 9222), ("account_b", 9223)]
    total = 0

    for i, note in enumerate(NOTES):
        acc_name, port = accounts[i % 2]
        print(f"\n[{i+1}/5] Publishing: {note['title']} -> {acc_name}")
        tid = publish_note(note, acc_name, port)
        if tid:
            total += 1
        if i < len(NOTES) - 1:
            wait = random.randint(30, 60)
            print(f"  Waiting {wait}s...")
            time.sleep(wait)

    print(f"\n{'='*50}")
    print(f"Done! Published {total}/5 notes.")
    print(f"Check http://127.0.0.1:8000/tasks for progress")


if __name__ == "__main__":
    main()

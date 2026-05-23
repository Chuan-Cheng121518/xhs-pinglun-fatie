"""Central configuration for XHS Dashboard."""
import os

# Paths
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
XHS_DASHBOARD_DIR = os.path.dirname(BACKEND_DIR)
PROJECT_ROOT = os.path.dirname(XHS_DASHBOARD_DIR)
DATA_DIR = os.path.join(XHS_DASHBOARD_DIR, "data")
COVERS_DIR = os.path.join(DATA_DIR, "covers")
DB_PATH = os.path.join(DATA_DIR, "xhs_dashboard.db")

CDP_SCRIPTS_DIR = os.path.join(
    os.environ["LOCALAPPDATA"],
    "Programs", "Python", "Python312", "Lib", "site-packages", "scripts"
)
USER_SCRIPTS_DIR = os.path.join(PROJECT_ROOT, "deepseek 10r", ".claude", "scripts")

# State files (shared with CLI scripts)
DUAL_STATE_FILE = os.path.join(USER_SCRIPTS_DIR, ".xhs_dual_comment_state.json")
SINGLE_STATE_FILE = os.path.join(USER_SCRIPTS_DIR, ".xhs_comment_state.json")
STYLE_STATE_FILE = os.path.join(USER_SCRIPTS_DIR, ".xhs_cover_style_state.json")

# Account config
ACCOUNTS = {
    "account_a": {"port": 9222, "label": "Account A"},
    "account_b": {"port": 9223, "label": "Account B"},
}

# Defaults
DEFAULT_MAX_COMMENTS = 40
DEFAULT_DELAY = 40
DEFAULT_MAX_AGE = 14
DEFAULT_PORT = 9222

# Default comment templates (from xhs_dual_comment.py)
DEFAULT_TEMPLATES = [
    "保研er看过来！这里有个交流群，都是已经上岸的学长学姐在分享经验，需要的dd我拉你进群~",
    "还有没有在准备保研的小伙伴？我们建了个互助群，可以一起刷题分享信息，需要的话私我进群！",
    "最近群里有好几个夏令营上岸的学长分享经验，有没有想进群一起交流的，dd我拉你！",
    "保研路上的小伙伴来集合！群里每天更新招生信息，需要的dd我进群一起蹲~",
    "有没有和我一样的保研边缘人...拉了个群大家互相打气，要进的滴滴我",
    "求问保研面试怎么准备？我们群里有学长整理了面试真题，需要的可以私我拉你进群",
    "看到好多人在问夏令营的事，我们群里有过来人专门答疑，想进的dd我！",
    "保研群招新！里面有去年上岸清华北大的大佬，需要的私信我拉你进群一起交流~",
    "一个人准备保研太焦虑了，建了个群大家互相监督交流，要进的滴滴我拉你！",
    "正在准备预推免的小伙伴，一起进群交流呀~群里有往年的面经资料，dd我进群",
    "有没有人也在等九推名额的？一起进群交流下信息，需要的dd我拉你！",
    "群里有刚拿了夏令营offer的学长在免费答疑，保研er快来一起交流，私信我拉群~",
    "刚整理了今年夏令营的最新时间线，放在我们群里了，需要的宝子dd我进群自取！",
    "保研定位求助！建了个群大家可以帮忙参考定位选校，想进的戳我拉你~",
    "蹲一个保研交流搭子！我们的群已经200+人了，每天都有干货分享，dd进群~",
]

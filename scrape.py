import asyncio
import csv
import os
import re
from datetime import datetime, timedelta
from playwright.async_api import async_playwright

# ============ 配置 ============
URL_POWER = "https://y.qq.com/tmead/promotion/h5/powering/1793152992875?_hidehd=1&_miniplayer=1&adtag=share_task&singerId=6665073&p_share=w2pZEizuC5V-xTHRIivoTwD_5f_DMRfGNgTtS7isP_4&hosteuin=oiEqow6FoiCA7n**&ADTAG=wxfshare"
URL_TEAM = "https://y.qq.com/tmead/promotion/h5/team-activity/detail?_hidehd=1&_miniplayer=1&adtag=ccsszd&singerId=6665073&activityId=17950803893335&searchid=126207998870504291,&hosteuin=7wEPNKcz7ioi&ADTAG=wxfshare"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "power_data.csv")

# ============ 抓取与存储 ============
def parse_num(text):
    if not text: return None
    m = re.search(r"[\d,]+", str(text))
    return int(m.group(0).replace(",", "")) if m else None

async def scrape_team(page):
    """抓取团建电力值 和 本团今日心动人数"""
    result = {"团建电力值": None, "心动人数": None}
    max_retries = 5

    for attempt in range(max_retries):
        try:
            print(f"🎯 第 {attempt + 1}/{max_retries} 次尝试抓取团建电力与心动...")
            await page.goto(URL_TEAM, wait_until="domcontentloaded", timeout=90000)
            try:
                await page.wait_for_selector("body", timeout=15000)
            except:
                pass
            await page.wait_for_timeout(3000)

            try:
                body_text = await page.locator("body").inner_text()

                # 1. 抓取团建电力值
                matches = re.findall(r"(\d{1,3}(?:,\d{3})+)\s*/\s*(\d{1,3}(?:,\d{3})+)", body_text)
                if matches:
                    best = max(matches, key=lambda x: int(x[0].replace(",", "")))
                    result["团建电力值"] = int(best[0].replace(",", ""))
                else:
                    team_match = re.search(r"团建电力[^\d]*([\d,]+)", body_text)
                    if team_match:
                        result["团建电力值"] = int(team_match.group(1).replace(",", ""))

                # 2. 抓取心动人数 (匹配 "524人" 或 "本团今日心动")
                # 方案A：找 "XXX人 本团今日心动"
                heart_match = re.search(r"([\d,]+)\s*人\s*本团今日心动", body_text)
                if heart_match:
                    result["心动人数"] = int(heart_match.group(1).replace(",", ""))
                else:
                    # 方案B：直接找 "本团今日心动" 后面的数字
                    heart_match2 = re.search(r"本团今日心动[^\d]*([\d,]+)", body_text)
                    if heart_match2:
                         result["心动人数"] = int(heart_match2.group(1).replace(",", ""))
                    else:
                        # 方案C：实在找不到，尝试找整个页面最大的非电力的单独数字（备用）
                        # 仅作兜底，如果前面都失效了可以看看
                        pass

            except Exception as parse_e:
                print(f"  解析异常: {parse_e}")

            if result["团建电力值"] is not None and result["心动人数"] is not None:
                print(f"✅ 抓取成功！团建电力值: {result['团建电力值']}, 心动人数: {result['心动人数']}")
                return result
            else:
                print(f"⚠️ 第 {attempt + 1} 次抓取数据不完整，准备重试...")
                await page.reload()
                await page.wait_for_timeout(10000)

        except Exception as e:
            print(f"⚠️ 第 {attempt + 1} 次抓取异常: {e}")
            await page.wait_for_timeout(10000)

    return result

async def scrape_power(page):
    result = {"总电力值": None, "发电总人数": None}
    max_retries = 5

    for attempt in range(max_retries):
        try:
            print(f"🎯 第 {attempt + 1}/{max_retries} 次尝试抓取电力及人数...")
            await page.goto(URL_POWER, wait_until="domcontentloaded", timeout=90000)
            try:
                await page.wait_for_selector("body", timeout=15000)
            except:
                pass
            await page.wait_for_timeout(4000)

            try:
                body_text = await page.locator("body").inner_text()
                nums = re.findall(r"\d{1,3}(?:,\d{3})+", body_text)
                if nums:
                    result["总电力值"] = max(int(n.replace(",", "")) for n in nums)

                people_matches = re.search(r"发电总人数\s*([\d,]+)", body_text)
                if people_matches:
                    result["发电总人数"] = int(people_matches.group(1).replace(",", ""))
                else:
                    participate_matches = re.search(r"参与.*?([\d,]+)", body_text)
                    if participate_matches:
                        result["发电总人数"] = int(participate_matches.group(1).replace(",", ""))
            except Exception as parse_e:
                pass

            if result["总电力值"] is not None:
                print(f"✅ 成功！总电力: {result['总电力值']}, 发电总人数: {result['发电总人数']}")
                return result
            else:
                print(f"⚠️ 第 {attempt + 1} 次抓取异常，准备重试...")
                await page.reload()
                await page.wait_for_timeout(10000)

        except Exception as e:
            print(f"⚠️ 第 {attempt + 1} 次抓取总电力异常: {e}")
            await page.wait_for_timeout(10000)

    return result

def load_all_rows():
    if not os.path.exists(CSV_FILE): return [], []
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with open(CSV_FILE, "r", encoding=enc, newline="") as f:
                content = list(csv.reader(f))
            return content[0], content[1:]
        except:
            continue
    return [], []

def get_prev_hour_record(curr_dt, all_rows):
    def fmt_no_pad(dt_obj):
        return f"{dt_obj.year}/{dt_obj.month}/{dt_obj.day} {dt_obj.hour}"

    for i in range(1, 26):
        prev_hour_dt = curr_dt - timedelta(hours=i)
        prev_hour_str = fmt_no_pad(prev_hour_dt)

        for row in reversed(all_rows):
            if not row or len(row) < 9: # 注意这里改成了9，因为新格式是9列
                continue
            if row[0].startswith(prev_hour_str):
                return row
    return None

def append_csv(row_dict):
    file_exists = os.path.exists(CSV_FILE)
    header, all_rows = load_all_rows()
    curr_dt = datetime.strptime(row_dict["时间"], "%Y-%m-%d %H:%M:%S")

    if curr_dt.minute >= 50:
        curr_dt = curr_dt + timedelta(minutes=(60 - curr_dt.minute))

    formatted_time = f"{curr_dt.year}/{curr_dt.month}/{curr_dt.day} {curr_dt.hour:02d}:{curr_dt.minute:02d}"
    prev_row = get_prev_hour_record(curr_dt, all_rows)

    def calc_delta(curr_val, col_idx):
        if curr_val is None: return ""
        if prev_row is None: return ""
        try:
            prev_val_str = prev_row[col_idx]
            if prev_val_str == "" or prev_val_str is None: return ""
            return int(curr_val) - int(prev_val_str)
        except:
            return ""

    # 原有字段的计算
    total_delta = calc_delta(row_dict.get("总电力值"), 6)
    people_delta = calc_delta(row_dict.get("发电总人数"), 8)
    team_delta = calc_delta(row_dict.get("团建电力值"), 4)
    # 新增：心动增幅的计算
    heart_delta = calc_delta(row_dict.get("心动人数"), 2)

    # 重点：重写 row 列表，严格按照前端需要的 9 列格式排列
    row = [
        formatted_time,                            # 0: 时间
        row_dict.get("心动人数") or "",            # 1: 心动人数 (前端字段 heart)
        heart_delta,                               # 2: 心动增幅 (前端字段 heartDelta)
        row_dict.get("团建电力值") or "",          # 3: 团建电力值 (前端字段 power)
        team_delta,                                # 4: 团建电力值增幅 (前端字段 powerDelta)
        row_dict.get("总电力值") or "",            # 5: 总电力值 (前端字段 totalPower)
        total_delta,                               # 6: 总电增幅 (前端字段 totalDelta)
        row_dict.get("发电总人数") or "",          # 7: 发电总人数 (前端字段 people)
        people_delta                               # 8: 人数增幅 (前端字段 peopleDelta)
    ]

    with open(CSV_FILE, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            # 这里保持与前端代码完美对应的表头
            writer.writerow(
                ["时间", "心动人数", "心动增幅", "团建电力值", "电力值增幅", "总电力值", "总电增幅", "发电总人数", "人数增幅"])
        writer.writerow(row)
    print(f"✅ [{formatted_time}] 写入完成。\n")

async def run_once():
    now_bj = datetime.now() + timedelta(hours=8)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
        context = await browser.new_context(
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
            viewport={"width": 390, "height": 844}, is_mobile=True, locale="zh-CN", timezone_id="Asia/Shanghai"
        )
        page = await context.new_page()

        data = {"时间": now_bj.strftime("%Y-%m-%d %H:%M:%S")}

        # 从团建页面抓取 团建电力值 和 心动人数
        team = await scrape_team(page)
        data["团建电力值"] = team["团建电力值"]
        data["心动人数"] = team["心动人数"]

        # 从主页面抓取 总电力值和总人数
        pwr = await scrape_power(page)
        data["总电力值"] = pwr["总电力值"]
        data["发电总人数"] = pwr["发电总人数"]

        await browser.close()

    if data["总电力值"] is None and data["团建电力值"] is None:
        print("❌ 抓取失败：总电力值和团建电力值均为空。")
        return

    append_csv(data)

if __name__ == "__main__":
    asyncio.run(run_once())
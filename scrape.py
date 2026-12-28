import asyncio asyncio
导入 csv csv
导入 os os
导入 re re
from datetime import datetime, timedelta datetime import datetime, timedelta
from playwright.async_api import async_playwright playwright.async_api import async_playwright

# ============ 配置 ============
URL_POWER = "https://y.qq.com/tmead/promotion/h5/powering/1793152992875?_hidehd=1&_miniplayer=1&adtag=share_task&singerId=6665073&p_share=w2pZEizuC5V-xTHRIivoTwD_5f_DMRfGNgTtS7isP_4&hosteuin=oiEqow6FoiCA7n**&ADTAG=wxfshare""https://y.qq.com/tmead/promotion/h5/powering/1793152992875?_hidehd=1&_miniplayer=1&adtag=share_task&singerId=6665073&p_share=w2pZEizuC5V-xTHRIivoTwD_5f_DMRfGNgTtS7isP_4&hosteuin=oiEqow6FoiCA7n**&ADTAG=wxfshare"

# 【已更新】你提供的最新团建链接
URL_TEAM = "https://y.qq.com/tmead/promotion/h5/team-activity/detail?_hidehd=1&_miniplayer=1&adtag=ccsszd&singerId=6665073&activityId=17983754836559&searchid=761938442907626,&hosteuin=7wEPNKcz7ioi&ADTAG=wxfshare"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))path.dirname(os.path.abspath(__file__))
CSV_FILE = os.path.join(BASE_DIR, "power_data.csv")path.join(BASE_DIR, "power_data.csv")


异步函数 scrape_team(page): def scrape_team(page):
    “抓取团建电力值 和 本团今日心动人数（全都要）”"""抓取团建电力值 和 本团今日心动人数 (全都要)"""
    result = {"团建电力值": None, "心动人数": None}{"团建电力值": None, "心动人数": None}
    最大重试次数 = 55

    for attempt in range(max_retries):for attempt in range(max_retries):
        try:try:
            print(f"🎯 [团建] 第 {attempt + 1}/{max_retries} 次尝试抓取...")print(f"🎯 [团建] 第 {attempt + 1}/{max_retries} 次尝试抓取...")
            await page.goto(URL_TEAM, wait_until="networkidle", timeout=90000)await page.goto(URL_TEAM, wait_until="networkidle", timeout=90000)

            尝试：try:
                等待页面选择器“body”，超时15000await page.wait_for_selector("body", timeout=15000)
            except Exception:except Exception:
                通过pass

            # 死等：必须同时看到“团建电力”格式和“心动”字样# 死等：必须同时看到“团建电力”格式和“心动”字样
            尝试：try:
                等待页面函数await page.wait_for_function(
                    """() => {"""() => {
                        const body = document.body ? document.body.innerText : '';
                        if (!body) return false;
                        const hasTeamPower = /\\d{1,3}(?:,\\d{3})+\\s*\\/\\s*\\d{1,3}(?:,\\d{3})+/.test(body);
                        const hasHeart = /([\\d,]+)\\s*人/.test(body) || /心动[^\\d]*([\\d,]+)/.test(body);
                        return hasTeamPower && hasHeart;
                    }""",
                    timeout=20000,
                )
            except Exception:
                print("⚠️ [团建] 等待页面数据特征超时，可能没加载出来...")

            body_text = await page.locator("body").inner_text()

            # 1. 提取团建电力值
            matches = re.findall(r"(\d{1,3}(?:,\d{3})+)\s*/\s*(\d{1,3}(?:,\d{3})+)", body_text)
            if matches:
                best = max(matches, key=lambda x: int(x[0].replace(",", "")))
                result["团建电力值"] = int(best[0].replace(",", ""))

            # 2. 提取心动人数
            heart_match = re.search(r"([\d,]+)\s*人\s*本团今日心动", body_text)
            if not heart_match:
                heart_match = re.search(r"本团今日心动[^\d]*([\d,]+)", body_text)
            if not heart_match:
                heart_match = re.search(r"心动人数[^\d]*([\d,]+)", body_text)
            if not heart_match:
                heart_section = re.search(r"心动(.{0,50})", body_text, re.DOTALL)
                if heart_section:
                    nums = re.findall(r"\d{1,3}(?:,\d{3})+", heart_section.group(1))
                    if nums:
                        result["心动人数"] = int(nums[0].replace(",", ""))

            if heart_match and result["心动人数"] is None:
                result["心动人数"] = int(heart_match.group(1).replace(",", ""))

            # 🚨 严格校验：必须两个都抓到才算成功
            if result["团建电力值"] is not None and result["心动人数"] is not None:
                print(f"✅ [团建] 完美抓齐！团建电力值: {result['团建电力值']}, 心动人数: {result['心动人数']}")
                return result
            else:
                print(
                    f"⚠️ [团建] 抓取不完整 (电力:{result['团建电力值']}, 心动:{result['心动人数']})。页面内容片段: {body_text[:80].replace(chr(10), ' ')}...")
                await page.reload(wait_until="networkidle")
                await page.wait_for_timeout((attempt + 1) * 2000)

        except Exception as e:
            print(f"⚠️ [团建] 第 {attempt + 1} 次异常: {e}")
            await page.wait_for_timeout((attempt + 1) * 2000)

    return result


async def scrape_power(page):
    """抓取总电力值 和 发电总人数 (全都要)"""
    result = {"总电力值": None, "发电总人数": None}
    max_retries = 5

    for attempt in range(max_retries):
        try:
            print(f"🎯 [总电力] 第 {attempt + 1}/{max_retries} 次尝试抓取...")
            await page.goto(URL_POWER, wait_until="networkidle", timeout=90000)

            try:
                await page.wait_for_selector("body", timeout=15000)
            except Exception:
                pass

            # 死等：必须同时看到“发电总人数”和 千分位大数字
            try:
                await page.wait_for_function(
                    """() => {
                        const body = document.body ? document.body.innerText : '';
                        if (!body) return false;
                        const hasPeople = /发电总人数[^\\d]*([\\d,]+)/.test(body) || /参与人数[^\\d]*([\\d,]+)/.test(body);
                        const hasBigNum = /\\d{1,3}(?:,\\d{3})+/.test(body);
                        return hasPeople && hasBigNum;
                    }""",
                    timeout=20000,
                )
            except Exception:
                print("⚠️ [总电力] 等待页面数据特征超时，可能没加载出来...")

            body_text = await page.locator("body").inner_text()

            # 1. 提取总电力值
            nums = re.findall(r"\d{1,3}(?:,\d{3})+", body_text)
            if nums:
                result["总电力值"] = max(int(n.replace(",", "")) for n in nums)

            # 2. 提取发电总人数
            people_match = re.search(r"发电总人数\s*([\d,]+)", body_text)
            if not people_match:
                people_match = re.search(r"参与.*?([\d,]+)", body_text)
            if not people_match:
                people_match = re.search(r"人数[^\d]*([\d,]+)", body_text)

            if people_match:
                result["发电总人数"] = int(people_match.group(1).replace(",", ""))

            # 🚨 严格校验：必须两个都抓到才算成功
            if result["总电力值"] is not None and result["发电总人数"] is not None:
                print(f"✅ [总电力] 完美抓齐！总电力: {result['总电力值']}, 发电总人数: {result['发电总人数']}")
                return result
            else:
                print(
                    f"⚠️ [总电力] 抓取不完整 (电力:{result['总电力值']}, 人数:{result['发电总人数']})。页面内容片段: {body_text[:80].replace(chr(10), ' ')}...")
                await page.reload(wait_until="networkidle")
                await page.wait_for_timeout((attempt + 1) * 2000)

        except Exception as e:
            print(f"⚠️ [总电力] 第 {attempt + 1} 次异常: {e}")
            await page.wait_for_timeout((attempt + 1) * 2000)

    return result


def load_all_rows():
    if not os.path.exists(CSV_FILE):
        return [], []
    for enc in ("utf-8-sig", "utf-8", "gbk", "gb18030"):
        try:
            with open(CSV_FILE, "r", encoding=enc, newline="") as f:
                content = list(csv.reader(f))
            return content[0], content[1:]
        except Exception:
            continue
    return [], []


def get_prev_hour_record(curr_dt, all_rows):
    def fmt_no_pad(dt_obj):
        return f"{dt_obj.year}/{dt_obj.month}/{dt_obj.day} {dt_obj.hour}"

    for i in range(1, 26):
        prev_hour_dt = curr_dt - timedelta(hours=i)
        prev_hour_str = fmt_no_pad(prev_hour_dt)

        for row in reversed(all_rows):
            if not row or len(row) < 9:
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
        except Exception:
            return ""

    heart_delta = calc_delta(row_dict.get("心动人数"), 1)
    team_delta = calc_delta(row_dict.get("团建电力值"), 3)
    total_delta = calc_delta(row_dict.get("总电力值"), 5)
    people_delta = calc_delta(row_dict.get("发电总人数"), 7)

    # 严格判断是否为 None，防止 0 被判定为空
    row = [
        formatted_time,
        row_dict.get("心动人数") if row_dict.get("心动人数") is not None else "",
        heart_delta,
        row_dict.get("团建电力值") if row_dict.get("团建电力值") is not None else "",
        team_delta,
        row_dict.get("总电力值") if row_dict.get("总电力值") is not None else "",
        total_delta,
        row_dict.get("发电总人数") if row_dict.get("发电总人数") is not None else "",
        people_delta,
    ]

    with open(CSV_FILE, "a", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(
                ["时间", "心动人数", "增幅", "团建电力值", "增幅", "总电力值", "增幅", "发电总人数", "增幅"]
            )
        writer.writerow(row)
    print(f"✅ [{formatted_time}] 写入完成。\n")


async def run_once():
    now_bj = datetime.now() + timedelta(hours=8)

    # 【终极保险】最多尝试 3 个整轮（如果第一轮有数据没抓到，重新开浏览器从头抓）
    max_global_rounds = 3
    final_data = {}

    for global_round in range(max_global_rounds):
        print(f"\n================ 开始第 {global_round + 1}/{max_global_rounds} 轮全局抓取 ================")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-dev-shm-usage"])

            context = await browser.new_context(
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1",
                viewport={"width": 390, "height": 844},
                is_mobile=True,
                locale="zh-CN",
                timezone_id="Asia/Shanghai",
            )
            page = await context.new_page()

            # 注意：这里每次重新抓，时间都用当前时间
            data = {"时间": (datetime.now() + timedelta(hours=8)).strftime("%Y-%m-%d %H:%M:%S")}

            team = await scrape_team(page)
            data["团建电力值"] = team["团建电力值"]
            data["心动人数"] = team["心动人数"]

            pwr = await scrape_power(page)
            data["总电力值"] = pwr["总电力值"]
            data["发电总人数"] = pwr["发电总人数"]

            await browser.close()

        # 检查这轮是否全抓齐了
        if any(v is None for v in [data["团建电力值"], data["心动人数"], data["总电力值"], data["发电总人数"]]):
            print(f"❌ 第 {global_round + 1} 轮未抓齐，数据缺失: {data}")
            print("🔄 准备重新开启浏览器，进行下一轮尝试...")
            # 全局重试前先休息 5 秒
            await asyncio.sleep(5)
            continue
        else:
            # 全抓齐了！跳出循环
            print("🎉 恭喜！所有数据均已成功抓齐！")
            final_data = data
            break

    # 只有所有数据全部齐了，才会写入 CSV
    if final_data:
        append_csv(final_data)
    else:
        print(f"❌ 经过 {max_global_rounds} 轮全局重试，依然存在漏抓，本次放弃写入以避免污染数据。")


if __name__ == "__main__":
    asyncio.run(run_once())

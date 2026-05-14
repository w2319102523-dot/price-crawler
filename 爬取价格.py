import requests
import pandas as pd
from datetime import datetime
import time
import random
from playwright.sync_api import sync_playwright

# ================= 配置区 =================
# SMM 产品 ID 映射表 (19个)
SMM_MAP = {
    "202302120098": "铁精粉", "201102250293": "电解铜", "201102250311": "A00铝",
    "201102250008": "1#锡", "201102250059": "碳酸锂", "202506260003": "高碳铬铁",
    "201308090018": "仲钨酸铵", "202107140003": "钼铁", "201102250546": "1#锑锭",
    "201102250375": "电解钴", "201102250162": "镨钕氧化物", "202212260001": "碳酸锆",
    "201102250115": "1#镍", "202405200007": "酸级萤石精粉", "202005210038": "鳞片石墨",
    "202410290003": "氯化钾", "202005210005": "磷矿石", "202202224003": "WTI原油",
    "202303140005": "动力煤末煤"
}

def get_smm_data():
    """模块1: 抓取SMM的19个产品价格"""
    print("\n>>> [1/3] 开始采集 SMM 数据 (API方式)...")
    results = []
    headers = {"User-Agent": "Mozilla/5.0"}
    today = datetime.now().strftime("%Y-%m-%d")
    
    for pid, name in SMM_MAP.items():
        try:
            # 抓取最近两周的数据确保覆盖最新更新
            api_url = f"https://hq.smm.cn/ajax/spot/history/{pid}/2026-03-01/{today}"
            resp = requests.get(api_url, headers=headers, timeout=10)
            data = resp.json()
            if data.get("data"):
                latest = data["data"][-1]
                results.append({
                    "日期": latest["renew_date"],
                    "产品名称": name,
                    "均价": latest["average_show"],
                    "单位": "见官网",
                    "来源": "SMM"
                })
                print(f"  [OK] {name}: {latest['average_show']}")
            time.sleep(random.uniform(0.3, 0.7))
        except Exception as e:
            print(f"  [Error] SMM ID {pid} 失败: {e}")
    return results

def get_playwright_data():
    """模块2&3: 抓取铀和天然气 (硬核稳定版)"""
    results = []
    print("\n>>> 模块切换，正在清理环境...")
    time.sleep(2)
    
    with sync_playwright() as p:
        # headless=False 保持可见，能极大降低被反爬识别的概率
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # --- 聚金数据: 铀 ---
        try:
            print(">>> [2/3] 正在尝试打开聚金数据(铀)...")
            page.goto("https://www.jujindata.com/commodity/detail/uranium-us", timeout=60000, wait_until="networkidle")
            
            # 关键改进：等待表格 ID 出现
            page.wait_for_selector("#tablerecent", timeout=30000)
            
            # 再次改进：死等第一行数据格子的文本不为空
            # 这样可以防止 DataTables 插件还没填数就被我们抓了
            print(">>> 等待数据填充到表格...")
            page.wait_for_function(
                '() => document.querySelector("#tablerecent tbody tr td:nth-child(3)")?.innerText.length > 1'
            )
            
            # 定位数据行 (使用 ID 更加精准)
            row = page.locator("#tablerecent tbody tr").first
            cols = row.locator("td").all_text_contents()
            
            # 清洗数据
            clean_cols = [c.strip() for c in cols]
            
            if len(clean_cols) >= 3:
                results.append({
                    "日期": clean_cols[1], "产品名称": "铀 (Uranium)",
                    "均价": clean_cols[2], "单位": clean_cols[3], "来源": "聚金数据"
                })
                print(f"  [OK] 铀: {clean_cols[2]}")
            else:
                print(f"  [Warning] 抓到了行，但列数不足! 实际内容: {clean_cols}")
                
        except Exception as e:
            print(f"  [Error] 铀模块发生错误: {e}")
            page.screenshot(path="outputs/err_uranium_final.png")

        # --- 金投网: 天然气 ---
        print("\n>>> [3/3] 正在跳转金投网...")
        try:
            # 同样的逻辑：先找链接
            page.goto("https://www.cngold.org/tianranqi/index.html", timeout=60000)
            target_link = page.get_by_text("今日液化天然气最新价格查询").first
            article_url = target_link.get_attribute("href")
            
            full_url = "https:" + article_url if article_url.startswith("//") else article_url
            page.goto(full_url, timeout=60000)
            
            page.wait_for_selector("table", timeout=20000)
            # 关键词过滤行
            target_row = page.get_by_role("row").filter(has_text="LNG下游接货价").first
            cols = target_row.locator("td").all_text_contents()
            
            if len(cols) >= 3:
                results.append({
                    "日期": cols[-1].strip(), "产品名称": "LNG下游接货价",
                    "均价": cols[2].strip(), "单位": cols[3].strip(), "来源": "金投网"
                })
                print(f"  [OK] 天然气: {cols[2].strip()}")
            else:
                print(f"  [Warning] 天然气详情页表格匹配失败")
        except Exception as e:
            print(f"  [Error] 天然气模块失败: {e}")

        browser.close()
    return results

def main():
    # 1. 汇总所有数据
    data_smm = get_smm_data()
    data_pw = get_playwright_data()
    final_list = data_smm + data_pw
    
    # 2. 导出到 Excel
    if final_list:
        df = pd.DataFrame(final_list)
        # 整理列顺序
        df = df[["日期", "产品名称", "均价", "单位", "来源"]]
        filename = f"outputs/大宗商品价格采集_{datetime.now().strftime('%Y%m%d')}.xlsx"
        df.to_excel(filename, index=False)
        print(f"\n✨ ✨ ✨ 全部采集完成！文件保存在: {filename}")
    else:
        print("\n❌ 遗憾，未能抓取到任何数据。")

if __name__ == "__main__":
    main()

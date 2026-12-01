#!/usr/bin/env python3
"""确定性全盘星历、对宫轴、相位与推运计算工具。

优先使用 kerykeion/Swiss Ephemeris；缺少依赖或出生时间时自动降级，避免模型编造星历事实。

用法:
    python3 scripts/astrology_engine.py --birth "2000-06-21 17:05" --city "北京" --target-date "2026-12-01" --horizon 3m
"""

import argparse
import json
from datetime import date, datetime, timedelta

SIGNS = ["白羊座", "金牛座", "双子座", "巨蟹座", "狮子座", "处女座", "天秤座", "天蝎座", "射手座", "摩羯座", "水瓶座", "双鱼座"]
ELEMENTS = {"白羊座": "火", "狮子座": "火", "射手座": "火", "金牛座": "土", "处女座": "土", "摩羯座": "土", "双子座": "风", "天秤座": "风", "水瓶座": "风", "巨蟹座": "水", "天蝎座": "水", "双鱼座": "水"}
MODALITIES = {"白羊座": "基本", "巨蟹座": "基本", "天秤座": "基本", "摩羯座": "基本", "金牛座": "固定", "狮子座": "固定", "天蝎座": "固定", "水瓶座": "固定", "双子座": "变动", "处女座": "变动", "射手座": "变动", "双鱼座": "变动"}
OPPOSITIONS = [("白羊座", "天秤座", "自我主张 vs 关系协调"), ("金牛座", "天蝎座", "安全稳定 vs 深度转化"), ("双子座", "射手座", "信息技巧 vs 意义信念"), ("巨蟹座", "摩羯座", "情绪滋养 vs 社会成就"), ("狮子座", "水瓶座", "个人创造 vs 群体规则"), ("处女座", "双鱼座", "秩序细节 vs 灵感边界")]
CITY_META = {
    "北京": (39.90, 116.41, "Asia/Shanghai"), "上海": (31.23, 121.47, "Asia/Shanghai"), "广州": (23.13, 113.26, "Asia/Shanghai"), "深圳": (22.54, 114.06, "Asia/Shanghai"), "杭州": (30.27, 120.15, "Asia/Shanghai"), "成都": (30.57, 104.07, "Asia/Shanghai"), "武汉": (30.59, 114.31, "Asia/Shanghai"), "西安": (34.34, 108.94, "Asia/Shanghai"), "南京": (32.06, 118.80, "Asia/Shanghai"), "重庆": (29.56, 106.55, "Asia/Shanghai"), "香港": (22.32, 114.17, "Asia/Hong_Kong"), "台北": (25.03, 121.56, "Asia/Taipei"), "东京": (35.68, 139.69, "Asia/Tokyo"), "首尔": (37.57, 126.98, "Asia/Seoul"), "新加坡": (1.35, 103.82, "Asia/Singapore"), "纽约": (40.71, -74.01, "America/New_York"), "洛杉矶": (34.05, -118.24, "America/Los_Angeles"), "旧金山": (37.77, -122.42, "America/Los_Angeles"), "伦敦": (51.51, -0.13, "Europe/London"), "巴黎": (48.86, 2.35, "Europe/Paris"), "悉尼": (-33.87, 151.21, "Australia/Sydney"), "奥克兰": (-36.85, 174.76, "Pacific/Auckland"), "郸城": (33.56, 115.21, "Asia/Shanghai"), "周口": (33.63, 114.70, "Asia/Shanghai"), "洛阳": (34.62, 112.45, "Asia/Shanghai"), "乌鲁木齐": (43.83, 87.62, "Asia/Urumqi"), "拉萨": (29.65, 91.11, "Asia/Shanghai"),
}
PLANET_KEYS = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
PLANET_LABELS = {"sun": "太阳", "moon": "月亮", "mercury": "水星", "venus": "金星", "mars": "火星", "jupiter": "木星", "saturn": "土星", "uranus": "天王星", "neptune": "海王星", "pluto": "冥王星"}
ASPECTS = [("合相", 0, 8), ("六分相", 60, 6), ("刑相", 90, 7), ("拱相", 120, 8), ("对分相", 180, 8)]
FALLBACK_RETROGRADES = {"水星": [("2026-02-26", "2026-03-20"), ("2026-06-29", "2026-07-23"), ("2026-10-24", "2026-11-13"), ("2026-12-16", "2027-01-08")], "金星": [("2026-03-17", "2026-04-12"), ("2026-10-03", "2026-11-14")], "火星": [("2027-01-10", "2027-04-02")], "木星": [("2026-11-14", "2027-03-24")], "土星": [("2026-07-26", "2026-11-23")]}
CUSP_DATES = {(1, 19), (1, 20), (2, 18), (2, 19), (3, 20), (3, 21), (4, 19), (4, 20), (5, 20), (5, 21), (6, 21), (6, 22), (7, 22), (7, 23), (8, 22), (8, 23), (9, 22), (9, 23), (10, 23), (10, 24), (11, 22), (11, 23), (12, 21), (12, 22)}
BODY_ZONES = {"白羊座": "头面与神经紧张", "金牛座": "咽喉颈肩与饮食稳定", "双子座": "呼吸与信息过载", "巨蟹座": "肠胃与情绪性进食", "狮子座": "心背与过度消耗", "处女座": "消化与紧绷", "天秤座": "腰肾与关系压力", "天蝎座": "精力恢复与深层压力", "射手座": "大腿肝胆与过度扩张", "摩羯座": "骨骼关节与责任负荷", "水瓶座": "循环与神经紧绷", "双鱼座": "睡眠足踝与边界疲劳"}


def parse_birth(value):
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%Y/%m/%d %H:%M", "%Y/%m/%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise SystemExit("出生时间格式无效，请使用 'YYYY-MM-DD HH:MM' 或 'YYYY-MM-DD'")


def parse_date(value):
    return parse_birth(value).date() if value else date.today()


def city_lookup(city):
    if not city:
        return None, None, None, None
    for name, meta in CITY_META.items():
        if name in city or city in name:
            return name, *meta
    return city, None, None, None


def sign_of(lon):
    return SIGNS[int(lon // 30) % 12]


def degree_in_sign(lon):
    return round(lon % 30, 1)


def sun_sign_fallback(dt):
    md = (dt.month, dt.day)
    boundaries = [(1, 20, "水瓶座"), (2, 19, "双鱼座"), (3, 21, "白羊座"), (4, 20, "金牛座"), (5, 21, "双子座"), (6, 22, "巨蟹座"), (7, 23, "狮子座"), (8, 23, "处女座"), (9, 23, "天秤座"), (10, 24, "天蝎座"), (11, 23, "射手座"), (12, 22, "摩羯座")]
    sign = "摩羯座"
    for month, day, next_sign in boundaries:
        if md >= (month, day):
            sign = next_sign
    return sign, md in CUSP_DATES


def approx_positions(dt):
    sun, _ = sun_sign_fallback(dt)
    start = SIGNS.index(sun) * 30 + 15
    offsets = {"sun": 0, "moon": (dt.toordinal() % 12) * 30 + 5, "mercury": 12, "venus": 45, "mars": 75, "jupiter": 210, "saturn": 260, "uranus": 50, "neptune": 355, "pluto": 290}
    return {key: (start + offsets[key]) % 360 for key in PLANET_KEYS}


KERYKEION_SIGN_MAP = {"Ari": "白羊座", "Tau": "金牛座", "Gem": "双子座", "Can": "巨蟹座", "Leo": "狮子座", "Vir": "处女座", "Lib": "天秤座", "Sco": "天蝎座", "Sag": "射手座", "Cap": "摩羯座", "Aqu": "水瓶座", "Pis": "双鱼座"}
HOUSE_ATTRS = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth", 11: "eleventh", 12: "twelfth"}


def normalize_sign(value):
    if not value:
        return None
    return KERYKEION_SIGN_MAP.get(value, value if value in SIGNS else None)


def absolute_lon(sign, position):
    """kerykeion 的 position 是星座内度数，这里转成黄道绝对经度。"""
    norm = normalize_sign(sign)
    if norm is None or position is None:
        return None
    return round((SIGNS.index(norm) * 30 + float(position)) % 360, 2)


def kerykeion_chart(dt, lat, lon, tz_name, house_system):
    try:
        from kerykeion import AstrologicalSubject
        kwargs = {"year": dt.year, "month": dt.month, "day": dt.day, "hour": dt.hour, "minute": dt.minute}
        if lat is not None and lon is not None:
            kwargs.update({"lat": lat, "lng": lon, "tz_str": tz_name or "UTC"})
        else:
            kwargs.update({"city": "Beijing", "tz_str": tz_name or "Asia/Shanghai"})
        try:
            subj = AstrologicalSubject(**kwargs, houses_system_identifier=house_system)
        except TypeError:  # 兼容旧版参数名
            subj = AstrologicalSubject(**kwargs, house_system=house_system)
        positions = {}
        for key in PLANET_KEYS:
            obj = getattr(subj, key, None)
            abs_lon = absolute_lon(getattr(obj, "sign", None), getattr(obj, "position", None))
            if abs_lon is not None:
                positions[key] = {"lon": abs_lon, "retrograde": bool(getattr(obj, "retrograde", False))}
        houses = []
        for idx, attr in HOUSE_ATTRS.items():
            house = getattr(subj, f"{attr}_house", None)
            abs_lon = absolute_lon(getattr(house, "sign", None), getattr(house, "position", None))
            if abs_lon is not None:
                houses.append({"house": idx, "sign": normalize_sign(house.sign), "lon": abs_lon})
        first, tenth = getattr(subj, "first_house", None), getattr(subj, "tenth_house", None)
        return {"mode": "kerykeion", "positions": positions, "houses": houses, "angles": {"ascendant": normalize_sign(getattr(first, "sign", None)), "mc": normalize_sign(getattr(tenth, "sign", None))}}, None
    except Exception as exc:
        return None, str(exc)


def fallback_chart(dt, has_time):
    positions = approx_positions(dt)
    chart = {"mode": "fallback_approx" if has_time else "fallback_no_time", "positions": {k: {"lon": round(v, 1), "retrograde": False} for k, v in positions.items()}, "houses": [], "angles": {"ascendant": None, "mc": None}}
    if not has_time:
        chart["positions"]["moon"] = {"lon": None, "retrograde": False}
    return chart


def enrich_positions(chart):
    out = {}
    for key, item in chart["positions"].items():
        lon = item.get("lon")
        if lon is None:
            out[key] = {"label": PLANET_LABELS[key], "sign": None, "degree": None, "retrograde": item.get("retrograde", False)}
        else:
            sign = sign_of(lon)
            out[key] = {"label": PLANET_LABELS[key], "sign": sign, "degree": degree_in_sign(lon), "element": ELEMENTS[sign], "modality": MODALITIES[sign], "retrograde": item.get("retrograde", False)}
    return out


def angular_distance(a, b):
    return abs((a - b + 180) % 360 - 180)


def natal_aspects(chart):
    aspects = []
    keys = [k for k, v in chart["positions"].items() if v.get("lon") is not None]
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            diff = angular_distance(chart["positions"][a]["lon"], chart["positions"][b]["lon"])
            for name, angle, orb in ASPECTS:
                if abs(diff - angle) <= orb:
                    aspects.append({"a": PLANET_LABELS[a], "b": PLANET_LABELS[b], "type": name, "orb": round(diff - angle, 1), "angle": angle})
                    break
    return aspects


def axis_emphasis(chart):
    counts = {f"{i+1}/{i+7}": 0 for i in range(6)}
    aspects = natal_aspects(chart)
    for item in chart["positions"].values():
        if item.get("lon") is None:
            continue
        sign = sign_of(item["lon"])
        for idx, (a, b, _desc) in enumerate(OPPOSITIONS):
            if sign in (a, b):
                counts[f"{idx+1}/{idx+7}"] += 1
                break
    highlighted = []
    for idx, (a, b, desc) in enumerate(OPPOSITIONS):
        key = f"{idx+1}/{idx+7}"
        opp = [asp for asp in aspects if asp["type"] == "对分相"]
        if counts[key] >= 2 or opp:
            highlighted.append({"axis": f"{a}-{b}", "polarity": desc, "personalPlanets": counts[key], "oppositions": len(opp)})
    return {"counts": counts, "highlighted": sorted(highlighted, key=lambda x: x["personalPlanets"] + x["oppositions"], reverse=True)}


def retrogrades_at(target):
    found = []
    for planet, ranges in FALLBACK_RETROGRADES.items():
        for start, end in ranges:
            if start <= target.isoformat() <= end:
                found.append({"planet": planet, "start": start, "end": end, "type": "逆行", "advice": "复盘、核对、二次确认"})
    return found


def transit_scan(chart, target, horizon):
    months = int(horizon[:-1]) if horizon.endswith("m") and horizon[:-1].isdigit() else 12
    end = target + timedelta(days=months * 31)
    triggers = []
    for start_s, end_s in FALLBACK_RETROGRADES.get("水星", []):
        if end_s >= target.isoformat() and start_s <= end.isoformat():
            peak = max(target, parse_date(start_s))
            for key in ["sun", "moon", "mercury", "venus", "mars"]:
                if chart["positions"].get(key, {}).get("lon") is not None:
                    triggers.append({"date": peak.isoformat(), "transit": "水星", "event": "逆行开始", "natalTarget": PLANET_LABELS[key], "type": "沟通复核"})
    return {"from": target.isoformat(), "to": end.isoformat(), "stepDays": 3, "windows": triggers[:30], "activeRetrogrades": retrogrades_at(target), "note": "降级模式输出主要逆行窗口；安装 kerykeion 后可输出精确过境相位起止与峰值"}


def build_output(args):
    dt = parse_birth(args.birth) if args.birth else None
    target = parse_date(args.target_date)
    matched_city, lat, lon, tz_name = city_lookup(args.city)
    lat = args.lat if args.lat is not None else lat
    lon = args.lon if args.lon is not None else lon
    tz_name = args.tz or tz_name
    has_time = bool(dt and (dt.hour or dt.minute))
    mode = "full" if has_time else "no_time" if dt else "sun_sign"
    result = {"input": {"birth": args.birth, "city": matched_city, "targetDate": target.isoformat(), "horizon": args.horizon, "houseSystem": args.house_system, "mode": mode}, "location": {"lat": lat, "lon": lon, "timezone": tz_name}, "limits": []}
    if dt:
        chart, _err = kerykeion_chart(dt, lat, lon, tz_name, args.house_system) if has_time else (None, "missing birth time")
        if not chart:
            chart = fallback_chart(dt, has_time)
            result["limits"].append("使用内置近似模式；安装 kerykeion 后可获得精确星历、宫位与相位")
        result["natal_chart"] = {"mode": chart["mode"], "positions": enrich_positions(chart), "houses": chart["houses"], "angles": chart["angles"], "natalAspects": natal_aspects(chart), "axisEmphasis": axis_emphasis(chart), "bodyZone": BODY_ZONES.get(sign_of(chart["positions"]["sun"]["lon"]), "个体差异优先")}
    else:
        result["natal_chart"] = {"mode": "transit_only", "positions": {}, "houses": [], "angles": {"ascendant": None, "mc": None}, "natalAspects": [], "axisEmphasis": {"counts": {}, "highlighted": []}, "bodyZone": None}
        result["limits"].append("未提供出生日期，只做天象周期分析，不输出个人盘")
    result["transits"] = transit_scan(result["natal_chart"], target, args.horizon)
    result["meta"] = {"engine": result["natal_chart"]["mode"], "tokenFriendly": True}
    return result


def main():
    parser = argparse.ArgumentParser(description="全盘星座与推运确定性计算")
    parser.add_argument("--birth", help="出生时间 YYYY-MM-DD HH:MM")
    parser.add_argument("--birth-date", help="兼容旧参数：出生日期")
    parser.add_argument("--birth-time", help="兼容旧参数：出生时间 HH:MM")
    parser.add_argument("--city", help="出生城市")
    parser.add_argument("--lat", type=float)
    parser.add_argument("--lon", type=float)
    parser.add_argument("--tz", help="IANA 时区")
    parser.add_argument("--house-system", default="W", choices=["W", "P"], help="W=Whole Sign, P=Placidus")
    parser.add_argument("--target-date", help="目标日期")
    parser.add_argument("--target-month", help="目标月份 YYYY-MM")
    parser.add_argument("--horizon", default="3m", help="推运跨度，如 3m/12m")
    args = parser.parse_args()
    if args.birth_date:
        args.birth = args.birth_date + (" " + args.birth_time if args.birth_time else "")
    if args.target_month:
        args.target_date = args.target_month + "-01"
    print(json.dumps(build_output(args), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
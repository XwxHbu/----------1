"""查天气工具：彩云天气 v2.6 实时接口"""
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel, Field
import httpx
from app.config import settings


class WeatherArgs(BaseModel):
    region: str = Field(..., description="地区名称，如'武汉'")


WEATHER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询地区实时天气、气温、湿度、风力和日期。当用户问今天天气、适不适合打药时调用。",
        "parameters": WeatherArgs.model_json_schema(),
    },
}

# 经纬度顺序：经度, 纬度
CITY_COORDS = {
    "武汉": (114.3055, 30.5928),
    "北京": (116.4074, 39.9042),
    "上海": (121.4737, 31.2304),
    "广州": (113.2644, 23.1291),
    "成都": (104.0668, 30.5728),
    "深圳": (114.0579, 22.5431),
    "杭州": (120.1551, 30.2741),
    "南京": (118.7969, 32.0603),
    "郑州": (113.6254, 34.7466),
    "长沙": (112.9388, 28.2282),
}

SKYCON = {
    "CLEAR_DAY": "晴",
    "CLEAR_NIGHT": "晴",
    "PARTLY_CLOUDY_DAY": "多云",
    "PARTLY_CLOUDY_NIGHT": "多云",
    "CLOUDY": "阴",
    "LIGHT_HAZE": "轻度雾霾",
    "MODERATE_HAZE": "中度雾霾",
    "HEAVY_HAZE": "重度雾霾",
    "LIGHT_RAIN": "小雨",
    "MODERATE_RAIN": "中雨",
    "HEAVY_RAIN": "大雨",
    "STORM_RAIN": "暴雨",
    "FOG": "雾",
    "LIGHT_SNOW": "小雪",
    "MODERATE_SNOW": "中雪",
    "HEAVY_SNOW": "大雪",
    "STORM_SNOW": "暴雪",
    "DUST": "浮尘",
    "SAND": "沙尘",
}


async def get_weather(region: str) -> dict:
    token = settings.caiyun_token
    if not token:
        return {
            "region": region,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "error": "未配置彩云 Token，无法联网查询",
        }

    coords = CITY_COORDS.get(region)
    if not coords:
        return {
            "region": region,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "error": f"未找到地区 {region} 的坐标，请补充到 CITY_COORDS",
        }

    lon, lat = coords
    url = f"https://api.caiyunapp.com/v2.6/{token}/{lon},{lat}/realtime.json"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, params={"lang": "zh_CN", "unit": "metric"})
            resp.raise_for_status()
            data = resp.json()

        if data.get("status") != "ok":
            raise RuntimeError(data.get("error") or data.get("api_status") or "彩云返回异常")

        realtime = data["result"]["realtime"]
        sky = SKYCON.get(realtime.get("skycon", ""), realtime.get("skycon", "未知"))
        temp = realtime.get("temperature")
        humidity_raw = realtime.get("humidity")
        humidity = round(humidity_raw * 100, 1) if humidity_raw is not None else None
        wind = realtime.get("wind", {}).get("speed")

        # 联网时间：优先 server_time + 时区偏移
        server_time = data.get("server_time")
        tzshift = data.get("tzshift", 28800)
        if server_time:
            tz = timezone(timedelta(seconds=tzshift))
            net_dt = datetime.fromtimestamp(server_time, tz)
        else:
            net_dt = datetime.now()
        date_str = net_dt.strftime("%Y-%m-%d")

        advice = "湿度适中，适合喷药，避开正午高温"
        if humidity is not None and humidity > 85:
            advice = "湿度偏高，建议暂缓喷药，注意通风"
        elif wind is not None and wind > 20:
            advice = "风力较大，不建议喷药，避免药液飘散"

        return {
            "region": region,
            "date": date_str,
            "weather": sky,
            "temperature": f"{temp}℃" if temp is not None else "未知",
            "humidity": f"{humidity}%" if humidity is not None else "未知",
            "wind": f"{wind}km/h" if wind is not None else "未知",
            "advice": advice,
            "source": "彩云天气实时数据",
        }
    except Exception as e:
        return {
            "region": region,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "error": f"彩云天气查询失败：{e}",
        }
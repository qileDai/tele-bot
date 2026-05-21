from langchain_core.tools import tool
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
import httpx
import gzip
import json
from config import Config

# ============ 参数模型 ============
class BaziParams(BaseModel):
    name: str = Field(description="姓名")
    sex: int = Field(description="性别 0男 1女", ge=0, le=1)
    type: int = Field(description="历类型 0农历 1公历", ge=0, le=1)
    year: int = Field(description="出生年", ge=1900, le=2026)
    month: int = Field(description="出生月", ge=1, le=12)
    day: int = Field(description="出生日", ge=1, le=31)
    hours: int = Field(description="出生时", ge=0, le=23)
    minute: int = Field(description="出生分", ge=0, le=59)
    zhen: Optional[int] = Field(default=2, description="真太阳时 1使用 2不使用 3全球")
    province: Optional[str] = Field(default=None, description="省")
    city: Optional[str] = Field(default=None, description="市")
    lang: Optional[str] = Field(default="zh-cn", description="语言")

class FutureParams(BaseModel):
    name: str
    sex: int
    type: int
    year: int
    month: int
    day: int
    hours: int
    minute: int
    yunshi_year: int
    compute_daily: Optional[int] = 2

class NameParams(BaseModel):
    page_size: Optional[int] = 10
    namewords: Optional[int] = 3
    fix_mid_name: Optional[str] = ""

class ScoreParams(BaseModel):
    name: str

class LingqianParams(BaseModel):
    lang: Optional[str] = "zh-cn"

# ============ 通用 API 调用 ============
async def call_yuanfenju_api(endpoint: str, params: dict) -> Dict[str, Any]:
    params["api_key"] = Config.YUANFENJU_API_KEY
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{Config.YUANFENJU_BASE_URL}/{endpoint}",
            data=params,
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        if endpoint == "jingpan" and response.headers.get("Content-Encoding") == "gzip":
            decompressed = gzip.decompress(response.content)
            return json.loads(decompressed)
        return response.json()

# ============ 9个工具 ============
@tool(args_schema=BaziParams, parse_docstring=True)
async def bazi_cesuan(name: str, sex: int, type: int, year: int, month: int, day: int,
                       hours: int, minute: int, zhen: int = 2, province: str = None,
                       city: str = None, lang: str = "zh-cn") -> str:
    """八字测算工具 - 测算骨相、五行、姻缘、财运等"""
    params = {k:v for k,v in locals().items() if v is not None and k not in ("args_schema","self")}
    result = await call_yuanfenju_api("cesuan", params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=BaziParams, parse_docstring=True)
async def bazi_jingpan(name: str, sex: int, type: int, year: int, month: int, day: int,
                        hours: int, minute: int, zhen: int = 2, province: str = None,
                        city: str = None, lang: str = "zh-cn") -> str:
    """八字精盘工具 - 流年流月详细分析"""
    params = {k:v for k,v in locals().items() if v is not None and k not in ("args_schema","self")}
    params["load_mode"] = 2
    result = await call_yuanfenju_api("jingpan", params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=FutureParams, parse_docstring=True)
async def bazi_weilai(name: str, sex: int, type: int, year: int, month: int, day: int,
                       hours: int, minute: int, yunshi_year: int, compute_daily: int = 2) -> str:
    """未来运势工具"""
    params = {k:v for k,v in locals().items() if k not in ("args_schema","self")}
    result = await call_yuanfenju_api("weilai", params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=BaziParams, parse_docstring=True)
async def bazi_zwpan(name: str, sex: int, type: int, year: int, month: int, day: int,
                      hours: int, minute: int, zhen: int = 2, province: str = None,
                      city: str = None, lang: str = "zh-cn") -> str:
    """紫微排盘工具"""
    params = {k:v for k,v in locals().items() if v is not None and k not in ("args_schema","self")}
    result = await call_yuanfenju_api("zwpan", params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=NameParams, parse_docstring=True)
async def online_qiming(page_size: int = 10, namewords: int = 3, fix_mid_name: str = "") -> str:
    """在线起名工具"""
    params = {"page_size": page_size, "namewords": namewords}
    if fix_mid_name:
        params["fix_mid_name"] = fix_mid_name
    result = await call_yuanfenju_api("qiming", params)
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=ScoreParams, parse_docstring=True)
async def name_scoring(name: str) -> str:
    """姓名打分工具"""
    result = await call_yuanfenju_api("xingming", {"name": name})
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool
async def baijiaxing_query() -> str:
    """百家姓查询工具"""
    result = await call_yuanfenju_api("baijiaxing", {})
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=LingqianParams, parse_docstring=True)
async def fozu_lingqian(lang: str = "zh-cn") -> str:
    """佛祖灵签工具"""
    result = await call_yuanfenju_api("fozu", {"lang": lang})
    return json.dumps(result, ensure_ascii=False, indent=2)

@tool(args_schema=LingqianParams, parse_docstring=True)
async def yuelao_lingqian(lang: str = "zh-cn") -> str:
    """月老灵签工具"""
    result = await call_yuanfenju_api("yuelao", {"lang": lang})
    return json.dumps(result, ensure_ascii=False, indent=2)

TOOLS = [
    bazi_cesuan, bazi_jingpan, bazi_weilai, bazi_zwpan,
    online_qiming, name_scoring, baijiaxing_query,
    fozu_lingqian, yuelao_lingqian
]
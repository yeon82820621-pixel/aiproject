
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from geopy.geocoders import Nominatim
import math

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="전국 날씨 예보",
    page_icon="🌤️",
    layout="wide"
)

st.title("🌤️ 전국 날씨 예보")
st.caption("기상청 단기예보 API를 활용한 지역별 날씨 정보")

KST = ZoneInfo("Asia/Seoul")

try:
    API_KEY = st.secrets["kma_api"]
except Exception:
    st.error("API 키를 찾을 수 없습니다. Streamlit Secrets의 kma_api를 확인하세요.")
    st.stop()

# ==========================================
# 2. 전국 시도 및 시군구 데이터
# ==========================================

REGIONS = {
    "서울특별시": [
        "종로구", "중구", "용산구", "성동구", "광진구",
        "동대문구", "중랑구", "성북구", "강북구", "도봉구",
        "노원구", "은평구", "서대문구", "마포구", "양천구",
        "강서구", "구로구", "금천구", "영등포구", "동작구",
        "관악구", "서초구", "강남구", "송파구", "강동구"
    ],

    "부산광역시": [
        "중구", "서구", "동구", "영도구", "부산진구",
        "동래구", "남구", "북구", "해운대구", "사하구",
        "금정구", "강서구", "연제구", "수영구", "사상구",
        "기장군"
    ],

    "대구광역시": [
        "중구", "동구", "서구", "남구", "북구",
        "수성구", "달서구", "달성군", "군위군"
    ],

    "인천광역시": [
        "중구", "동구", "미추홀구", "연수구", "남동구",
        "부평구", "계양구", "서구", "강화군", "옹진군"
    ],

    "광주광역시": [
        "동구", "서구", "남구", "북구", "광산구"
    ],

    "대전광역시": [
        "동구", "중구", "서구", "유성구", "대덕구"
    ],

    "울산광역시": [
        "중구", "남구", "동구", "북구", "울주군"
    ],

    "세종특별자치시": [
        "세종시"
    ],

    "경기도": [
        "수원시", "성남시", "의정부시", "안양시", "부천시",
        "광명시", "평택시", "동두천시", "안산시", "고양시",
        "과천시", "구리시", "남양주시", "오산시", "시흥시",
        "군포시", "의왕시", "하남시", "용인시", "파주시",
        "이천시", "안성시", "김포시", "화성시", "광주시",
        "양주시", "포천시", "여주시", "연천군", "가평군",
        "양평군"
    ],

    "강원특별자치도": [
        "춘천시", "원주시", "강릉시", "동해시", "태백시",
        "속초시", "삼척시", "홍천군", "횡성군", "영월군",
        "평창군", "정선군", "철원군", "화천군", "양구군",
        "인제군", "고성군", "양양군"
    ],

    "충청북도": [
        "청주시", "충주시", "제천시", "보은군", "옥천군",
        "영동군", "증평군", "진천군", "괴산군", "음성군",
        "단양군"
    ],

    "충청남도": [
        "천안시", "공주시", "보령시", "아산시", "서산시",
        "논산시", "계룡시", "당진시", "금산군", "부여군",
        "서천군", "청양군", "홍성군", "예산군", "태안군"
    ],

    "전북특별자치도": [
        "전주시", "군산시", "익산시", "정읍시", "남원시",
        "김제시", "완주군", "진안군", "무주군", "장수군",
        "임실군", "순창군", "고창군", "부안군"
    ],

    "전라남도": [
        "목포시", "여수시", "순천시", "나주시", "광양시",
        "담양군", "곡성군", "구례군", "고흥군", "보성군",
        "화순군", "장흥군", "강진군", "해남군", "영암군",
        "무안군", "함평군", "영광군", "장성군", "완도군",
        "진도군", "신안군"
    ],

    "경상북도": [
        "포항시", "경주시", "김천시", "안동시", "구미시",
        "영주시", "영천시", "상주시", "문경시", "경산시",
        "의성군", "청송군", "영양군", "영덕군", "청도군",
        "고령군", "성주군", "칠곡군", "예천군", "봉화군",
        "울진군", "울릉군"
    ],

    "경상남도": [
        "창원시", "진주시", "통영시", "사천시", "김해시",
        "밀양시", "거제시", "양산시", "의령군", "함안군",
        "창녕군", "고성군", "남해군", "하동군", "산청군",
        "함양군", "거창군", "합천군"
    ],

    "제주특별자치도": [
        "제주시", "서귀포시"
    ]
}

# ==========================================
# 3. 위경도를 기상청 격자 좌표로 변환
# ==========================================

def convert_grid(lat, lon):

    RE = 6371.00877
    GRID = 5.0
    SLAT1 = 30.0
    SLAT2 = 60.0
    OLON = 126.0
    OLAT = 38.0
    XO = 43
    YO = 136

    DEGRAD = math.pi / 180.0

    re = RE / GRID
    slat1 = SLAT1 * DEGRAD
    slat2 = SLAT2 * DEGRAD
    olon = OLON * DEGRAD
    olat = OLAT * DEGRAD

    sn = math.tan(math.pi * 0.25 + slat2 * 0.5) / \
         math.tan(math.pi * 0.25 + slat1 * 0.5)

    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(sn)

    sf = math.tan(math.pi * 0.25 + slat1 * 0.5)
    sf = (sf ** sn) * math.cos(slat1) / sn

    ro = math.tan(math.pi * 0.25 + olat * 0.5)
    ro = re * sf / (ro ** sn)

    ra = math.tan(math.pi * 0.25 + lat * DEGRAD * 0.5)
    ra = re * sf / (ra ** sn)

    theta = lon * DEGRAD - olon

    if theta > math.pi:
        theta -= 2.0 * math.pi

    if theta < -math.pi:
        theta += 2.0 * math.pi

    theta *= sn

    nx = int(ra * math.sin(theta) + XO + 0.5)
    ny = int(ro - ra * math.cos(theta) + YO + 0.5)

    return nx, ny


# ==========================================
# 4. 지역 위경도 검색
# ==========================================

@st.cache_data(ttl=86400)
def get_coordinates(province, district):

    geolocator = Nominatim(
        user_agent="streamlit_kma_weather_app"
    )

    query = f"{district}, {province}, South Korea"

    location = geolocator.geocode(
        query,
        timeout=15
    )

    if location is None:
        return None

    return location.latitude, location.longitude


# ==========================================
# 5. 기상청 API 기준시각 계산
# ==========================================

def get_base_times():

    now = datetime.now(KST) - timedelta(minutes=40)

    times = [
        "2300", "2000", "1700", "1400",
        "1100", "0800", "0500", "0200"
    ]

    candidates = []

    for day_offset in range(3):

        day = now.date() - timedelta(days=day_offset)

        for t in times:

            hour = int(t[:2])

            candidate = datetime(
                day.year,
                day.month,
                day.day,
                hour,
                0,
                tzinfo=KST
            )

            if candidate <= now:
                candidates.append(candidate)

    return sorted(candidates, reverse=True)


# ==========================================
# 6. 기상청 단기예보 API 호출
# ==========================================

@st.cache_data(ttl=600)
def get_weather(nx, ny):

    url = (
        "https://apis.data.go.kr/1360000/"
        "VilageFcstInfoService_2.0/getVilageFcst"
    )

    candidates = get_base_times()

    for base in candidates:

        params = {
            "serviceKey": API_KEY,
            "numOfRows": 1000,
            "pageNo": 1,
            "dataType": "JSON",
            "base_date": base.strftime("%Y%m%d"),
            "base_time": base.strftime("%H%M"),
            "nx": nx,
            "ny": ny
        }

        try:

            response = requests.get(
                url,
                params=params,
                timeout=20
            )

            response.raise_for_status()

            data = response.json()

            header = data.get(
                "response", {}
            ).get("header", {})

            if header.get("resultCode") != "00":
                continue

            items = (
                data["response"]["body"]["items"]["item"]
            )

            if items:
                return items, base

        except Exception:
            continue

    return None, None


# ==========================================
# 7. 날씨 아이콘 및 상태
# ==========================================

def weather_status(sky, pty):

    pty = str(pty) if pty is not None else "0"
    sky = str(sky) if sky is not None else ""

    if pty == "1":
        return "🌧️ 비"

    elif pty == "2":
        return "🌨️ 비/눈"

    elif pty == "3":
        return "❄️ 눈"

    elif pty == "4":
        return "🌦️ 소나기"

    elif pty == "5":
        return "🌧️ 빗방울"

    elif pty == "6":
        return "🌨️ 빗방울/눈날림"

    elif pty == "7":
        return "❄️ 눈날림"

    if sky == "1":
        return "☀️ 맑음"

    elif sky == "3":
        return "⛅ 구름 많음"

    elif sky == "4":
        return "☁️ 흐림"

    return "🌤️ 정보 없음"


# ==========================================
# 8. 옷차림 추천
# ==========================================

def recommend_clothes(temp, pty):

    if temp is None:
        return "기온 정보 없음"

    if temp <= 0:
        result = "패딩, 두꺼운 외투, 목도리"

    elif temp <= 5:
        result = "두꺼운 코트, 니트"

    elif temp <= 10:
        result = "코트, 재킷, 따뜻한 상의"

    elif temp <= 16:
        result = "가디건, 얇은 재킷"

    elif temp <= 22:
        result = "긴팔 셔츠, 맨투맨"

    elif temp <= 27:
        result = "얇은 긴팔, 반팔"

    else:
        result = "반팔, 가벼운 옷"

    if pty not in [None, "", "0"]:
        result += " + 우산"

    return result


# ==========================================
# 9. 예보 데이터 정리
# ==========================================

def make_forecast(items):

    forecast = {}

    for item in items:

        date = item["fcstDate"]
        time = item["fcstTime"]
        category = item["category"]
        value = item["fcstValue"]

        key = (date, time)

        if key not in forecast:
            forecast[key] = {}

        forecast[key][category] = value

    return forecast


# ==========================================
# 10. 시간대별 예보 선택
# ==========================================

def find_forecast(forecast, target_date, target_hour):

    date_string = target_date.strftime("%Y%m%d")

    available = []

    for (date, time), values in forecast.items():

        if date != date_string:
            continue

        hour = int(time[:2])
        minute = int(time[2:])

        distance = abs(
            (hour * 60 + minute) - (target_hour * 60)
        )

        if distance <= 120:
            available.append(
                (distance, values, time)
            )

    if not available:
        return None

    available.sort(key=lambda x: x[0])

    return available[0][1]


# ==========================================
# 11. 화면 구성
# ==========================================

st.divider()

col1, col2 = st.columns(2)

with col1:

    province = st.selectbox(
        "📍 시·도 선택",
        list(REGIONS.keys())
    )

with col2:

    district = st.selectbox(
        "📍 시·군·구 선택",
        REGIONS[province]
    )


if st.button(
    "🔍 날씨 예보 조회하기",
    type="primary",
    use_container_width=True
):

    with st.spinner("지역 정보와 날씨를 불러오는 중입니다..."):

        coordinates = get_coordinates(
            province,
            district
        )

        if coordinates is None:

            st.error(
                "해당 지역의 좌표를 찾을 수 없습니다. "
                "잠시 후 다시 시도해 주세요."
            )

            st.stop()

        lat, lon = coordinates

        nx, ny = convert_grid(lat, lon)

        items, base_time = get_weather(nx, ny)

        if not items:

            st.error(
                "기상청 예보 자료를 가져오지 못했습니다. "
                "API 인증키, 활용 신청 상태 및 서비스 응답을 확인해 주세요."
            )

            st.stop()

        forecast = make_forecast(items)

        st.success(
            f"📍 {province} {district} 날씨 예보"
        )

        st.caption(
            f"기상청 발표 기준: "
            f"{base_time.strftime('%Y-%m-%d %H:%M')}"
        )

        now = datetime.now(KST)

        st.subheader("📅 5일 날씨 예보")

        rows = []

        time_periods = [
            ("아침", 8),
            ("정오", 12),
            ("저녁", 18)
        ]

        for day in range(5):

            target_date = (
                now.date() + timedelta(days=day)
            )

            for period, target_hour in time_periods:

                values = find_forecast(
                    forecast,
                    target_date,
                    target_hour
                )

                if values is None:

                    rows.append({
                        "날짜": target_date.strftime(
                            "%m월 %d일"
                        ),
                        "요일": [
                            "월", "화", "수", "목",
                            "금", "토", "일"
                        ][target_date.weekday()],
                        "시간대": period,
                        "기온": "자료 없음",
                        "날씨": "자료 없음",
                        "강수확률": "자료 없음",
                        "강수량": "자료 없음",
                        "습도": "자료 없음",
                        "풍속": "자료 없음",
                        "옷차림 추천": "자료 없음"
                    })

                    continue

                temp = values.get("TMP")
                sky = values.get("SKY")
                pty = values.get("PTY", "0")
                pop = values.get("POP")
                pcp = values.get("PCP")
                reh = values.get("REH")
                wsd = values.get("WSD")

                temp_value = (
                    float(temp)
                    if temp not in [None, ""]
                    else None
                )

                status = weather_status(
                    sky,
                    pty
                )

                clothes = recommend_clothes(
                    temp_value,
                    pty
                )

                rows.append({

                    "날짜": target_date.strftime(
                        "%m월 %d일"
                    ),

                    "요일": [
                        "월", "화", "수", "목",
                        "금", "토", "일"
                    ][target_date.weekday()],

                    "시간대": period,

                    "기온": (
                        f"{temp}℃"
                        if temp is not None
                        else "자료 없음"
                    ),

                    "날씨": status,

                    "강수확률": (
                        f"{pop}%"
                        if pop is not None
                        else "자료 없음"
                    ),

                    "강수량": (
                        pcp
                        if pcp is not None
                        else "자료 없음"
                    ),

                    "습도": (
                        f"{reh}%"
                        if reh is not None
                        else "자료 없음"
                    ),

                    "풍속": (
                        f"{wsd}m/s"
                        if wsd is not None
                        else "자료 없음"
                    ),

                    "옷차림 추천": clothes

                })

        df = pd.DataFrame(rows)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        st.subheader("👕 오늘의 옷차림 추천")

        today_rows = [
            row for row in rows
            if row["날짜"] == now.strftime("%m월 %d일")
        ]

        for row in today_rows:

            st.write(
                f"**{row['시간대']}** : "
                f"{row['옷차림 추천']}"
            )

        st.caption(
            "※ 옷차림 추천은 예보 기온을 기준으로 한 참고 정보입니다."
        )

        st.divider()

        st.caption(
            "자료 출처: 기상청 단기예보 조회서비스"
        )

else:

    st.info(
        "위에서 지역을 선택하고 "
        "'날씨 예보 조회하기' 버튼을 눌러주세요."
    )

    st.markdown(
        """
        ### 🌦️ 제공 기능

        - 전국 시·도 및 시·군·구 선택
        - 오늘부터 5일간 날씨 예보
        - 아침 · 정오 · 저녁 시간대별 정보
        - 기온 및 강수확률
        - 강수량, 습도, 풍속
        - 날씨 아이콘 표시
        - 기온에 따른 옷차림 추천
        """
    )

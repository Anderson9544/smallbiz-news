import base64, datetime, hashlib, html, random, re, sys, time, unicodedata, urllib.parse
from operator import ge, gt, lt
from urllib.parse import urljoin, urlparse
import feedparser, requests
from bs4 import BeautifulSoup

LT = chr(60)   # 여는 꺾쇠
GT = chr(62)   # 닫는 꺾쇠

SITE_TITLE = "오늘의 소상공인 뉴스"
SITE_DESC = "소상공인 지원금·정책자금·비용·시장 변화·위기관리 관련 최신 뉴스 모음"
# [미리보기] 링크 공유 시 대표 이미지 주소 (없으면 비워두세요)
OG_IMAGE = "https://anderson9544.github.io/smallbiz-news/sosang2.png"

# ==================== [애널리틱스] 구글 애널리틱스 설정 ====================
# [애널리틱스] 측정 ID (G-로 시작). 비워두면 애널리틱스와 개인정보 안내가 자동으로 빠집니다.
ANALYTICS_ID = "G-J988RSLCKD"
ANALYTICS_ENABLED = bool(ANALYTICS_ID)

# [개인정보] 개인정보(방문 기록) 수집 안내 문구 ON/OFF. 애널리틱스가 켜져 있을 때만 나옵니다.
PRIVACY_NOTICE_ENABLED = True
PRIVACY_NOTICE = ("이 사이트는 방문 통계 분석을 위해 구글 애널리틱스를 사용하며, 이 과정에서 쿠키가 사용되고 "
                  "접속 기기·브라우저·유입 경로 등 방문 정보가 익명으로 수집될 수 있습니다. "
                  "브라우저 설정에서 쿠키를 차단하면 수집을 거부할 수 있습니다.")
# ==========================================================================

# ==================== [큐레이션] 카카오 선물하기 큐레이션 광고 설정 ====================
# [큐레이션] 광고 전체 ON/OFF 스위치: False로 바꾸면 위/아래 광고와 안내 문구가 모두 빠집니다.
CURATION_ENABLED = False

# [큐레이션] 광고하는 제품을 바꾸려면 아래 link / image / title 세 가지를 모두 새 값으로 교체하세요.
#   link  : 카카오 큐레이터 링크 (비워두면 이 자리의 광고만 빠집니다)
#   image : 제품 이미지 주소 (https:// 로 시작). GitHub Actions에서 카카오 접속이 막히는 날이 있으니 직접 적는 것을 권장
#   title : 제품 이름 (이미지 아래 글자로 표시)
CURATION_TOP = dict(                       # 맨 위 광고
    link="https://gift-link.kakao.com/c/4B9g3si0",
    image="https://img1.kakaocdn.net/thumb/C375x375@2x.q82/?fname=https%3A%2F%2Fst.kakaocdn.net%2Fproduct%2Fgift%2Fproduct%2F20260901123606_371242c781ef4abe959176232c8becbf.png",
    title="스위프클링 유선 이불 침구청소기 오아 진드기 쇼파 침대 카페트 매트리스 러그 집먼지 UV살균 청소기 결혼 집들이선물",
)
CURATION_BOTTOM = dict(                    # 맨 아래 광고
    link="https://gift-link.kakao.com/c/9JWPz1BQ",
    image="https://img1.kakaocdn.net/thumb/C375x375@2x.q82/?fname=https%3A%2F%2Fst.kakaocdn.net%2Fproduct%2Fgift%2Fproduct%2F20260909133036_675e208cee874db3867e0a72b6a3f0f3.jpg",
    title="테리파머 [선물포장] 200g 10장 호텔수건 고중량 수건 선염 5장 세트 선물추천 수건선물세트 타올세트 타올 타월 신혼 이사",
)

# [큐레이션] 카카오 정책상 광고 밑에 반드시 넣어야 하는 안내 문구 (위/아래 광고 밑에 똑같이 들어갑니다)
CURATION_NOTICE = "이 포스팅은 선물하기 큐레이터 활동의 일환으로, 주문 발생 시 일정액의 수수료를 제공받습니다."
# ====================================================================================

# ==================== [텐핑] 텐핑 소문박스 광고 설정 ====================
# [텐핑] 광고 전체 ON/OFF 스위치: False로 바꾸면 텐핑 광고와 보안 설정 추가분이 모두 빠집니다.
TENPING_ENABLED = True
# [텐핑] 소문박스 코드의 값 (소문박스를 새로 만들면 여기만 바꾸세요)
TENPING_TOP_TYPE = "67%2be3LHzHbblsB9oLrOpWQ%3d%3d"       # 상단: 리스트형
TENPING_BOTTOM_TYPE = "1LawCE8FqKOhetXZhMopsQ%3d%3d"      # 하단: 큰 광고형
TENPING_CLIENT = "zsTeAO0h1kHbFRjC4bp7XT7lcf%2bwfENBojDg6W2G9tn2wCripspSmLvIvitvH3qX"
# [텐핑] 광고 밑에 표시되는 수익 안내 문구
TENPING_NOTICE = "이 광고를 클릭하거나 참여·구매하면 사이트 운영자에게 일정액의 수익이 제공됩니다."
# ========================================================================

# ==================== 뉴스 카테고리 설정 ====================
# quota : 이 카테고리에서 보여줄 기사 수 (전체 비율 = 10 : 20 : 10 = 1/4 : 1/2 : 1/4)
# window: 최근 며칠 이내 기사만 (키워드가 드문 카테고리는 길게)
# keywords: 검색 키워드. 맨 뒤에 새 키워드를 추가/삭제하세요. (여러 카테고리에 같은 키워드가 있으면 앞쪽 카테고리에만 적용)
CATEGORIES = [
    dict(
        name="📢 지원금 · 정책 · 창업",
        quota=10, window="when:7d",
        keywords=[
            "소상공인지원금", "소상공인정책자금", "소상공인대출", "폐업지원금", "지원금", "키오스크",
            "희망리턴패키지", "세금환급금조회", "소상공인폐업지원금", "소상공인정책자금대출",
            "소상공인경영안전자금", "서민금융지원센터", "중소기업", "개인사업자폐업신고", "청년사업지원금",
            "초기창업패키지", "k스타트업", "개인사업자폐업지원금", "법인설립절차", "고용지원금",
            "청년전용창업자금", "고용촉진장려금", "국가지원금", "폐업철거지원금", "개인사업자지원금",
            "자영업자폐업", "소상공인철거지원금", "소상공인지원", "kstartup", "소상공인창업대출", "폐업신고",
            "소상공인스마트상점", "청년고용지원금", "정부지원사업", "재도전특별자금", "정부정책자금",
            "소상공인정부지원금", "법인사업자대출", "소상공인지원사업", "청년지원사업", "경기도지원금",
            "소상공인정책자금신청", "개인사업자정부지원금", "고령자고용지원금", "사업자금대출", "재창업지원금",
            "소상공인희망리턴패키지", "철거비용지원", "고용유지지원금", "경영인정기보험", "소상공인창업지원금",
            "청년창업센터", "요즘뜨는직업", "정부지원", "근로자금융지원센터", "고령자계속고용장려금",
            "가전제품무상수거", "정부창업지원금", "중고사무용품", "중고식품기계", "중고카페가구",
            "소상공인정책", "정부지원정책자금", "중고씽크대", "업소용중고매장", "중고물품", "중고", "컨설팅",
            "사회적기업", "근로계약서", "주휴수당", "종합소득세", "부가세 신고", "자영업",
            # 추가 키워드
            "소상공인시장진흥공단", "신용보증재단", "새출발기금", "근로장려금",
        ],
    ),
    dict(
        name="💰 비용 · 시장 변화",
        quota=20, window="when:3d",
        keywords=[
            "전기세", "전기요금", "가스요금", "수도세", "수도요금", "4대보험료", "최저임금", "세금신고",
            "간이과세", "부가세", "종소세", "임대차 계약", "상가 월세", "공실률", "재개발", "재건축",
            "배달앱", "배달앱 수수료", "쿠팡이츠", "배달의민족", "네이버 플레이스", "스마트스토어",
            "지역 축제", "유동인구", "신규 지하철", "플랫폼 수수료", "플랫폼 뉴스", "가성비", "1인가구",
            "반려동물", "무알콜", "마케팅", "소상공인 마케팅", "점포관리", "판매전략", "영업", "판매", "유행",
            "상권분석", "프랜차이즈", "프랜차이즈 가맹", "스마트상점", "무인매장",
            # 추가 키워드
            "상가 임대료", "상권 변화", "가맹점주",
        ],
    ),
    dict(
        name="⚠️ 위기관리",
        quota=10, window="when:7d",
        keywords=[
            "원자재", "식자재", "인력난", "구인난", "외국인 고용", "소비자 분쟁", "위생", "안전",
            "벌금 과태료", "채무조정",
            # 추가 키워드
            "식자재 가격", "위생 점검", "노쇼", "악성 리뷰", "폐업률", "자영업자 연체",
        ],
    ),
]

# 뜻이 넓어서 소상공인과 상관없는 기사가 섞이기 쉬운 키워드: 제목에 BIZ_WORDS 중 하나가 있는 기사만 통과
GENERIC = {
    "중고", "컨설팅", "영업", "판매", "유행", "마케팅", "가성비", "안전", "위생", "1인가구", "반려동물",
    "무알콜", "중고물품", "재개발", "재건축", "공실률", "플랫폼 뉴스", "원자재", "식자재", "인력난",
    "구인난", "외국인 고용", "소비자 분쟁", "벌금 과태료", "채무조정", "지원금", "정부지원", "국가지원금",
    "사회적기업", "지역 축제", "유동인구", "신규 지하철", "판매전략", "노쇼", "악성 리뷰", "요즘뜨는직업",
    "근로계약서", "전기세", "전기요금", "가스요금", "수도세", "수도요금", "식자재 가격", "위생 점검",
    "신용보증재단", "새출발기금", "근로장려금", "폐업률",
}
BIZ_WORDS = ["소상공인", "자영업", "사장", "점포", "매장", "가게", "사업자", "창업", "상권", "상인", "업주",
             "가맹", "프랜차이즈", "식당", "카페", "음식점", "외식", "상가", "점주", "배달", "골목",
             "전통시장", "폐업", "임대"]

PER_KEYWORD = 3               # 키워드 하나에서 후보로 가져올 기사 수 (카테고리 안에서 키워드를 돌아가며 뽑습니다)
MAX_TITLE = 200               # 제목 최대 글자 수
MAX_BYTES = 3 * 1024 * 1024   # 응답 최대 크기
MAX_SECONDS = 40              # 응답 최대 수신 시간
LINK_HOST = "news.google.com"  # 이 호스트의 https 링크만 허용

# 제목에 들어 있으면 제외할 단어 (필요하면 추가/삭제하세요)
BLOCK_WORDS = ["성매매", "야동", "몰카", "불법촬영", "음란"]

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"}

KST = datetime.timezone(datetime.timedelta(hours=9))
now = datetime.datetime.now(KST)
today = now.strftime("%Y-%m-%d")
updated = now.strftime("%Y-%m-%d %H:%M")


def host_ok(url):
    # https 이고 호스트가 LINK_HOST 인 주소만 True
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme == "https" and host == LINK_HOST


def feed_url(q, window):
    return ("https://news.google.com/rss/search?q="
            + urllib.parse.quote(q + " " + window)
            + "&hl=ko&gl=KR&ceid=KR:ko")


def fetch_entries(url, retries=4):
    for i in range(retries):
        status = None
        try:
            t0 = time.monotonic()
            with requests.get(url, headers=HEADERS, timeout=(10, 20), stream=True) as r:
                if not host_ok(r.url):
                    print("예상 밖 주소로 이동하여 중단: " + str(r.url), file=sys.stderr)
                    return []
                buf, ok = bytearray(), True
                for chunk in r.iter_content(65536):
                    buf.extend(chunk)
                    if gt(len(buf), MAX_BYTES) or gt(time.monotonic() - t0, MAX_SECONDS):
                        ok = False
                        break
                status = r.status_code
            if ok and status == 200:
                return feedparser.parse(bytes(buf)).entries   # 기사가 0건이어도 정상 응답이므로 바로 반환
            print(f"retry {i + 1}: status={status}", file=sys.stderr)
        except requests.RequestException as ex:
            print(f"retry {i + 1}: {ex}", file=sys.stderr)
        time.sleep((15 if status == 429 else 3) * (i + 1))   # 429(요청 과다)면 더 오래 대기
    return []


HANGUL = re.compile(r"[가-힣]")


def safe_title(raw):
    t = re.sub(r"[\x00-\x1f\x7f]", " ", str(raw))
    t = re.sub(r"\s+", " ", t).strip()
    return t[:MAX_TITLE]


def blocked(title):
    t = unicodedata.normalize("NFKC", title).lower()
    return any(unicodedata.normalize("NFKC", w).lower() in t for w in BLOCK_WORDS)


def title_key(title):
    # 같은 기사가 여러 언론사로 중복 노출되는 것을 줄이기 위한 비교용 키
    return re.sub(r"[^0-9a-z가-힣]", "", title.lower())[:25]


# ---------- HTML 조립 도구 (꺾쇠 문자를 직접 쓰지 않음) ----------
def attr_str(attrs):
    out = ""
    for k, v in attrs.items():
        name = k.rstrip("_").replace("_", "-")
        out += " " + name + '="' + html.escape(str(v), quote=True) + '"'
    return out


def el(name, inner="", **attrs):
    return LT + name + attr_str(attrs) + GT + inner + LT + "/" + name + GT


def meta(**attrs):
    return LT + "meta" + attr_str(attrs) + GT


# ---------- [큐레이션] 광고 조립 도구 ----------
def kakao_host_ok(url):
    # [큐레이션] 카카오 도메인(kakao.com 및 하위 도메인)의 http(s) 주소만 True
    try:
        u = urlparse(url)
        host = (u.hostname or "").lower()
    except ValueError:
        return False
    return u.scheme in ("http", "https") and (host == "kakao.com" or host.endswith(".kakao.com"))


def curation_lookup(item):
    # [큐레이션] 이미지/제목 결정 순서: 1) 위 설정에 직접 적은 값 2) 링크에서 자동 추출(재시도 4회)
    link = item.get("link", "").strip()
    image = item.get("image", "").strip()
    title = item.get("title", "").strip()
    if image and title:
        return image, title
    got_img, got_title = "", ""
    for attempt in range(4):
        try:
            r = requests.get(link, headers=HEADERS, timeout=(10, 20), allow_redirects=True)
            # 카카오 도메인으로 도착했을 때만 읽는다 (엉뚱한 곳으로 가면 무시)
            if r.status_code == 200 and kakao_host_ok(r.url):
                soup = BeautifulSoup(r.content[:2 * 1024 * 1024], "html.parser")
                m = soup.find("meta", attrs={"property": "og:image"})
                if m and m.get("content"):
                    got_img = urljoin(r.url, m["content"].strip())
                m = soup.find("meta", attrs={"property": "og:title"})
                if m and m.get("content"):
                    got_title = m["content"].strip()
                if got_img:
                    break
            else:
                print(f"  [큐레이션] 예상 밖 응답({attempt + 1}회): {r.status_code} {r.url}", file=sys.stderr)
        except requests.RequestException as ex:
            print(f"  [큐레이션] 요청 오류({attempt + 1}회): {ex}", file=sys.stderr)
        time.sleep(3 * (attempt + 1))
    image = image or got_img
    title = title or got_title
    if not image.startswith("https://"):
        image = ""   # 안전을 위해 https 이미지만 허용
    return image, title[:100]


def curation_ad(label_, item):
    # [큐레이션] 광고 1개: 제품 이미지(클릭하면 큐레이터 링크로 이동) + 제품 이름 + 아래에 수수료 안내 문구
    link = item.get("link", "").strip()
    if not link:
        return ""
    if not kakao_host_ok(link):
        print(f"  [큐레이션] {label_}: 카카오 링크가 아니라서 건너뜀: {link}", file=sys.stderr)
        return ""
    image, title = curation_lookup(item)
    print(f"  [큐레이션] {label_}: 이미지 {'있음' if image else '없음(버튼으로 대체)'}", file=sys.stderr)
    if image:
        img = LT + "img" + attr_str(dict(src=image, alt=title or "추천 상품", loading="lazy",
                                         referrerpolicy="no-referrer")) + GT
        inner = img
    else:
        inner = el("span", html.escape(title or "추천 상품 보러가기"), class_="adbtn")
    name_html = el("span", html.escape(title), class_="adname") if (image and title) else ""
    a = el("a", inner + name_html, href=link, target="_blank", rel="noopener noreferrer sponsored")
    note = el("p", html.escape(CURATION_NOTICE), class_="adnote")
    return el("div", a + note, class_="ad")


# ---------- 수집 ----------
def collect(kw, window):
    # 키워드 하나의 후보 기사 목록 [(키워드, 제목, 링크), ...]
    out = []
    for e in fetch_entries(feed_url('"' + kw + '"', window)):
        title = safe_title(e.get("title", ""))
        link = str(e.get("link", ""))
        if lt(len(title), 2) or blocked(title):
            continue
        if not host_ok(link):
            continue
        if not HANGUL.search(title):          # 한국어 뉴스만
            continue
        if kw in GENERIC and not any(w in title for w in BIZ_WORDS):
            continue
        out.append((kw, title, link))
        if ge(len(out), PER_KEYWORD):
            break
    return out


def pick(cands, quota, rng, seen_links, seen_titles):
    # 키워드를 섞은 뒤 돌아가며 한 개씩 뽑아서 여러 키워드의 기사가 골고루 나오게 한다
    kws = list(cands)
    rng.shuffle(kws)
    chosen = []
    while lt(len(chosen), quota) and any(cands[k] for k in kws):
        for k in kws:
            if not cands[k]:
                continue
            kw, title, link = cands[k].pop(0)
            tk = title_key(title)
            if link in seen_links or tk in seen_titles:
                continue
            seen_links.add(link)
            seen_titles.add(tk)
            chosen.append((kw, title, link))
            if ge(len(chosen), quota):
                break
    return chosen


rng = random.Random(today)   # 같은 날은 같은 순서, 날마다 다른 순서
used_kw, seen_links, seen_titles = set(), set(), set()
sections, total = [], 0
for cat in CATEGORIES:
    cands = {}
    for kw in cat["keywords"]:
        if kw in used_kw:
            continue
        used_kw.add(kw)
        got = collect(kw, cat["window"])
        if got:
            cands[kw] = got
        time.sleep(1.5)   # 쿼리 사이 대기 (차단 방지)
    chosen = pick(cands, cat["quota"], rng, seen_links, seen_titles)
    print(f"[{cat['name']}] 후보 키워드 {len(cands)}개 → 기사 {len(chosen)}/{cat['quota']}건", file=sys.stderr)
    if chosen:
        lis = "".join(
            el("li", el("a", html.escape(t), href=l, target="_blank", rel="noopener noreferrer")
               + el("span", html.escape(k), class_="kw"))
            for k, t, l in chosen)
        sections.append(el("h2", html.escape(cat["name"])) + el("ul", lis))
        total += len(chosen)

if not sections:
    print("뉴스가 0건이라 발행을 중단합니다.", file=sys.stderr)
    sys.exit(1)   # 워크플로가 실패로 표시되고, 기존 index.html이 덮어써지지 않음

# ---------- 스타일 (CSP 해시로 허용) ----------
CSS = ("body{max-width:720px;margin:auto;padding:16px;font-family:sans-serif}\n"
       "li{margin:6px 0}\n"
       ".kw{color:#888;font-size:.75em;margin-left:6px;white-space:nowrap}\n"
       ".foot{color:#888;font-size:.85em;margin-top:2em}\n")

# [큐레이션] 광고 스타일 (가운데 정렬, 이미지 최대 크기, 제품 이름, 안내 문구 글자 크기)
CSS += (".ad{text-align:center;margin:14px 0}\n"
        ".ad a{display:inline-block;text-decoration:none}\n"
        ".ad img{display:block;max-width:100%;max-height:320px;height:auto;margin:0 auto;"
        "border-radius:8px;border:1px solid #ddd}\n"
        ".adbtn{display:inline-block;padding:12px 20px;background:#f6f8fa;border:1px solid #ddd;"
        "border-radius:8px;color:#222}\n"
        ".adnote{color:#888;font-size:.75rem;margin:6px 0 0}\n"
        ".adname{display:block;margin-top:8px;font-size:.9rem;font-weight:600;color:#222}\n")

# [개인정보] 개인정보(방문 기록) 수집 안내 문구 스타일
CSS += ".privacy{color:#888;font-size:.75rem;margin:8px 0 0;text-align:center;line-height:1.5}\n"

# [애널리틱스] 구글 애널리틱스 초기화 스크립트 (아래 CSP에 이 글자 그대로의 해시가 등록되므로 내용을 고치지 마세요)
GA_JS = ("window.dataLayer=window.dataLayer||[];function gtag(){dataLayer.push(arguments);}"
         "gtag('js',new Date());gtag('config','" + ANALYTICS_ID + "');")

css_hash = base64.b64encode(hashlib.sha256(CSS.encode("utf-8")).digest()).decode()
ga_hash = base64.b64encode(hashlib.sha256(GA_JS.encode("utf-8")).digest()).decode()
CSP = ("default-src 'none'; style-src 'sha256-" + css_hash + "'; "
       "base-uri 'none'; form-action 'none'")

if ANALYTICS_ENABLED:
    CSP += "; script-src 'sha256-" + ga_hash + "' https://www.googletagmanager.com"

# [큐레이션] 제품 이미지를 보여주기 위한 이미지 허용 (애널리틱스도 같은 허용을 공유)
if CURATION_ENABLED or ANALYTICS_ENABLED:
    CSP += "; img-src https:"

if ANALYTICS_ENABLED:
    CSP += ("; connect-src https://*.google-analytics.com https://*.analytics.google.com "
            "https://*.googletagmanager.com")

# [텐핑] 광고가 동작하도록 보안 설정(CSP)에 텐핑 주소를 합칩니다. (같은 항목을 두 번 쓰면 뒤의 것이 무시되므로 합쳐야 함)
if TENPING_ENABLED:
    rules = dict(part.strip().split(" ", 1) for part in CSP.split(";"))
    for key in ("script-src", "connect-src", "frame-src", "img-src", "font-src"):
        rules[key] = (rules.get(key, "") + " https://*.tenping.kr").strip()
    # 광고가 자체 스타일을 넣으므로 인라인 스타일 허용 (해시가 함께 있으면 이 허용이 무시되어 해시는 뺍니다)
    rules["style-src"] = "'unsafe-inline'"
    CSP = "; ".join(key + " " + value for key, value in rules.items())

# [큐레이션] 광고 HTML 만들기 (OFF거나 link가 비어 있으면 빈 문자열이라 아무것도 안 들어감)
print("[큐레이션]", file=sys.stderr)
AD_TOP = curation_ad("상단", CURATION_TOP) if CURATION_ENABLED else ""
AD_BOTTOM = curation_ad("하단", CURATION_BOTTOM) if CURATION_ENABLED else ""

# [큐레이션] 광고 이미지를 못 가져왔으면 발행을 중단 (실패 처리되어 기존 index.html이 유지됨)
if CURATION_ENABLED:
    for name, ad, cfg in (("상단", AD_TOP, CURATION_TOP), ("하단", AD_BOTTOM, CURATION_BOTTOM)):
        if cfg.get("link") and (LT + "img") not in ad:
            print(f"[큐레이션] {name} 광고 이미지 확보 실패, 발행 중단(기존 페이지 유지)", file=sys.stderr)
            sys.exit(1)


# [텐핑] 상단·하단 광고와 광고 스크립트 만들기 (OFF면 빈 문자열)
def tenping_ad(display_type):
    box = el("tenping", "", class_="adsbytenping",
             style="width:100%;max-width:768px;margin:0px auto;display:block;",
             tenping_ad_display_type=display_type,
             tenping_ad_client=TENPING_CLIENT)
    return el("div", box + el("p", html.escape(TENPING_NOTICE), class_="adnote"), class_="ad")


TENPING_TOP, TENPING_BOTTOM, TENPING_SCRIPT = "", "", ""
if TENPING_ENABLED:
    TENPING_TOP = tenping_ad(TENPING_TOP_TYPE)
    TENPING_BOTTOM = tenping_ad(TENPING_BOTTOM_TYPE)
    # 스크립트는 페이지에 한 번만 넣으면 됩니다
    TENPING_SCRIPT = el("script", "", async_="async",
                        src="https://ads.tenping.kr/scripts/adsbytenping.min.js")

# [애널리틱스] head에 넣을 태그 만들기 (OFF면 빈 문자열)
GA_TAGS = ""
if ANALYTICS_ENABLED:
    GA_TAGS = (el("script", "", async_="async",
                  src="https://www.googletagmanager.com/gtag/js?id=" + ANALYTICS_ID)
               + el("script", GA_JS))

# [개인정보] 개인정보(방문 기록) 수집 안내 HTML (애널리틱스와 안내 스위치가 모두 켜져 있을 때만 생성)
PRIVACY_HTML = ""
if ANALYTICS_ENABLED and PRIVACY_NOTICE_ENABLED:
    PRIVACY_HTML = el("p", html.escape(PRIVACY_NOTICE), class_="privacy")

head = (
    meta(charset="utf-8")
    + meta(**{"http-equiv": "Content-Security-Policy", "content": CSP})
    # [텐핑] 광고 실적 확인을 위해 사이트 주소(도메인)만 전달
    + meta(name="referrer", content="origin" if TENPING_ENABLED else "no-referrer")
    + meta(name="viewport", content="width=device-width, initial-scale=1")
    + meta(property="og:title", content=SITE_TITLE + " (" + today + ")")
    + meta(property="og:description", content=SITE_DESC)
    + (meta(property="og:image", content=OG_IMAGE) if OG_IMAGE else "")
    + el("title", SITE_TITLE)
    + GA_TAGS
    + el("style", CSS)
)
body = (
    el("h1", "🏪 " + SITE_TITLE + " (" + today + ")")
    + TENPING_TOP                             # [텐핑] 상단 광고 (리스트형)
    + AD_TOP                                  # [큐레이션] 상단 광고 (제목 아래, 뉴스 목록 위)
    + "".join(sections)
    + TENPING_BOTTOM                          # [텐핑] 하단 광고 (큰 광고형)
    + AD_BOTTOM                               # [큐레이션] 하단 광고 (뉴스 목록 아래, 갱신 문구 위)
    + el("p", "마지막 갱신 " + updated, class_="foot")
    + PRIVACY_HTML                            # [개인정보] 방문 기록 수집 안내 (맨 아래, 갱신 문구 밑)
    + TENPING_SCRIPT                          # [텐핑] 광고 스크립트
)
page = LT + "!doctype html" + GT + "\n" + el("html", el("head", head) + el("body", body), lang="ko")
open("index.html", "w", encoding="utf-8").write(page)
print(f"완료: 카테고리 {len(sections)}개, 기사 {total}건 발행", file=sys.stderr)

# Crypto Twitter Alert Bot 🤖

Twitter API 없이 **Nitter** 미러를 통해 고참여 크립토 트윗을 수집하고,
**텔레그램**으로 매 1시간마다 알림을 보내는 봇입니다.
**GitHub Actions** 위에서 완전 무료로 동작합니다.

---

## 구조

```
crypto-twitter-bot/
├── .github/
│   └── workflows/
│       └── bot.yml          ← GitHub Actions 스케줄러 (매 1시간)
├── scripts/
│   └── bot.py               ← 메인 봇 코드
├── requirements.txt
└── README.md
```

---

## 세팅 가이드 (5단계)

### 1단계 — 텔레그램 봇 만들기

1. 텔레그램에서 **@BotFather** 검색 → `/newbot`
2. 봇 이름 입력 (예: `MyCryptoAlertBot`)
3. 발급된 **Bot Token** 복사 (예: `7123456789:AAFxxxx...`)
4. 봇에게 메시지 하나 보내기 (아무 말이나)
5. 아래 URL에서 **chat_id** 확인:
   ```
   https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates
   ```
   → 응답 JSON의 `result[0].message.chat.id` 값

---

### 2단계 — GitHub 레포 만들기

1. [github.com/new](https://github.com/new) 에서 새 레포 생성
2. 이 폴더 전체를 업로드 (또는 `git push`)

---

### 3단계 — GitHub Secrets 등록

레포 → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

| Secret 이름 | 값 |
|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather에서 받은 토큰 |
| `TELEGRAM_CHAT_ID` | getUpdates에서 확인한 chat_id |

---

### 4단계 — Actions 활성화 확인

레포 → **Actions** 탭 → `Crypto Twitter Alert Bot` 워크플로우 확인
→ 비활성 상태면 **Enable workflow** 클릭

---

### 5단계 — 테스트 실행

Actions 탭 → 워크플로우 선택 → **Run workflow** → 수동 실행
→ 텔레그램으로 알림 오면 완료! ✅

---

## 검색 쿼리 커스터마이징

`scripts/bot.py` 상단의 `SEARCHES` 리스트를 수정하면 됩니다:

```python
SEARCHES = [
    {
        "label": "🇰🇷 Korean NFT/Web3",
        "query": "NFT 크립토 Web3 lang:ko -scam -airdrop -giveaway",
        "min_likes": 30,      # 최소 좋아요 수
        "min_retweets": 5,    # 최소 리트윗 수
    },
    # 원하는 검색어 추가 가능
]
```

**자주 쓰는 쿼리 예시:**

| 목적 | 쿼리 |
|---|---|
| 한국 NFT | `NFT 크립토 민팅 lang:ko -scam` |
| 한국 DeFi 분석 | `DeFi 온체인 알파 분석 lang:ko` |
| Noble/USDN | `Noble USDN stablecoin` |
| Pharos 관련 | `Pharos crypto ecosystem` |
| 영어 롱폼 스레드 | `crypto thread 1/ -scam lang:en` |

---

## 주의사항

- Nitter 인스턴스는 가끔 다운될 수 있습니다. `NITTER_INSTANCES` 리스트에서 여러 개를 유지하면 자동 폴백됩니다.
- GitHub Actions 무료 플랜은 월 2,000분까지 무료. 매 1시간 실행 시 약 720분/월 사용 (여유 있음).
- 중복 알림 방지를 위해 최근 24시간 발송 내역을 `/tmp`에 저장합니다.

---

## 알림 예시

```
━━━━━━━━━━━━━━━━
🇰🇷 Korean NFT/Web3
🕐 2025-03-17 09:00 UTC
Found 3 new high-engagement posts
━━━━━━━━━━━━━━━━

👤 @cryptokorean

NFT 시장 회복 신호? 거래량이 3주 만에 최고치를 기록했습니다...

❤️ 482  🔁 89  💬 34
🔗 View tweet
```

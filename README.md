# 立法院會議日曆（Google 日曆訂閱）

把立法院的公開會議整理成 ICS 日曆，可在 Google 日曆以網址訂閱，不必逐一到立法院網站查詢。

> 這是個人整理的非官方工具。時間、地點與議程可能臨時變動，**一律以立法院官方公告為準**（[立法院全球資訊網](https://www.ly.gov.tw/)、[議事暨公報資訊網](https://ppg.ly.gov.tw/)）。

## 訂閱方式

1. 在**電腦版** Google 日曆，左側「其他日曆」旁點 ＋ →「加入日曆網址」。
2. 從下表複製你要的日曆的**完整網址**（整串，包含最後的 `.ics`），貼進「日曆網址」欄位，按「新增日曆」。
3. 想訂幾份就各加一次；每份是獨立日曆，可分別改顏色或隱藏。手機 App 沒有新增入口，但在電腦設定好後會同步顯示。

注意：
- 要貼的是 `.ics` 檔的網址，不是 `https://didi-ghb.github.io/ly-calendar/` 這個首頁網址。
- 下表網址是純文字，請整串選取複製；把網址貼進瀏覽器網址列只會下載檔案，不會訂閱。
- 網址若顯示 404，通常是少打檔名或 `.ics`，或網站剛更新還沒生效，等幾分鐘再試。

| 日曆 | 完整網址 |
|---|---|
| 公廣關注（Taiwan Broadcasting System，TBS）：教育及文化委員會全部會議，加上機關為文化部、國家通訊傳播委員會、客家委員會，或會議事由提到公視、公共電視、公共媒體、客家電視、華視、TaiwanPlus 的會議（標題前有 ★） | `https://didi-ghb.github.io/ly-calendar/tbs.ics` |
| 全部公開會議 | `https://didi-ghb.github.io/ly-calendar/all.ics` |
| 院會 | `https://didi-ghb.github.io/ly-calendar/plenary.ics` |
| 朝野黨團協商 | `https://didi-ghb.github.io/ly-calendar/caucus.ics` |
| 公聽會 | `https://didi-ghb.github.io/ly-calendar/hearing.ics` |
| 內政委員會 | `https://didi-ghb.github.io/ly-calendar/internal-administration.ics` |
| 經濟委員會 | `https://didi-ghb.github.io/ly-calendar/economics.ics` |
| 財政委員會 | `https://didi-ghb.github.io/ly-calendar/finance.ics` |
| 教育及文化委員會 | `https://didi-ghb.github.io/ly-calendar/education-culture.ics` |
| 交通委員會 | `https://didi-ghb.github.io/ly-calendar/transportation.ics` |
| 社會福利及衛生環境委員會 | `https://didi-ghb.github.io/ly-calendar/social-welfare-environmental-hygiene.ics` |
| 程序委員會 | `https://didi-ghb.github.io/ly-calendar/procedure.ics` |
| 外交及國防委員會 | `https://didi-ghb.github.io/ly-calendar/foreign-affairs-defense.ics` |
| 司法及法制委員會 | `https://didi-ghb.github.io/ly-calendar/judiciary-organic-laws.ics` |

同一場會議可能同時出現在多份日曆中（例如教文委員會的會議在「公廣關注」與「教育及文化委員會」都有），同時訂閱會重複顯示，請擇一。委員會的檔名是依立法院英文網站的名稱命名；換屆後若出現新委員會，檔名會暫時是 `committee-<代號>.ics`，上表可能需要更新。

## 名詞說明

- **公廣集團**（英文 Taiwan Broadcasting System, TBS）：公視基金會旗下的各電視台，目前包含公視、小公視、華視、客家電視台、台語台與 TaiwanPlus。原住民族電視台已於 2014 年脫離，由原住民族文化事業基金會經營，因此不在「公廣關注」範圍內。
- 本日曆的「公廣關注」只是依機關與關鍵字做的簡單篩選，不代表會議一定討論公廣議題，也可能漏掉。

## 內容說明

- 一個開會日是一個事件；同一天上午、下午的會議各是一個事件。
- 事件描述包含召集人、會議事由、立法院議事網詳細頁、會議影片，以及開會通知單、議事日程等附件連結（有才顯示）。
- 會議事由在來源資料中偶爾被截斷（「詳見議事日程」），請看議事日程附件。
- `★` 是依機關欄位與會議事由關鍵字的簡單判斷，可能漏抓或多抓，僅供提醒。

## 更新頻率與限制

- 由 GitHub Actions 每天定時更新兩次，預定時間為台灣時間約 08:30 與 18:30（GitHub 的排程可能延遲數分鐘到更久）；資料沒有變動就不更新檔案。
- Google 日曆重新讀取外部網址的時間不受本工具控制，更新不是即時的。
- 預設收錄過去 60 天至已公告的未來會議。

## 資料來源與授權

會議資料來自 [LYAPI（OpenFun 立法院 API）](https://ly.govapi.tw/)，依 CC-BY-4.0 授權使用；LYAPI 的資料取自立法院公開資訊。本專案程式碼以 MIT 授權釋出，詳見 `LICENSE`。

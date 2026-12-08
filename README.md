# MES 批號進出站與自動化生產模擬器 (MES Lot Tracking Simulator)

本專案使用 **Python** 與 **PostgreSQL** 模擬製造執行系統（MES）中最核心的在製品（WIP）流轉邏輯、設備防呆互鎖（Interlock）以及生產履歷追蹤機制。

## 核心功能與實作重點

 * **狀態機與防呆機制 (State Machine & Fool-proofing)**
  * **進站檢核 (`track_in`)**：透過 SQL 條件式更新，確保僅處於等待狀態（`WAIT`）的批號可進站，且自動攔截處於故障（`DOWN`）或加工中（`RUN`）的機台。
  * **出站推進 (`track_out`)**：驗證批號必須為加工中（`RUN`）且機台編號相符才允許出站，完成後自動釋放機台並將批號推進至下一製程站點（Step）。
 * **資料一致性與交易控制 (ACID Transaction)**
    使用 `psycopg2` 的 Context Manager (`with conn:`) 實作原子性交易控制。確保「批號狀態更新」、「機台狀態切換」與「寫入歷史紀錄 (`lot_history`)」三個動作同生共死；任一步驟發生異常時自動觸發 `ROLLBACK`，避免產生帳料不符的髒資料。
 * **多站點自動化生產模擬 (`auto_run_lot`)**
    透過製程路由（Routing）設定，模擬批號依序經過多站機台加工，並在遇到異常機台時自動觸發停機保護。
 * **環境變數與資安隔離**
    採用 `python-dotenv` 管理資料庫連線設定，並透過 `.gitignore` 隔離敏感資訊。

## 資料庫架構 (Database Schema)

系統由三張核心關聯表組成：
1. `lots`：記錄批號（Lot ID）、當前製程站點（Step）、目前狀態（`WAIT` / `RUN` / `HOLD`）及所在機台。
2. `machines`：記錄機台編號（Machine ID）與即時狀態（`IDLE` / `RUN` / `DOWN`）。
3. `lot_history`：完整記錄每次 `TRACK_IN` 與 `TRACK_OUT` 的時間戳記與機台履歷。

## 如何執行 (Quick Start)

1. 安裝相依套件：
   pip install psycopg2-binary python-dotenv

import os
import psycopg2
import time
conn_paramas={
    "host": os.getenv("DB_HOST"),
    "port": os.getenv("DB_PORT"),
    "dbname": os.getenv("DB_NAME"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}

#定義(進站)函式 接收批號(lot_id)與機台(machine_id)
def track_in(lot_id,machine_id):
    try:
        # 進入with conn區塊 自動開啟 Transaction (等同 SQL 的 BEGIN)
        with psycopg2.connect(**conn_paramas) as conn:#用psycopg2的connect含式連接資料 **conn_param：把剛剛打包好的字典(conn_param)「拆開(**部分)」，變成 host="localhost", port="5432"... 一個個丟進 connect()
            with conn.cursor() as cur:#cursor我理解為建立一個代理人進行資料庫操控 as cur:存入cur裡面
                #動作1 帶防呆的狀態更新(lot_sattus != wait且machines.status不是down(停止)才會更新)
                update_sql = """
                    UPDATE lots
                    SET lot_status = 'RUN',
                        machine_id = %s,
                        in_time = NOW()
                    WHERE lot_id= %s
                        AND lot_status = 'WAIT'
                        AND EXISTS(
                            select 1 from machines
                            where machine_id = %s AND status != 'DOWN'
                        );
                """
                
                # 依序填入上面三個 %s
                cur.execute(update_sql,(machine_id,lot_id,machine_id))
                
                # 檢查剛剛改到了幾筆 如果是 0 代表條件不符（被防呆擋下）
                if cur.rowcount == 0:
                    print(f"進站失敗:{lot_id} 狀態不符 或機台{machine_id}故障中")
                    return False
                
                # 進站成功後 查出這批貨目前在哪一站 準備寫入歷史表
                cur.execute("SELECT current_step FROM lots WHERE lot_id = %s", (lot_id,))
                current_step = cur.fetchone()[0] # fetchone()抓一筆Tuple [0]取第一個值
                
                # 寫入歷史履歷表
                insert_sql = """
                    INSERT INTO lot_history (lot_id,step_id,machine_id,action)
                    values(%s, %s, %s, 'TRACK_IN')
                """
                cur.execute(insert_sql,(lot_id, current_step, machine_id))
                print(f"進佔成功:{lot_id}已進入{machine_id}(第{current_step}站)加工")
                return True
                
    except Exception as err:
        print("發生錯誤,交易復原",err)
        
def track_out(lot_id,next_step):
    try:
        
        with psycopg2.connect(**conn_paramas) as conn : #用psycopg2的connect含式連接資料 **conn_param：把剛剛打包好的字典(conn_param)「拆開(**部分)」，變成 host="localhost", port="5432"... 一個個丟進 connect()
            with conn.cursor() as cur : #cursor我理解為建立一個代理人進行資料庫操控 as cur:存入cur裡面
                # 先確認這批貨是不是在 'RUN' 狀態，並抓出它目前在哪一站、哪一台機器
                check_sql="""
                    SELECT current_step,machine_id
                    FROM lots
                    WHERE lot_id = %s AND lot_status = 'RUN';
                """
                cur.execute(check_sql,(lot_id,))
                row = cur.fetchone() # 抓一筆資料如果沒抓到會回傳 None
                # 防呆檢查：如果 row 是 None 代表貨不存在 或目前根本不在加工中 (不是 RUN)
                if row is None:
                    print(f'出站失敗：{lot_id} 目前不在加工中（非 RUN 狀態），無法出站！')
                    return False
                # 把抓到的 Tuple 拆開存進兩個變數（Tuple Unpacking）
                current_step, machine_id = row
                # 寫入歷史履歷表（記錄它剛在這一站、這台機器完成加工）
                insert_sql="""
                    INSERT INTO lot_history (lot_id, step_id, machine_id, action)
                    values(%s, %s ,%s, 'TRACK_OUT')
                """
                cur.execute(insert_sql,(lot_id, current_step, machine_id))
                # 更新 lots 現況表（狀態改回 WAIT、清空機台為 NULL、推進到下一站）
                update_sql="""
                    UPDATE lots
                    SET lot_status = 'WAIT',
                        machine_id = NULL,
                        current_step = %s,
                        in_time = NOW()
                    WHERE lot_id= %s
                """
                cur.execute(update_sql,(next_step, lot_id))
                print(f"出站成功：{lot_id} 已離開 {machine_id}（第 {current_step} 站）推進至第 {next_step} 站等待")
                return True
    except Exception as err:
        print("發生錯誤,交易復原",err)
        

def auto_run_lot(lot_id):#自動化模擬引擎
    # 定義這批貨要走的生產路線表(由tuple組成的list)
    # 格式:(這站要用哪台機器&加工&做完要推到第幾站)
    route =[
        ("M-01", 2, 30),
        ("M-02", 3, 30)
    ]
    print(f"啟動全自動生產模擬:{lot_id}")
    
    # 用for迴圈自動一站一站跑下去
    for machine_id, process_time, next_step in route:
        # 嘗試進站
        if not track_in(lot_id, machine_id):
            print("異常停機:無法進站，自動模擬中只")
            break
        
        # 模擬機台真實加工等待時間
        print(f"{machine_id}加工中(預計{process_time}秒)")
        time.sleep(process_time)
        
        #加工完成 自動出站
        if not track_out(lot_id, next_step):
            print("異常停機:出戰失敗")
            break
    print("模擬結束")

#測試區
auto_run_lot("lot-01")
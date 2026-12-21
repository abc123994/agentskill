# 使用隨附工具

K 指含 SKILL.md 的技能資料夾，B 指 Blender 執行檔。若環境只提供文字資源，先讀取本技能列出的支援檔，在工作目錄保留相對路徑；不要把原始專案放在技能目錄內。工具使用 Python 3 標準庫及 Blender 內建 bpy、numpy；在 Blender 5.2.2 實測。下面是 shell 範例，先以實際路徑設定各變數，不執行來源不明的內嵌腳本。

## 新案
```sh
python3 "$K/scripts/project.py" "$NEW_DIR" --name "$CHARACTER" --stop V06 --profile quadruped --motion trot --input "$FRONT" --input "$SIDE"
```
--profile 自訂體型字串，--motion 可重複或省略；只記錄目標，不會自動建模或推進超過停止點。產生 project.json、stages、audit、renders、delivery；不複製素材，不覆寫既有目錄。--input 可重複，僅記本機參考路徑與 SHA-256，分享前注意移除私有路徑。--stop 用 V01 至 V12。既有案以 assets/project.json 作欄位參考，複製 record_example 到 stages 陣列記錄每次候選。先填 scope、views、保護範圍與決策，再補實測。計畫、失敗、技術通過、目視通過與最終交付分開標記。沒有證據不要填 PASS。

## 讀取模型
```sh
"$B" -b "$BLEND" --python-exit-code 1 -P "$K/scripts/probe.py" -- --frame 1 --out "$REPORT"
```
使用新 JSON 檔名及已存在的輸出目錄，檢查程序退出碼與 REPORT 行。每份包含磁碟雜湊、場景幀範圍、內嵌影像數、骨頭世界端點、網格與曲線的求值頂點數／面數／世界包圍盒及座標指紋。**不是自動及格證明**。比較同一 Blender 版本、相同幀、動作、相機與姿態的兩份報告。用保護清單逐件查遺失、更名、指紋和骨架差異，舞台等新增物件分開列。量化至 1e-5 場景單位的指紋依頂點順序而定，改變可能是重排或捨入，不等同真實位移；相同也不能證明拓撲、UV、材質或動畫一致。必要時依拓撲對應直接量最大距離，重拓撲用雙向表面距離。此工具不列集合實例的每一實例，不驗所有修改器的渲染狀態。

## 任意角色的指定部件軌跡
在命令後追加 --span 1 24 --track "RootMarker" --track "TipMarker"，換成實際起訖幀與物件名稱，可指定多個物件。tracking.origins_xyz 記錄每個整幀求值後的世界原點。支援空物件、硬件、浮空本體與父子層級。它不會自動找到骨端、蒙皮頂點或接觸點；若物件原點不動但蒙皮在動，用追隨骨頭的現成標記、在受允許的副本設置標記，或另量求值頂點。每一項依 references/profiles.md 選取相關檢查，不能拿輪心當作輪胎著地點。

## 可選雙足直線走路
在上面命令的 --out 參數之後追加，例如：
```sh
--walk 1 48 --soles LeftFoot RightFoot --forward=-Y --contacts 1:L,13:R,25:L,37:R --floor 0
```
只用於 Z 向上、固定水平地面、沿 X 或 Y 軸直行、有兩個獨立鞋底物件的片段。負方向用等號。換成新角色的片段首末整幀、鞋底名稱、正向和觸地排程；起幀為第一次著地，至少兩步，末幀晚於最後落腳。若有雙支撐、轉彎、斜坡或足部屬單一身體網格，改用角色專屬量測。每半幀讀求值鞋底；lead 為著地超前量，contact_z 為相對地面的最低點，swing_peak 是對腳最高離地距離，drift_xy 為當前落地至下次落地或末幀的水平最大漂移，lateral 為全片相對各腳起點的橫向偏移。依比例與設計判斷；反向軸會導致負超前量，要先確認朝向。程序成功不等於步態合格。

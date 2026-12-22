# 專案紀錄與工具

工具皆可選。K 為含 SKILL.md 的資料夾，B 為 Blender，python 指可用的 Python 3。下列是 shell 參數範例，換成實際路徑。PowerShell 呼叫帶引號的執行檔變數用 & "$B"。使用可信腳本，原件與輸出留在專案內，勿放進 Skill。檢查退出碼、實際檔案與內容。

## 先找進度

既有案優先按 [進度與選版](progress.md) 核對最近進度，勿重跑初始化。長任務把進度保存在專案內，迭代紀錄可直接引用檢查點編號，無須重抄。多方案的試作方法和取捨依 [自主製作](autonomy.md)。

## 開新案或延續

[初始化工具](../scripts/project.py) 只使用 Python 標準庫。可直接以自然語言設定任務。

```sh
python "$K/scripts/project.py" "$NEW_DIR" --name "$CHARACTER" --goal "修正轉向時的外殼干涉" --protect "核准的中立外形" --allow "轉軸和內側間隙" --input "$SOURCE" --deliver "可編輯模型"
```

--goal 或 --stop 至少一項。--stop 接受文字停點及舊案代號。--profile 可省略。--input、--motion、--protect、--allow、--deliver 可重複。產生 [project.json](../assets/project.json) 及 work、audit、renders、delivery。只記來源路徑與 SHA-256，不複製素材、不建模、不覆寫已有目錄，分享前移除私有路徑。

新案 schema 3 的 requirements 放要求、依據和如何看出失敗，assumptions 放推定，decisions 記取捨，iterations 只追加有意義的改動和結果。需要時用如下格式。舊案沿用既有 stages、record_example、路徑和命名，不重跑初始化或強制遷移。

```json
{
  "source_sha256": "",
  "candidate": "",
  "candidate_sha256": "",
  "question": "",
  "change": "",
  "technical": {"status": "pending", "evidence": []},
  "visual": {"status": "pending", "observations": [], "evidence": []},
  "reused_from": [],
  "remaining": [],
  "next": ""
}
```

## 同機位對照

[比圖工具](../scripts/compare.py) 需要有 Pillow 的 Python。若沒有，用原圖與實渲並排目視，無須修改 Blender 環境。先按 [對位方法](compare.md) 確認相機、畫布、色彩空間和姿態可比，再用同尺寸、方向已校正、同一 sRGB 匯出設定的 8 位元單張影像。只有前後版時以基準版作 --target，省略 --before，這只能驗改動。

```sh
python "$K/scripts/compare.py" --target "$REF" --candidate "$NEW" --before "$OLD" --out "$BOARD"
```

輸出到已有目錄的新 PNG。首排為目標、候選、等權疊圖、RGB 絕對差。提供 --before 時次排把目標換成核准版。可用 --region X Y W H 同時取左上角起算的固定像素區域。透明處合成於同一灰底，--background 取 0 至 255，必要時以黑白兩底重測。工具不自動裁切對位、修正色彩或打分。同尺寸不保證對齊，差圖不辨識原因，透明度與底色相抵可能看不出差異。保留原圖並實際查看輸出。

## Blender 求值與保護項

```sh
"$B" -b "$BLEND" --python-exit-code 1 -P "$K/scripts/probe.py" -- --frame 1 --out "$REPORT"
```

[量測工具](../scripts/probe.py) 在 Blender 內使用 bpy 和 numpy，讀已儲存檔案，不存回場景。指定範圍內的幀、已有輸出目錄及新 JSON 檔名。核對 REPORT 行、磁碟雜湊、場景、幀範圍、內嵌影像數、骨頭世界端點、網格與一般曲線的求值頂點數／面數、世界包圍盒及座標指紋。

比較同一軟體版本、場景、幀、動作及姿態。查保護項有無遺失、更名、指紋或骨架差異。指紋量化至 1e-5 場景單位，受頂點順序和捨入影響，不證明拓撲、UV、材質或動畫一致。必要時依對應頂點量最大位移，重拓撲改用雙向表面距離。未逐一展開集合實例，也無法代替碰撞檢查或實際渲染。

### 部件軌跡

在 --out 參數後追加 --span 1 24 --track "RootMarker" --track "TipMarker"。換成實際起訖幀及物件名，可多選。tracking.origins_xyz 記每整幀求值後的世界原點。原點不一定是骨端、接觸點或蒙皮頂點。用跟隨目標的標記、獲准副本上的測點或直接量求值頂點。

### 雙足直線步行的特例

```sh
--walk 1 48 --soles LeftFoot RightFoot --forward=-Y --contacts 1:L,13:R,25:L,37:R --floor 0
```

只適用 Z 向上、固定水平地面、沿 X 或 Y 軸直行、兩個獨立鞋底物件、交替單支撐。負方向用等號。起幀第一次著地，至少兩步，末幀晚於最後落腳。雙支撐、轉彎、斜坡、腳掌滾動或單一網格改用 [實際接觸量測](motion.md)。

每半幀取樣。lead 是著地超前量，contact_z 是對地最低點，swing_peak 是對腳最高離地距離。drift_xy 是當前落地至下次落地或末幀的水平最大漂移，lateral 是相對各腳起點的最大橫向偏移。水平量用鞋底頂點平均位置，受形變和頂點分布影響，不能當作真實接觸點滑移。

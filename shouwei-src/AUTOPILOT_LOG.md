# Autopilot log

- 2026-12-02 (manual session) source and tests added for the nightly autopilot.
- 2026-12-03 00:48 Brisbane (autopilot) — 部署提示不再遮挡战场：战斗中的提示（"点地图上发光的格子部署…"、"符力不足"等）原先固定在屏幕 22% 高度，正好盖住地图第一排高台格和单位。现在会自动找空位：地图上方空隙 → 右侧卡牌栏上/下方空位 → 地图下方，放不下就自动换行缩小字号，绝不压在地图上；非战斗界面保持原位。toast 的 transition 只作用于 opacity。新增 tests/tdhint.py（SE / Pro Max / 竖屏 / 平板 × 4 张与多张卡）并加入 AUTOPILOT.md 关卡门。t.py / tdtouch.py / tdtap.py 全部通过，无 pageerror。SW: xingyuan-v7。
- 2026-12-03 03:57 Brisbane (autopilot) — 已部署的角色卡变成大号技能按钮：原先部署后卡片变成几乎全黑、"已部署"黑字看不清，点了也没用；手机上要点中地图上的小头像才能放技能。现在卡片保持清晰，显示"蓄力 N%"和蓄力条；蓄满时卡片金色描边 + "释放"，一点即放；未蓄满时点卡片在卡栏旁打开该角色面板（技能进度/撤退），并在地图上画出射程圈，再点一次关闭。顺带修复：第一排角色的技能名会飘进顶部 HUD、贴边时被裁掉，现在始终在 HUD 下方且不出屏；角色阵亡时自动关闭其面板。先做了全关卡平衡扫描（新增 tests/tdbal.py，机器人打 18 关）：3★+4★ 阵容按正常等级全部三星通关，首领关 1 级打不过属合理，本次不改数值。新增 tests/tdskill.py（SE / Pro Max / 竖屏 / 平板真实触摸）并加入关卡门。t / tdtouch / tdtap / tdhint / tdskill 全部通过，无 pageerror。SW: xingyuan-v8。

# Autopilot log

- 2026-12-02 (manual session) source and tests added for the nightly autopilot.
- 2026-12-03 00:48 Brisbane (autopilot) — 部署提示不再遮挡战场：战斗中的提示（"点地图上发光的格子部署…"、"符力不足"等）原先固定在屏幕 22% 高度，正好盖住地图第一排高台格和单位。现在会自动找空位：地图上方空隙 → 右侧卡牌栏上/下方空位 → 地图下方，放不下就自动换行缩小字号，绝不压在地图上；非战斗界面保持原位。toast 的 transition 只作用于 opacity。新增 tests/tdhint.py（SE / Pro Max / 竖屏 / 平板 × 4 张与多张卡）并加入 AUTOPILOT.md 关卡门。t.py / tdtouch.py / tdtap.py 全部通过，无 pageerror。SW: xingyuan-v7。

# CLAUDE-CARD-ID-01 · OPEN

FOLLOWUP-WUA-CLAUDE-CARD-ID-001. `python -B tools/task_slot_rotate.py check --card <карточка>` вернул Codex `OK/TASK`, exit 0, а Claude `INVALID/NO_TASK_ID`, exit 3. SHA‑256 карточки Claude `5d9632db09649b82cd49a9295a508fc804f5bd009716de41f858878b9814b5e4`.

`tools.test_task_slot_rotate.RealCards.test_real_cards_are_valid` воспроизвёл ошибку в исходной копии и стал единственным FAIL в итоговом наборе 103/104, exit 1. Первое расхождение `AssertionError: 3 != 0`, `block1.state=INVALID`, `task_id=null`, `problems=[NO_TASK_ID]`. В истории уже есть `H-CLAUDE-000010` для `CLAUDE-WUA-CHAT-RUNSTORE-P9-001`. Требуется отдельное решение владельца карточки, после него повторить оба `check` и `RealCards`.

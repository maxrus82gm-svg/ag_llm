# E-ELECTRON — BLOCKED / cause UNKNOWN

Финальная сборка build-05: installed GUI launch rejected, exit 2147483651 = 0x80000003, stage before_ready, PID 38060, launcher_restricted=false (не причина сбоя). app.log 2 bytes; Chromium log отсутствует. Прямой изолированный запуск build-02, PID 24172, тот же код, ready=false. Windows Application Events — `Attempted to perform an unauthorized operation`. Не доказано, что причина в sandbox, бинарнике или параметрах. Нет успешного теста окна/трея. Защита не ослаблялась.

Локально: `gui-installed-05/2d7437f26f5043238d4a4624693dd03b-exit.json`, `resume-28/electron-direct.log`, `electron-diagnosis/windows-events.txt`.

# E-TCP-OWNER — BLOCKED / native evidence unavailable

Независимый пробный собственный loopback socket: GetExtendedTcpTable для AF_INET (2) и AF_INET6 (23), первый вызов возвращает 5 (ERROR_ACCESS_DENIED), size=0. Доказательство принадлежности listener недоступно; один PID/ответ HTTPS не заменяет проверку. Ранее ядро build-02 сообщило TLS readiness на порту 58013, но native ownership не доказан. Обработчик отображает отказ/unknown, не выдаёт ложный RUNNING. Не менялись системные права и проверки защиты.

Локально: `resume-28/native-tcp-probe.jsonl`, `gui-installed-05/native-start.log`, журналы установочных профилей в W61D/run/w62gui/.

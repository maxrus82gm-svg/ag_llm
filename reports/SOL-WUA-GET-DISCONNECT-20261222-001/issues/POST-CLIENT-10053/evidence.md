# POST-CLIENT-10053 — первый естественный отказ

run-02/green_regression.log, independent_delivery.Independent.test_negative_and_normal, exit 1 (42 PASS, 1 ERROR). Клиент: HTTPConnection.getresponse → response.begin → _read_status → socket.recv_into → ConnectionAbortedError [WinError 10053]. Первоначальный факт получения 403 клиентом отсутствует, корреляция серверной стороны отсутствует, причина OPEN. Защита не изменена.

run-04/negative_diagnostic.log — адресный повтор, exit 0: 50/50 server/client 403 (2 headers-only, 24 ordinary, 24 body-after-decision); 0 чтений body, 0 обращений к модели, SHA settings неизменен. Отказ не повторился. Отсутствие повторения не устанавливает причину первого ERROR.

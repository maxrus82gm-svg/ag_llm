# Исчезновение чата · №31

Список сообщений, строка чата и активный ответ наблюдались отдельно. В случае потока частичный ответ расположен за списком сообщений. Отсутствие сохранённой карточки в кадре остаётся исходным событием. Два накопительных снимка открытого документа учитываются один раз. В столбец переходов попадают только кадры с явной меткой перехода между диалогами и нулём смонтированных сообщений.

| Опыт | Кадры | Исходные события | Нет строки | Виден поток | Выбран другой диалог, идёт загрузка | Без объяснения |
|---|---:|---:|---:|---:|---:|---:|
| [virtualdoneFlowTraceLongDraftChrome](evidence/runs/M/virtualdoneFlowTraceLongDraftChrome.txt) | 892 | 5 | 0 | 0 | 5 | 0 |
| [edgedoneBenchLookupChrome](evidence/runs/M/edgedoneBenchLookupChrome.txt) | 1907 | 0 | 0 | 0 | 0 | 0 |
| [edgedoneBenchSwitchChromeLongDraft](evidence/runs/M/edgedoneBenchSwitchChromeLongDraft.txt) | 639 | 0 | 0 | 0 | 0 | 0 |
| [virtualdoneFlowTraceLongDraftEdge](evidence/runs/M/virtualdoneFlowTraceLongDraftEdge.txt) | 834 | 0 | 0 | 0 | 0 | 0 |
| [edgedoneBenchLookupEdge](evidence/runs/M/edgedoneBenchLookupEdge.txt) | 1918 | 0 | 0 | 0 | 0 | 0 |
| [edgedoneBenchSwitchEdgeLongDraft](evidence/runs/M/edgedoneBenchSwitchEdgeLongDraft.txt) | 547 | 0 | 0 | 0 | 0 | 0 |

[Переходы с ID, временем, поколением и источником изменения](evidence/visibility.json) · [Сетевые испытания](network.md).

При выборе нового диалога прежнее содержимое очищается до подгрузки следующей страницы, чтобы не показать данные другого чата. Отдельный прогон до последней корректировки позиции дал в Chrome 53 кадра с видимым потоком, в Edge шесть кадров при явном переходе. Эти два опыта не прибавлены к таблице итоговой версии. После двух F5, смены моделей и возврата подтверждены шесть уникальных RAW и три учтённых вызова. Состояние скрытой страницы и промежутки между кадрами не оцениваются. Причину каждого кадра H91 задним числом установить нельзя.

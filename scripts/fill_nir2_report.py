#!/usr/bin/env python3
"""Заполнить бланк НИР-2 и дописать текст практики.

Бланк не перерисовывается: подставляются ФИО, научрук и дневник,
затем после дневника идут главы с рисунками. Руководитель практики
в бланке не меняется.
"""

from __future__ import annotations

import csv
import shutil
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(
    "/home/dizel/Загрузки/Telegram Desktop/01_04_02_ИМиИТ,_М25,_Образец_отчета_НИР_2.docx"
)
OUT = ROOT / "docs" / "reports" / "Синев_Денис_М-25_НИР_2.docx"
SUMMARY = ROOT / "reports" / "ml" / "compare_summary.csv"
CURRENT = ROOT / "reports" / "current"
ML = ROOT / "reports" / "ml"

TITLES = {
    "zscore": "z-оценка",
    "iqr": "межквартильный размах",
    "iforest": "Isolation Forest",
    "lof": "LOF",
    "ocsvm": "One-Class SVM",
    "knn": "kNN",
    "pca": "PCA",
    "hbos": "HBOS",
    "mahalanobis": "Махаланобис",
    "elliptic": "эллиптическая оболочка",
    "gmm": "одна гауссиана",
    "kmeans": "k-средних",
}
ORDER = list(TITLES)
KPI_SHORT = ("ocsvm", "knn")


def font(run, size=14, bold=False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(0, 0, 0)
    run.font.italic = False
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rfonts.set(qn(attr), "Times New Roman")


def write(paragraph, text, *, size=14, bold=False, align="justify", indent=True, before=0, after=0) -> None:
    paragraph.clear()
    if align == "center":
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "left":
        paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    else:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt = paragraph.paragraph_format
    fmt.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.first_line_indent = Cm(1.25 if indent and align == "justify" else 0)
    run = paragraph.add_run(text)
    font(run, size, bold)


def insert_before(anchor) -> Paragraph:
    new_p = OxmlElement("w:p")
    anchor._p.addprevious(new_p)
    return Paragraph(new_p, anchor._parent)


def body(anchor, text, **kwargs) -> None:
    write(insert_before(anchor), text, **kwargs)


def heading(anchor, text) -> None:
    body(anchor, text, bold=True, align="center", indent=False, before=12, after=8)


def subhead(anchor, text) -> None:
    body(anchor, text, bold=True, align="left", indent=False, before=10, after=4)


def caption(anchor, text) -> None:
    body(anchor, text, size=12, align="center", indent=False, after=8)


def page_break(anchor) -> None:
    paragraph = insert_before(anchor)
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run()
    run.add_break(WD_BREAK.PAGE)
    font(run, 14)


def picture(doc: Document, anchor, path: Path, text: str, width=14.5) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6)
    run = paragraph.add_run()
    run.add_picture(str(path), width=Cm(width))
    anchor._p.addprevious(paragraph._p)
    caption(anchor, text)


def shade_header(cell) -> None:
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), "F2F2F2")
    shd.set(qn("w:val"), "clear")
    tcPr.append(shd)


def add_table(doc: Document, anchor, headers, rows, bold_row=None) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Сетка таблицы1"
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(header)
        font(run, 11, True)
        shade_header(cell)
    for r, row in enumerate(rows, start=1):
        mark = bold_row is not None and row[0] == bold_row
        for c, value in enumerate(row):
            cell = table.rows[r].cells[c]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(value)
            font(run, 11, mark)
    anchor._p.addprevious(table._tbl)


def set_cell(cell, text, size=12, bold=False) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run(text)
    font(run, size, bold)


def load_summary():
    table = {}
    with SUMMARY.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            table[(row["model"], row["source"])] = row
    return table


def metric(row, key) -> str:
    return f"{float(row[key]):.3f}".replace(".", ",")


def points(row, key) -> str:
    return f"{int(row[key]):,}".replace(",", " ")


def metric_rows(summary, source, models):
    out = []
    for name in models:
        row = summary[(name, source)]
        out.append(
            [
                TITLES[name],
                metric(row, "PR-AUC"),
                metric(row, "P"),
                metric(row, "R"),
                points(row, "n_train"),
                points(row, "n_test"),
            ]
        )
    return out


def fill_form(doc: Document) -> Paragraph:
    paragraphs = doc.paragraphs
    for index, paragraph in enumerate(paragraphs):
        text = paragraph.text.strip()
        prev = paragraphs[index - 1].text.strip() if index else ""
        if text == "___________________________" and "Автор" in prev:
            write(paragraph, "Синев Денис Евгеньевич", bold=True, align="center", indent=False)
        elif text.startswith("____") and "Фамилия, Имя, Отчество" in paragraphs[index + 1].text:
            write(paragraph, "Синев Денис Евгеньевич", bold=True, align="center", indent=False)
        elif text.startswith("Научный руководитель практики:"):
            write(
                paragraph,
                "Научный руководитель практики: к.ф.-м.н., доцент Секорин Всеслав Станиславович",
                align="left",
                indent=False,
            )
        elif text.startswith("Научный руководитель:") and "/" in text:
            write(
                paragraph,
                "Научный руководитель: ________________________/В.С.Секорин",
                align="left",
                indent=False,
            )
        elif text.startswith("Научный руководитель ") and "/" in text:
            write(
                paragraph,
                "Научный руководитель ___________________________/В.С.Секорин",
                align="left",
                indent=False,
            )
        elif text.startswith("____") and index + 1 < len(paragraphs) and paragraphs[index + 1].text.strip().startswith("(ФИО"):
            write(paragraph, "Синев Денис Евгеньевич", bold=True, align="center", indent=False)

    # Текст задания — в пустые абзацы бланка, дату выдачи не сдвигаем.
    start = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip() == "Индивидуальное задание на практику:")
    end = next(i for i, p in enumerate(doc.paragraphs) if p.text.strip().startswith("Дата выдачи задания"))
    lines = [
        "Подготовка телеметрии четырёх источников и выбор метода обнаружения аномалий без учителя.",
        "1. Привести NAB, KPI, Prometheus и Zabbix к единой схеме из шести колонок и зафиксировать состав наборов.",
        "2. Построить общее признаковое пространство ряда. Оценку качества выполнять только на размеченных наборах NAB и KPI.",
        "3. Сравнить двенадцать детекторов без учителя при временном разбиении выборки. Метку аномалии при обучении не использовать.",
        "4. Выбрать модель по метрике PR-AUC, представить таблицу и графики. Сервис оповещения относится к следующему этапу работы.",
    ]
    slots = [p for p in doc.paragraphs[start + 1 : end] if not p.text.strip()]
    if len(slots) < len(lines):
        raise SystemExit("В бланке не хватает пустых строк под задание")
    for paragraph, line in zip(slots, lines):
        write(paragraph, line, align="justify", indent=True)

    diary = doc.tables[1]
    tasks = [
        ("1.", "Получение индивидуального задания", "14.12.2026", "Выполнено"),
        ("2.", "Анализ источников данных и построение признакового пространства", "15.12.2026 – 17.12.2026", "Выполнено"),
        ("3.", "Сравнительный анализ двенадцати детекторов на наборах NAB и KPI", "18.12.2026 – 21.12.2026", "Выполнено"),
        ("4.", "Интерпретация результатов, выбор модели и оформление отчёта", "22.12.2026 – 24.12.2026", "Выполнено"),
        ("5.", "Защита практики", "25.12.2026", "Выполнено"),
    ]
    for row_index, task in enumerate(tasks, start=1):
        for col, value in enumerate(task):
            set_cell(diary.rows[row_index].cells[col], value, size=12, bold=(col == 0))

    return next(p for p in doc.paragraphs if p.text.strip().startswith("ХАРАКТЕРИСТИКА"))


def write_report(doc: Document, anchor, summary) -> None:
    page_break(anchor)
    heading(anchor, "Содержание")
    for line in [
        "Введение",
        "1. Подготовка данных",
        "2. Методика сравнительного анализа",
        "3. Результаты и выбор модели",
        "Заключение",
        "Список литературы",
    ]:
        body(anchor, line, align="left", indent=False)

    page_break(anchor)
    heading(anchor, "Введение")
    body(
        anchor,
        "Целью научно-исследовательской работы является подготовка телеметрии микросервисов "
        "к обнаружению аномалий и выбор детектора, пригодного для последующего включения в систему мониторинга. "
        "Объект исследования — временные ряды метрик. Предмет исследования — методы обнаружения аномалий без учителя "
        "и протокол их сравнения на размеченных наборах.",
    )
    body(
        anchor,
        "В работе решены следующие задачи: приведение источников NAB, KPI, Prometheus и Zabbix "
        "к единой схеме данных; построение признакового пространства ряда; сравнительный анализ "
        "двенадцати детекторов на наборах NAB и KPI; выбор модели по метрике PR-AUC. "
        "Программная реализация сервиса оповещения в объём настоящей работы не входит "
        "и рассматривается как следующий этап.",
    )
    body(
        anchor,
        "Отчёт построен в соответствии с индивидуальным заданием. В первом разделе описаны источники, "
        "состав наборов и признаки. Во втором разделе изложен протокол сравнения. "
        "В третьем разделе приведены численные результаты и обоснован выбор модели Isolation Forest.",
    )

    heading(anchor, "1. Подготовка данных")
    subhead(anchor, "1.1. Источники и единая схема")
    body(
        anchor,
        "Наблюдение представляется шестью полями: момент времени, идентификатор сервиса или узла, "
        "имя метрики, числовое значение, метка и источник. Метка принимает значение 0 для нормального состояния, "
        "1 для размеченной аномалии и −1 при отсутствии разметки. "
        "Признаки вычисляются внутри одного ряда, заданного тройкой «источник, сервис, метрика». "
        "Скользящее окно не пересекает границу ряда.",
    )
    body(
        anchor,
        "Источники различаются по наличию разметки, шагу дискретизации и смыслу измеряемых величин. "
        "Наборы NAB и KPI содержат метки и используются для количественной оценки детекторов. "
        "Выгрузки Prometheus и Zabbix получены с промышленного контура и меток аномалий не содержат. "
        "Объединение всех источников в одну выборку с последующим расчётом общей метрики качества "
        "методологически некорректно, поэтому оценка выполняется раздельно и только на размеченных рядах.",
    )
    add_table(doc, 
        anchor,
        ["Источник", "Характеристика", "Метка", "Назначение"],
        [
            ["NAB", "58 рядов, эталонный набор", "0 или 1", "оценка детекторов"],
            ["KPI", "бизнес-показатели, файлы обучения и проверки", "0 или 1", "оценка детекторов"],
            ["Prometheus", "метрики сервисов", "−1", "вход системы мониторинга"],
            ["Zabbix", "история и тренды", "−1", "вход системы мониторинга"],
        ],
    )
    caption(anchor, "Таблица 1. Назначение источников данных")

    subhead(anchor, "1.2. Состав наборов")
    body(
        anchor,
        "Объединённый набор содержит 6 292 551 наблюдение. "
        "Набор NAB включает 365 541 точку, из них 332 046 соответствуют нормальному состоянию "
        "и 33 495 — аномалии. Набор KPI включает 5 922 913 точек, из них 5 788 799 нормальных "
        "и 134 114 аномальных. В том же файле присутствуют 4 097 точек Prometheus, все с меткой −1. "
        "Живые выгрузки Prometheus и Zabbix в объединённый файл не включались и хранятся отдельно.",
    )
    picture(doc, 
        anchor,
        CURRENT / "NAB" / "anomaly_distribution.png",
        "Рис. 1. Метки NAB: 332 046 точек нормы и 33 495 аномалий.",
        width=12,
    )
    picture(doc, 
        anchor,
        CURRENT / "KPI" / "anomaly_distribution.png",
        "Рис. 2. Метки KPI: 5 788 799 точек нормы и 134 114 аномалий.",
        width=12,
    )
    body(
        anchor,
        "Данные Prometheus загружаются из локальных файлов формата Parquet. "
        "Выгрузка содержит 772 файла и охватывает период с 4 августа 2026 года; "
        "источник данных — сервер 195.58.153.88:9090. "
        "В составе выгрузки представлены ряды backend, bot, worker, postgres, redis, node-exporter "
        "и проверок blackbox. Задание cAdvisor не содержит рядов, поэтому метрики узла берутся из node-exporter. "
        "Корзины гистограмм и служебные ряды процесса исполнения в признаковое пространство не включаются.",
    )
    body(
        anchor,
        "Данные Zabbix получены из дампа базы данных. История содержит 16 626 504 строки: "
        "имя метрики соответствует ключу элемента данных, идентификатор сервиса — узлу. "
        "Тренды содержат 14 380 893 строки; значение представляет собой среднее за интервал, "
        "в имени метрики указано зерно trend_avg. История и тренды относятся к разным масштабам времени "
        "и в один ряд не объединяются.",
    )

    subhead(anchor, "1.3. Признаковое пространство")
    body(
        anchor,
        "Для каждого ряда вычисляются восемь признаков и сохраняется исходное значение метрики. "
        "Используются скользящие среднее и стандартное отклонение с окнами 5 и 15, "
        "минимум и максимум окна длины 5, приращение и относительное приращение. "
        "Начальные точки, для которых окно ещё не сформировано, заполняются нулевым значением, "
        "что позволяет сохранить ряд в обучающей выборке.",
    )
    body(
        anchor,
        "На ряде температуры набора NAB резкое изменение уровня отражается и в скользящем среднем, "
        "и в стандартном отклонении. Счётчик времени простоя процессора из node-exporter монотонно возрастает. "
        "Использование абсолютного уровня такого ряда приводит к тому, что более поздние наблюдения "
        "систематически отличаются от более ранних. Информативным для детектора является приращение, "
        "поэтому признак delta входит в обязательный набор.",
    )
    picture(doc, 
        anchor,
        CURRENT / "NAB" / "features_data.png",
        "Рис. 3. Ряд температуры набора NAB: значение метрики и скользящие признаки.",
    )
    picture(doc, 
        anchor,
        CURRENT / "PROMETHEUS" / "features_data.png",
        "Рис. 4. Счётчик времени простоя процессора из node-exporter. Для обнаружения аномалий используется приращение.",
    )

    heading(anchor, "2. Методика сравнительного анализа")
    subhead(anchor, "2.1. Протокол обучения и проверки")
    body(
        anchor,
        "Все двенадцать методов относятся к обучению без учителя. "
        "На этапе обучения модели передаётся только вектор признаков. "
        "Метка аномалии используется исключительно при расчёте precision, recall и PR-AUC "
        "на проверочной части ряда.",
    )
    body(
        anchor,
        "Случайное перемешивание наблюдений не применяется. Аномальные состояния образуют интервалы во времени. "
        "Перемешивание приводит к попаданию фрагментов одного интервала и в обучение, и в проверку, "
        "что завышает оценку качества относительно режима, в котором будущие наблюдения недоступны.",
    )
    body(
        anchor,
        "Для набора NAB обучающая часть ряда завершается перед первым размеченным окном аномалии. "
        "При отсутствии окон разрез выполняется на уровне 70 % временной протяжённости ряда. "
        "Для набора KPI обучающая и проверочная выборки заданы отдельными файлами организаторов. "
        "Точки обучения, по времени попадающие в проверочный интервал того же ряда, исключаются.",
    )
    body(
        anchor,
        "Основной метрикой сравнения является PR-AUC. Доля аномалий мала, поэтому доля верных ответов "
        "на всём ряде слабо различает методы: правило, всегда относящее наблюдение к норме, "
        "получает высокое значение этой величины. Кривые ROC рассчитываются дополнительно. "
        "По ROC методы различаются слабее, чем по PR-AUC, поэтому выбор модели выполняется по PR-AUC.",
    )
    body(
        anchor,
        "Если метод возвращает непрерывную оценку аномальности, бинарное решение принимается по порогу, "
        "равному 97,5-му перцентилю оценок на обучающей части. "
        "Порог может быть изменён на последующем этапе в зависимости от допустимой доли ложных срабатываний.",
    )

    subhead(anchor, "2.2. Состав сравниваемых методов")
    body(
        anchor,
        "Всем методам подаётся один и тот же вектор признаков. Масштабирование выполняется "
        "по обучающей части соответствующего ряда. "
        "В качестве базовых правил используются z-оценка и межквартильный размах по значению метрики. "
        "z-оценка относит точку к аномалиям при отклонении более чем на три стандартных отклонения от среднего. "
        "Правило межквартильного размаха относит к аномалиям наблюдения, выходящие за границы "
        "1,5 межквартильного размаха. Эти правила задают уровень, относительно которого оцениваются остальные методы.",
    )
    body(
        anchor,
        "К методам, учитывающим окрестность наблюдения, относятся Isolation Forest, LOF, One-Class SVM и kNN. "
        "Isolation Forest строит ансамбль случайных деревьев: аномальное наблюдение отделяется "
        "от основной массы за меньшее число разбиений. LOF оценивает локальную плотность "
        "и относит к аномалиям точки, плотность окрестности которых ниже плотности окрестностей соседей. "
        "One-Class SVM строит границу области, содержащей обучающие наблюдения. "
        "kNN использует расстояние до ближайших соседей.",
    )
    body(
        anchor,
        "Шесть методов описывают форму распределения. PCA оценивает ошибку восстановления наблюдения "
        "по нескольким главным компонентам. HBOS строит гистограммы по каждому признаку. "
        "Расстояние Махаланобиса учитывает корреляцию признаков. "
        "Эллиптическая оболочка аппроксимирует основную массу наблюдений эллипсоидом. "
        "Однокомпонентная гауссова модель оценивает плотность, метод k-средних — расстояние до ближайшего центра. "
        "Наблюдение, удалённое от основной массы, относится к аномалиям.",
    )
    body(
        anchor,
        "Для One-Class SVM и kNN установлены ограничения на объём обучения: 10 000 и 20 000 точек соответственно. "
        "Ряд, превышающий ограничение, данным методом не обрабатывается. "
        "Параметры эллиптической оболочки оцениваются не более чем по 8 000 случайно выбранным точкам обучающей части. "
        "Предварительный прогон на трёх рядах NAB в итоговую таблицу не включается, "
        "поскольку его объём недостаточен для выбора модели.",
    )
    body(
        anchor,
        "Итоговый эксперимент выполнен 24 октября 2026 года. Набор NAB использован полностью: "
        "58 рядов, 365 558 точек. Для KPI взят срез из восьми рядов — первые восемь идентификаторов "
        "пересечения файлов обучения и проверки. Объём среза составляет 822 319 точек обучения "
        "и 798 580 точек проверки. Полные файлы KPI, содержащие около трёх миллионов наблюдений "
        "в каждой части, в оперативную память целиком не загружались.",
    )

    heading(anchor, "3. Результаты и выбор модели")
    subhead(anchor, "3.1. Результаты на наборе NAB")
    body(
        anchor,
        "На наборе NAB для десяти методов объём выборки совпадает: 135 755 точек обучения "
        "и 229 803 точки проверки. Для One-Class SVM один длинный ряд исключён ограничением объёма, "
        "поэтому в соответствующей строке указаны иные значения. "
        "Наибольшее значение PR-AUC получено для Isolation Forest и составляет 0,207. "
        "Ближайший результат показывает HBOS: 0,206. Различие мало, и одного набора NAB "
        "недостаточно для окончательного выбора. z-оценка обеспечивает более высокую точность, "
        "однако полнота составляет 0,116.",
    )
    headers = ["Модель", "PR-AUC", "Precision", "Recall", "Обучение", "Проверка"]
    add_table(doc, anchor, headers, metric_rows(summary, "NAB", ORDER), bold_row="Isolation Forest")
    caption(anchor, "Таблица 2. NAB, 58 рядов. У One-Class SVM на один ряд меньше.")
    picture(doc, 
        anchor,
        ML / "pr_auc_bars_NAB.png",
        "Рис. 5. Значения PR-AUC на наборе NAB.",
    )
    picture(doc, 
        anchor,
        ML / "cm_NAB_iforest.png",
        "Рис. 6. Матрица ошибок Isolation Forest на NAB.",
        width=12,
    )

    subhead(anchor, "3.2. Результаты на срезе KPI")
    body(
        anchor,
        "На срезе KPI десять методов обучены на всех 822 319 точках. "
        "Для Isolation Forest получены PR-AUC 0,464, полнота 0,870 и точность 0,112. "
        "z-оценка на том же срезе даёт точность 0,649 и полноту 0,061: "
        "число ложных срабатываний невелико, однако большая часть аномалий остаётся необнаруженной. "
        "Для задачи мониторинга предпочтителен режим с высокой полнотой. "
        "Порог 97,5 % может быть повышен на этапе эксплуатации, если доля ложных срабатываний окажется неприемлемой.",
    )
    main_models = [name for name in ORDER if name not in KPI_SHORT]
    add_table(doc, anchor, headers, metric_rows(summary, "KPI", main_models), bold_row="Isolation Forest")
    caption(anchor, "Таблица 3. KPI, восемь рядов, обучение на всём срезе: 822 319 и 798 580 точек.")
    body(
        anchor,
        "Методы One-Class SVM и kNN в таблицу 3 не включены. На срезе KPI они обработали только два коротких ряда "
        "объёмом 17 568 точек обучения и 17 568 точек проверки. "
        "Полученные значения PR-AUC составляют 0,418 и 0,383. "
        "Эти результаты относятся к иной выборке и с результатами остальных методов не сопоставляются.",
    )
    add_table(doc, anchor, headers, metric_rows(summary, "KPI", list(KPI_SHORT)))
    caption(anchor, "Таблица 4. KPI, только два коротких ряда. В общий рейтинг не входит.")
    body(
        anchor,
        "На полном срезе за Isolation Forest следуют расстояние Махаланобиса (0,385), метод k-средних (0,378), "
        "гауссова модель (0,374) и HBOS (0,355). Ансамбль методов не строился. "
        "Объединение ответов обосновано лишь при различии типов ошибок, что в настоящей работе не исследовалось. "
        "Поэтому для дальнейшего использования выбрана одна модель.",
    )
    picture(doc, 
        anchor,
        ML / "pr_auc_bars_KPI.png",
        "Рис. 7. Значения PR-AUC на срезе KPI. Столбцы One-Class SVM и kNN соответствуют двум коротким рядам.",
    )
    picture(doc, 
        anchor,
        ML / "pr_curves_KPI.png",
        "Рис. 8. Кривые precision–recall на срезе KPI.",
    )
    picture(doc, 
        anchor,
        ML / "roc_curves_KPI.png",
        "Рис. 9. Кривые ROC на срезе KPI.",
    )
    picture(doc, 
        anchor,
        ML / "cm_KPI_iforest.png",
        "Рис. 10. Матрица ошибок Isolation Forest на срезе KPI: 9 224 обнаруженные аномалии, 1 383 пропуска, 73 407 ложных срабатываний.",
        width=12,
    )
    body(
        anchor,
        "Сумма 9 224 обнаруженных аномалий и 1 383 пропусков составляет 10 607 аномальных точек проверочной части. "
        "При полноте 0,870 метод относит к аномалиям также 73 407 наблюдений нормального класса. "
        "Порог определялся по обучающей части и по меткам проверки не подбирался.",
    )

    subhead(anchor, "3.3. Выбор модели и направление дальнейшей работы")
    body(
        anchor,
        "Для последующего использования выбран метод Isolation Forest. "
        "На наборе NAB он занимает первое место при малом отрыве от HBOS. "
        "На срезе KPI отрыв существенен, причём набор KPI по характеру рядов ближе к прикладной телеметрии.",
    )
    body(
        anchor,
        "Сохранённый файл обученной модели в рамках работы не формировался. "
        "Обучение выполняется отдельно для каждого ряда, и модель, построенная на одном ряде, "
        "не переносится на ряд иной природы. Результатом этапа являются протокол сравнения, "
        "сводная таблица и графики. Правило применения модели фиксируется так: "
        "тот же вектор признаков, тот же способ задания порога, отдельное обучение на ряде.",
    )
    body(
        anchor,
        "Следующим этапом является программный сервис, размещаемый рядом с Prometheus или Zabbix. "
        "Сервис должен читать конфигурацию источника, использовать последние наблюдения ряда, "
        "вычислять те же признаки с окном 15 и передавать оповещение через webhook. "
        "Реализация контейнера в настоящей работе не выполнялась.",
    )

    heading(anchor, "Заключение")
    body(
        anchor,
        "В ходе работы телеметрия четырёх источников приведена к единой схеме. "
        "Наборы NAB и KPI использованы для количественной оценки, выгрузки Prometheus и Zabbix — "
        "как источники промышленной телеметрии без разметки. "
        "Двенадцать детекторов сравнены при временном разбиении выборки и без использования метки на этапе обучения.",
    )
    body(
        anchor,
        "По метрике PR-AUC выбран метод Isolation Forest: 0,207 на наборе NAB и 0,464 на срезе KPI. "
        "На срезе KPI при принятом пороге метод не обнаруживает 1 383 аномалии из 10 607 "
        "и формирует 73 407 ложных срабатываний. "
        "Результаты One-Class SVM и kNN на наборе KPI получены на иной выборке и в выбор модели не включались.",
    )
    body(
        anchor,
        "Дальнейшая работа состоит в сохранении выбранной модели и реализации сервиса мониторинга. "
        "Подготовка научной публикации по результатам сравнения выполняется отдельно.",
    )

    heading(anchor, "Список литературы")
    literature = [
        "Chandola V., Banerjee A., Kumar V. Anomaly Detection: A Survey // ACM Computing Surveys. — 2009. — Vol. 41, no. 3. — P. 15:1–15:58.",
        "Lavin A., Ahmad S. Evaluating Real-time Anomaly Detection Algorithms — the Numenta Anomaly Benchmark // Proceedings of the 14th International Conference on Machine Learning and Applications (ICMLA). — 2015. — P. 38–44.",
        "NetManAIOps. KPI Anomaly Detection [Электронный ресурс]. — URL: https://github.com/NetManAIOps/KPI-Anomaly-Detection (дата обращения: 18.12.2026).",
        "Liu F. T., Ting K. M., Zhou Z.-H. Isolation Forest // Proceedings of the 8th IEEE International Conference on Data Mining. — 2008. — P. 413–422.",
        "Breunig M. M., Kriegel H.-P., Ng R. T., Sander J. LOF: Identifying Density-Based Local Outliers // ACM SIGMOD Record. — 2000. — Vol. 29, no. 2. — P. 93–104.",
        "Schölkopf B., Platt J. C., Shawe-Taylor J., Smola A. J., Williamson R. C. Estimating the Support of a High-Dimensional Distribution // Neural Computation. — 2001. — Vol. 13, no. 7. — P. 1443–1471.",
        "Goldstein M., Dengel A. Histogram-based Outlier Score (HBOS): A Fast Unsupervised Anomaly Detection Algorithm // KI-2012: Poster and Demo Track. — 2012. — P. 59–63.",
        "Prometheus. HTTP API [Электронный ресурс]. — URL: https://prometheus.io/docs/prometheus/latest/querying/api/ (дата обращения: 18.12.2026).",
        "Zabbix. Documentation [Электронный ресурс]. — URL: https://www.zabbix.com/documentation (дата обращения: 18.12.2026).",
    ]
    for index, line in enumerate(literature, start=1):
        body(anchor, f"{index}. {line}", align="justify", indent=False, after=4)


def main() -> None:
    if not TEMPLATE.is_file():
        raise SystemExit(f"Нет бланка: {TEMPLATE}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(TEMPLATE, OUT)
    doc = Document(OUT)
    anchor = fill_form(doc)
    write_report(doc, anchor, load_summary())
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()

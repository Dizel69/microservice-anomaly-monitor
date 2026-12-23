#!/usr/bin/env python3
"""Отчёт по научно-исследовательской работе 2 (декабрь 2026).

Продолжение docs/reports/01_первый_отчёт.docx: состав четырёх источников,
сравнение двенадцати детекторов и выбор Isolation Forest.
Цифры качества читаются из reports/ml/compare_summary.csv.
Старые числа первого отчёта сюда не подставляются.

Запуск из корня репозитория:
    .venv/bin/python scripts/generate_nir2_report.py
"""

from __future__ import annotations

import csv
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, Twips

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "docs" / "reports" / "02_отчёт_нир_декабрь_2026.docx"
SUMMARY_CSV = ROOT / "reports" / "ml" / "compare_summary.csv"
CURRENT = ROOT / "reports" / "current"
ML = ROOT / "reports" / "ml"

MODEL_TITLES = {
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
    "gmm": "смесь гауссиан",
    "kmeans": "k-средних",
}

# На KPI эти две модели посчитаны только на двух коротких рядах.
KPI_SHORT_MODELS = ("ocsvm", "knn")


class _FigCounter:
    def __init__(self) -> None:
        self.n = 1

    def caption(self, text: str) -> str:
        cap = f"Рис. {self.n}. {text}"
        self.n += 1
        return cap


FIG = _FigCounter()


def _set_run_font(run, size_pt: int = 14, bold: bool = False) -> None:
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:cs"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    run._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")


def _set_normal_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(14)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style._element.rPr.rFonts.set(qn("w:ascii"), "Times New Roman")
    style._element.rPr.rFonts.set(qn("w:hAnsi"), "Times New Roman")
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_after = Pt(0)


def _set_margins(doc: Document) -> None:
    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        _add_page_number(section)


def _add_page_number(section) -> None:
    footer = section.footer
    footer.is_linked_to_previous = False
    paragraph = footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    _set_run_font(run, 12)

    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(end)


def add_paragraph(
    doc: Document,
    text: str,
    *,
    align=WD_ALIGN_PARAGRAPH.JUSTIFY,
    size: int = 14,
    bold: bool = False,
    space_before: int = 0,
    space_after: int = 0,
    first_line_indent_cm: float = 1.25,
) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    if first_line_indent_cm and align == WD_ALIGN_PARAGRAPH.JUSTIFY:
        paragraph.paragraph_format.first_line_indent = Cm(first_line_indent_cm)
    else:
        paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run(text)
    _set_run_font(run, size, bold)


def add_center(doc: Document, text: str, size: int = 14, bold: bool = False, space_before: int = 0) -> None:
    add_paragraph(
        doc,
        text,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=size,
        bold=bold,
        space_before=space_before,
        first_line_indent_cm=0,
    )


def add_heading(doc: Document, title: str) -> None:
    add_paragraph(
        doc,
        title,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=14,
        bold=True,
        space_before=12,
        space_after=12,
        first_line_indent_cm=0,
    )


def add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for cell in table.rows[0].cells:
        cell.width = Twips(1400)
    for index, header in enumerate(headers):
        cell = table.rows[0].cells[index]
        cell.text = ""
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(header)
        _set_run_font(run, 11, bold=True)
    for row_index, row in enumerate(rows, start=1):
        for col_index, value in enumerate(row):
            cell = table.rows[row_index].cells[col_index]
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(value)
            _set_run_font(run, 11, bold=(value == "Isolation Forest"))
    doc.add_paragraph()


def add_image(doc: Document, path: Path, caption: str, width_cm: float = 14.5) -> None:
    if not path.is_file():
        raise FileNotFoundError(path)
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    cap.paragraph_format.space_after = Pt(6)
    caption_run = cap.add_run(caption)
    _set_run_font(caption_run, 12)


def page_break(doc: Document) -> None:
    doc.add_page_break()


def fmt_metric(value: str) -> str:
    return f"{float(value):.3f}".replace(".", ",")


def fmt_int(value: str | int) -> str:
    return f"{int(value):,}".replace(",", " ")


def load_summary() -> dict[tuple[str, str], dict[str, str]]:
    table: dict[tuple[str, str], dict[str, str]] = {}
    with SUMMARY_CSV.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            table[(row["model"], row["source"])] = row
    return table


def metric_rows(
    summary: dict[tuple[str, str], dict[str, str]],
    source: str,
    models: list[str],
) -> list[list[str]]:
    rows: list[list[str]] = []
    for model in models:
        row = summary[(model, source)]
        rows.append(
            [
                MODEL_TITLES[model],
                fmt_metric(row["PR-AUC"]),
                fmt_metric(row["P"]),
                fmt_metric(row["R"]),
                fmt_int(row["n_train"]),
                fmt_int(row["n_test"]),
            ]
        )
    return rows


def title_page(doc: Document) -> None:
    for line in [
        "МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ",
        "РОССИЙСКОЙ ФЕДЕРАЦИИ",
        "Федеральное государственное бюджетное",
        "образовательное учреждение высшего образования",
        "«Тверской государственный университет»",
        "Институт математики и информационных технологий",
        "Направление 01.04.02 – Прикладная математика и информатика",
        "Профиль подготовки «Системное программирование»",
    ]:
        add_center(doc, line)
    add_center(doc, "Отчет по итогам производственной практики", bold=True, space_before=12)
    add_center(doc, "(научно-исследовательская работа 2)")
    add_center(doc, "2026–2027 уч. год, 1 семестр")
    add_center(doc, "Группа М-25", space_before=6)
    add_center(doc, "Автор: студент 2 курса", space_before=12)
    add_center(doc, "Синев Денис Евгеньевич", bold=True)
    add_center(doc, "Руководитель практики:", space_before=12)
    add_center(doc, "д.ф.-м.н., профессор Дудаков С. М.")
    add_center(doc, "Научный руководитель:")
    add_center(doc, "к.ф.-м.н., доцент Секорин В. С.")
    add_center(doc, "Оценка: ____________________", space_before=18)
    add_center(doc, "__________________________")
    add_center(doc, "(подпись)")
    add_center(doc, "Тверь – 2026", bold=True, space_before=18)


def individual_assignment(doc: Document) -> None:
    page_break(doc)
    for line in [
        "Министерство науки и высшего образования Российской Федерации",
        "ФГБОУ ВО «Тверской государственный университет»",
        "Институт математики и информационных технологий",
    ]:
        add_center(doc, line)
    add_center(doc, "ИНДИВИДУАЛЬНОЕ ЗАДАНИЕ НА ПРАКТИКУ", bold=True, space_before=12)
    add_center(doc, "Синев Денис Евгеньевич", bold=True, space_before=6)
    add_center(doc, "Фамилия, имя, отчество студента полностью", size=12)
    add_paragraph(doc, "Направление подготовки: 01.04.02 Прикладная математика и информатика", space_before=8)
    add_paragraph(doc, "Направленность (профиль) программы: Системное программирование")
    add_paragraph(doc, "Группа: М-25. Курс: 2.")
    add_paragraph(doc, "Вид практики: производственная")
    add_paragraph(doc, "Тип практики: научно-исследовательская работа 2")
    add_paragraph(doc, "Руководитель практики: д.ф.-м.н., профессор Дудаков Сергей Михайлович")
    add_paragraph(doc, "Научный руководитель: к.ф.-м.н., доцент Секорин Всеслав Станиславович")
    add_paragraph(
        doc,
        "Индивидуальное задание на практику: сравнение алгоритмов обнаружения аномалий "
        "без учителя на телеметрии микросервисов и выбор детектора для дальнейшего сервиса. "
        "Задание включает пункты:",
        space_before=8,
    )
    for item in [
        "Зафиксировать состав данных четырёх источников (NAB, KPI, Prometheus, Zabbix) в одной схеме из шести колонок и одном признаковом пространстве.",
        "Сравнить двенадцать детекторов без учителя на размеченных рядах NAB и KPI при временном разрезе. Метку в обучение не подавать.",
        "Выбрать модель по PR-AUC и сохранить сводную таблицу, кривые и матрицы ошибок.",
        "Описать полученный результат и следующий шаг: сохранение выбранного детектора и сервис рядом с Prometheus или Zabbix.",
    ]:
        add_paragraph(doc, item)
    add_paragraph(doc, "Дата выдачи задания: 13.08.2026 года", space_before=8)
    add_paragraph(doc, "Руководитель практики   ___________________ / С. М. Дудаков", space_before=12)
    add_paragraph(doc, "Научный руководитель   ___________________ / В. С. Секорин")


def diary(doc: Document) -> None:
    page_break(doc)
    add_heading(doc, "ДНЕВНИК ПРАКТИКИ")
    add_table(
        doc,
        ["№", "Задачи", "Планируемые сроки", "Выполнение"],
        [
            [
                "1",
                "Четвёртый источник (Zabbix) и состав размеченного набора",
                "13.08.2026 – 20.09.2026",
                "вып.",
            ],
            [
                "2",
                "Протокол эксперимента и прогон двенадцати детекторов",
                "20.09.2026 – 24.10.2026",
                "вып.",
            ],
            [
                "3",
                "Выбор модели, сводная таблица и графики",
                "24.10.2026",
                "вып.",
            ],
            [
                "4",
                "Черновик текста диссертации и задание на ВКР",
                "25.10.2026 – 30.10.2026",
                "вып.",
            ],
            [
                "5",
                "Отчёт по итогам этапа",
                "01.12.2026 – 18.12.2026",
                "вып.",
            ],
        ],
    )
    add_paragraph(
        doc,
        "Отметка о выполнении проставляется руководителем практики.",
        first_line_indent_cm=0,
    )


def contents(doc: Document) -> None:
    page_break(doc)
    add_heading(doc, "Содержание")
    for line in [
        "Индивидуальное задание на практику",
        "Дневник практики",
        "1. Состав данных",
        "2. Протокол сравнения детекторов",
        "3. Результаты и выбор модели",
        "4. Следующий этап",
        "Заключение",
        "Аттестационный лист",
        "Характеристика на обучающегося",
    ]:
        add_paragraph(doc, line, first_line_indent_cm=0)


def chapter_data(doc: Document) -> None:
    page_break(doc)
    add_heading(doc, "1. Состав данных")
    add_paragraph(
        doc,
        "Первая научно-исследовательская работа (май–июнь 2026 года) собрала конвейер "
        "для NAB, KPI и Prometheus. За отчётный период конвейер доведён до четырёх источников: "
        "добавлен Zabbix, а размеченный набор зафиксирован в том виде, в котором он используется "
        "для сравнения моделей.",
    )
    add_paragraph(
        doc,
        "Каждая точка хранится в шести колонках: timestamp, service, metric_name, value, label, source. "
        "Метка label равна 0 для нормы, 1 для аномалии и −1, если разметки нет. "
        "Признаки считаются внутри ряда (source, service, metric_name) и не пересекают границу ряда: "
        "скользящие среднее и стандартное отклонение с окнами 5 и 15, минимум и максимум окна 5, "
        "приращение value и относительное приращение. В модель уходят исходное value и эти восемь признаков. "
        "Пропуски в начале окна заполняются нулём.",
    )
    add_paragraph(
        doc,
        "Роли источников разные. NAB и KPI размечены, по ним считается качество. "
        "Prometheus и Zabbix приходят с промышленного контура без меток аномалий, "
        "поэтому в таблицу precision, recall и PR-AUC они не входят. "
        "Один общий числовой столбец из всех источников не собирается: у рядов разные шаг, масштаб и смысл.",
    )
    add_table(
        doc,
        ["Источник", "Что это", "Метка", "Как используется"],
        [
            ["NAB", "58 рядов, бенчмарк", "0/1, окна", "сравнение детекторов"],
            ["KPI", "бизнес-KPI, train и ground truth", "0/1", "сравнение детекторов"],
            ["Prometheus", "живая телеметрия сервисов", "−1", "вход будущего сервиса"],
            ["Zabbix", "история и тренды", "−1", "второй вход будущего сервиса"],
        ],
    )
    add_paragraph(
        doc,
        "Исправленный объединённый прогон августа 2026 года содержит 6 292 551 строку. "
        "NAB: 365 541 точка, из них 332 046 нормы и 33 495 аномалий. "
        "KPI: 5 922 913 точек, из них 5 788 799 нормы и 134 114 аномалий. "
        "Prometheus в этом файле: 4 097 точек, все с меткой −1. "
        "Живые выгрузки Prometheus и Zabbix в этот файл не входили и лежат отдельно.",
    )
    add_image(
        doc,
        CURRENT / "NAB" / "features_data.png",
        FIG.caption("Ряд температуры из NAB: значение и скользящие признаки."),
    )
    add_image(
        doc,
        CURRENT / "NAB" / "anomaly_distribution.png",
        FIG.caption("Метки NAB: 332 046 точек нормы и 33 495 аномалий."),
        width_cm=12,
    )
    add_image(
        doc,
        CURRENT / "KPI" / "anomaly_distribution.png",
        FIG.caption("Метки KPI: 5 788 799 точек нормы и 134 114 аномалий."),
        width_cm=12,
    )
    add_paragraph(
        doc,
        "Живой Prometheus читается из локальных файлов. На диске 772 файла Parquet, "
        "история с 4 августа 2026 года, адрес контура 195.58.153.88:9090. "
        "В рядах есть backend, bot, worker, postgres, redis, node-exporter и проверки blackbox. "
        "Задание cAdvisor пустое, хостовые метрики берутся из node-exporter. "
        "Гистограммные корзины и служебные ряды процесса в признаковое пространство не входят.",
    )
    add_image(
        doc,
        CURRENT / "PROMETHEUS" / "features_data.png",
        FIG.caption(
            "Счётчик простоя CPU из node-exporter. Уровень растёт монотонно, "
            "для детектора используется приращение."
        ),
    )
    add_paragraph(
        doc,
        "Zabbix загружен из дампов базы. История содержит 16 626 504 строки: "
        "метрика — ключ элемента данных, сервис — узел. "
        "Тренды содержат 14 380 893 строки, значение — среднее за интервал, "
        "в имени метрики стоит пометка зерна trend_avg. "
        "История и тренды в один ряд не смешиваются: это разные масштабы времени.",
    )


def chapter_protocol(doc: Document) -> None:
    add_heading(doc, "2. Протокол сравнения детекторов")
    add_paragraph(
        doc,
        "Детектор учится без учителя: метод fit получает только признаки и не видит колонку label. "
        "Метка нужна один раз, когда по проверочной части ряда считаются precision, recall и PR-AUC. "
        "Случайное перемешивание не используется. У NAB обучающая часть ряда кончается перед первым "
        "размеченным окном аномалии; если окна нет, разрез ставится на 70 % временного диапазона. "
        "У KPI обучение и проверка взяты из разных файлов организаторов, а точки обучения, "
        "которые по времени попадают в проверку того же ряда, отбрасываются.",
    )
    add_paragraph(
        doc,
        "Главная метрика — PR-AUC. Аномалий мало, поэтому доля верных ответов на всём ряде "
        "почти ничего не различает. Precision и recall считаются по бинарному решению. "
        "Для детекторов, которые выдают непрерывную оценку, порог бинарного решения — "
        "97,5-й перцентиль оценок на обучающей части. ROC строится дополнительно.",
    )
    add_paragraph(
        doc,
        "В один прогон поставлены двенадцать детекторов scikit-learn. "
        "Простые правила по одной колонке value: z-оценка с порогом 3 и межквартильный размах. "
        "Методы ближайшего окружения и границы: Isolation Forest, LOF, One-Class SVM, kNN. "
        "Методы формы распределения: PCA по ошибке восстановления, HBOS, расстояние Махаланобиса, "
        "эллиптическая оболочка, однокомпонентная смесь гауссиан и k-средних. "
        "Один и тот же вектор признаков подаётся всем моделям, масштаб считается по обучающей части ряда.",
    )
    add_paragraph(
        doc,
        "One-Class SVM и kNN ограничены по числу обучающих точек (10 000 и 20 000): "
        "ряд длиннее предела в их прогон не входит. "
        "Эллиптическая оболочка оценивается не более чем по 8 000 случайных точек обучающей части. "
        "Короткий пробный прогон на трёх рядах NAB в отчёт качества не входит. "
        "Таблица ниже собрана полным прогоном 24 октября 2026 года.",
    )
    add_paragraph(
        doc,
        "NAB в прогоне — все 58 рядов, 365 558 точек. "
        "KPI в прогоне — срез из восьми рядов, первые восемь идентификаторов из пересечения "
        "файлов обучения и проверки: 822 319 точек обучения и 798 580 точек проверки. "
        "Полные файлы KPI (около 3,0 млн точек обучения и 2,9 млн точек проверки) в память целиком не загружались.",
    )


def chapter_results(doc: Document, summary: dict[tuple[str, str], dict[str, str]]) -> None:
    add_heading(doc, "3. Результаты и выбор модели")
    nab_models = list(MODEL_TITLES)
    add_paragraph(
        doc,
        "На NAB у десяти моделей совпадает число точек: 135 755 в обучении и 229 803 в проверке. "
        "У One-Class SVM на один длинный ряд меньше, поэтому в строке другие объёмы. "
        "Наибольший PR-AUC у Isolation Forest.",
    )
    headers = ["Модель", "PR-AUC", "Precision", "Recall", "Обучение", "Проверка"]
    add_table(doc, headers, metric_rows(summary, "NAB", nab_models))
    add_paragraph(doc, "Таблица 1. NAB, 58 рядов.", align=WD_ALIGN_PARAGRAPH.CENTER, size=12, first_line_indent_cm=0)
    add_image(
        doc,
        ML / "pr_auc_bars_NAB.png",
        FIG.caption("PR-AUC на NAB. Isolation Forest и HBOS стоят рядом, остальные ниже."),
    )
    add_image(
        doc,
        ML / "cm_NAB_iforest.png",
        FIG.caption("Матрица ошибок Isolation Forest на NAB."),
        width_cm=12,
    )

    kpi_main = [name for name in MODEL_TITLES if name not in KPI_SHORT_MODELS]
    add_paragraph(
        doc,
        "На срезе KPI десять моделей обучены на всех 822 319 точках. "
        "Разрыв уже заметный: Isolation Forest получает PR-AUC 0,464 при полноте 0,870 и точности 0,112. "
        "z-оценка на том же срезе держит точность 0,649 и полноту 0,061. "
        "Для мониторинга выбран режим, который пропускает меньше аномалий. "
        "Порог 97,5 % можно сдвинуть позже, если ложных тревог окажется слишком много.",
    )
    add_table(doc, headers, metric_rows(summary, "KPI", kpi_main))
    add_paragraph(
        doc,
        "Таблица 2. KPI, восемь рядов, полное обучение среза (822 319 / 798 580 точек).",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=12,
        first_line_indent_cm=0,
    )
    add_paragraph(
        doc,
        "One-Class SVM и kNN на этом срезе посчитаны только на двух коротких рядах, "
        "по 17 568 точек в обучении и в проверке. Их числа в таблицу 2 не входят и с остальными десятью не сравниваются.",
    )
    add_table(doc, headers, metric_rows(summary, "KPI", list(KPI_SHORT_MODELS)))
    add_paragraph(
        doc,
        "Таблица 3. KPI, только два коротких ряда. В общий рейтинг не входит.",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=12,
        first_line_indent_cm=0,
    )
    add_image(
        doc,
        ML / "pr_auc_bars_KPI.png",
        FIG.caption("PR-AUC на срезе KPI. Столбцы One-Class SVM и kNN относятся к двум коротким рядам."),
    )
    add_image(
        doc,
        ML / "pr_curves_KPI.png",
        FIG.caption("Кривые precision–recall на срезе KPI."),
    )
    add_image(
        doc,
        ML / "roc_curves_KPI.png",
        FIG.caption(
            "ROC на срезе KPI. Кривые различаются слабее, чем PR-AUC, поэтому модель выбрана по PR-AUC."
        ),
    )
    add_image(
        doc,
        ML / "cm_KPI_iforest.png",
        FIG.caption(
            "Матрица ошибок Isolation Forest на срезе KPI: "
            "9 224 найденные аномалии, 1 383 пропуска и 73 407 ложных тревог."
        ),
        width_cm=12,
    )
    iforest = summary[("iforest", "KPI")]
    add_paragraph(
        doc,
        "Для продукта и для текста диссертации выбран Isolation Forest. "
        f"На NAB его PR-AUC равен {fmt_metric(summary[('iforest', 'NAB')]['PR-AUC'])}, "
        f"на полном обучении среза KPI — {fmt_metric(iforest['PR-AUC'])}. "
        "Следующие по срезу KPI: расстояние Махаланобиса (0,385), k-средних (0,378), "
        "смесь гауссиан (0,374) и HBOS (0,355). Ансамбль не строился. "
        "Файл модели не сохранялся: каждый ряд обучается отдельно, "
        "воспроизводимый результат этого этапа — сводка reports/ml/compare_summary.csv и рисунки к ней.",
    )


def chapter_next(doc: Document) -> None:
    add_heading(doc, "4. Следующий этап")
    add_paragraph(
        doc,
        "К декабрю 2026 года закрыты состав данных и выбор детектора. "
        "Черновик текста диссертации собран в LaTeX на шаблоне института, "
        "бланк задания на выпускную работу заполнен. Номер приказа по университету в бланке пока пустой.",
    )
    add_paragraph(
        doc,
        "Дальше выбранный лес сохраняется в файл и ставится сервисом рядом с Prometheus или Zabbix. "
        "Сервис читает конфигурацию источника, считает те же признаки с окном 15 "
        "и отправляет оповещение на webhook. Контейнер и файл модели в этом отчёте ещё не представлены: "
        "это работа следующего этапа, после сдачи отчёта.",
    )
    add_paragraph(
        doc,
        "Научная статья планируется по уже посчитанному сравнению: какой детектор брать для телеметрии, "
        "если ряд нельзя перемешивать и метка не участвует в обучении. "
        "Срок публикации в календарном плане выпускной работы — 12 мая 2027 года.",
    )


def conclusion(doc: Document) -> None:
    add_heading(doc, "Заключение")
    add_paragraph(
        doc,
        "За период с 13 августа по 18 декабря 2026 года телеметрия четырёх источников сведена "
        "к одной схеме. Размеченные ряды NAB и KPI отделены от промышленной телеметрии Prometheus и Zabbix. "
        "Двенадцать детекторов без учителя сравнены на временном разрезе. "
        "По PR-AUC выбран Isolation Forest: 0,207 на NAB и 0,464 на срезе KPI. "
        "Следующая работа — сохранить эту модель и оформить сервис оповещения.",
    )


def attestation(doc: Document) -> None:
    page_break(doc)
    add_heading(doc, "АТТЕСТАЦИОННЫЙ ЛИСТ")
    add_center(doc, "уровня освоения профессиональных компетенций")
    add_center(doc, "в ходе прохождения практики")
    add_center(doc, "«Производственная практика (научно-исследовательская работа) 2»")
    add_center(doc, "обучающимся Синев Денис Евгеньевич", bold=True, space_before=8)
    add_center(doc, "Фамилия, имя, отчество студента полностью", size=12)
    add_paragraph(
        doc,
        "по направлению 01.04.02 Прикладная математика и информатика, группа М-25",
        space_before=8,
    )
    add_table(
        doc,
        ["Код", "Компетенция и индикаторы", "Уровень освоения"],
        [
            [
                "ПК-1",
                "Способен проводить научные исследования. ПК-1.1 работает с научной документацией. ПК-1.2 решает научные задачи прикладного характера.",
                "Выполнена большая часть индикаторов",
            ],
            [
                "ПК-2",
                "Способен использовать математические методы и программное обеспечение. ПК-2.1–ПК-2.3: выбор метода, выбор ПО, решение задачи.",
                "Выполнена большая часть индикаторов",
            ],
            [
                "ПК-3",
                "Способен получать прикладные результаты. ПК-3.1 работает с технической документацией. ПК-3.2 решает прикладные задачи.",
                "Выполнена большая часть индикаторов",
            ],
            [
                "ПК-4",
                "Способен применять математические методы при разработке ПО. ПК-4.1 модули. ПК-4.2 архитектура продукта.",
                "Выполнена большая часть индикаторов",
            ],
        ],
    )
    add_paragraph(doc, "Руководитель практики   ___________________ / С. М. Дудаков", space_before=12)
    add_paragraph(doc, "Научный руководитель   ___________________ / В. С. Секорин")
    add_paragraph(doc, "«18» декабря 2026 года")


def characteristic(doc: Document) -> None:
    page_break(doc)
    add_heading(doc, "ХАРАКТЕРИСТИКА НА ОБУЧАЮЩЕГОСЯ")
    add_center(doc, "прошедшего производственную практику")
    add_center(doc, "с 13.08.2026 года по 18.12.2026 года")
    add_center(doc, "(научно-исследовательская работа) 2")
    add_center(doc, "Синев Денис Евгеньевич", bold=True, space_before=8)
    add_center(doc, "(ФИО)", size=12)
    add_paragraph(doc, "2 курс, группа М-25, 01.04.02 – Прикладная математика и информатика", space_before=8)
    add_paragraph(
        doc,
        "В ходе практики у обучающегося сформированы компетенции в соответствии с рабочей программой практики.",
    )
    add_paragraph(
        doc,
        "Качество выполнения работы в соответствии с требованиями индивидуального задания на практику "
        "(отметить один из вариантов):",
    )
    for line in [
        "Задание выполнено полностью корректно",
        "Задание выполнено с небольшими недочетами",
        "Корректно выполнена существенная часть задания",
        "Задание не выполнено или содержит грубые ошибки",
    ]:
        add_paragraph(doc, "☐  " + line, first_line_indent_cm=0)
    add_paragraph(doc, "Замечания и рекомендации: ____________________________________________", space_before=8)
    add_paragraph(doc, "Итоговая оценка по практике ____________________________________", space_before=8)
    add_paragraph(doc, "Руководитель практики   ___________________ / С. М. Дудаков", space_before=12)
    add_paragraph(doc, "Научный руководитель   ___________________ / В. С. Секорин")
    add_paragraph(doc, "«18» декабря 2026 года")


def build() -> Path:
    summary = load_summary()
    expected = {(model, source) for model in MODEL_TITLES for source in ("NAB", "KPI")}
    missing = expected - set(summary)
    if missing:
        raise SystemExit(f"В сводке нет строк: {sorted(missing)}")

    doc = Document()
    _set_normal_style(doc)
    _set_margins(doc)
    title_page(doc)
    individual_assignment(doc)
    diary(doc)
    contents(doc)
    chapter_data(doc)
    chapter_protocol(doc)
    chapter_results(doc, summary)
    chapter_next(doc)
    conclusion(doc)
    attestation(doc)
    characteristic(doc)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT_PATH)
    return OUT_PATH


if __name__ == "__main__":
    path = build()
    print(path)

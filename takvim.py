"""Dayframe month calendar and daily agenda."""

from __future__ import annotations

import calendar
import sys
from datetime import date, datetime

from PySide6.QtCore import QDate, QEasingCurve, QEvent, QLocale, QPoint, QTime, Qt, QTimer, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPalette, QTextCharFormat
from PySide6.QtWidgets import (
    QApplication, QCalendarWidget, QDialog, QDialogButtonBox, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QDateEdit, QScrollArea, QSizePolicy, QTableView, QTextEdit, QTimeEdit, QVBoxLayout, QWidget,
)

import calendar_store


ENGLISH_LOCALE = QLocale(QLocale.Language.English, QLocale.Country.UnitedKingdom)


STYLE = """
QWidget { font-size: 10pt; }
QWidget#card { background: #211f1c; border: 1px solid #37332d; border-radius: 14px; }
QPushButton { background: #2d2924; border: 1px solid #494237; border-radius: 8px; padding: 8px 12px; }
QPushButton:hover { background: #3a332a; border-color: #917554; }
QPushButton:focus { border-color: #efb775; }
QPushButton#primary { background: #efb775; color: #25180c; font-weight: 600; }
QPushButton#primary:hover { background: #ffd39d; }
QPushButton#event { text-align: left; background: #3b2e20; border-color: #685035; font-weight: 600; }
QPushButton#event:hover, QPushButton#event:focus { border-color: #efb775; }
QLineEdit, QTextEdit { background: #191714; border: 1px solid #494237; border-radius: 6px; padding: 7px; }
QScrollArea { border: 0; }
QCalendarWidget QAbstractItemView { background: #171614; alternate-background-color: #29251f; }
QToolTip { background: #2d2924; color: #f4eee5; border: 1px solid #66523b; }
"""


def apply_dark_theme(app):
    app.setStyle("Fusion")
    palette = QPalette()
    colors = {
        "Window": "#171614", "WindowText": "#f4eee5",
        "Base": "#191714", "AlternateBase": "#29251f", "Text": "#f4eee5",
        "Button": "#2d2924", "ButtonText": "#f4eee5",
        "Highlight": "#efb775", "HighlightedText": "#25180c",
        "PlaceholderText": "#c0b4a5",
    }
    for role, color in colors.items():
        palette.setColor(QPalette.ColorRole[role], QColor(color))
    for role in (QPalette.ColorRole.Text, QPalette.ColorRole.WindowText, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor("#958778"))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)


def style_calendar(widget):
    widget.setLocale(ENGLISH_LOCALE)
    weekend = QTextCharFormat()
    weekend.setForeground(QColor("#e9a98e"))
    widget.setWeekdayTextFormat(Qt.DayOfWeek.Saturday, weekend)
    widget.setWeekdayTextFormat(Qt.DayOfWeek.Sunday, weekend)


def month_name(d: date) -> str:
    return f"{ENGLISH_LOCALE.standaloneMonthName(d.month)} {d.year}"


class EventDialog(QDialog):
    def __init__(self, parent, day: date, event=None):
        super().__init__(parent)
        self.setWindowTitle("Edit event" if event else "New event")
        self.setMinimumWidth(390)
        self.result_fields = None
        self.event = event
        outer = QVBoxLayout(self)
        heading = QLabel("Edit event" if event else "New event")
        heading.setStyleSheet("font-size: 17pt; font-weight: 700")
        outer.addWidget(heading)
        form = QFormLayout()
        self.title_edit = QLineEdit((event or {}).get("title", ""))
        self.date_edit = QDateEdit()
        event_day = date.fromisoformat(event["day"]) if event else day
        self.date_edit.setDate(QDate(event_day.year, event_day.month, event_day.day))
        self.date_edit.setCalendarPopup(True)
        style_calendar(self.date_edit.calendarWidget())
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.start_edit, self.end_edit = QTimeEdit(), QTimeEdit()
        self.start_edit.setDisplayFormat("HH:mm")
        self.end_edit.setDisplayFormat("HH:mm")
        for field, key, fallback in ((self.start_edit, "start", "09:00"), (self.end_edit, "end", "10:00")):
            h, m = map(int, (event or {}).get(key, fallback).split(":"))
            field.setTime(QTime(h, m))
        self.notes_edit = QTextEdit()
        self.notes_edit.setFixedHeight(90)
        self.notes_edit.setPlainText((event or {}).get("notes", ""))
        form.addRow("Title", self.title_edit)
        form.addRow("Date", self.date_edit)
        form.addRow("Start time", self.start_edit)
        form.addRow("End time", self.end_edit)
        form.addRow("Notes", self.notes_edit)
        outer.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Save")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Cancel")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        outer.addWidget(buttons)
        self.day = day

    def _save(self):
        title = self.title_edit.text().strip()
        start, end = self.start_edit.time().toString("HH:mm"), self.end_edit.time().toString("HH:mm")
        a = datetime.strptime(start, "%H:%M")
        b = datetime.strptime(end, "%H:%M")
        if not title:
            QMessageBox.warning(self, "Title required", "Enter a title for the event.")
            self.title_edit.setFocus()
            return
        if b <= a:
            QMessageBox.warning(self, "Invalid time range", "The end time must be after the start time.")
            return
        qday = self.date_edit.date()
        self.result_fields = (date(qday.year(), qday.month(), qday.day()).isoformat(), start, end,
                              title, self.notes_edit.toPlainText().strip())
        self.accept()


class CalendarWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Dayframe")
        self.resize(1080, 760)
        self.setMinimumSize(800, 570)
        self.selected = date.today()
        self.month = self.selected.replace(day=1)
        self.events = []
        self._signature = None
        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(28, 22, 28, 24)
        outer.setSpacing(16)
        header = QHBoxLayout()
        title = QLabel("Dayframe")
        title.setStyleSheet("font-size: 24pt; font-weight: 750")
        header.addWidget(title)
        header.addStretch()
        today_button = QPushButton("Today")
        today_button.clicked.connect(self.go_today)
        header.addWidget(today_button)
        outer.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(14)
        outer.addLayout(content, 1)
        left = QWidget(); left.setObjectName("card")
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(18, 14, 18, 16)
        nav = QHBoxLayout()
        prev = QPushButton("‹"); prev.setFixedWidth(40); prev.clicked.connect(lambda: self.change_month(-1))
        nxt = QPushButton("›"); nxt.setFixedWidth(40); nxt.clicked.connect(lambda: self.change_month(1))
        self.month_label = QLabel()
        self.month_label.setStyleSheet("font-size: 15pt; font-weight: 700")
        self.month_label.ensurePolished()
        metrics = self.month_label.fontMetrics()
        label_width = max(
            metrics.horizontalAdvance(month_name(date(8888, month, 1)))
            for month in range(1, 13)
        )
        self.month_label.setFixedWidth(label_width + 12)
        self.month_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(prev)
        nav.addWidget(self.month_label)
        nav.addWidget(nxt)
        nav.addStretch()
        left_layout.addLayout(nav)
        self.calendar = QCalendarWidget()
        style_calendar(self.calendar)
        self.calendar.setGridVisible(False)
        self.calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.setNavigationBarVisible(False)
        self.calendar.setMinimumHeight(420)
        self.calendar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.calendar.clicked.connect(self._calendar_clicked)
        self.calendar.selectionChanged.connect(self._calendar_selection_changed)
        self.calendar.currentPageChanged.connect(self._calendar_page_changed)
        self.calendar_view = self.calendar.findChild(QTableView)
        self.calendar_view.viewport().installEventFilter(self)
        self.month_overlay = QWidget(self.calendar)
        self.month_overlay.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.month_overlay.hide()
        self.outgoing_month = QLabel(self.month_overlay)
        self.incoming_month = QLabel(self.month_overlay)
        self.month_transition = QVariantAnimation(self)
        self.month_transition.setDuration(180)
        self.month_transition.setStartValue(0)
        self.month_transition.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.month_transition.valueChanged.connect(self._position_month_frames)
        self.month_transition.finished.connect(self.month_overlay.hide)
        left_layout.addWidget(self.calendar, 1)
        content.addWidget(left, 3)

        right = QWidget(); right.setObjectName("card"); right.setMinimumWidth(320); right.setMaximumWidth(430)
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(18, 18, 18, 16)
        self.agenda_title = QLabel()
        self.agenda_title.setStyleSheet("font-size: 16pt; font-weight: 700")
        self.agenda_subtitle = QLabel("Daily schedule")
        self.agenda_subtitle.setStyleSheet("color: #c0b4a5")
        right_layout.addWidget(self.agenda_title)
        right_layout.addWidget(self.agenda_subtitle)
        add = QPushButton("＋  Add event"); add.setObjectName("primary"); add.clicked.connect(self.add_event)
        right_layout.addWidget(add)
        self.scroll = QScrollArea(); self.scroll.setWidgetResizable(True)
        self.agenda_content = QWidget(); self.agenda_layout = QVBoxLayout(self.agenda_content)
        self.agenda_layout.setContentsMargins(0, 8, 6, 8); self.agenda_layout.setSpacing(2)
        self.scroll.setWidget(self.agenda_content)
        right_layout.addWidget(self.scroll, 1)
        content.addWidget(right, 2)

        self._refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._poll)
        self.timer.start(2500)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Type.Wheel and watched is self.calendar_view.viewport():
            previous_month = self.month
            view = self.calendar_view
            first_week_y = view.viewport().mapTo(view, QPoint()).y() + view.rowViewportPosition(1)
            grid = view.rect().adjusted(0, first_week_y, 0, 0)
            outgoing = view.grab(grid)
            QTimer.singleShot(0, self, lambda: self._slide_month(previous_month, grid, outgoing))
        return super().eventFilter(watched, event)

    def _slide_month(self, previous_month, grid, outgoing):
        if self.month == previous_month:
            return
        self.month_transition.stop()
        self.month_overlay.move(self.calendar_view.mapTo(self.calendar, grid.topLeft()))
        self.month_overlay.resize(grid.size())
        self.outgoing_month.setPixmap(outgoing)
        self.incoming_month.setPixmap(self.calendar_view.grab(grid))
        for frame in (self.outgoing_month, self.incoming_month):
            frame.resize(self.month_overlay.size())
        distance = self.month_overlay.height()
        self.month_transition.setEndValue(-distance if self.month > previous_month else distance)
        self._position_month_frames(0)
        self.month_overlay.raise_()
        self.month_overlay.show()
        self.month_transition.start()

    def _position_month_frames(self, offset):
        self.outgoing_month.move(0, offset)
        self.incoming_month.move(0, offset - self.month_transition.endValue())

    def _calendar_clicked(self, qdate):
        self._select_qdate(qdate)

    def _calendar_selection_changed(self):
        self._select_qdate(self.calendar.selectedDate())

    def _calendar_page_changed(self, year, month):
        self.month = date(year, month, 1)
        self._refresh(sync_calendar=False)

    def _select_qdate(self, qdate):
        chosen = date(qdate.year(), qdate.month(), qdate.day())
        if chosen != self.selected:
            self.selected = chosen
            self.month = chosen.replace(day=1)
            self._refresh()

    def go_today(self):
        self.selected = date.today()
        self.month = self.selected.replace(day=1)
        self._refresh()

    def change_month(self, delta):
        idx = self.month.year * 12 + self.month.month - 1 + delta
        year, month0 = divmod(idx, 12)
        self.month = date(year, month0 + 1, 1)
        self.selected = date(year, month0 + 1, min(self.selected.day, calendar.monthrange(year, month0 + 1)[1]))
        self._refresh()

    def _refresh(self, *, sync_calendar=True):
        scroll_value = self.scroll.verticalScrollBar().value() if hasattr(self, "scroll") else 0
        self.month_label.setText(month_name(self.month))
        if sync_calendar:
            self.calendar.blockSignals(True)
            self.calendar.setSelectedDate(QDate(self.selected.year, self.selected.month, self.selected.day))
            self.calendar.setCurrentPage(self.month.year, self.month.month)
            self.calendar.blockSignals(False)
        self.events, event_days, error = self._read_data()
        self._signature = (self.events, event_days, error)
        self.calendar.setDateTextFormat(QDate(), QTextCharFormat())
        for day_number in range(1, calendar.monthrange(self.month.year, self.month.month)[1] + 1):
            day = date(self.month.year, self.month.month, day_number)
            fmt = QTextCharFormat()
            fmt.setFontWeight(QFont.Weight.DemiBold)
            fmt.setBackground(QColor("#503a24" if day_number in event_days else "#28241f"))
            self.calendar.setDateTextFormat(QDate(day.year, day.month, day.day), fmt)
        self.agenda_title.setText(f"{self.selected.day} {month_name(self.selected)}")
        while self.agenda_layout.count():
            item = self.agenda_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.hide()
                widget.deleteLater()
        if error:
            label = QLabel(f"Could not load calendar data:\n{error}"); label.setWordWrap(True)
            label.setStyleSheet("color: #ffb4a0"); self.agenda_layout.addWidget(label)
        else:
            grouped = {h: [] for h in range(24)}
            for event in self.events:
                grouped[int(event["start"][:2])].append(event)
            for hour in range(24):
                row = QHBoxLayout(); time_label = QLabel(f"{hour:02d}:00")
                time_label.setFixedWidth(48); time_label.setStyleSheet("color: #c0b4a5; font-size: 9pt")
                row.addWidget(time_label, 0, Qt.AlignmentFlag.AlignTop)
                if grouped[hour]:
                    cards = QVBoxLayout(); cards.setSpacing(5)
                    for event in grouped[hour]:
                        card = QPushButton(f"{event['start']}–{event['end']}\n{event['title']}")
                        card.setToolTip(event.get("notes", "") or "Click to edit")
                        card.setObjectName("event")
                        card.clicked.connect(lambda checked=False, ev=event: self.edit_event(ev))
                        cards.addWidget(card)
                    row.addLayout(cards, 1)
                else:
                    rule = QWidget(); rule.setFixedHeight(1); rule.setStyleSheet("background:#37332d")
                    row.addWidget(rule, 1)
                container = QWidget(); container.setLayout(row)
                self.agenda_layout.addWidget(container)
            if not self.events:
                empty = QLabel("No events scheduled."); empty.setStyleSheet("color:#c0b4a5; padding-left:52px")
                self.agenda_layout.insertWidget(0, empty)
        self.agenda_layout.addStretch(1)
        self.scroll.verticalScrollBar().setValue(scroll_value)

    def _save_dialog(self, dialog):
        dialog.exec()
        if dialog.result_fields is None:
            return
        try:
            if dialog.event:
                calendar_store.update_event(dialog.event["id"], *dialog.result_fields)
            else:
                calendar_store.add_event(*dialog.result_fields)
        except Exception as exc:
            QMessageBox.critical(self, "Could not save the event", str(exc))
        self._refresh()

    def add_event(self):
        self._save_dialog(EventDialog(self, self.selected))

    def edit_event(self, event):
        dialog = EventDialog(self, self.selected, event)
        buttons = dialog.findChild(QDialogButtonBox)
        delete = buttons.addButton("Delete", QDialogButtonBox.ButtonRole.DestructiveRole)
        delete.clicked.connect(lambda: self._delete_from_dialog(dialog, event))
        self._save_dialog(dialog)

    def _delete_from_dialog(self, dialog, event):
        answer = QMessageBox.question(dialog, "Delete event", f"Delete “{event['title']}”?",
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                      QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            try:
                calendar_store.delete_event(event["id"])
                dialog.result_fields = None
                dialog.accept()
                self._refresh()
            except Exception as exc:
                QMessageBox.critical(dialog, "Could not delete the event", str(exc))

    def _poll(self):
        # Keep the current day and scroll location while showing edits made by CLI/other processes.
        events, event_days, error = self._read_data()
        signature = (events, event_days, error)
        if signature != self._signature:
            self._refresh()

    def _read_data(self):
        try:
            events = calendar_store.list_events(self.selected.isoformat())
            event_days = calendar_store.month_event_days(self.month.year, self.month.month)
            return events, event_days, ""
        except Exception as exc:
            return [], set(), str(exc)


def main():
    QLocale.setDefault(ENGLISH_LOCALE)
    app = QApplication(sys.argv)
    app.setApplicationName("Dayframe")
    app.setDesktopFileName("dayframe")
    apply_dark_theme(app)
    window = CalendarWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

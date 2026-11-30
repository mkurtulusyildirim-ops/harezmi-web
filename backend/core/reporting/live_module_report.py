"""Gercek arayuz girdisi ve hesap sonucu ile alt modul raporlama adaptoru."""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Any
from copy import deepcopy


_RESULT_ATTRS = (
    "_ai_pdf_sonuc", "_sonuc_verisi", "sonuc_dict", "hesap_sonucu",
    "sonuc", "rapor_verisi", "hesap_verisi",
)
_OUTPUT_NAMES = ("sonuc", "rapor", "result", "cikti", "output")
_SENSITIVE_NAMES = ("password", "sifre", "token", "secret", "api_key", "apikey")
_PLACEHOLDER_WORDS = ("parametreleri girin", "hesapla butonuna", "henüz hesaplanmadı", "henuz hesaplanmadi")


def _widget_label(widget) -> str:
    """Widget icin QLabel buddy veya QFormLayout etiketini bulur."""
    try:
        from PySide6.QtWidgets import QFormLayout, QLabel
        parent = widget.parentWidget()
        if parent is None:
            return ""
        for label in parent.findChildren(QLabel):
            if label.buddy() is widget and label.text().strip():
                return label.text().strip().rstrip(":")
        layout = parent.layout()
        if isinstance(layout, QFormLayout):
            for row in range(layout.rowCount()):
                label_item = layout.itemAt(row, QFormLayout.LabelRole)
                field_item = layout.itemAt(row, QFormLayout.FieldRole)
                if label_item and field_item and field_item.widget() is widget:
                    label = label_item.widget()
                    if label:
                        return label.text().strip().rstrip(":")
    except Exception:
        pass
    return ""


def _input_values(frame) -> dict[str, Any]:
    from PySide6.QtWidgets import (
        QCheckBox, QComboBox, QDoubleSpinBox, QLineEdit, QRadioButton, QSpinBox,
        QTableWidget,
    )

    values: dict[str, Any] = {}
    types = (QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox, QRadioButton)
    widgets = [widget for cls in types for widget in frame.findChildren(cls)]
    attribute_names = {
        id(value): key for key, value in vars(frame).items()
        if any(isinstance(value, cls) for cls in types)
    }
    for widget in widgets:
        try:
            # isVisible() rejects valid fields inside an inactive tab. Explicitly
            # hidden inputs are excluded, while inactive tab contents are read.
            if not widget.isEnabled() or widget.isHidden():
                continue
            name = widget.objectName().strip() or attribute_names.get(id(widget), "")
            if any(word in name.casefold() for word in _SENSITIVE_NAMES + _OUTPUT_NAMES):
                continue
            label = _widget_label(widget)
            key = label or name or f"Alan {len(values) + 1}"
            if isinstance(widget, QLineEdit):
                if widget.echoMode() != QLineEdit.EchoMode.Normal:
                    continue
                value = widget.text().strip()
                if not value:
                    continue
            elif isinstance(widget, QComboBox):
                value = widget.currentText().strip()
                if not value:
                    continue
            elif isinstance(widget, (QSpinBox, QDoubleSpinBox)):
                value = widget.value()
            else:
                value = bool(widget.isChecked())
            if key in values:
                key = f"{key} ({name or len(values) + 1})"
            values[key] = value
        except RuntimeError:
            continue
    for table in frame.findChildren(QTableWidget):
        try:
            if table.isHidden() or not table.isEnabled():
                continue
            table_name = table.objectName().strip() or attribute_names.get(id(table), "")
            if any(word in table_name.casefold() for word in _OUTPUT_NAMES):
                continue
            for row in range(table.rowCount()):
                for column in range(table.columnCount()):
                    item = table.item(row, column)
                    value = item.text().strip() if item else ""
                    if not value:
                        continue
                    header_item = table.horizontalHeaderItem(column)
                    column_name = header_item.text().strip() if header_item else f"Sütun {column + 1}"
                    values[f"{table_name or 'Tablo'} / Satır {row + 1} / {column_name}"] = value
        except RuntimeError:
            continue
    return values


def _result_values(frame) -> dict[str, Any]:
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QTableWidget, QTextBrowser, QTextEdit

    for attr in _RESULT_ATTRS:
        try:
            value = getattr(frame, attr, None)
            if isinstance(value, dict) and value:
                if value.get("basarili") is False or value.get("success") is False:
                    return {}
                return {"hesap_sonucu": value}
            if value is not None and not isinstance(value, (str, int, float, bool)):
                as_dict = getattr(value, "__dict__", None)
                if isinstance(as_dict, dict) and as_dict:
                    return {"hesap_sonucu": as_dict}
        except RuntimeError:
            continue

    outputs: dict[str, str] = {}
    attribute_widgets = {
        id(value): key for key, value in vars(frame).items()
        if isinstance(value, (QTextEdit, QPlainTextEdit, QTextBrowser, QTableWidget, QLabel))
    }
    for cls in (QTextEdit, QPlainTextEdit, QTextBrowser):
        for widget in frame.findChildren(cls):
            name = widget.objectName().strip() or attribute_widgets.get(id(widget), "")
            if not any(token in name.casefold() for token in _OUTPUT_NAMES):
                continue
            try:
                text = widget.toPlainText().strip()
                lowered = text.casefold()
                if (text and not any(p in lowered for p in _PLACEHOLDER_WORDS)
                        and not any(word in lowered for word in ("geçersiz giriş", "gecersiz giris", "hesaplama hatası", "hesaplama hatasi"))):
                    outputs[name or "Hesap raporu"] = text
            except RuntimeError:
                pass
    for widget in frame.findChildren(QLabel):
        name = widget.objectName().strip() or attribute_widgets.get(id(widget), "")
        if not any(token in name.casefold() for token in _OUTPUT_NAMES):
            continue
        try:
            text = widget.text().strip()
            lowered = text.casefold()
            if (text and not any(p in lowered for p in _PLACEHOLDER_WORDS)
                    and not any(word in lowered for word in ("geçersiz giriş", "gecersiz giris", "hesaplama hatası", "hesaplama hatasi"))):
                outputs[name or "Hesap sonucu"] = text
        except RuntimeError:
            pass
    for table in frame.findChildren(QTableWidget):
        name = table.objectName().strip() or attribute_widgets.get(id(table), "")
        if not any(token in name.casefold() for token in _OUTPUT_NAMES):
            continue
        try:
            rows = []
            for row in range(table.rowCount()):
                values = []
                for column in range(table.columnCount()):
                    item = table.item(row, column)
                    values.append(item.text().strip() if item else "")
                if any(values):
                    rows.append(values)
            if rows:
                outputs[name or "Sonuç tablosu"] = rows
        except RuntimeError:
            pass
    return outputs


def collect_live_module_data(frame) -> tuple[dict[str, Any], dict[str, Any]]:
    """Hesaplama aninda birlikte kaydedilen gercek girdi ve sonucu dondurur."""
    if frame is None:
        raise ValueError("Raporlanacak alt modül arayüzü bulunamadı.")
    inputs = getattr(frame, "_ai_pdf_girdi", None)
    results = getattr(frame, "_ai_pdf_sonuc", None)
    if not inputs:
        raise ValueError("Bu alt modülde raporlanabilir bir hesap çalıştırılmadı. Önce Hesapla düğmesine basın.")
    if not results:
        raise ValueError("Hesap girdisi kaydedildi ancak sonuç alınamadı; alt modül sonucu rapora aktarmıyor.")
    if _input_values(frame) != inputs:
        raise ValueError("Form girdileri son başarılı hesaptan sonra değişmiş. Rapor oluşturmadan önce hesabı yeniden çalıştırın.")
    return dict(inputs), dict(results)


def arm_calculation_capture(frame) -> None:
    """Hesaplama tamamlanınca form girdisi ile sonucu aynı snapshot'ta saklar."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QPushButton

    if frame is None or getattr(frame, "_ai_capture_armed", False):
        return
    frame._ai_capture_armed = True
    try:
        frame._ai_pdf_baslangic_sonucu = deepcopy(_result_values(frame))
    except Exception:
        frame._ai_pdf_baslangic_sonucu = _result_values(frame)

    def capture(*_args):
        try:
            inputs = _input_values(frame)
            results = _result_values(frame)
            if inputs and results:
                old_inputs = getattr(frame, "_ai_pdf_girdi", None)
                old_results = getattr(frame, "_ai_pdf_sonuc", None)
                baseline = getattr(frame, "_ai_pdf_baslangic_sonucu", None)
                if inputs == old_inputs or (results != old_results and results != baseline):
                    frame._ai_pdf_girdi = inputs
                    frame._ai_pdf_sonuc = deepcopy(results)
        except Exception:
            return

    # Hesaplama düğmesinin mevcut slotları önce çalışır; sıfır gecikmeli kayıt
    # böylece senkron hesapların yeni sonuç nesnesini görür.
    for button in frame.findChildren(QPushButton):
        text = button.text().casefold()
        if any(word in text for word in ("hesap", "calculate", "analiz", "çalıştır", "calistir", "boyutlandır", "boyutlandir")):
            button.clicked.connect(lambda *_args, target=frame: QTimer.singleShot(0, capture))

    # Asenkron hesap motorlarında sonuç sinyalini de dinle.
    for signal_name in ("hesap_tamamlandi", "calculation_completed", "sonuc_hazir"):
        signal = getattr(frame, signal_name, None)
        if signal is not None and hasattr(signal, "connect"):
            try:
                signal.connect(capture)
            except (RuntimeError, TypeError):
                pass


def _flatten(data: Any, prefix: str = "") -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    if isinstance(data, dict):
        for key, value in data.items():
            rows.extend(_flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(data, (list, tuple)):
        if all(not isinstance(item, (dict, list, tuple)) for item in data):
            rows.append((prefix or "Değer", ", ".join(map(str, data))))
        else:
            for index, value in enumerate(data, 1):
                rows.extend(_flatten(value, f"{prefix}[{index}]"))
    else:
        rows.append((prefix or "Değer", str(data)))
    return rows


def live_module_pdf(proje_adi: str, muhendis: str, oda_sicil: str,
                    girdi_dict: dict, sonuc_dict: dict, cikti_yolu: str,
                    modul: dict | None = None, **_kw) -> str:
    """Statik demo şablonları yerine yalnızca verilen çalışma verisini PDF'e yazar."""
    if not isinstance(girdi_dict, dict) or not girdi_dict:
        raise ValueError("Gerçek hesap girdisi olmadan rapor üretilemez.")
    if not isinstance(sonuc_dict, dict) or not sonuc_dict:
        raise ValueError("Gerçek hesap sonucu olmadan rapor üretilemez.")

    from core.reporting.uzman_rapor_motoru import UzmanRaporMotoru

    title = (modul or {}).get("ad") or (modul or {}).get("alt_baslik") or "Alt Modül Hesap Raporu"
    standard = (modul or {}).get("standart") or "Bu rapor, modülün çalışma anında sunduğu çıktıları içerir."
    motor = UzmanRaporMotoru(proje_adi, muhendis, oda_sicil)
    motor.kapak(str(title).upper(), "Gerçek arayüz girdileri ve hesap sonucu")
    motor.bolum(1, "Rapor Kapsamı")
    motor.paragraf(
        "Bu rapor, seçili alt modülün arayüzünden toplanan mevcut giriş değerlerini ve hesaplama "
        "sonucunu gösterir. Bağımsız standart uygunluk denetimi veya mühendis onayı içermez."
    )
    motor.bolum(2, "Hesap Girdileri")
    rows = [[escape(k), escape(v)] for k, v in _flatten(girdi_dict)]
    motor.tablo("Çalışma anında okunan arayüz değerleri", ["Parametre", "Değer"], rows)
    motor.bolum(3, "Hesap Sonucu")
    rows = [[escape(k), escape(v)] for k, v in _flatten(sonuc_dict)]
    motor.tablo("Alt modülün ürettiği sonuç", ["Sonuç alanı", "Değer / içerik"], rows)
    motor.bolum(4, "Yöntem Bilgisi")
    motor.paragraf(f"Modül kataloğundaki standart/yöntem notu: <b>{escape(str(standard))}</b>")
    motor.paragraf("Hesap formülleri, kabuller ve sınır değerleri ilgili alt modülün teknik dokümantasyonundan ayrıca doğrulanmalıdır.")
    motor.bolum(5, "Veri Kaynağı ve Sınırlamalar")
    motor.paragraf("Girdiler ve sonuç, modülün hesaplama tamamlandığında sunduğu çalışma verisinden birlikte alınmıştır.")
    motor.paragraf("Bu raporda örnek şablon değerleri gerçek proje sonucu olarak kullanılmamıştır.")
    return motor.uret(str(Path(cikti_yolu)))

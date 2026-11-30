"""Общее оформление полей Django Forms в существующем Bootstrap UI."""

from django import forms


class BootstrapFormMixin:
    """Назначить классы виджетам без изменения правил проверки данных."""

    def __init__(self, *args, **kwargs):
        """Сохранить стандартную инициализацию формы и настроить виджеты."""
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css = "form-check-input"
            elif isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"
            widget.attrs["class"] = css

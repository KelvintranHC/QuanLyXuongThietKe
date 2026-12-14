from calendar import monthrange
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from django import forms
from django.http import QueryDict
from django.utils import timezone

QUICK_PERIODS = (
    ("all", "Tất cả"), ("today", "Hôm nay"), ("week", "Tuần này"), ("month", "Tháng này"),
)


class DateRangeForm(forms.Form):
    start = forms.DateField(label="Từ ngày", input_formats=["%Y-%m-%d"],
                            widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))
    end = forms.DateField(label="Đến ngày", input_formats=["%Y-%m-%d"],
                          widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"))

    def clean(self):
        values = super().clean()
        start, end = values.get("start"), values.get("end")
        if start and end and start > end:
            self.add_error("end", "Ngày kết thúc phải từ ngày bắt đầu trở đi.")
        return values


@dataclass(frozen=True)
class ReportingPeriod:
    key: str
    start: date | None = None
    end: date | None = None

    @property
    def query(self):
        values = QueryDict(mutable=True)
        if self.start:
            values["period"] = self.key
            if self.key == "custom":
                values["start"] = self.start.isoformat()
                values["end"] = self.end.isoformat()
        return values

    def orders(self, orders):
        return orders.filter(received_date__range=(self.start, self.end)) if self.start else orders

    def payments(self, payments):
        if not self.start:
            return payments
        tz = timezone.get_current_timezone()
        return payments.filter(created_at__range=(
            datetime.combine(self.start, time.min, tz),
            datetime.combine(self.end, time.max, tz),
        ))


def read_period(params, today):
    key = params.get("period", "all")
    if key == "custom":
        form = DateRangeForm(params)
        if not form.is_valid():
            return ReportingPeriod(key), form
        return ReportingPeriod(key, form.cleaned_data["start"], form.cleaned_data["end"]), form

    start = end = today
    if key == "week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif key == "month":
        start = today.replace(day=1)
        end = today.replace(day=monthrange(today.year, today.month)[1])
    elif key != "today":
        return ReportingPeriod("all"), DateRangeForm()
    return ReportingPeriod(key, start, end), DateRangeForm(initial={"start": start, "end": end})
